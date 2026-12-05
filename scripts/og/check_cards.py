#!/usr/bin/env python3
"""check_cards.py — 构建后检查文章 OG 分享卡：标题墨迹有没有越界。

卡片的折行、标点禁则、字号阶梯规则很多（themes/xuanmo/layouts/partials/og/），改字体、
字号或栏宽之后的回归只能靠看图。本脚本扫描构建产物里所有引用了生成卡
（/og/bg-split_*.png）的页面，逐张量出标题区墨迹范围，与安全区比较。

用法: python3 scripts/og/check_cards.py [构建输出目录，默认 public/]   （退出码非 0 = 有越界）
依赖：pip3 install --user pillow
"""
import os
import re
import sys
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parent.parent.parent

# 版式常量，须与 themes/xuanmo/layouts/partials/og/card.html 一致
CARD = (1200, 630)
BG = (0xEF, 0xE6, 0xD2)             # 右侧素宣底色
TITLE_BAND = (424, 135, 1164, 478)  # 标题可能出现的区域（避开署名、日期、印章与发丝线）
SAFE = (430, 1140, 135, 478)        # 标题墨迹必须落在 x 430..1140、y 135..478
THRESH = 60                         # 与底色的单通道差超过它才算墨迹
CARD_RE = re.compile(r'property="og:image" content="[^"]*/(og/bg-split_[^"]+\.png)"')


def ink_bbox(path: Path):
    im = Image.open(path).convert("RGB")
    if im.size != CARD:
        return "size", im.size
    band = im.crop(TITLE_BAND)
    r, g, b = ImageChops.difference(band, Image.new("RGB", band.size, BG)).split()
    mask = ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v > THRESH else 0)
    box = mask.getbbox()
    if not box:
        return "noink", None
    x0, y0 = TITLE_BAND[0], TITLE_BAND[1]
    return "ok", (box[0] + x0, box[1] + y0, box[2] + x0, box[3] + y0)


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "public"
    pages = {}
    for html in out.rglob("*.html"):
        if not html.is_file():  # 目录式页面的目录名也以 .html 结尾
            continue
        m = CARD_RE.search(html.read_text(encoding="utf-8", errors="replace"))
        if m:
            pages.setdefault(m.group(1), []).append(html)
    if not pages:
        sys.exit(f"{out}: 没有找到生成卡（/og/bg-split_*.png）——是构建产物目录吗？")

    offenders, sizes, ext = [], [], [9999, 0, 9999, 0]
    for card, refs in sorted(pages.items()):
        path = out / card
        if not path.exists():
            offenders.append(f"{card}: 被引用但文件不存在")
            continue
        sizes.append(path.stat().st_size)
        status, val = ink_bbox(path)
        if status != "ok":
            offenders.append(f"{card}: {status} {val} ← {refs[0].relative_to(out)}")
            continue
        sx0, sx1, sy0, sy1 = SAFE
        bad = (val[0] < sx0, val[2] > sx1, val[1] < sy0, val[3] > sy1)
        if any(bad):
            offenders.append(f"{card}: 墨迹 x {val[0]}..{val[2]} y {val[1]}..{val[3]} 越出安全区 ← {refs[0].relative_to(out)}")
        ext = [min(ext[0], val[0]), max(ext[1], val[2]), min(ext[2], val[1]), max(ext[3], val[3])]

    kb = [s / 1024 for s in sizes]
    print(f"生成卡 {len(pages)} 张，被 {sum(len(v) for v in pages.values())} 个页面引用")
    print(f"标题墨迹范围 x {ext[0]}..{ext[1]}（安全区 {SAFE[0]}..{SAFE[1]}）  y {ext[2]}..{ext[3]}（安全区 {SAFE[2]}..{SAFE[3]}）")
    print(f"文件大小 最小 {min(kb):.0f} KB / 平均 {sum(kb) / len(kb):.0f} KB / 最大 {max(kb):.0f} KB")
    if offenders:
        print(f"✗ 越界 {len(offenders)} 张：")
        for o in offenders:
            print("  -", o)
        sys.exit(1)
    print("✓ 分享卡全部在安全区内")


if __name__ == "__main__":
    main()
