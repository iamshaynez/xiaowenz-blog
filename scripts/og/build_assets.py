#!/usr/bin/env python3
"""build_assets.py — 生成文章 OG 分享卡的静态物料（背景图 + 字体子集 + 字符集）。

文章分享卡由主题在构建期按标题渲染（themes/xuanmo/layouts/partials/og/），依赖三样物料：

  themes/xuanmo/assets/og/bg-split.png    背景底图：水墨西洋杯（裁自 og-site 品牌卡左半）+ 素宣 + 发丝线 + 朱红印章
  themes/xuanmo/assets/fonts/*-vN.otf|ttf  字体子集：标题 思源宋体 SemiBold、署名/日期 Libre Baskerville（文件名带版本号）
  themes/xuanmo/assets/og/charset.txt    字体子集覆盖的字符集（Hugo 与 lint-content.py 共用：标题超出即回退默认品牌卡）

源字体不入库：它们是 SIL OFL 授权，入库的是子集产物与协议文本（assets/fonts/）。
只有改版式或扩字符集时才需要重跑：

  python3 scripts/og/build_assets.py --serif <NotoSerifCJKsc-SemiBold.otf> --latin <LibreBaskerville.ttf>

源字体下载地址见 assets/fonts/README.md。依赖：pip3 install --user fonttools pillow
"""
import argparse
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent.parent
ASSETS = ROOT / "themes" / "xuanmo" / "assets"

# 色值取自现有品牌卡（og-site / og-about）：素宣、墨、朱红印章、发丝线
CREAM2 = (0xEF, 0xE6, 0xD2)
VERM = (0x94, 0x24, 0x1A)
HAIR = (0x5A, 0x53, 0x42)
PANEL_W = 420  # 左侧插画栏宽度；右侧标题区 x 480..1120（640px）
# 字体内容变更（换字重、换字形）时递增：Hugo 的产物哈希不含字体字节，靠文件名换版本让全部卡片换 URL
FONT_REV = "v1"

SERIF_NAME = ("Xuanmo OG Serif SC", "SemiBold", "XuanmoOGSerifSC-SemiBold")
LATIN_NAME = ("Xuanmo OG Latin Serif", "Regular", "XuanmoOGLatinSerif-Regular")


def blend(a, b, t):
    return tuple(round(x * (1 - t) + y * t) for x, y in zip(a, b))


def og_charset() -> str:
    """分享卡标题可用的字符：ASCII、Latin-1、常用符号、CJK 标点与全半角形式、GB2312 全部汉字。"""
    chars = set(chr(c) for c in range(0x20, 0x7F))
    chars |= set(chr(c) for c in range(0xA0, 0x100))
    chars |= set("‐‑‒–—―“”‘’…·•‧′″€£¥×÷±≤≥≠≈→←↑↓")
    chars |= set(chr(c) for c in range(0x2000, 0x2070))
    chars |= set(chr(c) for c in range(0x3000, 0x3040))
    chars |= set(chr(c) for c in range(0xFF00, 0xFFF0))
    for lead in range(0xB0, 0xF8):  # GB2312 一二级汉字 6763 个
        for trail in range(0xA1, 0xFF):
            try:
                chars.add(bytes([lead, trail]).decode("gb2312"))
            except UnicodeDecodeError:
                pass
    return "".join(sorted(chars))


def rename(font: TTFont, family: str, subfamily: str, ps_name: str) -> None:
    """子集属于修改版本：按 OFL 惯例改掉字体内部名称，不占用原字体名。"""
    for rec in font["name"].names:
        if rec.nameID in (1, 16):
            rec.string = family
        elif rec.nameID in (2, 17):
            rec.string = subfamily
        elif rec.nameID == 4:
            rec.string = f"{family} {subfamily}"
        elif rec.nameID == 6:
            rec.string = ps_name
        elif rec.nameID == 3:
            rec.string = f"{ps_name}-subset"


def subset_font(src: Path, dst: Path, text: str, names: tuple[str, str, str]) -> None:
    font = TTFont(src)
    if "fvar" in font:  # 可变字体先固化到 400 字重
        font = instantiateVariableFont(font, {"wght": 400})
    opts = subset.Options()
    opts.name_IDs = ["*"]
    opts.name_legacy = True
    opts.name_languages = ["*"]
    opts.notdef_outline = True
    opts.recommended_glyphs = True
    opts.hinting = False  # Hugo 以 HintingNone 渲染，提示信息无用
    # Hugo 的文字渲染不走 OpenType 排版特性：不留 GSUB/GPOS，也就不带出各语言变体字形
    opts.layout_features = []
    opts.drop_tables += ["GPOS", "GSUB", "DSIG"]
    sub = subset.Subsetter(options=opts)
    sub.populate(text=text)
    sub.subset(font)
    rename(font, *names)
    dst.parent.mkdir(parents=True, exist_ok=True)
    font.save(dst)
    print(f"{dst.relative_to(ROOT)}  {dst.stat().st_size / 1024:.0f} KB  glyphs={font['maxp'].numGlyphs}")


def build_bg(og_site: Path, dst: Path) -> None:
    src = Image.open(og_site).convert("RGB")
    panel = src.crop((70, 0, 530, 630)).resize((PANEL_W, 630), Image.LANCZOS)
    im = Image.new("RGB", (1200, 630), CREAM2)
    im.paste(panel, (0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([PANEL_W, 0, PANEL_W, 629], fill=blend(CREAM2, HAIR, 0.72))
    d.rectangle([480, 486, 505, 511], fill=VERM)
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst, optimize=True)
    print(f"{dst.relative_to(ROOT)}  {dst.stat().st_size / 1024:.0f} KB")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--serif", required=True, type=Path, help="NotoSerifCJKsc-SemiBold.otf")
    ap.add_argument("--latin", required=True, type=Path, help="LibreBaskerville.ttf（可变字体）")
    args = ap.parse_args()

    charset = og_charset()
    charset_path = ASSETS / "og" / "charset.txt"
    charset_path.write_text(charset, encoding="utf-8")
    print(f"{charset_path.relative_to(ROOT)}  {len(charset)} 字符")

    build_bg(ROOT / "static" / "og" / "og-site.png", ASSETS / "og" / "bg-split.png")
    subset_font(args.serif, ASSETS / "fonts" / f"xuanmo-og-serif-sc-semibold-{FONT_REV}.otf", charset, SERIF_NAME)
    # 署名与日期只有 ASCII
    subset_font(args.latin, ASSETS / "fonts" / f"xuanmo-og-latin-serif-{FONT_REV}.ttf", "".join(chr(c) for c in range(0x20, 0x7F)), LATIN_NAME)


if __name__ == "__main__":
    main()
