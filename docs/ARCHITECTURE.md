# 架构与维护

> 面向维护者。使用说明见 [README.md](../README.md)，项目约定见 [AGENTS.md](../AGENTS.md)，变更历史见 [CHANGELOG.md](../CHANGELOG.md)。

## 目标与约束

- 纯静态站点：主体 Python 3 标准库生成；精读页由共享的 Node 构建器 `tools/reader-build/`（仅内置模块，无 npm 依赖）在 build 时渲染。CI 用 actions/setup-node 22。
- 外部请求收紧：不引 CDN、外部字体、图标库；统计只有 GoatCounter 一份，`src/site.json` 的 `analytics.code` 为空时页面零外部请求。
- 子路径部署：`https://xiuerhuahuazi.github.io/blog-xiuerhuahuazi/`。
- URL 不变：首页、书架、精读页、手记、关于、404 的既有路径都要保持。
- 页面不依赖 JS 也能读；JS 只做主题、进度条、目录高亮等增强。

## 目录

```text
src/
  site.json                 站名、导航、关于页文案、站点 URL
  content/
    posts/*.json            技术手记正文（唯一数据源）
    readers/<slug>/data/    精读数据（由 sync_readers 从 bilingual-readers 同步）
    readers/<slug>/media/   精读媒体（cloud 外置文件）
    readers_curated.json    精读策展：分类、一句话导读、featured
    reader_descriptions.json 精读 meta description（46 条）
    reader_notes.json       读后笔记（build 时注入精读页）
    terms.json              词表：族、一句话、能要什么、出处与相关词
    links.json              外链
  static/                   构建时原样复制到 dist/
    assets/site.css|js
    assets/track.js
    img/
    .nojekyll
  templates/
    base.html               全站外壳
    home.html / readers.html / notes.html / post.html / terms.html / term.html / about.html / 404.html
    reader-note.html        读后笔记区块（build 时注入精读页）
    partials/               可复用片段
    readers-shell/          精读页外壳（CSS / JS / 顶栏；build 时注入）
tools/
  build.py                  薄入口：清空 dist 后全量生成
  check.py                  薄入口：调用 blog.sitecheck
  new_post.py               Markdown → 手记，再跑 build + check
  sync_readers.py           从 bilingual-readers 同步 data + media（--check 只报告差异）
  reader-build/             vendor 自 skill 2.3.3 的共享精读渲染器（只用 Node 内置模块）
    build.mjs               data/*.json → 精读 HTML（READER_ROOT / READER_OUT / READER_ASSET_BASE）
    src/{template.html,style.css,app.js}
  oneoff/import_legacy.py   一次性抽取 Butterfly 老文章（历史脚本）
  blog/
    config.py               路径与站点配置
    links.py                外链读取与校验
    utils.py                转义、相对路径、日期、导航
    template.py             单遍 {{key}} 模板渲染器
    content.py              读取手记
    markdown.py             Markdown → HTML 纯函数
    pages.py                页面构建与 dist 输出
    readers_render.py       精读渲染：查 data → Node builder → 注入外壳 → 共享资产 → catalog
    reader_shell.py         外壳资源与 inject / hero_numbers
    reader_notes.py         读后笔记校验与渲染
    sitecheck.py            dist 自检
tests/
  test_sitecheck.py 等      检查器 + reader 渲染 helper 回归测试
.github/workflows/pages.yml Actions 构建与 Pages 部署
docs/
  ARCHITECTURE.md           本文件
```

## 数据流

1. `src/content` 是内容唯一来源：手记、`readers/<slug>/{data,media}` 精读数据、策展、`reader_notes.json`、`terms.json`、`links.json`。**没有 `src/readers` 成品，也没有 `readers.json`**；catalog 在 build 时算出。
2. `tools/build.py` 清空 `dist/` → 复制 `src/static/` → `readers_render.render_to(DIST)` 对 46 篇各跑一次 `node tools/reader-build/build.mjs`（`READER_ROOT=src/content/readers/<slug>`、`READER_OUT=dist/readers/<slug>/index.html`、`READER_ASSET_BASE=../../assets/reader/`、`IMAGE_MODE=external`、`VIDEO_MODE=external`、`MEDIA_BASE=media/`），再 `reader_shell.inject()` 接外壳、写 description、`externalize_shell()` 把 mast/nav/a11y/events 换成共享外链，复制 `media/`。
3. 渲染完从页面 `hero_numbers()` 得到 pairs/words/chars，拼出按 published 倒序的 readers catalog；再 `inject_reader_notes()` 按 `reader_notes.json` 注入到 `dist`（不碰 `src`）。
4. `tools/check.py` 检查 `dist/` 的链接、资源、锚点与 canonical。CI 跑 build + check + 单元测试，把 `dist/` 作为 Pages 产物上传。

## 模块职责

- `blog/config.py`：所有路径与 `SITE` / `BASE` 的唯一来源。
- `blog/template.py`：`{{key}}` 单遍替换；缺 key 直接报错，替换值不二次扫描。
- `blog/pages.py`：页面级逻辑；HTML 应放在 `src/templates/`，这里只拼数据、条件与循环。
- `blog/sitecheck.py`：离线检查；`resolve()` 负责把相对/绝对/站外引用解析到 `dist/`。
- `blog/markdown.py`：只做手记需要的 Markdown 子集，不追求 CommonMark。
- `blog/readers_render.py`：精读渲染编排。`render_one()` 跑共享 builder + inject + description + 外壳外链；`write_shared_assets()` 写 `dist/assets/reader/`；`build_catalog()` 返回 readers 列表（排序、pairs/words/chars/terms/figures/cover/featured）。
- `blog/reader_shell.py`：读 `readers-shell/` 资源，`inject()` 注入站点外壳（build 时用），`hero_numbers()` 从页面抽计数。

## 视觉系统（夜读手账 / Moonlit Journal，2026-12-15 起）

- **来源**：色板取自作者手绘夜景头像 `src/static/img/avatar.jpg`——墨蓝 `#20222e`、月黄 `#ece576`、月白 `#edeef4`；「夜读手账」与题句「故事好好写，然后想成真」都从这张图和它的手写文字来。首页月窗就是这张原图，不另造图。
- **两套主题**：`<html data-theme="dark">` 为默认；head 内联 boot 只在 `localStorage['site-theme'] === 'light'` 时切 `light`。`site.js` / readers-shell 的 `mast.js` 都把 `dataset.theme` 写成 `dark` / `light`，并同步 `meta[name=theme-color]`（夜 `#20222e`、昼 `#eef0f4`）与主题按钮（固定 `aria-label="深色模式"` + `aria-pressed` 表示当前是否深色）。
- **字体**（全部系统，无 `@font-face`）：Songti SC 900 展示；PingFang / Hiragino 正文；Iowan Old Style 英文原文；Menlo 只给数据与代码；Hannotate 只作非关键批注。
- **颜色纪律**：月黄只作底色/点亮（`--accent` + `--accent-ink` 压字）；昼主题的强调文字用 `--hand` / `--accent-text` 深墨黄 `#5f5306`。`src/static/assets/site.css` 是站内唯一 CSS；精读页样式在 `src/templates/readers-shell/mast.css`，同名令牌值与站内对齐（`--card`、`--accent-soft`、`--ease` 等）。
- **句对联动**：`[data-pair]` 容器内两侧 `[data-side="en"|"zh"]`；CSS `:has(:hover, :focus-visible)` 是主路径，`site.js` 给触摸/键盘加 `.is-peer` 后备。首页样张来自 `src/site.json` 的 `home_specimen`（真实句对）。
- **动效**：首屏纯 CSS 入场（`hero-line-in` / `mark-sweep` / `moonwin-in` / `moon-breath`）与内页页头入场；滚动渐入由 head 内联 boot 加 `html.js-motion`（仅非 `prefers-reduced-motion` 且支持 IntersectionObserver；3 秒 `motionReady` 兜底），`site.js` 给 `[data-reveal]` 加 `.is-in`（`--i` 由父级 nth-child 设 0..5，`reveal-in .42s`）；无 JS / reduce 时无隐藏。跨页 View Transition 淡入淡出 + 主题圆形揭示；`pagereveal` 给首屏 `[data-reveal]` 补 `is-in` + `vt-snap`，快照不会空白。长正文段落不逐段 reveal。
- **精读页**：`src/content/readers/<slug>/{data,media}` 是唯一源（从 bilingual-readers 同步），`tools/reader-build/` 是 46 篇共用的一份渲染器（模板 / style / app）；输出 `dist/readers/<slug>/index.html` + `media/`。共享 CSS/JS 在 `dist/assets/reader/`（reader.css、reader.js、site-mast.css/js、site-nav.css、site-a11y.js），各页用 `../../assets/reader/…` 引用——不再是 46 份内联拷贝。`reader_shell.inject()` 注入顶栏 / canonical / og / lang / a11y / analytics；`externalize_shell()` 把外壳的 style/script 块换成外链。改 `readers-shell/*` 或 `reader-build/src/*` 后只需重跑 build（无需“刷新 46 篇”）。`reader_descriptions.json` 存 46 条 meta description；`reader_notes.json` 在 build 时注入。
- **旧文归档**：`src/content/posts/*.json` 可写 `"archived": true`。归档页仍按原 URL 生成，但带「早期存档」说明条 + `noindex, follow`，不出现相关推荐/上下篇，不进 notes 索引、首页、sitemap，也不计入首页 `{{notes}}`。
- **404**：`build_404()` 把 CSS / JS / favicon 内联，页面任意深度可自包含打开；其余资源仍走正常引用。

## 命令

```bash
python3 tools/build.py          # 清空 dist 后全量生成
python3 tools/build.py --check  # 只打印页面字符数，不写文件
python3 tools/check.py          # 检查 dist/，失败 exit 1
python3 -m unittest discover -s tests -v
python3 tools/new_post.py note.md
python3 tools/sync_readers.py --src ~/Documents/project/bilingual-readers   # 同步 data+media；--check 只看差异
python3 -m http.server -d dist 8000
```

## 检查器覆盖

`tools/check.py` 检查：

- `href` / `src` / `data-src` / `poster` / `srcset` / `og:image` 指向的文件是否存在；
- 目录链接必须命中该目录的 `index.html`，不能只是目录存在；
- 站内绝对路径必须带站点子路径前缀 `/blog-xiuerhuahuazi/`；
- 页内锚点与跨页锚点是否存在于目标 HTML；
- 每页 `<title>`、`meta description`、`rel=canonical`；非 404 页的 canonical 必须等于当前页地址。

不覆盖（有意或暂未做）：

- 外部链接的可用性（检查器离线运行）；
- CSS `url()` 与 JS 运行时生成的 URL；
- 图片尺寸、颜色对比度、性能指标。
- `404.html` 的 canonical / description 按设计跳过。

## 当前验收基线（2026-12-18 升级后实测）

- build：119 个生成页（build 输出口径），**生成侧** HTML 合计 1,577 KB；`dist/` 全部 163 个 HTML、37.3 MB（其中精读 46 页 index 合计 6.23 MB；升级前为 8.88 MB，−30%）；`dist/assets/reader/` 共享资产 68 KB。
- check：163 个页面 / 5,709 个引用，exit 0（`OK：链接、资源、锚点与 canonical 都正常`）。
- tests：36 条（`tests/test_sitecheck.py` 9 + `test_analytics.py` 4 + `test_terms.py` 6 + `test_reader_notes.py` 5 + `test_links.py` 6 + `test_reader_shell.py` 2 + `tests/test_readers_render.py` 4），全过。
- 读后笔记：20 篇在 build 时注入 `dist/readers/<slug>/index.html`（`</main>` 前插笔记）。
- 精读：46 篇。数据在 `src/content/readers/<slug>/{data,media}`（从 bilingual-readers 同步）；`tools/reader-build/` 一份共享渲染器（模板 / style / app）+ `blog/readers_render.py`；7,699 句对 / 141,020 英文词 / 858 术语 / 232 图；catalog（pairs/words/chars/…）由 build 渲染时算出，无手写 readers.json。2026-12-18 同日：把 18 篇 Anthropic `deep-guide` 短读改成全文精读（2,830 句对）→ 升级为数据化 + 共享渲染（删 `src/readers`、`readers.json`、`import_readers.py`、两枚 patch 脚本；SEO 描述移到 `src/content/reader_descriptions.json`，图注 alt 标签进 `figures.json.alt_label`）。
- 手记：16 个 JSON——13 篇现役、3 篇旧站存档（`archived: true`，`/notes/` 只列 13 篇；首页账本「技术手记 13 篇」）。
- 外链：`src/content/links.json` 1 条（`poteto-fyi`）；导航在「词表」与「关于」之间，sitemap 含 `links/`。
- 视觉验收（design-shot，Chrome 158，2026-12-15）：10 类页面 × 1440 / 390、夜 / 昼、若干 768 / 1024 响应式截图——横向溢出 0、对比度失败 0、焦点环 12/12、reduced-motion 低透明度 0；唯一外部请求是已开启的 GoatCounter `count.js`。
- 交互回归：`site.js` 115 条无头 Chrome 断言（主题快速连点 / 句对 hover·focus·click / 词族筛选 / 目录 / 进度条 / 弹框 / 图集 / 复制）全过。
- 数字随内容与模板变化；每次改版后重跑并更新本节（上一版基线是 2026-12-18 升级前：163 页 / 5,387 引用 / 精读 8.88 MB 内联；再上一版 2026-12-15：52 个生成页、704 KB、78 页 / 2218 引用 / 28 篇精读；设计评审与评分见 `docs/REVIEW-2026-12.md`）。

## 内容工作流

- 新手记：`tools/new_post.py` 写 `src/content/posts/<slug>.json`，自动 build + check。正文图片用 `{{ROOT}}img/...`，构建时按页面层级替换；不要写 `/img/...`。
- 手记页两个可选块：`related`（相关文章 slug 列表，始终补足 3 篇：显式优先 → 标签重合度 → 日期；桌面渲染在左栏目录下的星座小球，≤1024px 移到文末）与 `files`（`{href,name,desc}`，文件放 `src/static/files/`，构建时算体积；正文以弹框预览纯文本、可复制，行内另有「下载」链接）。
- 新精读：在 `bilingual-readers` 写数据 → `python3 tools/sync_readers.py --src ...`（复制 data + cloud/media 到 `src/content/readers/<slug>/`）→ 补 `readers_curated.json`（新 slug 的 category/blurb）与 `reader_descriptions.json`（meta description）→ `python3 tools/build.py`。**不再需要 import_readers / patch_reader_meta / patch_finding_unknowns / readers.json**；`sync_readers --check` 验差异为 0。
- 读后笔记：改 `src/content/reader_notes.json` → build；build 时把笔记注入 `dist/readers/<slug>/index.html`，**不需要重新导入精读**。四个列表（`understood` / `dig` / `apply` / `open`）可缺省或为空，但整条至少一项非空；slug 必须在 `readers_curated.json` 里，`updated` 为 `YYYY-MM-DD`。文件不存在时按「没有笔记」处理，不让 build 失败。
- 词表：改 `src/content/terms.json`；`readers` 字段只填真在该精读里出现过的 slug（构建时 `load_terms()` 校验，不在 `src/content/readers/` 里就报错并指出两边的 slug），详情页据此渲染「在读过的文章里」。索引页的族筛选是 JS 渐进增强：无 JS 时筛选条隐藏、各族照常全部显示。
- 外链：改 `src/content/links.json` → build。每条需 `slug` / `title` / `url` / `why`，`url` 为 http(s) 绝对地址，slug 唯一；`tags` 与 `added` 可选（`added` 为 `YYYY-MM-DD`），按 `added` 倒序、同日期保持文件顺序。文件缺失直接失败——外链是主内容，不是可选项。
- 首页「本期精读」的编辑判据（2026-12-02 定）：位置只有一篇，由 `readers_curated.json` 的 `featured` 指定 slug；未指定时落到最新一篇，全空则首页不渲染这张卡（`blog/pages.py` 的 `FEATURED`）。被选中那篇会从首页下方列表剔除，并接管首页 og:image。
  - 「本期」指**这一轮更新**，不是自然月或自然周：站点不定刊，新一轮精读进来就应重新点名，不按日期自动轮换。
  - 判据四条，按顺序看：①读完能改变做法——读者会回去重估手里的活，而非只多知道一件事；②咬住站点主线——优先补书架空位、能把既有篇目串起来的那类；③无前置知识也能读进去（长文自带入口，如具体故事或场景）；④时机——话题还新，且与站内既有篇目不重复。
  - 不按「最新」自动选，也不按阅读量（站点无统计、零外部请求）：自动排序会把编辑判断退化成时间排序，卡片随之失去信息量。
- 同步预检：`sync_readers.py` 校验每篇 `data/meta.json` 必填字段与 `part-*.json` 存在；mirror 删除源里已没有的 data/media 文件。`readers_render.build_catalog()` 对 `readers_curated.json` 的 slug 顺序渲染（未在 curated 的源会 warning）。
- 老文章：`tools/oneoff/import_legacy.py` 只对 Butterfly 时期原始页面有效，正常维护不要跑。
- 旧文处理：不想要的手记不要删 JSON（会断 URL）——给它加 `"archived": true`，它就从主列表/首页/sitemap/相关推荐里消失，原 URL 仍可访问并显示「早期存档」说明。

## 测试与验收

```bash
python3 tools/build.py
python3 tools/check.py
python3 -m unittest discover -s tests -v
```

模板或生成逻辑改动后，与改动前的 `dist/` 做逐字节对比；无意改版时应零差异。精读导入改动后，源仓未变时重导应零差异。

## 部署

推 `main` 触发 `.github/workflows/pages.yml`：build → check → 单测 → 上传 `dist/` → 部署 Pages。Pages 发布源必须是 **GitHub Actions**；`dist/` 不入库。

## 项目级信息的归属

- **当前结构、命令、检查器覆盖、验收数字**：本文件；变更历史：`CHANGELOG.md`。
- **项目约定与不变量**：`AGENTS.md`。
- **本机项目台账、原始审计报告**：仓库内 `.agents/`（gitignored，不发布）。
- **全局记忆**（`~/.agents/identity/memory-projects-*.md`）：只放项目指针、跨会话需要的判断与可复用教训；不抄目录树、模块清单、提交哈希、检查器细目。
