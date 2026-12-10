# 架构与维护

> 面向维护者。使用说明见 [README.md](../README.md)，项目约定见 [AGENTS.md](../AGENTS.md)，变更历史见 [CHANGELOG.md](../CHANGELOG.md)。

## 目标与约束

- 纯静态站点：Python 3 标准库生成，无第三方运行时依赖。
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
    readers.json            精读索引（由 import_readers.py 生成）
    readers_curated.json    精读策展：分类、一句话导读、featured
    reader_notes.json       读后笔记（可选，build 时注入精读页，不碰 src/readers/）
    terms.json              词表：族、一句话、能要什么、出处与相关词
    links.json              外链：站外值得反复打开的地方
  readers/<slug>/           精读成品页（导入物，构建时原样复制）
  static/                   构建时原样复制到 dist/
    assets/site.css|js
    img/
    .nojekyll
  templates/
    base.html               全站外壳
    home.html / readers.html / notes.html / post.html / terms.html / term.html / about.html / 404.html
    reader-note.html        读后笔记区块（build 时二次注入精读页）
    partials/               可复用片段（列表行、feature 卡、TOC、上下篇……）
      reader-note-group.html  读后笔记分组列表
    readers-shell/          注入精读成品页的 CSS / JS / 顶栏 / meta 模板
tools/
  build.py                  薄入口：清空 dist 后全量生成
  check.py                  薄入口：调用 blog.sitecheck
  new_post.py               Markdown → 手记，再跑 build + check
  import_readers.py         从双语精读项目导入成品
  oneoff/import_legacy.py   一次性抽取 Butterfly 老文章（历史脚本）
  blog/
    config.py               路径与站点配置
    links.py                外链读取与校验
    utils.py                转义、相对路径、日期、导航
    template.py             单遍 {{key}} 模板渲染器
    content.py              读取手记
    markdown.py             Markdown → HTML 纯函数
    pages.py                页面构建与 dist 输出
    sitecheck.py            dist 自检
    reader_shell.py         精读页注入资源与函数（导入时使用）
    reader_notes.py         读后笔记校验与渲染（build 时使用）
tests/
  test_sitecheck.py         检查器回归测试
.github/workflows/pages.yml Actions 构建与 Pages 部署
docs/
  ARCHITECTURE.md           本文件
```

## 数据流

1. `src/content` 是内容唯一来源（手记、精读索引/策展、`reader_notes.json` 读后笔记、`terms.json` 词表、`links.json` 外链）；`src/readers` 是导入成品。
2. `tools/build.py` 清空 `dist/`，先复制 `src/static/` 与 `src/readers/`，再用 `src/templates/` 渲染页面。复制完精读后按 `reader_notes.json` 对 `dist/readers/<slug>/index.html` 做一次二次注入（`</main>` 前插笔记、`</head>` 前插 `note.css`），不改 `src/readers/`。
3. `tools/check.py` 检查 `dist/` 的链接、资源、锚点与 canonical。
4. CI 跑 build + check + 单元测试，把 `dist/` 作为 Pages 产物上传。

## 模块职责

- `blog/config.py`：所有路径与 `SITE` / `BASE` 的唯一来源。
- `blog/template.py`：`{{key}}` 单遍替换；缺 key 直接报错，替换值不二次扫描。
- `blog/pages.py`：页面级逻辑；HTML 应放在 `src/templates/`，这里只拼数据、条件与循环。
- `blog/sitecheck.py`：离线检查；`resolve()` 负责把相对/绝对/站外引用解析到 `dist/`。
- `blog/markdown.py`：只做手记需要的 Markdown 子集，不追求 CommonMark。
- `blog/reader_shell.py`：读取 `readers-shell/` 资源，负责向第三方精读成品页注入站点外壳。

## 命令

```bash
python3 tools/build.py          # 清空 dist 后全量生成
python3 tools/build.py --check  # 只打印页面字符数，不写文件
python3 tools/check.py          # 检查 dist/，失败 exit 1
python3 -m unittest discover -s tests -v
python3 tools/new_post.py note.md
python3 tools/import_readers.py --src /path/to/bilingual-readers --force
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

## 当前验收基线（2026-12-10 实测）

- build：52 个生成页（含 16 篇手记、28 个词表页与 1 个外链页；其中 sitemap.xml / robots.txt 也计入这 52 项），**生成侧**合计 603 KB（build 输出口径）——不含导入的 28 篇精读页；`dist/` 全部 78 个 HTML 合计约 5.82 MiB。
- check：78 个页面 / 2199 个引用，exit 0（`OK：链接、资源、锚点与 canonical 都正常`）。
- tests：27 条（`tests/test_sitecheck.py` 9 条 + `tests/test_analytics.py` 4 条 + `tests/test_terms.py` 3 条 + `tests/test_reader_notes.py` 5 条 + `tests/test_links.py` 6 条），全过。
- 读后笔记：2 篇（`claude-code-review`、`super-agent-design`）在 build 时注入 `dist/readers/<slug>/index.html`，不改 `src/readers/`。
- 精读：28 篇（`src/readers/` 与 `readers.json` 各 28）；最近新增《好写作，用不用智能体都一样》（2026-12-08），build / check / 单测全绿。
- 外链：`src/content/links.json` 1 条（`poteto-fyi`）；导航在「词表」与「关于」之间，sitemap 含 `links/`。
- 数字随内容与模板变化；每次改版后重跑并更新本节（上一版基线是 2026-12-05：51 个生成页、76 页 / 2069 引用 / 27 篇精读）。

## 内容工作流

- 新手记：`tools/new_post.py` 写 `src/content/posts/<slug>.json`，自动 build + check。正文图片用 `{{ROOT}}img/...`，构建时按页面层级替换；不要写 `/img/...`。
- 手记页两个可选块：`related`（相关文章 slug 列表，始终补足 3 篇：显式优先 → 标签重合度 → 日期；桌面渲染在左栏目录下的星座小球，≤1024px 移到文末）与 `files`（`{href,name,desc}`，文件放 `src/static/files/`，构建时算体积；正文以弹框预览纯文本、可复制，行内另有「下载」链接）。
- 新精读：先在 `bilingual-readers` 生成 `cloud/`，再 `import_readers.py --force`，然后 build。分类、导读、`featured` 改 `src/content/readers_curated.json`。
- 读后笔记：改 `src/content/reader_notes.json` → build；build 时把笔记注入 `dist/readers/<slug>/index.html`，**不需要重新导入精读**。四个列表（`understood` / `dig` / `apply` / `open`）可缺省或为空，但整条至少一项非空；slug 必须在 `readers.json` 里，`updated` 为 `YYYY-MM-DD`。文件不存在时按「没有笔记」处理，不让 build 失败。
- 词表：改 `src/content/terms.json`；`readers` 字段只填真在该精读里出现过的 slug（构建时 `load_terms()` 校验，不在 `readers.json` 里就报错并指出两边的 slug），详情页据此渲染「在读过的文章里」。索引页的族筛选是 JS 渐进增强：无 JS 时筛选条隐藏、各族照常全部显示。
- 外链：改 `src/content/links.json` → build。每条需 `slug` / `title` / `url` / `why`，`url` 为 http(s) 绝对地址，slug 唯一；`tags` 与 `added` 可选（`added` 为 `YYYY-MM-DD`），按 `added` 倒序、同日期保持文件顺序。文件缺失直接失败——外链是主内容，不是可选项。
- 首页「本期精读」的编辑判据（2026-12-02 定）：位置只有一篇，由 `readers_curated.json` 的 `featured` 指定 slug；未指定时落到最新一篇，全空则首页不渲染这张卡（`blog/pages.py` 的 `FEATURED`）。被选中那篇会从首页下方列表剔除，并接管首页 og:image。
  - 「本期」指**这一轮更新**，不是自然月或自然周：站点不定刊，新一轮精读进来就应重新点名，不按日期自动轮换。
  - 判据四条，按顺序看：①读完能改变做法——读者会回去重估手里的活，而非只多知道一件事；②咬住站点主线——优先补书架空位、能把既有篇目串起来的那类；③无前置知识也能读进去（长文自带入口，如具体故事或场景）；④时机——话题还新，且与站内既有篇目不重复。
  - 不按「最新」自动选，也不按阅读量（站点无统计、零外部请求）：自动排序会把编辑判断退化成时间排序，卡片随之失去信息量。
- 导入预检：`import_readers.py` 会校验 `meta.json` 必需字段、`meta.cover.asset` 指向的媒体文件、`glossary.json` / `figures.json` 的结构；缺 glossary / figures 会告警并按 0 计，不再静默。
- 老文章：`tools/oneoff/import_legacy.py` 只对 Butterfly 时期原始页面有效，正常维护不要跑。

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
