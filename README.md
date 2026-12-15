# blog-xiuerhuahuazi

个人站点：**双语精读** + **技术手记**。纯静态页面，Python 生成，没有 CDN、没有第三方库；统计默认关闭（`src/site.json` 的 `analytics.code`），开启后只加载一份 GoatCounter 脚本。直接托管在 GitHub Pages。

线上地址：<https://xiuerhuahuazi.github.io/blog-xiuerhuahuazi/>

## 目录

```
src/
  site.json                 站点配置：站名、导航、关于页文案、站点 URL
  content/
    posts/*.json            技术手记正文（唯一数据源）
    readers.json            精读索引（由 import_readers.py 生成）
    readers_curated.json    精读策展：分类、一句话导读、本期精读（首页主推）
  readers/<slug>/           精读成品页（导入物，构建时原样复制）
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
    readers-shell/          注入精读成品页的顶栏、主题、CSS 与脚本
tools/
  build.py                  生成 dist/（清空后全量重建）
  check.py                  链接 / 资源 / 锚点 / canonical 自检
  new_post.py               Markdown → 技术手记
  import_readers.py         从双语精读项目导入成品
  oneoff/import_legacy.py   一次性抽取老文章（历史脚本）
  blog/                     生成器内核：config / template / pages / markdown ...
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
```

`build.py` 会先清空 `dist/`，再复制 `src/static/` 与 `src/readers/`，最后写页面；它不改写 `src/readers/`。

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

精读页由 `bilingual-annotated-reader` 技能在 `bilingual-readers/<slug>/` 里生成。发布到本站：

```bash
python3 tools/import_readers.py --src /path/to/bilingual-readers --force
python3 tools/build.py
```

它会：

1. 复制每个项目的 `cloud/`（HTML + 外置 `media/`，视频按需加载）到 `src/readers/<slug>/`；
2. 注入站点外壳（品牌 / 全站导航 / 主题顶栏、深色主题、跨页过渡）与分享用的 `og:` 标签；
3. 从 `data/meta.json`、`glossary.json`、`figures.json` 与页头统计里生成 `src/content/readers.json`。

分类、一句话导读与「本期精读」是人工策展的，位置在 `src/content/readers_curated.json`（`featured` 指定首页大图卡）。注入用的 CSS / JS / 顶栏在 `src/templates/readers-shell/`。

## 设计约定

- 全站（含精读页）同一套语言「夜读手账 / Moonlit Journal」：墨蓝 `#20222e`、月黄 `#ece576`、月白 `#edeef4`——色板取自作者手绘夜景头像；**默认夜主题**，昼主题是第二套完整配色，手动切换并持久化（`localStorage['site-theme']` 为 `dark` / `light`），不跟随系统。
- 只用系统字体：Songti SC 900 展示、PingFang / Hiragino 正文、Iowan Old Style 英文原文、Menlo 数据与代码、Hannotate 只作非关键批注；不加载任何外部字体与图标。
- 页面不依赖 JS 也能读：无 JS / 不支持 IntersectionObserver / `prefers-reduced-motion` 时所有内容直接可见；滚动渐入（`html.js-motion` + `[data-reveal].is-in`）只是增强。首屏入场（标题遮罩上浮、月黄马克笔扫过、月窗呼吸）纯 CSS；JS 还负责主题切换（View Transition 圆形揭示）、句对联动（`[data-pair]`，`:has()` 为主路径、JS 为触摸/键盘后备）、阅读进度条、目录、弹框与词族筛选；跨页用 View Transition 轻淡入淡出。
- 页面模板只放静态 HTML 与 `{{槽位}}`；条件、循环、转义都在 `tools/blog/` 里，模板缺槽位会直接报错。
- 视觉验收用 design-shot（Chrome，1440 + 390，夜 + 昼）：横向溢出 0、对比度失败 0、焦点环 12/12、reduced-motion 下无隐藏内容。评审与评分见 [`docs/REVIEW-2026-12.md`](docs/REVIEW-2026-12.md)。

## 部署

推 `main` 即发布：`.github/workflows/pages.yml` 会跑 build → check → 单测，把 `dist/` 作为 Pages 产物上传并部署。

仓库的 Pages 发布源需要是 **GitHub Actions**（Settings → Pages → Build and deployment → Source）。`dist/` 不入库。

## 变更记录

见 [CHANGELOG.md](CHANGELOG.md)。维护者文档（目录职责、检查器覆盖、部署细节）见 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)。
