# xiaowenz.com — 静态站（Hugo）

三杯过后 | Xiaowen.Z Deployed。第三代架构：Hugo 静态生成 + Cloudflare Pages 托管；评论、订阅、Newsletter、统计由独立自研服务 **xiaowen-core**（私有仓库）承担。本仓库 = 内容 + 主题，Git 是内容的唯一真相源。

## 快速开始

```bash
npm ci                  # 安装构建依赖（pagefind，锁定于 package-lock.json）
hugo server -D          # 本地预览 http://localhost:1313
hugo --minify           # 产出到 public/
npx pagefind --site public   # 生成搜索索引（/search/ 依赖）
```

## 目录契约

```
content/
  blog/{YYYY}/{yyyy-mm-dd}-{slug}.md   # 博客，URL = /blog/{slug}.html（与 Typlog 时代一致），布局标准见下
  blog/{YYYY}/_index.md   # 年度索引 /blog/{YYYY}/（年份 stub，layout: year）
  episodes/{slug}.md      # 播客，URL = /episodes/{slug}，frontmatter 见下
  archive/{YYYY}.md       # /archive/{YYYY}/ 归档页
  recipes/{slug}.md       # 菜谱，URL = /recipes/{slug}（拼音 slug，frontmatter 带 category 分类；/_index.md 为手工维护的索引页）
  pages/*.md              # 独立页（about / read-books / search / subscribed ...）
themes/xuanmo/            # 玄墨主题（自研，Typlog 版移植）
scripts/og/               # 文章分享卡：build_assets.py 重建物料、check_cards.py 构建后检查、src/ 手做卡源稿
scripts/sync/             # Typlog 内容同步脚本 + 媒体清单（迁移一次性用途）
media-sync/               # 已下载的媒体原件（gitignored，待传 R2）
```

### 博客布局标准

- **路径**：`content/blog/{YYYY}/{yyyy-mm-dd}-{slug}.md`，`YYYY` 与 `yyyy-mm-dd` 都取 frontmatter `date` 的字面日期。文件名只为文件系统排序服务。
- **URL 只由 frontmatter `slug` 决定**（`permalinks: blog: /blog/:slug.html`），所以 `slug` **必填**；改文件名、挪目录都不影响 URL，改 `slug` 才会。
- **例外**：Typlog 时代的老文章 slug 本身以日期开头（如 `2012-04-12-12`），文件名就是 `{slug}.md`，不重复加前缀。
- **跨年开箱**：新年份第一篇文章前，先建 `content/blog/{YYYY}/_index.md`（`title: "YYYY"`、`layout: "year"`、`year: YYYY`），否则 `/blog/{YYYY}/` 缺页。
- **改日期**：改了 `date` 就要同步改文件名/目录（lint 会提示目标路径），URL 不变。
- 主题里取文章一律用 `where site.RegularPages "Section" .Section`，不要用 `.RegularPages` / `.PrevInSection` / `.NextInSection`——它们只看页面所在目录，年份分桶后会漏文章。

以上全部由 `scripts/lint-content.py` 把守。

### 播客剧集 frontmatter

```yaml
type: episode
episode: 7
audio_slug: "my-episode-slug"      # 对应 R2 上 audio/{slug}.mp3
audio_bytes: 14277501              # 必须准确，iTunes enclosure length 依赖
audio_duration: "16:45"
```

feed 里的 enclosure URL 由 `config.yaml` 的 `params.audioBase`（core 的 302 计数端点）+ `audio_slug.mp3` 拼成；GUID = 页面 URL（无尾斜杠），与 Apple/Spotify 存量订阅兼容。

## 发布流

- **写文章**：新建 `content/blog/{YYYY}/{yyyy-mm-dd}-{slug}.md`（frontmatter 必带 `slug`）→ push 到 main → Pages 自动构建上线。
- **发播客**（音频先于文字，防 enclosure 404）：① core 管理台上传 MP3（文件名 `{audio_slug}.mp3`，按此注册 302 计数）；② 管理台「媒体库 → 播客对账」复制该音频的 frontmatter 片段（slug/bytes 与媒体库一致），写 `content/episodes/{slug}.md` + shownotes；③ push——pre-push lint 自动对账 core 302 与字节数，Apple/Spotify/小宇宙抓取 feed 自动更新。
- **Newsletter**：在 core 管理台写 markdown 群发，不在本仓库。发文后可在管理台「新建 Newsletter」页直接粘贴文章 URL 抓取生成草稿（标题/导语/链接自动填），人工检查后发送。

### 内容门禁（slug 与 frontmatter 守护）

直推即发布，URL 是冻结资产——推前门禁把守布局、命名与元数据不变量（博客：年份目录 + 日期前缀文件名 + slug 必填；播客/菜谱：文件名即 slug）：

```bash
python3 scripts/lint-content.py          # 手动跑
git config core.hooksPath .githooks      # 一次性启用 pre-push 自动跑（本仓已配置）
```

CI（`content-lint` 工作流）在每次 push/PR 上提供同样检查的快速失败信号；Pages 构建不看它状态，所以本地钩子是第一道闸。

### 文章分享卡（OG）

博客文章的 `og:image` 在构建期按标题生成（1200×630，分栏·水墨，与手做的 og-site / og-about 同一构图），不再全部共用一张品牌卡。

- **回退链**：页面显式 `og_image` > 播客品牌卡 > 生成的标题卡（`params.og.sections`，默认只有 blog）> 文章封面 > `og/og-site.png`。
- **产物**：`/og/bg-split_hu_<哈希>.png`，每篇约 240KB。哈希随标题与背景图变化，改标题即换 URL，各平台缓存的旧卡随之失效；全站构建多出 1–2 秒。
- **字体**：标题用思源宋体子集、署名用 Libre Baskerville 子集（`themes/xuanmo/assets/fonts/`，SIL OFL，协议文本随附），覆盖 GB2312 全部汉字。标题含子集外字符（生僻字、emoji）时该页回退为默认品牌卡，`lint-content.py` 会提醒。
- **改版式或换字体**：折行与字号规则在 `themes/xuanmo/layouts/partials/og/`；物料用 `scripts/og/build_assets.py` 重建（换字体时递增文件名里的版本号）；改完跑 `python3 scripts/og/check_cards.py` 检查全部卡片的标题有没有越界。

## URL 策略（重要）

Hugo 0.164 对 `/blog/:slug.html` 输出目录式页面（尾斜杠 URL）。为保持与 Typlog 完全一致的规范 URL：

- 主题内 `util/canonical-url.html` 统一输出无尾斜杠的 canonical/og:url/sitemap/feed 链接（博客、播客、独立页）；
- `themes/xuanmo/static/_redirects` 用 Cloudflare Pages 的 200 rewrite 把无斜杠 URL 映射到目录内容，**零 301，规范 URL 不变**。

改动 URL 结构前，先读 `themes/xuanmo/layouts/partials/util/canonical-url.html` 的规则。

## Cloudflare Pages 部署

- 构建命令：`npm ci && hugo --minify && npx pagefind --site public`（pagefind 锁定在 package-lock.json，npx 离线可用）
- 输出目录：`public`
- 环境变量：`HUGO_VERSION=0.164.0`（钉版本）
- 域名：`xiaowenz.com` 绑定到 Pages 项目

## 相关文档

- 迁移切换手册：`MIGRATION.md`
- core 服务规格：core 仓库的 `docs/SPEC.md`
