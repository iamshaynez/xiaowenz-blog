# 分享卡字体子集

文章 OG 分享卡（`layouts/partials/og/`）在构建期用 Hugo 的 `images.Text` 画标题，需要能随仓库分发的字体。
这里放的是两份 **SIL OFL 1.1** 字体的子集产物；源字体不入库，协议文本随附。

| 文件 | 用途 | 来源 | 许可 |
|---|---|---|---|
| `xuanmo-og-serif-sc-semibold-v1.otf` | 卡片标题 | Noto Serif CJK SC SemiBold（思源宋体），[notofonts/noto-cjk](https://github.com/notofonts/noto-cjk) `Serif/OTF/SimplifiedChinese/` | [OFL-NotoSerifCJK.txt](OFL-NotoSerifCJK.txt)，© 2017-2024 Adobe |
| `xuanmo-og-latin-serif-v1.ttf` | 卡片署名、日期 | Libre Baskerville Regular，[google/fonts](https://github.com/google/fonts/tree/main/ofl/librebaskerville) | [OFL-LibreBaskerville.txt](OFL-LibreBaskerville.txt)，Copyright 2012 The Libre Baskerville Project Authors |

- **覆盖范围**：标题字体覆盖 `assets/og/charset.txt` 里的全部字符（ASCII、Latin-1、常用符号、CJK 标点、全半角形式、GB2312 全部 6763 个汉字）。标题出现子集外的字符时，主题会让该页回退为默认品牌卡，`lint-content.py` 会提醒。
- **是修改版本**：子集化去掉了 OpenType 排版特性表，并按 OFL 惯例改了字体内部名称（Libre Baskerville 声明了保留字体名，子集不得沿用），所以文件里没有原字体名。
- **文件名带版本号**：卡片的产物哈希随标题变化，但不含字体字节，所以只换字体文件时各平台缓存的旧卡不会刷新。换字重或字形时递增 `build_assets.py` 里的 `FONT_REV`，全部卡片随之换 URL；只扩字符集、字形不变则不必。
- **重新生成**（改覆盖范围或版式字号时才需要）：

  ```bash
  # 下载上面两份源字体后：
  python3 scripts/og/build_assets.py --serif <NotoSerifCJKsc-SemiBold.otf> --latin <LibreBaskerville.ttf>
  ```

  依赖 `fonttools`、`pillow`；字符集规则写在脚本的 `og_charset()` 里。
