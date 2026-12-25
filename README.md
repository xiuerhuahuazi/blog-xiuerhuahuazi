# blog-xiuerhuahuazi

个人站点：**双语精读** + **技术手记**。纯静态页面：主体 Python 生成，46 篇精读由共享的 Node 构建器 `tools/reader-build/`（只用内置模块）在 build 时用同一套模板 / CSS / JS 渲染。没有 CDN 或浏览器端第三方脚本；数学公式使用锁定版本的构建时 KaTeX；统计由 `src/site.json` 的 `analytics.code` 控制，设为空即关闭；开启时只加载一份 GoatCounter 脚本。直接托管在 GitHub Pages。

线上地址：<https://xiuerhuahuazi.github.io/blog-xiuerhuahuazi/>

## 目录

```
src/
  site.json                 站点配置：站名、导航、关于页文案、站点 URL
  content/
    posts/*.json            技术手记正文（唯一数据源）
    readers/<slug>/data/    精读内容数据（从 bilingual-readers 同步；part / meta / glossary / figures / links）
    readers/<slug>/media/   精读媒体（外置，cloud 版）
    readers_curated.json    精读策展：分类、一句话导读、本期精读（首页主推）
    reader_journeys.json    问题式选读路线、接读指向、本站实质更新
    reader_descriptions.json 精读 meta description（46 条）
    reader_notes.json       读后笔记（build 时注入精读页）
  static/                   构建时原样复制到 dist/
    assets/site.css|js      全站样式与交互
    img/                    站点图片
    .nojekyll               GitHub Pages 不跑 Jekyll
  templates/
    base.html               全站外壳（head / 顶栏 / 页脚）
    home.html               首页
    readers.html            双语书架
    notes.html              技术手记列表
    post.html               手记正文
    about.html              关于
    404.html                404
    partials/               可复用片段（列表行、feature 卡、TOC、上下篇、标签…）
    readers-shell/          精读页外壳：顶栏、主题、CSS 与脚本（build 时注入）
tools/
  build.py                  生成 dist/（清空后全量重建）
  check.py                  链接 / 资源 / 锚点 / canonical 自检
  new_post.py               Markdown → 技术手记
  sync_readers.py           从 bilingual-readers 同步 data + media
  reader-build/             vendor 的共享精读渲染器（build.mjs / template / style / app）
  oneoff/import_legacy.py   一次性抽取老文章（历史脚本）
  blog/                     生成器内核：config / template / pages / markdown / readers_render ...
tests/
  test_sitecheck.py         检查器回归测试（CI 会跑）
docs/
  ARCHITECTURE.md           维护者文档：结构、命令、检查器覆盖、部署
.agents/                    本机项目台账与原始审计（gitignored，不发布）
dist/                       构建产物，已 gitignore，不要手改、不要提交
.github/workflows/pages.yml GitHub Pages 构建与部署
```

**源文件与产物是分开的**：`src/` 是唯一的手改区域，`dist/` 每次构建都会清空重建。

## 本地预览

```bash
npm ci --ignore-scripts
python3 tools/build.py
python3 -m http.server -d dist 8000
# 打开 http://127.0.0.1:8000/
```

站内链接以相对路径为主；`404.html` 与 canonical / `og:` 元信息按设计使用绝对地址。直接在仓库根起静态服务即可。

## 生成与自检

```bash
python3 tools/build.py          # 生成全站到 dist/
python3 tools/build.py --check  # 只打印每个页面的字符数，不写文件
python3 tools/check.py          # 检查 dist/ 的链接、目录索引、站内绝对路径前缀、锚点与 canonical
python3 -m unittest discover -s tests -v
# 公式浏览器回归（需要 Python Playwright 和 Chromium/Chrome）
python3 tools/check_math_layout.py --browser /path/to/chromium
```

`build.py` 会先清空 `dist/`，复制 `src/static/`，再用共享构建器把 46 篇精读从 `src/content/readers/<slug>/data` 渲染到 `dist/readers/<slug>/`（媒体从 `media/` 复制），最后写页面。**精读不再是入库的成品 HTML**；catalog 的 pairs/words/chars 在渲染后从页面里算出。

需要 Python 3.12+ 与 Node 22.12+。首次及依赖变更后运行 `npm ci --ignore-scripts`（KaTeX 仅构建使用，CSS/字体本地部署）。

## 新增一篇技术手记

```bash
python3 tools/new_post.py ~/Desktop/note.md
```

Markdown 开头可选 front matter：

```markdown
---
title: SSH 连接 Docker 容器太麻烦？
date: 2026-11-20
tags: docker, ssh
desc: 一句话摘要，会显示在列表和搜索摘要里
slug: ssh-docker-alias
---

# SSH 连接 Docker 容器太麻烦？

正文……
```

支持的 Markdown 子集：标题、段落、有序/无序列表、引用、代码块、分隔线、图片、链接、粗体/斜体/行内代码。**表格不支持**——真要表格就手工改 `src/content/posts/<slug>.json` 里的 HTML 片段。

脚本写完 `src/content/posts/<slug>.json` 后会自动跑 `build.py` 与 `check.py`。页面落在 `dist/<年>/<月>/<日>/<slug>/`，URL 形态与老文章一致。

图片放 `src/static/img/`，正文里写 `{{ROOT}}img/xxx.png`（构建时会把 `{{ROOT}}` 换成当前页面到站点根的相对前缀）。**不要写 `/img/xxx.png`**：站点部署在 `/blog-xiuerhuahuazi/` 子路径下，域名根绝对路径会 404。

## 更新双语精读

精读内容在 `bilingual-readers/<slug>/data` 写作，博客只保存**数据**（`src/content/readers/<slug>/{data,media}`）——不再保存逐页成品 HTML。发布到本站：

```bash
python3 tools/sync_readers.py --src ~/Documents/project/bilingual-readers   # 只同步 data + cloud/media；--check 可看差异
# 新篇补策展与描述，并按原文维护 src/content/reader_chapters.json
python3 tools/check_reader_content.py
python3 tools/build.py
```

`build.py` 做的事：

1. 用 `tools/reader-build/build.mjs` 对 46 篇数据各渲染一次（模板 / style / app 一份，`dist/assets/reader/` 共享 CSS/JS 外链，不再逐页内联）；
2. 通过显式模板插槽生成外壳、SEO 与可选读后笔记，直接写到 `dist`；
3. 使用 Node 返回的结构化统计生成书架，不解析页面文案。

分类、一句话导读与「本期精读」在 `src/content/readers_curated.json`（`featured` 指定首页大图卡）。`src/templates/readers-shell/` 是外壳的 CSS/JS/HTML（build 时注入；`reader-build/src/` 是精读正文的共享模板）。

## 读者导览

- `src/content/reader_journeys.json` 维护首页和书架的阅读路线、重点精读的接读推荐，以及标有实际日期的本站更新。精读数据照常从上游同步；推荐不写入原文数据。章节链接使用构建产物已有的 ID，站点链接检查会拦截无效锚点。
- `/search/` 只搜标题、导读、标签等元数据；目录由构建生成，通过独立的版本化索引按需加载。搜索失败或无 JS 时，三个静态目录仍在。
- 「原文发表」和「本站实质更新」分开；站点地图的 `lastmod` 只出现在有据可查的页面，不写全站构建日期。

## 精读反馈和续读

- 文章级反馈链接无 JS 可用；章节级链接打开预填 GitHub 草稿，仅带公开的文章地址与章节标题，不自动提交。续读只在当前浏览器存章节 ID，无服务器、无自动跳转；带锚点的链接优先。
- 现有访问统计启用时，`reading-route/open/<路线 ID>` 记打开首篇，`reading-route/continue/<路线 ID>` 记同标签 30 分钟内从首篇点击该路线的下一篇。临时关联留在标签页，不上传身份或搜索词。打开数与接读数是导航事件，不是阅读完成率；搜索页不加载统计且不发送 Referer。

## 设计约定

- 全站（含精读页）同一套语言「夜读手账 / Moonlit Journal」：墨蓝 `#20222e`、月黄 `#ece576`、月白 `#edeef4`——色板取自作者手绘夜景头像；**默认夜主题**，昼主题是第二套完整配色，手动切换并持久化（`localStorage['site-theme']` 为 `dark` / `light`），不跟随系统。
- 只用系统字体：Songti SC 900 展示、PingFang / Hiragino 正文、Iowan Old Style 英文原文、Menlo 数据与代码、Hannotate 只作非关键批注；不加载任何外部字体与图标。
- 页面不依赖 JS 也能读：无 JS / 不支持 IntersectionObserver / `prefers-reduced-motion` 时所有内容直接可见；滚动渐入（`html.js-motion` + `[data-reveal].is-in`）只是增强。首屏入场（标题遮罩上浮、月黄马克笔扫过、月窗呼吸）纯 CSS；JS 还负责主题切换（View Transition 圆形揭示）、句对联动（`[data-pair]`，`:has()` 为主路径、JS 为触摸/键盘后备）、阅读进度条、目录、弹框与词族筛选；跨页用 View Transition 轻淡入淡出。
- 页面模板只放静态 HTML 与 `{{槽位}}`；条件、循环、转义都在 `tools/blog/` 里，模板缺槽位会直接报错。
- 视觉验收用 design-shot（Chrome，1440 + 390，夜 + 昼）：横向溢出 0、对比度失败 0、焦点环 12/12、reduced-motion 下无隐藏内容。评审与评分见 [`docs/REVIEW-2026-12.md`](docs/REVIEW-2026-12.md)。

## 部署

PR 与 main 都跑章节内容检查、构建、链接检查和单测；只在 main 上传 `dist/` 并部署 Pages。

仓库的 Pages 发布源需要是 **GitHub Actions**（Settings → Pages → Build and deployment → Source）。`dist/` 不入库。

## 变更记录

见 [CHANGELOG.md](CHANGELOG.md)。维护者文档（目录职责、检查器覆盖、部署细节）见 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)。


## 数学公式与公开更新日志

- 手记 Markdown 以及精读的正文文本单元支持行内 `$x^2$` 或 `\(x^2\)`，独立公式 `$$...$$` 或 `\[...\]`。公式必须完整地放在同一个文本单元内，不能跨双语句对或 HTML 标签；多行块公式可使用单独的开始、结束行。美元金额用普通文本（必要时使用代码或转义美元），代码块、行内代码、URL 和外链不作公式解析。数学内容按构建期 KaTeX 的支持范围排版，解析错误中止构建，不注入不受信任的外部资源。精读数据仍应从源仓同步，勿直接改镜像来添加公式。
- 构建完成后统一处理真实链接与正文数学：站内普通导航同标签页，站外 HTTP(S) 另开标签页并安全隔离，下载、mailto/tel 及键盘组合的原生行为不变。公式页面加载本地 CSS 与字体，无浏览器端 KaTeX 脚本。
- `/changelog/` 的唯一公开日志数据源是 `src/content/changelog.json`，按实际记录日期倒序，稳定且唯一的 id、type、标题、读者影响说明、相关站内链接或 PR。新功能 PR 同时维护日志。开发者用的 `CHANGELOG.md` 继续独立维护，不直接发布。公开日志可以筛选类别，关闭 JS 仍显示全量。
