# 设计研究档案：blog-xiuerhuahuazi 改版

- 编制：研究成员 researcher2（替代前一位失败的研究员）
- 日期：2026-12-15（所有网页的访问日期均为这一天；时区 Asia/Shanghai）
- 范围：为一篇「双语逐句精读 + 技术手记」的个人静态站点寻找新的设计方向、可落地手法、以及「AI 味」审计依据。
- 写法：中性第三人称；不代入站点人格。本文件只是研究档案，不改仓库其他文件。
- 证据口径：带「来源」的地方都给出可点击 URL 和原文短句；原文为英文时附中文转述。访问受限的站点单独列在第 8 节，不作为结论依据。对比度数字由 WCAG 2.x 相对亮度公式本地计算（见 §6 脚注）。
- 配套文件：[source-access-log.md](./source-access-log.md)（本次实际尝试取回的 100 个 URL、字节数、页面标题与 ok/blocked 状态，由取回文件自动生成）。

---

## 0. 先看本站：内容、现状与真正的问题

### 0.1 内容盘点（读自 `src/content/` 与 `src/site.json`）

| 项目 | 实际内容 | 对设计的含义 |
|---|---|---|
| 双语精读 | 28 篇；逐句对照 4,869 对；英文原文合计约 84,300 词；每篇 48–845 对句子 | 站点的主角是「一对方括号里的两句话」，版式必须为对照阅读服务，而不是为营销首页的卡片服务 |
| 精读分类 | 智能体架构 11、工程实践 6、智能体协作 3、安全 2、上下文工程 2、写作与表达 1、自动化 1、工程基建 1、学习路线 1 | 主题集中而专业：智能体、工程实践、工具链；设计应像专业读者的工作台，而不是生活方式杂志 |
| 词表 | 27 个词，5 族：游戏手感（4）、用户感知（5）、系统正确性（7）、存储与缓存（6）、工程判断（5） | 词条解释很短、很具体，如 coyote time「已经走出平台边缘，仍然允许起跳的那几帧」；术语卡天然适合「高亮 / 批注」的视觉隐喻 |
| 技术手记 | 16 篇，2026-02 至 2026-11；含 ffmpeg、SSH/Docker alias、Hermes、本地 Ollama、Open WebUI、Krea 2 提示词与修手、图生图一致性、记忆系统、Modern Web Guidance、设计资源等 | 是「踩坑记录」：命令、报错、为什么这么修。版式需要代码、表格、截图、步骤的可读性，且要显得「手做过」 |
| 外链 | 1 条（Lauren Tan / poteto.fyi 的 Agent 工程中文整理） | 外链页目前极薄，不宜给它单独的视觉戏份；可并入「词表 / 索引」的策展体系 |
| 关于 | 「写代码，也读长文。」；站点放四样东西：精读、手记、词表、外链；「能复现的才写下来」 | 作者人格是「自己读完、踩完之后写下来的人」，不是机构媒体。新方向应保留这种第一人称的手作感与证据感 |

**从真实内容里长出来的三个视觉母题**（建议新设计至少认领其中两个）：

1. **对照（pair）**：英文与中文逐句并列、悬停联动。最强的「本站专属图形」不是装饰纹样，而是「一对方括号 / 一条连接线」。
2. **标注（mark）**：术语卡、译者注、图注、词表 one-liner——都是对一句原文的旁注。荧光笔、铅笔划 line、页边注是直接来自内容的记号。
3. **索引（index）**：28 篇、27 个词、5 个族、日期、句对数量、阅读分钟数——这些是真实的序列与数据，可以用来做编号、目录和账本式列表；但编号只能标在真实序列上（见 §5）。

### 0.2 现状诊断：为什么旧设计必须整套换掉，而不只是换色

读 `src/static/assets/site.css` 头部与 tokens（第 1–40 行）：

- 基调：`--paper: #fbf8f3`、`--card: #fffdf9`、`--ink: #241f1a`、`--accent: #b0512b`；`--serif: "Iowan Old Style", "Palatino Linotype", Palatino, ... "Songti SC", ...`；文件头自述「暖纸底色、衬线标题、赭红强调」。
- 首页（`src/templates/home.html`）：小字 eyebrow `Bilingual Reader · Notes`；大标题「把值得读的文章，读透。」中只把「读透」做成斜体强调色；四组大数字统计；右侧圆角卡片式的「逐句对照 EN / 中」样张，里面有 `01`、`02` 编号；下方 `data-reveal` 的滚动淡入（`site.css:1898–1901` 给未进入视口的元素 `opacity:0; translate: 0 14px`）。
- 精读页（`src/readers/…/index.html` 内联样式）：同一套暖纸 / 赭红 tokens；顶栏 `backdrop-filter: blur(12px) saturate(1.2)` 的粘性玻璃感；顶栏内 `border-radius:999px` 的胶囊分段控件；阅读进度条是 `linear-gradient(90deg, var(--accent), #d99a63)`；正文与侧栏大量圆角卡片与柔和阴影。
- 其它可查的旧站默认痕迹：`.feature:hover` 抬升 `translateY(-4px)` 并加 `box-shadow`（`site.css:322–324`）；`backdrop-filter` 在 `site.css` 出现 5 处、在一篇精读页出现 7 处；`data-reveal` 在首页模板出现 3 处。这些与 §5 的 B/C 组一一对应，改版后用同一组 grep 复查是否清零。
- 基线截图（`.agents/redesign/baseline-home/shot-1440-fold.png` 等）显示：页面完全符合「暖纸 + 衬线 + 赭红 + 斜体点词 + 大写小标签 + 卡片」的模板组合——它的问题不是不好看，而是**每一处都能在 AI 默认审美里找到对应项**，因而「作者是谁」看不出来。

### 0.3 最关键的发现：现在的风格已经是「第二波 AI 味」

这不是主观嫌旧，而是 2025–2026 年设计评论与测量里反复出现的一组特征：

- 《The New Yorker》报道 Claude Design 带来的「Claudian sameness」：网页上「a predominance of beige- and cream-colored backgrounds, rusty orange-hued accents, and large serif typefaces that are italicized and highlighted in zealous attempts to emphasize」——米色/奶油底、锈橙强调、大衬线、斜体或高亮强调词，几项同时出现。来源：[The New Yorker, *The A.I.-Design Aesthetic That's Taking Over the Internet*](https://www.newyorker.com/culture/infinite-scroll/the-ai-design-aesthetic-thats-taking-over-the-internet)（访问 2026-12-15）。
- Anthropic 自己发布的 `frontend-design` 技能明确把若干做法列为生成页面的常见 tell：标题里只强调一个词（斜体/粗体/变色）、全大写 labels、不必要的标题上方标签、把 `01/02/03` 用在并非序列的地方；并称每个 section 都 fade-and-slide-up、每张卡 hover 都抬升是「the generic default」。来源：[anthropics/skills · frontend-design/SKILL.md](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md)（访问 2026-12-15；原始 raw 文本已取回核对）。
- 一个把五个 AI 工具同一 brief 的产出与 945 个获奖站点做特征比较的测量项目写道：现在「Nobody used Inter. Nobody made a purple gradient. Nobody shipped the rounded-card grid.」；相反，多个工具独立落到了「a warm brass accent on a warm ground with a serif display face and uppercase letterspaced labels」。来源：[Machine-made websites converge on each other](https://ai-design-convergence.vercel.app/)（访问 2026-12-15；作者自己声明样本很小、结论只建立在少量两两距离上，只能当弱证据，但方向与 New Yorker、Anthropic 文档一致）。
- 一份整理这些研究的工程笔记把「cream/warm-paper canvas + terracotta/ember accent + serif display」直接列为**second-order tells**，还列出「serif headline with one italic or coloured accent word」「tracked uppercase eyebrows, monospace labels and 01/02/03 numbering」「grain/noise overlays」等。来源：[mitcsutt/kiln · ai-design-tells.md](https://github.com/mitcsutt/kiln/blob/main/docs/research/ai-design-tells.md)（访问 2026-12-15；作者注明多数证据是定性、样本小）。
- 第一波没有消失：Adrian Krebs 用无头浏览器按 16 个 DOM/CSS 模式给 1,590 个 Show HN 提交打分，结果是 High（4+ 模式）22%（347 个）、Medium（2–3 个）32%（508 个）、Low（0–1 个）46%（735 个）；他的清单里还点名「colored left borders」——一位设计师说它「almost as reliable a sign of AI-generated design as em-dashes for text」。来源：[Adrian Krebs · *Scoring Show HN submissions for AI design patterns*](https://adriankrebs.ch/blog/design-slop/)（2026-04-20；访问 2026-12-15）。

**结论**：在旧 token 上微调（例如把赭红换成蓝色、把暖纸换成冷纸、把 Iowan 换成另一种衬线）不会逃离「第二波默认」——`Swapping the hue does not escape the grammar`（Generative Labs）。必须换的是**组织观念**：谁在说话、页面的基本单位是什么、颜色与动效为什么存在。来源：[Generative Labs, *Why Do Claude Designs All Look the Same?*](https://www.generativelabs.com/insights/why-ai-design-tools-look-the-same)（访问 2026-12-15）。

### 0.4 不可违反的工程/产品约束及其设计含义

研究阶段不改代码；但下面每条约束都已在 §4 与 §6 的方向中落实，实现与审计时要逐条对照：

| 约束（来自项目约定与任务书） | 对视觉方向的具体含义 |
|---|---|
| 纯静态，Python 3 标准库生成，无第三方运行时依赖 | 新设计只能用原生 HTML/CSS/SVG 与少量原生 JS；不引入 Tailwind、Sass、打包器、字体子集工具或任何 npm 依赖。设计 token 必须写在 `src/static/assets/site.css` 或模板能输出的 `<style>` 里 |
| 零外部请求；唯一例外是显式开启的 GoatCounter | 不引 CDN、外部字体、图标库、图库直链、Google Fonts、任何 `@import url(https://…)`、远程背景图/纹理；图形一律用内联 SVG、CSS 形状/渐变/`background-image: url("data:image/svg+xml,…")` 或仓库内已有图片。所有设计不得依赖某个外站资源才能成立 |
| 只用系统字体 | 见 §7.2 的 role→stack；不写 `@font-face` 指向远程，不要求用户先装字体；中文栈要兼容 macOS（Hiragino Sans GB / Heiti SC / Songti SC / 可选 PingFang SC）、Windows（Microsoft YaHei / SimSun）与 Linux（Noto Sans CJK SC） |
| 页面不依赖 JS 也能读 | 内容不默认隐藏等 JS 淡入（旧站 `data-reveal` 的 `opacity:0` 是反例）；句对联动、TOC 高亮、术语弹层、语言切换只能做渐进增强；无 JS 时精读的 EN/ZH 顺序、词表、手记正文、目录、链接都应完整可读 |
| URL 结构不变 | 不改 `/`、`/readers/`、`/readers/<slug>/`、`/notes/`、`/<年>/<月>/<日>/<slug>/`、`/terms/`、`/terms/<slug>/`（`tools/blog/pages.py:176,555` 实际生成路径）、`/links/`、`/about/`、`/404.html`；新方向的导航命名与视觉分组必须落在既有路由上，不要求新增页面，也不做需要服务器路由的重写 |
| 部署在 GitHub Pages 子路径 `/blog-xiuerhuahuazi/` | 模板中资源路径用 `{{ROOT}}` 或相对路径；不写 `/img/...`；CSS 内 `url()` 用相对路径或 data URI；OG / canonical / sitemap 不因改版受影响 |
| 精读页是导入产物 | `src/readers/` 由 `tools/import_readers.py` 覆盖，不要手改；新视觉要覆盖精读页时，改动应在 `src/templates/readers-shell/`（如 `mast.css`、`nav.css`、`note.css`、`mast.html`）或模板注入层完成，并核对源仓未变时重导不会回退样式；精读页注入锚点（`topbar-in`、`<body>`）不能破坏 |
| 需要兼容深色主题 | 两套 token（浅/深）在 §6 各自给出并通过文字对比核算；`data-theme` 机制保留；旧站的 `localStorage` 键 `site-theme` 不要破坏；图片/封面在深色下不能刺眼 |
| 需要兼容 `prefers-reduced-motion` | 所有 transition/animation 都放 `@media (prefers-reduced-motion: no-preference)` 并在 reduce 下给静态等价反馈；见 T07、P8 |
| 需要兼容打印 | `@media print` 隐藏导航、进度条、主题按钮、装饰 rail；正文黑字白底；句对不跨页拆开；外部链接可打印 URL；见 T17 |
| 中文读者为主，内容双语 | 中文标题/正文/标签是第一读者体验，英文原文是精读页被对照的主角；不把英文当作「装饰性点缀」（例如满屏无意义英文大词）；字号/行距/标点/空格按 §7.3 与 R21–R24 |
| 改版验收 | 版式改动必须在真实浏览器里看首页、书架、一篇精读、一篇手记、404；390px 宽无横向溢出（项目 `AGENTS.md` 验收）。本档案的 §5、§9 是补充的审计清单 |

---

## 1. 执行摘要：本次改版应采用的 10 条判据

1. **换观念，不换皮**：新方案必须能用一个与本站内容直接相关的名词说清楚（例如「批注」「制图」「索引卡」），而不是「更现代 / 更干净 / 更高级」。判断一个新元素是否该留：它是否在表达「对照、标注、索引、状态」之一。
2. **每个可见选择写出一条正向理由**：不只写「不要暖纸」，要写「我们的纸色为什么是冷的、从哪里来」。反例研究：Systra 指出只列禁令时模型会滑向「blue with teal」；Schipper 用自己的站说明——「Asking which parts had a written reason separated my own choices from what an agent had added, and those additions went.」来源：[Systra Tools](https://systra.tools/guides/vibe-coding-without-ai-slop)、[Tim Schipper](https://tim-schipper.nl/en/blog/ai-slop-ui-tells)（均访问 2026-12-15）。
3. **先排好正文，再谈首页**：正文中文行长 17–40 字（横排不超过 48 字）、行距 1.7–1.85、字号 ≥16px；英文 45–90 字符/行、15–25px、行距 120–145%。来源：W3C CLReq、Butterick、typo.css（§2、§3）。
4. **对比度是硬门槛**：正文/小字对背景 ≥4.5:1，大字（≥18pt 或 14pt 粗体）≥3:1；控件、图形、焦点环 ≥3:1；深浅主题分别用同一公式验算。不要用 4.4:1 的灰色小字冒充克制。来源：[WCAG 2.2 SC 1.4.3](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)（访问 2026-12-15）。
5. **结构靠网格、间距、字号层级来分组，不靠套容器**：去掉等圆角卡片、卡片套卡片、统一柔和阴影与胶囊标签墙；相邻关系用 proximity 做，分隔用 1px 规则线或留白。来源：[NN/g Proximity](https://www.nngroup.com/articles/gestalt-proximity/)、[BIREP LLM UI Smells](https://gist.github.com/birep/bb865b2799d3f86d55fde62d7911afbb)、[dislop](https://github.com/dislop-ai/dislop)（均访问 2026-12-15）。
6. **颜色要少而有职**：最多一个品牌主色 + 一个功能记号色；每个颜色有语义（链接/标注、高亮/选中、错误/警示），且能说出它为什么属于这个站，而不是「暖色显得有文化」。来源：[HumanSignal *Measuring AI house style*](https://humansignal.com/blog/ai-has-a-house-style-we-measured-it-across-10-labs/)、[Fonts In Use · Jacco Bunt](https://news.abstractfonts.com/fontsinuse/jacco-bunt-portfolio-website)（访问 2026-12-15）。
7. **只用系统字体，并按角色分别写栈**：西文展示 / 中文标题 / 中文正文 / 西文正文 / 等宽各有明确 stack；不加载任何字体文件，不写只有装饰作用的 `@font-face`。理由：系统字体零下载、零 layout shift（Modern Font Stacks），且 W3C clreq 已给出各平台系统字映射（§6.4）。
8. **每个动效都要通过「Motivated Move」测试**：这个动作是在反馈状态、引导注意、表达对照关系，还是只是「显得有设计」？默认不做逐段滚动淡入、不做每卡悬浮抬升、不做视差和装饰光斑。来源：BIREP（「If no, cut」）、[NN/g *The Role of Animation and Motion in UX*](https://www.nngroup.com/articles/animation-purpose-ux/)（访问 2026-12-15）。
9. **无 JS 可读是底线，reduced-motion 要有等价设计**：所有内容与导航在没有 JS、没有 hover 的情况下可读、可键盘走到；`prefers-reduced-motion: reduce` 下不是把动画压成 0.01ms 了事，而是给静态的等价反馈（静态下划线、静态高亮块、即时切换）。来源：[web.dev prefers-reduced-motion](https://web.dev/articles/prefers-reduced-motion)、[Josh W. Comeau](https://www.joshwcomeau.com/react/prefers-reduced-motion/)（访问 2026-12-15）+ 项目不变量。
10. **作者人格来自真实素材与不完美，而不是手作滤镜**：手写边注、SVG 手绘线、剪贴式标题可以出现，但必须对应真实内容（日期、句对数、踩坑步骤、读书摘录），并接受「不完美是执行的小偏差而不是幻觉」。来源：[NN/g *Handmade Designs: The New Trust Signal*](https://www.nngroup.com/articles/handmade-designs/)、[Frank Chimero · *The Web's Grain*](https://frankchimero.com/blog/2015/the-webs-grain/)（访问 2026-12-15）。

> 使用方式：§5 的检查表用来给实现打分；判据 1、2、10 用来防止「为了不像 AI 而变成另一种模板」。

---

## 2. 设计资源目录（54 条独立资源；另见 §8 访问受限清单）

说明：「适合本站」列有三档：**是**（建议直接取用其方法/结构/参数）、**部分**（取其精神或局部，注意风险）、**只作校准**（看完成度或风向，不照搬）。全部访问日期：**2026-12-15**。

### 2.1 画廊与灵感集（看「别人怎么做个人站/作品集/编辑设计」）

| # | 名称 · URL | 能从这里拿走什么（含页面亲眼所见） | 适合本站 |
|---|---|---|---|
| R01 | [Awwwards](https://www.awwwards.com/) | 首页可见「Site of the Day · Dec 14, 2026 · Score 7.46 of 10 · Yogi Suria — One Thread」，以及 nominees、Sites of the Day/Month/Year 等策展维度。可用来校准「完成度与叙事」的上限；但它奖励的强动效/重视觉不应照搬给阅读站。 | 只作校准 |
| R02 | [Godly](https://godly.website/) | 首页自述「The best design inspiration on the Internet.」；导航按 All / Web / Interface / Branding / Motion / Illustration / Posters / Print 分类。适合找非模板化的工作室站与字体处理；其列表本身依赖 JS 渲染，说明「参考站好看」与「本站可复制」是两件事。 | 部分（只作灵感） |
| R03 | [Httpster](https://httpster.net/) | 页面上的真实风格计数很有信息量：Typographic 1193、Grid 647、Minimal 847、Unusual Layout 663、Retro 62、Brutalist 5、Print 3、Low carbon 3。可按 typographic / grid / unusual layout 找样本；也提醒：当「brutalist」「minimal」被标签化，它们本身就成了另一种模板。 | 部分（找参考入口） |
| R04 | [Minimal Gallery](https://www.minimal.gallery/) | 「Hand-picked web design inspiration, curated daily」；分类含 AI、Portfolio、Personal、Startup、One page、Agency、E-commerce。可从 Personal / Portfolio 里看克制的做法，但不要把「极简」当终点。 | 部分 |
| R05 | [PersonalSit.es](https://personalsit.es/) | 「home to ~1239 of them」；标签计数 developer 858、designer 341、writer 325、blog 257、indieweb 91。这是最直接的个人站样本池，证明个人站可以极其不统一且有生命力。 | 是（找同类个人站） |
| R06 | [Fonts In Use](https://fontsinuse.com/) | 「A searchable archive of typographic design, indexed by typeface, format, and topic.」；具体案例 Jacco Bunt 作品集（[页面](https://news.abstractfonts.com/fontsinuse/jacco-bunt-portfolio-website)）：首页是拼贴布局，项目页是 brutalist、minimal，正文蓝色、链接红色——「a color combination that is derived from Jacco's use of color in his illustrations」，hover 时链接随机角度旋转。学的是：排版与配色可以从作者自己的内容材料里长出来。 | 是（方法） |
| R07 | [Typewolf](https://www.typewolf.com/) | 首页「What's Trending in Type」逐日列站与字体组合，例如「Daylight · Grenette, Styrene」「Heart & Soil · Cardinal, Sweet Sans, Baskerville」。可学「字体配对先定气质」；本站不能加载这些商业字体，只借搭配逻辑映射到系统字体。 | 只作校准 |
| R08 | [1MB Club](https://1mb.club/) | 「a growing collection of performance-focused web pages weighing less than 1 megabyte.」轻量本身可以是一种作者立场；本站完全有资格做到远小于 1MB。 | 是（气质与约束） |
| R09 | [Neocities · Browse](https://neocities.org/browse) | 能看到大量个人站：「Reading Project」「MIDIfreak.Online」「olliveen into the ollieverse」等，各有自己的视觉怪癖。可取「敢有个性、不统一」的底气；不取嘈杂、失序与低可读性。 | 部分 |
| R10 | [IndieWeb](https://indieweb.org/) | 「The IndieWeb is a people-focused alternative to the 'corporate web'.」原则是 own your domain / publish on your own site first / own your content。适合为本站的「作者自治」立场背书，而不是拿来装修。 | 部分 |
| R11 | [Marginalia Search](https://search.marginalia.nu/) | 首页写明「Prioritizes non-commercial content」「Find lost old websites」「Simple technology, no AI」。可借它的「非商业、旧网、简单技术」气质提醒：个人站不需要模仿商业 SaaS 首页。 | 部分 |
| R12 | [It's Nice That](https://www.itsnicethat.com/) | 平面/数字设计媒体，频道含 Projects + Creatives、Insights + Opinion、Disciplines（Animation / Graphic Design / Illustration / Publication…），热门标签有 Collage、Font、Identity、Typography 等。用于补充当代平面语汇（拼贴、字体、印刷感）的参照。 | 部分 |
| R13 | [AIGA Eye on Design](https://eyeondesign.aiga.org/) | 可见 Branding / Typography 等栏目与长文（如 Elizabeth Goodspeed 的《The '80s Are Back, Baby》）。主要是平面设计评论与趋势反思，适合校准「趋势会轮回、不要追当下的平均」。 | 只作校准 |
| R14 | [Stripe Press](https://press.stripe.com/) | 书目页是极有纪律的目录设计：`[ NEW & FEATURED RELEASES ]`、编号、作者、类别、明快的索引感。可取的是「把目录当编辑设计」；不要照搬其商业出版物的精致距离感。 | 部分（目录手法） |
| R15 | [The Creative Independent](https://thecreativeindependent.com/) | 面向创作者的访谈/随笔/指南库，按 Themes（Adversity、Beginnings、Process…）与 Disciplines（Writing、Design、Technology…）组织。适合看「内容驱动的分类与索引」如何让长内容站不依赖大图。 | 部分 |
| R16 | [Are.na](https://www.are.na/) | 「Online software for saving and organizing the content that is important to you」，以 channel 组织可编辑、可排列的内容。可借「频道 = 策展单元」来重新想词表、外链和延伸阅读；不照搬其产品 UI。 | 部分 |

### 2.2 字体排印（西文 + 中文）

| # | 名称 · URL | 能从这里拿走什么 | 适合本站 |
|---|---|---|---|
| R17 | [Butterick's Practical Typography](https://practicaltypography.com/) · [Typography in ten minutes](https://practicaltypography.com/typography-in-ten-minutes.html) · [Line length](https://practicaltypography.com/line-length.html) | 直接给参数：「The typographic quality of your document is determined largely by how the body text looks.」Web 正文 15–25px；行距 120–145%；行长 45–90 字符或 2–3 个字母表；链接不必默认下划线，可以用更安静的内联记号。 | 是（硬依据） |
| R18 | [Modern Font Stacks](https://modernfontstacks.com/) | 「System font stack CSS organized by typeface classification for every modern OS. The fastest fonts available. No downloading, no layout shifts, no flashes — just instant renders.」给出 Old Style（`'Iowan Old Style', 'Palatino Linotype', 'URW Palladio L', P052, serif`）、Monospace Code（`ui-monospace, 'Cascadia Code', 'Source Code Pro', Menlo, Consolas, ...`）等 15 类现成栈；可照类型改写并补中文回退。 | 是 |
| R19 | [The Type](https://www.thetype.com/) | 华文世界重要的字体排印平台：栏目有书籍/物件/字体/读物/新知/活动/研究/服务，播客「字谈字畅」，专题含「中文排版需求」「孔雀计划：中文字体排印的思路」「从字体开始」。用于建立中文排印判断的语气与词汇，不搬其网站样式。 | 是（知识参照） |
| R20 | [justfont blog](https://blog.justfont.com/) | 台湾字型团队的博客，栏目分「懂字 / 用字 / 造字 / 买字」；文章讨论「蘭陽黑體——不同於一般黑體的感性魅力」等字体气质问题。可借「标题气质靠字重、字面与留白」的视角。 | 部分 |
| R21 | [W3C Requirements for Chinese Text Layout (clreq)](https://www.w3.org/TR/clreq/) | 中文排版的权威依据：书籍正文行长多在 17–40 字；行距（line gap）常见为字身框的 50%–100%；汉字与标点为 1:1 方块；提出行首行尾禁则、标点挤压、中西文混排间距等。 | 是（硬依据） |
| R22 | [W3C clreq · Recommended System Font Mappings for Generic Chinese Font Families](https://w3c.github.io/clreq/others/system-font-mappings.html) | 实测映射表：macOS 的 Songti SC、STSong 为 System font；Heiti SC 为 System font；PingFang SC 标注 Downloadable；文档提醒「Most of the additional families are downloadable rather than system fonts in Apple's terminology.」→ 栈里必须同时写 Songti SC / STSong / Heiti SC / PingFang SC / Hiragino Sans GB。 | 是（硬依据） |
| R23 | [中文文案排版指北（sparanoid/chinese-copywriting-guidelines）](https://github.com/sparanoid/chinese-copywriting-guidelines) | 中文与英文/数字之间加空格、数字与单位间加空格、全角标点与其他字符间不加空格；也指出 CSS 的 `text-spacing` 自动化尚未普及，所以「随手加空格」仍是纪律。 | 是（内容 lint） |
| R24 | [sofish/typo.css · Modern Chinese Typography](https://github.com/sofish/typo.css/blob/559c1c20d8f94f08327efe49da593e41e9fa6360/docs/modern-chinese-typography.md) | 把 CLReq 落成 CSS 的一份样例：`.typo-readable` 限宽 48em；`line-height: 1.75`；渐进增强 `text-autospace`、`text-spacing-trim`、`line-break: strict`；中文 sans 栈以 PingFang SC 开头。可借鉴规则，不要整包引入依赖。 | 是（CSS 参考） |
| R25 | [MDN · text-wrap](https://developer.mozilla.org/en-US/docs/Web/CSS/text-wrap) | `text-wrap: balance` 平衡标题换行（Chromium 支持 ≤6 行，Firefox ≤10 行）；`pretty` 用于改善段落孤行；属于渐进增强，不影响旧浏览器阅读。 | 是（标题/正文断行） |

### 2.3 色彩与无障碍

| # | 名称 · URL | 能从这里拿走什么 | 适合本站 |
|---|---|---|---|
| R26 | [WCAG 2.2 · Understanding SC 1.4.3 Contrast (Minimum)](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) | 正文/一般文字对比 ≥4.5:1；大号文字 ≥3:1（18pt，或 14pt 粗体）；「4.499:1 would not meet the 4.5:1 threshold」。验收脚本按这个算。 | 是（硬门槛） |
| R27 | [WCAG 2.2 · Understanding SC 1.4.12 Text Spacing](https://www.w3.org/WAI/WCAG22/Understanding/text-spacing.html) | 用户把行高提到 1.5 倍、段距 2 倍、字距 0.12 倍、词距 0.16 倍时，内容不能丢、不能重叠。含义：文章区域不要写死高度、不要用固定定位裁字。 | 是（实现约束） |
| R28 | [APCA · The Easy Intro to the APCA Contrast Method](https://git.apcacontrast.com/documentation/APCAeasyIntro) | 对比不是两个颜色差值的简单测量：它受上下文影响，「the 'spatial characteristics' of line thickness or text weight & size, govern our contrast sensitivity」。可用于解释为什么细字重小字需要更高对比；合规仍以 WCAG 2.2 为准。 | 是（补充判断） |
| R29 | [WebAIM Contrast Checker](https://webaim.org/resources/contrastchecker/) | 快速验 hex 对：Normal Text AA/AAA、Large Text、UI 组件等；适合实现时对每个新 token 组合跑一遍。 | 是（工具） |
| R30 | [Radix Colors](https://www.radix-ui.com/colors) | 12 级色阶，每一级对应具体用途（背景、hover、边框、实心色、文字）；「Text colors are guaranteed to pass target contrast ratios against the corresponding background colors.」学它的「按角色分阶」而不是只取色值。 | 部分（方法论） |
| R31 | [Evil Martians · OKLCH in CSS: why we moved from RGB and HSL](https://evilmartians.com/chronicles/oklch-in-css-why-quit-rgb-hsl) | 「L is perceived lightness (0-1). 'Perceived' means that it has consistent lightness for our eyes, unlike L in hsl().」用 `oklch()` 生成/微调浅深主题色阶，保持同样明度节奏；保留 hex fallback。 | 是（调色方法） |

### 2.4 版式、网格与 Gestalt

| # | 名称 · URL | 能从这里拿走什么 | 适合本站 |
|---|---|---|---|
| R32 | [NN/g · Proximity Principle in Visual Design](https://www.nngroup.com/articles/gestalt-proximity/) | 「Design elements near each other are perceived as related, while elements spaced apart are perceived as belonging to separate groups.」Proximity 可以压过颜色或形状的相似性——所以分组优先用间距与对齐，不是先加边框和卡片。 | 是（核心） |
| R33 | [Wikipedia · International Typographic Style](https://en.wikipedia.org/wiki/International_Typographic_Style) | 瑞士国际主义风格要点：「asymmetric layouts, use of a grid, sans-serif typefaces..., and flush left, ragged right text」；并引 Müller-Brockmann《Grid Systems in Graphic Design》。本站可取其不对称网格与左对齐参差右缘作为骨架，不必复制其冷峻的全貌。 | 是（骨架） |
| R34 | [Utopia · Fluid Responsive Design](https://utopia.fyi/) | 「Elegantly scale type and space without breakpoints」：定义小屏与大屏两套 type/space scale，让浏览器用 clamp 插值，减少断点补丁。用于 type scale 与间距 token。 | 是（tokens） |
| R35 | [Frank Chimero · The Web's Grain](https://frankchimero.com/blog/2015/the-webs-grain/) | 「I believe every material has a grain, including the web.」；「we eventually work through the naive belief that profundity comes from complication.」；共享的模式是媒介的证据，「not evidence of a visual monoculture.」设计要顺着 web 的材质（响应式、滚动、文本选择、链接）而不是贴一层假纸纹。 | 是（方向哲学） |

### 2.5 动效与交互

| # | 名称 · URL | 能从这里拿走什么 | 适合本站 |
|---|---|---|---|
| R36 | [Motion（原 Framer Motion）· motion.dev](https://motion.dev/) | 成熟的 JS/React 动画库，首页自述 JavaScript & React animation library。本站不引任何依赖，只借其概念框架（spring vs easing、enter/exit、reduced motion）并用原生 CSS transition / WAAPI 实现等价的小动作。 | 部分（只借概念） |
| R37 | [Easing Functions Cheat Sheet](https://easings.net/) | 「Objects in real life don't just start and stop instantly, and almost never move at a constant speed.」按用途选 ease-out / ease-in-out / 弹簧曲线；UI 入场常用 ease-out，退场 ease-in。 | 是（曲线选型） |
| R38 | [web.dev · prefers-reduced-motion: Sometimes less movement is more](https://web.dev/articles/prefers-reduced-motion) | 该媒体查询检测系统是否要求减少动画；「some users outright experience motion sickness when faced with parallax scrolling, zooming effects, and more.」实现上把装饰动效包进 `@media (prefers-reduced-motion: no-preference)`，reduce 时保留内容与状态。 | 是（硬要求） |
| R39 | [Josh W. Comeau · Accessible Animations with "prefers-reduced-motion"](https://www.joshwcomeau.com/react/prefers-reduced-motion/) | 解释前庭系统：估计 40 岁以上美国成年人中 up to 35% 经历过某种前庭功能障碍；运动敏感还涉及阅读障碍、ADHD、自闭症、癫痫、脑损伤等。启发：reduce 不是「少一点动画」，而是换一种不引发症状的表达。 | 是（无障碍依据） |
| R40 | [NN/g · The Role of Animation and Motion in UX](https://www.nngroup.com/articles/animation-purpose-ux/) | 「Animation in UX must be unobtrusive, brief, and subtle. Use it for feedback, state-change and navigation metaphors, and to enhance signifiers.」并警告无意义的动效会抢注意力。 | 是（动效职责） |

### 2.6 插画、纹理与手作感

| # | 名称 · URL | 能从这里拿走什么 | 适合本站 |
|---|---|---|---|
| R41 | [CSS-Tricks · Grainy Gradients](https://css-tricks.com/grainy-gradients/) | 用内联 SVG `feTurbulence` 生成 Perlin 噪声再叠 CSS 渐变的低依赖做法。可做零外部请求的纹理；但注意颗粒/噪点已被列为 second-order tell（kiln），只在概念需要时小面积用。 | 部分（谨慎） |
| R42 | [MDN · &lt;feTurbulence&gt;](https://developer.mozilla.org/en-US/docs/Web/SVG/Element/feTurbulence) | 「creates an image using the Perlin turbulence function. It allows the synthesis of artificial textures like clouds or marble.」参数 baseFrequency / numOctaves / seed / stitchTiles；可内联生成纸纹或抖点，风险是全屏滤镜的绘制开销。 | 部分 |
| R43 | [Hero Patterns](https://heropatterns.com/) | 可重复的 SVG 背景图案集合，首页标注 CC BY 4.0、可选前景/背景色与透明度并导出。可自绘同类的栅格/点阵内联 SVG patterns（归属与授权自行处理），不引外链。 | 部分 |
| R44 | [Open Peeps](https://www.openpeeps.com/) | 「A hand-drawn illustration library」by Pablo Stanley，CC0，通过混搭头、手、情绪、姿势拼人物。启发：若要人物插画，可为本站自绘少量可拼装 SVG；不以「下载图库」替代作者画。 | 部分（思路） |
| R45 | [Rough.js](https://roughjs.com/) | 「Create graphics with a hand-drawn, sketchy, appearance」，<9kB gzipped，可绘线、曲线、多边形并支持 SVG path。本站不引库，只用少量手写 SVG path + 圆头线帽做「铅笔标记」：2–3 条下划线、1 个圈画即可。 | 部分 |
| R46 | [Excalidraw](https://excalidraw.com/) | 手绘感白板的代表：不闭合的线、略抖的边框让人知道这是人画的。可作为「手绘线只用于标注，不用于正文容器」的参考；不要真把正文放进手绘框里。 | 部分 |
| R47 | [Abduzeedo · Soft Labor: Tactile SVG Web Design by Other Means](https://abduzeedo.com/soft-labor-tactile-svg-web-design-other-means) | 报道里，Soft Labor 的文字「opens in a grainy haze and sharpens only when a reader engages with it. Skimming hits a wall right away.」——触感与阅读动作绑定。启发：模糊/清晰只能用在装饰层，正文若必须 hover 才能看清会同时伤可访问性与无 JS 阅读。 | 部分（取其克制） |
| R48 | [NN/g · Handmade Designs: The New Trust Signal](https://www.nngroup.com/articles/handmade-designs/) | 手作感是 AI 疲劳下的信任信号，特征是「variable line weights, incomplete paths, visible brushstrokes, hand-lettered type, texture, misalignment, imperfect color fills」；但强调「Warmth that conceals the true attributes of a product undermines trust.」——手作必须是真的。 | 是（精神+警告） |

### 2.7 个人站与编辑设计的活样本

| # | 名称 · URL | 能从这里拿走什么 | 适合本站 |
|---|---|---|---|
| R49 | [Gwern.net · Design Of This Website](https://gwern.net/design) | 四条设计原则：「aesthetically-pleasing minimalism, accessibility/progressive-enhancement, speed, and a 'semantic zoom' approach to hypertext use」；「reader > author」「give the reader agency」；sidenotes、collapsible、popup previews。长文站信息架构的一流参考（不照搬其单色与超长页面）。 | 是（结构） |
| R50 | [Maggie Appleton](https://maggieappleton.com/) | 自述「makes visual essays about programming, design, and anthropology」；站点分 Garden / Essays / Notes / Patterns / Smidgeons / Talks / Podcasts / Library / Antilibrary。可借：数字花园的栏目命名与手绘视觉人格——栏目本身就在讲故事。 | 是（人格参照） |
| R51 | [Tom MacWright](https://macwright.com/) | 极简但信息完整：Writing / Reading / Micro / Photos / Drawings / Projects / About，日期列表直接暴露；有「Auto Light Dark」。可借：个人站不必用大图包装每一条内容，日期与标题的诚实排列本身就有作者味。 | 是 |
| R52 | [Manuel Moreale](https://manuelmoreale.com/) | 长期维护的个人博客，首页当前文章《The website's maintenance post》细数把站跑在 Kirby 近十年、一点点按自己需要改造的快乐；同时做 People and Blogs 访谈。可借：个人站的「维护感」「长期感」就是人格来源。 | 是 |
| R53 | [Robin Sloan](https://www.robinsloan.com/) | 把自己称作「a creative industrialist」，首页像一份作品总目录：novels、special projects、newsletter「always try to make it feel like a note from a friend」、博客、app、template……可借：个人站可以是多栖作者的总入口，栏目名可以有人味。 | 部分 |
| R54 | [Craig Mod](https://craigmod.com/) | 写作者+摄影师：Books & Essays、Membership、Shop、新闻通讯 Roden / Ridgeline、播客。可看图像/实物/写作如何在个人站共存；本站无需走到订阅制，只借「作者项目有主次」。 | 部分 |
> 计数：R01–R54 共 54 条独立资源（Stripe Press 在 R14 已计，不再重复编号；≥25 达标）。**访问受限、不计入上述目录的站点见 §8。**

---

## 3. 设计理念（13 条；出处 + 一句话主张 + 如何用到本站）

**P1. 顺着材料的纹理做设计，而不是给屏幕贴纸感。**
- 出处：[Frank Chimero · *The Web's Grain*](https://frankchimero.com/blog/2015/the-webs-grain/)（2015-02-18；访问 2026-12-15）。
- 主张：「I believe every material has a grain, including the web.」东西足够深刻不必靠复杂；共享的约束会形成最佳实践，而不必然造成视觉单文化。
- 用到本站：新方向应当利用 web 的原生材质——可变视口下的两栏对照、可选中高亮的句子、锚点、scroll、reduced-motion——而不是再画一层仿纸张/仿印刷。若用「纸感」，必须来自真实的版式行为（栅格、边注、账本），不是纹理滤镜。

**P2. 先把正文排到最好，其余都往后站。**
- 出处：[Butterick · *Typography in Ten Minutes*](https://practicaltypography.com/typography-in-ten-minutes.html)（访问 2026-12-15）。
- 主张：「The typographic quality of your document is determined largely by how the body text looks.」先让正文好看，再担心其余。
- 用到本站：把精读页（EN 19–20px / 中文 16.5–17.5px）与手记正文的参数写成 token，首页只是这些参数的一次演出；任何让首页更抢眼却让正文更差的改动都不合格。

**P3. 可读性是量出来的：行长、行距、字号都有区间。**
- 出处：[CLReq](https://www.w3.org/TR/clreq/)、[Butterick · Line length](https://practicaltypography.com/line-length.html)、[typo.css](https://github.com/sofish/typo.css/blob/559c1c20d8f94f08327efe49da593e41e9fa6360/docs/modern-chinese-typography.md)（访问 2026-12-15）。
- 主张：西文 45–90 字符/行、15–25px、行距 120–145%；中文书籍正文 17–40 字、横排行长不超过 48 字、行距约为字框的 50%–100%（`line-height` 约 1.5–2.0，实操取 1.75–1.85 对 CJK 更稳）。
- 用到本站：精读页两栏各自设 `max-width`（中文正文列 `max-width: 34em` 左右、英文列 `max-width: 62ch`），移动端单列时仍守行长；标题 `line-height` 中文 ≥1.25，避免大字号中文行撞行。

**P4. 分组靠距离，不靠容器。**
- 出处：[NN/g · Proximity Principle](https://www.nngroup.com/articles/gestalt-proximity/)（访问 2026-12-15）。
- 主张：「Items close together are likely to be perceived as part of the same group」；proximity 甚至可以压过颜色与形状的相似性来主导分组。
- 用到本站：把「标题—英文标题—说明—元数据」贴紧成一块，把不同条目之间拉开；取消列表卡片化、取消每块外面的 border+bg+radius+shadow。分组不够清楚时先调间距，而不是加边框。

**P5. 网格是骨架，但要让内容决定骨架的形状。**
- 出处：[Wikipedia · International Typographic Style](https://en.wikipedia.org/wiki/International_Typographic_Style)（访问 2026-12-15）；Müller-Brockmann《Grid Systems in Graphic Design》被列为其主要文献。
- 主张：不对称布局 + 网格 + 左对齐右参差；清晰来自秩序而非装饰。
- 用到本站：用 12 列网格，但首页做「不对称工作台」而非居中营销 hero：左边 7 列放正文/最新精读摘录，右边 4–5 列放真实元数据、目录或样张；元数据贴齐同一条基线。**不要**照搬「细黑发丝线报纸头版」（那是 kiln 点名的第二波 tell 之一）。

**P6. 颜色属于角色：先定用途，再定色值；按感知明度造阶。**
- 出处：[Evil Martians · OKLCH](https://evilmartians.com/chronicles/oklch-in-css-why-quit-rgb-hsl)、[Radix Colors](https://www.radix-ui.com/colors)、[WCAG 1.4.3](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)、[APCA Easy Intro](https://git.apcacontrast.com/documentation/APCAeasyIntro)（访问 2026-12-15）。
- 主张：OKLCH 的 L 是感知明度；Radix 每一阶对应固定角色并保证对比；APCA 提醒对比感受受字重/字号/上下文影响。
- 用到本站：定义 `--bg / --surface / --ink / --ink-2 / --muted / --rule / --link / --mark / --alert` 九类角色，浅深两套；每套用 WebAIM/WCAG 公式核算；交互强调色只给链接/标注/焦点，不让它成为大面积底色。

**P7. 每个动作都要有动机（Motivated Move）。**
- 出处：[BIREP · LLM UI Smells](https://gist.github.com/birep/bb865b2799d3f86d55fde62d7911afbb)（访问 2026-12-15）；[NN/g · Animation and Motion in UX](https://www.nngroup.com/articles/animation-purpose-ux/)（访问 2026-12-15）。
- 主张：LLM 会往 UI 里塞「unmotivated camera moves：为了视差而视差、发光紫色光斑、玻璃拟态、无端端的小标签」；正确的问题是「Does this flourish communicate a state change or guide attention to a high-priority action? If the answer is no, it is unmotivated. Cut it.」；NN/g 说动画应当是「unobtrusive, brief, and subtle」的反馈。
- 用到本站：只保留三类动作——① 对照联动的高亮反馈（hover/focus 句子 → 对侧同步记号）；② 阅读进度/位置的状态线；③ 主题切换、可展开内容等状态变化。删掉全局 `data-reveal` 逐节淡入、卡片 hover 抬升、滚动视差、无限渐变。

**P8. 为「减少动态」的设计要从一开始就做，而不是事后打补丁。**
- 出处：[web.dev · prefers-reduced-motion](https://web.dev/articles/prefers-reduced-motion)、[Josh W. Comeau](https://www.joshwcomeau.com/react/prefers-reduced-motion/)、[WCAG 1.4.12](https://www.w3.org/WAI/WCAG22/Understanding/text-spacing.html)（访问 2026-12-15）。
- 主张：前庭系统敏感的人不在少数；reduce 设置是系统级请求；动效必须被包在 `@media (prefers-reduced-motion: no-preference)` 里，reduce 时用静态等价物（高亮块变静态底色、连接线直接画出）。
- 用到本站：精读页的逐句高亮在 reduce 下用「淡黄/淡蓝背景常驻 + 下划线」表示当前句；进度条在 reduce 下仍是静态位置指示；不要用 `animation-duration: .01ms !important` 这种一刀切。

**P9. 读者 > 作者：给读者掌控感与渐进披露。**
- 出处：[Gwern.net · Design Of This Website](https://gwern.net/design)（访问 2026-12-15）。
- 主张：四条原则包含 accessibility/progressive-enhancement 与 semantic zoom；「reader > author」「give the reader agency」；让读者能在概览、目录、摘要、正文、注释之间自由缩放。
- 用到本站：词表卡片默认只给 one-liner，详情按需展开；精读页保留「只看中文 / 只看英文 / 双语」等切换（`seg` 控件可保留但重做外观）；手记给可跳转的 TOC；首页给「继续读 / 全部精读 / 全部手记」三个具体入口而不是泛泛 CTA。

**P10. 手作感是信任信号，但必须是真的。**
- 出处：[NN/g · Handmade Designs: The New Trust Signal](https://www.nngroup.com/articles/handmade-designs/)（访问 2026-12-15）。
- 主张：「In an era of AI-generated-everything, AI-fatigued users want designs that look like they were made by a person.」但「Warmth that conceals the true attributes of a product undermines trust」，且品牌原有的克制不必全盘推翻，只需让手作元素与原有材料并存。
- 用到本站：可以有不完全闭合的 SVG 下划线、略微歪斜的「手写便签」日期、手绘的箭头/圈画；但每一条都应指向真实内容（一句原文的重点、一个坑的根因、一个词的四族关系）。不要给每张卡片加手绘框，也不要伪造「手写涂鸦堆满屏」。

**P11. 约束比形容词更能带来辨识度；禁令要配替代方案。**
- 出处：[Systra Tools · Vibe coding without the AI look](https://systra.tools/guides/vibe-coding-without-ai-slop)（页面更新 2026-11-16；访问 2026-12-15）、[HumanSignal](https://humansignal.com/blog/ai-has-a-house-style-we-measured-it-across-10-labs/)（访问 2026-12-15）。
- 主张：「Style words do not help. Modern, clean, sleek or premium are not constraints but descriptions of the average.」「Bans need a counterpart... without purple it often becomes blue with teal.」；HumanSignal 实测 10 个模型的 100 个站点：Inter 出现在 47% 的字体系统里、IBM Plex Mono 30%，同一条医疗 brief 有八个模型不约而同地选了深青绿并各自以为在「避开平庸的蓝」。
- 用到本站：设计 brief 里禁用词后面必须跟「改用 X，因为 Y」。例如：不要暖纸底 → 使用冷调灰绿纸色 `#ECEFEA`，因为高亮笔的黄和墨色都需要一个不抢戏的中性面；不要大衬线标题 → 使用 Hiragino Sans GB / Avenir Next Condensed 的重字重做标题骨架，因为本站的「手作」来自标注笔迹而不是旧书。

**P12. 品味 = 判断 + 写下来的理由；tell 是「没人做过选择的默认」的证据，不是模型生成的罪证。**
- 出处：[Tim Schipper · *The AI tells on my site, and which ones I chose*](https://tim-schipper.nl/en/blog/ai-slop-ui-tells)（2026-09-28；访问 2026-12-15）、[Capital & Compute · *How to Fix AI Slop in Web Design, Tell by Tell*](https://capitalandcompute.net/blog/fix-ai-slop-design/)（2026-09-25；访问 2026-12-15）、[HumanSignal](https://humansignal.com/blog/ai-has-a-house-style-we-measured-it-across-10-labs/)（访问 2026-12-15）。
- 主张：Schipper 按「有没有写出理由」逐项审视自己的站点，把 agent 加的 `//` 标签、JetBrains Mono 等删掉；Capital & Compute 引 avoid-ai-design：a tell「is evidence of a default nobody chose, never proof that a model made the page.」；HumanSignal：「There's no compiler for taste.」
- 用到本站：改版时每条设计决策记录在案（例如进 `design-tokens` 注释或设计说明）：选它的正向理由 + 它替代了什么 + 它牺牲什么。审计员据此区分「有意识的借用」与「默认滑入」。

**P13（补充）. 一次编排好的时刻胜过满屏散装特效；不完美要像人手，而不是随机。**
- 出处：[Anthropic · frontend-design](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md)（访问 2026-12-15，注意属厂商文档）、[NN/g Handmade](https://www.nngroup.com/articles/handmade-designs/)。
- 主张：生成页面常见默认是「fade-and-slide-up entrances on each section and hover transitions on every card」；「A single orchestrated moment — one page-load sequence or one reveal — lands better than scattered effects」。手作的不完美是「a shape that's slightly off, or a line that doesn't quite close」，而不是随机错位。
- 用到本站：全站只保留 **一个** 编排时刻——例如首页/精读页上「高亮笔划过一句英文 → 对侧中文同步亮起」的那一下；其余都是即时的状态反馈。

---

## 4. 可直接落地的手法清单

| # | 手法 | 来源 | 用在哪 | 实现要点（零依赖、无外部请求） | 风险 / 注意 |
|---|---|---|---|---|---|
| T01 | 冷静的中性底 + 单一功能强调色 + 一个「记号色」 | HumanSignal、Capital & Compute；修正自旧 tokens | 全站 tokens | 为 `bg/surface/ink/muted/rule/link/mark/alert` 定角色；浅深两套；每个组合跑对比度；颜色写 hex（兼容）可另加 oklch 派生 | 颜色超过 3 个就失焦；primary 色不能只是「换个色相的暖纸」 |
| T02 | 中文正文排版基线 | CLReq、typo.css、Butterick | 手记正文、精读中文列、词条详情 | 中文正文 17–18px / 1.8；中文列 `max-width: 34em` 左右（≈27–34 字）；英文列 `62ch`；标题 `line-height: 1.3` 以上；`line-break: strict`（渐进增强） | `text-autospace`/`text-spacing-trim` 支持有限，别依赖；行宽太窄会让双语两栏总宽过大 |
| T03 | 中西文混排空格纪律 | 中文文案排版指北 | `src/content/` 文案、界面标签、词表 | 中文与英文/数字之间一个普通空格；数字与单位间空格；全角标点后不空格。可在 `tools/check.py` 外加一个只提示不阻断的 lint 脚本（勿破坏现有检查器） | 产品名/代码 span 例外；不要自动改写原文引用 |
| T04 | 用间距与字号建层级，取消卡片壳 | NN/g proximity、BIREP Smell 5、dislop | 首页列表、手记列表、词表、外链 | 列表行用 `border-top: 1px solid var(--rule)` + `padding-block: 1.1em`；无 radius、无影子；标题字重/字号做层级；hover 只做底色高亮或下划线生长 | 行太密会像 Excel；至少给 8–12px 垂直节奏 |
| T05 | 不对称 12 列网格 + 真实元数据 rail | Swiss 骨架；Maggie Appleton/MacWright 的诚实索引 | 首页、文章页、词表页 | 桌面 `grid-template-columns: repeat(12, 1fr)`；正文占 1–8 列，rail 占 9–12 列；rail 只放假信息（日期、read_min、pairs、category）；移动端 rail 折成标题下的 `dl` 行 | 不要让 rail 变成新的「装饰性编号栏」；数字必须是真数据 |
| T06 | 荧光笔高亮扫过（highlight sweep） | 本站核心交互；BIREP「motivated move」 | 精读句对 hover/focus 联动、首页 latest excerpt | 用 `background: linear-gradient(var(--mark), var(--mark)) no-repeat 0 60% / 0% .55em`；transition `background-size 200ms cubic-bezier(.22,.61,.36,1)`；hover/focus-visible 同步；文本选择色用同色系；不用 `box-shadow` 做整块发光 | 不要做成彩虹渐变；英文长句要允许换行时 `box-decoration-break: clone`；reduce 下常驻静态底/下划线 |
| T07 | 静态等价物：reduce 不是删反馈 | web.dev、Comeau | 所有动效 | 把 transition/animation 包在 `@media (prefers-reduced-motion: no-preference)`；reduce 时给 `:focus-visible`/`:hover` 式静态标记（如左侧 2px 色条或下划线）；同时关 `scroll-behavior: smooth` | 旧 CSS 用 `animation-duration: .01ms !important` 只是最后兜底，不应当是唯一方案 |
| T08 | 阅读进度：scroll-driven 优先、JS 兜底 | CSS scroll-driven animations；R37 | 精读页、手记长文 | 用 `animation-timeline: scroll()`（Chrome/Edge 115+）从 `scaleX(0)`→`scaleX(1)`；`@supports not` 时保留现有 JS 的 `#progress` 宽度更新（`site.js` 已有逻辑可复用）或退化不显示；reduce 下不做动画、只显示静态位置 | 需真实浏览器验证；不要让进度条成为渐变装饰（旧设计 `linear-gradient(accent,#d99a63)` 改纯色） |
| T09 | 手写批注 SVG（少量、可读） | NN/g Handmade、Rough.js 思路、R45 | 首页主视觉一处；文章小标题下划线 | 手写 2–3 条 `path`：下划线、圈画、小箭头；`stroke-linecap="round"`、`vector-effect="non-scaling-stroke"`、路径略不闭合；`aria-hidden="true"`；颜色 `--pen`；不动画或只做一次 300ms stroke-draw（reduce 直接完成） | 不要遍布全站成贴纸；每处必须对应一个真实重点；不要用 emoji 代替 |
| T10 | 内联 SVG 图案/点阵底纹（不引图库） | Hero Patterns（CC BY 4.0，可自绘）、MDN feTurbulence | 词表家族分区、精读页边栏、页脚 | `<svg><pattern id="dots" ...><circle .../></pattern></svg>` 用 CSS `background-image: url("data:image/svg+xml,...")` 或内联；小面积 | 大面积纹理/噪点是 second-order tell（kiln）+ 性能风险；不要做全屏纸张噪点 |
| T11 | 一页网格的编辑设计：首页像「工作台」而不是 landing | 汇总；见 §6 方向 A | 首页 | 首屏：左侧大标题 + 一行真实自述 + 一个「最近精读」真实句对（带 EN/ZH 与出处）；右侧：精读账本入口 / 词表入口；统计数字缩成一行等宽文本，不做大号 count-up | 信息量大，需要强势视觉焦点，否则像文档目录 |
| T12 | 索引/账本式列表（带真序号） | Stripe Press、Fonts In Use、MacWright | 首页精读列表、词表、手记 | 行内列：序号（仅对排序真实的列表）、中英标题、分类、pairs/read_min；hover 高亮整行 + 英文标题下划线；表头用普通字号而非大写小标签 | 不要把序号用作装饰 eyebrow；不同列在移动端要重排成两行而非挤压 |
| T13 | 可访问的句对联动（hover + focus + 键盘 + 触屏） | 本站「对照」母题；WCAG 操作可访问 | 精读页、术语提示 | 每个 pair 是 `div` 或 `li`，EN/ZH 均带 `id`/`data-pair`；指针 hover 或键盘 focus-within 时给对侧加 `.is-linked`（静态底色，不用纯色差区分）；不依赖 JS 也能顺序阅读 | 只在 hover 时出现信息不可接受；触屏没有 hover 要有 tap 或常驻样式；加 `aria-describedby` 要克制，避免读屏器刷屏 |
| T14 | 分段控件/开关做成直角纸签或下划线 tab | 旧设计 `seg` 胶囊是 AI 第一波「pill」痕迹 | 精读页语言切换、主题切换 | `border-radius: 0` 或 2px；1px rule 分隔；active 用 `--ink` 底或 2px 下划线；`aria-pressed` 保持；焦点环 `outline: 2px solid var(--pen)` | 触控目标 ≥44×44px（WCAG 2.5.8 最低 24px，取大更稳） |
| T15 | 主题偏好：尊重系统，允许覆盖 | MacWright 的 Auto Light Dark | 全站 | `@media (prefers-color-scheme: dark)` 给初始值；用户点击后用 `data-theme` + localStorage 覆盖；`meta theme-color` 跟随；首屏内联小脚本避免闪白（现有 base.html 已有雏形） | 现有脚本只读 `site-theme==='dark'`，不会跟系统；改时注意 localStorage 键不要破坏既有用户 |
| T16 | 深色主题单独调对比，不做「简单反色」 | Radix 12 阶思路、OKLCH | tokens | 深色 surface 用偏冷深灰绿/墨蓝；ink 不用纯白（避免 halation），用 `#ECF1EC` 一类；mark/pen 单独提亮；图片/封面加轻微减亮？仅 CSS `filter` 会在无 JS 下也可 | 深色下旧暖纸会发黄脏；不要使用 `filter: invert(1)` 粗暴反色 |
| T17 | 打印样式：内容优先、去掉导航和动效 | 站点约束；WCAG 1.4.12 | 精读页、手记 | `@media print`：白底黑字、去掉 sticky 顶栏/progress/rail、隐藏主题按钮与装饰文字；`a[href^="http"]::after { content: " (" attr(href) ")" }` 只给外部链接；`break-inside: avoid` 给句对；字体降回 `serif`/`sans-serif` 亦可 | 精读双栏在 A4 上可能过窄 → 打印时改单列对照；需要验证 |
| T18 | 焦点与可操作反馈做足 | WCAG 2.4.7/1.4.11；Schipper | 全站 | 统一 `:focus-visible`：2px solid var(--pen)、offset 3px；链接默认 underline（或 `text-decoration-thickness` + `text-underline-offset`）不做仅靠颜色的 hover；skip link 保留并改成新风格 | 不要用 outline:none；深色下 pen 色对比要重新验 |
| T19 | 标题断行微调 | MDN text-wrap、CLReq | 首页大标题、文章标题、词条大词 | `h1,h2,h3 { text-wrap: balance }`；正文 `p { text-wrap: pretty }`；中文大标题避免把两个字挤到下一行，必要时用 `<span class="nowrap">` 或手动 `<br>` | balance 只对短块有效；中文 break 规则需真实浏览器看 |
| T20 | 等宽字体只给真正的数据与代码 | BIREP Smell 1；Anthropic skill | 代码块、表格、日期/句对数（可选） | `--mono: ui-monospace, "SF Mono", SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace`；`font-variant-numeric: tabular-nums`；不用 mono 做装饰性 eyebrow 或 `//` 标签 | 旧设计 `BILINGUAL READER · NOTES` 是大写小标签；新设计不要用 mono 小标签换皮 |
| T21 | 真正的编辑清单：只让真序列带编号 | Anthropic skill；Stripe Press 索引感 | 精读列表的序号、步骤类手记 | 精读按日期排序才编号；词表按字母/族分组；手记的步骤用 `<ol>` 真有序列表；禁止给特性卡片硬加 `01 / 02 / 03` | 编号要与数据同源（如 `enumerate(readers)`），不要手写死 |
| T22 | 内容策展的新容器：「对照句摘」与「词条卡」 | 本站真实内容；Are.na / Maggie Appleton 的策展思路 | 首页、404、About、空状态 | 首页 hero 直接展示一条真实句对（带 reader slug、句子位置）；404 页给一句词表里的 `one_line` + 指向词表；About 做成「作者与本站的 colophon」而非无关小传 | 需要 Python 模板侧从现有数据取真实句子（可能是 `tools/blog/pages.py` 的工作；研究只提需求） |

---

## 5. 「AI 味」可识别特征清单（审计用；40 条：A 组 15 + B 组 11 + C 组 5 + D 组 9）

**总原则**（写进审计说明）：一条 tell 只是「某个默认没有人真正选过」的证据，**不是**「这个页面是 AI 生成」的证据；单条命中不构成否决，组合命中且说不出正向理由才扣分。反过来，有明确理由的借用不算 tell（例如为了表达「未读」状态而故意用虚线，而不是为了「手作感」）。来源：[Capital & Compute](https://capitalandcompute.net/blog/fix-ai-slop-design/)（访问 2026-12-15）、[Tim Schipper](https://tim-schipper.nl/en/blog/ai-slop-ui-tells)（访问 2026-12-15）。

**建议的审计记法**：每条记 `PASS / WATCH / HIT` + 证据（截图位置或 CSS 选择器/代码行）+ 若 HIT 是否有书面理由。优先检查「第二波」B 组，因为旧站正命中那里；同时别把 A 组误认为「已经过时」。

### A. 第一波：通用默认（仍在野）

| # | 可识别特征 | 来源依据 | 审计怎么查 |
|---|---|---|---|
| A1 | 靛蓝→紫→粉的对角渐变背景或渐变文字 | BIREP Smell 4；Schipper；dislop；Systra | 搜 CSS：`linear-gradient`、`from-indigo`/`violet`/`#6366f1`/`#8b5cf6`；截图看标题是否渐变裁切 |
| A2 | 暗底上的紫色极光/光斑、玻璃拟态模糊卡片，且背后没有可透内容 | BIREP；Systra；dislop | 搜 `backdrop-filter`、大半径 `radial-gradient`、`blur(…px)` + 装饰性 `position:absolute` 块 |
| A3 | 等半径圆角 + 同一柔和阴影 + hover 抬升，套在所有卡片/按钮/输入框上 | BIREP Smell 5；Systra；Anthropic skill | grep `border-radius` 唯一值/`box-shadow` 复用；看是否所有容器都是「圆角白卡+阴影」 |
| A4 | 三张或六张等宽 icon 卡片（图标=彩色方块/线性图标） | Systra；BIREP Smell 6；kiln | 截图结构数：等宽 3 列/6 列卡片，每张顶上一个无关图标 |
| A5 | Emoji 当图标或标题前缀（🚀 ✨ 🔥 🛡️） | BIREP Smell 6；Systra；dislop | 搜正文/模板中 emoji；看 nav/按钮/标题是否用 emoji 充当 icon |
| A6 | 胶囊标签墙（≥7 个 `rounded-full` pill 挤在一张卡里），把普通元数据都做成 pill | dislop `ui-pill-soup` | grep `border-radius: 999px`/`rounded-full`；截图数 pill 数量 |
| A7 | 卡片套卡片（3 层 border+radius+padding） | BIREP「card inception」；dislop `ui-box-in-box` | 检查列表项/文章卡片层级；嵌套 `.card > .card > .card` |
| A8 | Inter / JetBrains Mono 当唯一或默认字体；代码相关站尤其常见 | HumanSignal（Inter 47%、IBM Plex Mono 30%）；Schipper；BIREP | grep `font-family`；若用 Inter 需有充分理由（本站本就不能引外部字体，直接用系统栈） |
| A9 | 伪造的 macOS 窗口三点、假终端 chrome、无功能装饰性「//」前缀 | dislop `ui-template-card-grid`；Schipper；BIREP Smell 1 | 看截屏/模板；grep `//` 装饰标签、`::before` 伪造点 |
| A10 | 静态页上的 pulsing green dot、`ACTIVE / VERIFIED / LIVE / SYNCED` 徽章（无真实状态） | BIREP Smell 3；Schipper | 搜状态类名、`animation: pulse`；核对是否真的有动态状态在驱动它 |
| A11 | 死链接/空操作控件：`href="#"`、点了没反应的按钮 | dislop `ui-dead-control` | 点击每个看起来可点的元素；grep `href="#"`、无 `type` 按钮；自动检查器需人工补 |
| A12 | 多余装饰性 eyebrow：大写、字距拉开的 mono 小标签盖在每个标题/卡片上 | BIREP Smell 1；Anthropic skill；Schipper | grep `text-transform: uppercase` + `letter-spacing`；截图看每节标题上方是否都有小标签 |
| A13 | 卡片/引用块/代码块上的彩色左边线或顶边线（accent-colored border-left/top） | Krebs（设计师原话「colored left borders are almost as reliable a sign of AI-generated design as em-dashes for text」；布局类清单含「Colored borders on cards, on the top or left edge」） | grep 卡片/引用/提示块上的 `border-left: Npx solid var(--accent…)` / `border-top` 彩色边；若边线只是装饰就删。**新方向禁止把彩色竖条贴在卡片/代码块左侧**；分隔只用中性的 `--rule` |
| A14 | 永久深色 + 中灰正文勉强过线 + 全大写小标签；或「渐变一切」、大彩色 glow/box-shadow | Krebs（colors 清单：「Perma dark mode with medium-grey body text and all-caps section labels」「Barely passing body-text contrast in dark themes」「Gradient everything」「Large colored glows and colored box-shadows」） | 对深色主题逐个 `(ink/muted, bg)` 对复算；查 `text-shadow`/大半径彩色 `box-shadow`。旧站实算：深色 `--ink-3 #8b8274` 对 `--paper-2 #1c1a15` = 4.59:1（刚好压线）；精读页 `--ink-3 #8c8175` 对 `--paper #fbf8f3` = 3.60:1（小字不合 AA）→ 新主题不能沿用旧灰 |
| A15 | 统计横幅行（stat banner rows）：一排大数字 + 小标签卡 | Krebs（layout quirks「Stat banner rows」）；Anthropic skill（big number default）；旧站首页 `.stats` 四组大数字 → **命中** | 看首屏下方是否一排 hero 式大数字；若保留真实数字，改成账本一行或正文句，不做 stat banner |

### B. 第二波：「品味型 AI」（本站旧设计重点命中区）

| # | 可识别特征 | 来源依据 | 审计怎么查 · 旧站命中 |
|---|---|---|---|
| B1 | 暖奶油/米色纸底 + 铁锈橙/赭红/陶土强调 + 高对比大衬线（三件套同时出现） | New Yorker；Anthropic skill（第二波 clusters）；Generative Labs；kiln；Capital & Compute | 读 tokens（旧站 `--paper:#fbf8f3`、`--accent:#b0512b`、`--serif:Iowan…Songti SC`）→ **旧站命中**。查新 tokens 是否只是把色相平移 |
| B2 | 大标题里只把一个词斜体/变色/加粗来「点睛」 | Anthropic skill 明列；New Yorker「italicized and highlighted in zealous attempts to emphasize」；kiln | 看 H1/H2 的 `<em>/<strong>` 与局部 `color`（旧站「把值得读的文章，<em>读透</em>。」→ **命中**）；新方案若保留单个 `<em>` 需有理由（例如它是术语对照记号） |
| B3 | 全大写 + 宽字距的 eyebrow/label（含「BILINGUAL READER · NOTES」式） | Anthropic skill；BIREP Smell 1；Schipper | grep `text-transform:uppercase`、`letter-spacing`、`<p class="eyebrow">` → **旧站命中**（首页 hero 的 eyebrow、精读页 `.specimen-head` 等） |
| B4 | 等宽字体用于小标签/装饰数据；给非序列内容硬加 `01 / 02 / 03` | Anthropic skill；BIREP Smell 1；kiln | 截图看编号是否对应真实序列；旧站首页 specimen 的 `01`/`02` → **命中**（若那确实是两条样张可争辩，但视觉上属模板习惯） |
| B5 | 每个标题/卡片上方都有不必要的 typographic label | Anthropic skill「Adding unnecessary typographic labels above content」 | 看截图：去掉 label 后信息是否缺失？若否，删 |
| B6 | 大数字 + 小标签 + 渐变点缀的默认 hero 仪表盘；装饰性 stats | Anthropic skill「A big number with a small label, supporting stats, and a gradient accent is the default treatment」 | 旧站首页 28 篇 / 4,869 句 / 27 卡 / 16 篇的大数字统计 → **命中**（数据是真的，但呈现是全站默认款）。改法：把数字降为账本式一行，或作为真实索引的一部分 |
| B7 | broadsheet 报纸头版式排版：极细发丝线、零圆角、密集多栏；配宽字距 caps 子标题或 ticker 式滚动条 | Anthropic skill 第 3、5 条（「a broadsheet-style layout with hairline rules, zero border-radius, and dense newspaper-like columns」；「meta strings joined with middle dots ('A · B · C')」；「a '→' appended to link and button text」）；Generative Labs；kiln「broadsheet hairlines」；Capital & Compute | 看是否靠 ticker/宽字距/发丝线/密集多栏来「显得编辑」。新方案若用 1px 分隔线，只能是列表行的功能性分隔，不做多栏报纸排版、不做装饰性发丝线格子；`→` 不作每个链接的默认后缀。旧站的 `eyebrow`「Bilingual Reader · Notes」（中点连接）也属此簇 |
| B8 | 近黑底 + 单一荧光酸绿/朱红强调（另一种默认） | Anthropic skill；Capital & Compute；Schipper 的亲身经历（#08090b + #3bff9e） | 检查深色主题是否滑到这里；深色调应有独立设计逻辑，不是「把浅色反过来」 |
| B9 | 硬偏移的 neo-brutalist 阴影 + 粗黑描边 + 高饱和色块 | kiln；NN/g Neobrutalism（「designers must carefully balance its distinctive look with usability」） | grep `box-shadow: 4px 4px 0`、`border: 2/3px solid #000`；若新方向想「野」，防它变新模板 |
| B10 | 用 grain/noise/halftone 叠层冒充质感 | kiln 将 grain 列为 second-order tell；NN/g Handmade 警告「假手作会反噬信任」 | grep `feTurbulence`/noise data URI；看纹理是否遮字或纯装饰 |
| B11 | 手绘/手作元素当万能信任贴纸（与内容无关的涂鸦、假手写数字） | NN/g Handmade（authenticity 警告）；kiln | 每个手作元素问：它对应哪条真实内容？拿掉后内容是否受损？ |

### C. 版式与动效

| # | 可识别特征 | 来源依据 | 审计怎么查 |
|---|---|---|---|
| C1 | 每个 section 都 fade-and-slide-up 入场（约 20px / 300ms / 统一 stagger） | Anthropic skill；Brafton；BIREP「unmotivated camera moves」 | grep `@keyframes …translateY(20px)`、`IntersectionObserver` + `data-reveal`/`[data-aos]`；旧站 `data-reveal` + `js-motion` → **命中** |
| C2 | 每张卡 hover 都抬升/投影/放大 | Anthropic skill；Brafton；Systra | 看 CSS `:hover` 是否普遍 `translateY(-4px)` + `box-shadow` 变化 |
| C3 | 视差滚动、持续渐变文字、无限旋转/呼吸装饰、滚动劫持 | BIREP；web.dev；dislop `ui-glow-blob-chrome` | 看 `requestAnimationFrame` 循环、`background-position` 无限动画、`scroll-timeline` 用于装饰 |
| C4 | 动作时长/曲线随手写；没有 reduced-motion 分支 | R36–R40；Anthropic skill | grep 所有 `transition`/`animation`，核对时长 ≤300ms（装饰更短）、easing 语义、是否全部有 `prefers-reduced-motion` 分支 |
| C5 | 居中的大标题 + 两个并排按钮的 hero 默认结构 | Systra；Brafton | 看首屏结构；旧站是左对齐 hero + 右侧卡片，已避开「居中两按钮」但落入 B1/B6 |

### D. 文案与内容

| # | 可识别特征 | 来源依据 | 审计怎么查 |
|---|---|---|---|
| D1 | 「不是 X，而是 Y」「不只是 X，更是 Y」式否定并列过密 | Wikipedia Signs of AI writing；New Yorker | 在可见文案中数「不是…是…」「不是…而是…」「不仅…更…」；超过全文 1–2 处即 WATCH |
| D2 | 三段式排比（形容词×3 / 短语×3） | Wikipedia Signs of AI writing（「LLMs overuse the rule of three」） | 看标题/简介/要点是否总是「有用的、清晰的、而且是你自己的」三连 |
| D3 | 夸大的意义/遗产/趋势用语（pivotal、seamless、transformative、重塑、开启新篇章） | Wikipedia Signs of AI writing「Undue emphasis on significance…」；BIREP Smell 7；Systra | 搜形容词与宏大名词；问「删掉这个形容词，事实是否完整？」 |
| D4 | 模糊归因/空洞权威（「研究表明」「业界普遍认为」而无具体来源） | Wikipedia Signs of AI writing | 看每个数据/断言是否有具体来源链接或文件/命令依据 |
| D5 | em dash 过密（中文里通常是 —— 泛滥） | Wikipedia Signs of AI writing（overuse of em dashes）；New Yorker | 数每屏 em dash/破折号；AI 文案常两段一个 |
| D6 | 编造的精确数字/无法核验的具体性（「100% local」「提升 10 倍」） | BIREP Smell 7；Systra（invented numbers） | 每个数字追溯到数据源/命令输出；旧站统计数字是真的（保持） |
| D7 | 上下文泄漏/元叙述：把实现细节或对 AI 的说明写进用户界面（「阅读器里的真实交互」「Built with X」） | BIREP Smell 2；Schipper（「information nobody asked for」） | 看可见文案里是否有「悬停任一句，另一侧同步高亮 · 阅读器里的真实交互」这类自我解说 → 旧站 specimen-foot **命中**；改成正向的使用提示或直接删 |
| D8 | 全标题大写（Title Case）英文小标题 | Wikipedia Signs of AI writing | 看英文标题/导航是否每词首字母大写；本站英文标题应遵循原文/书名规范，不做装饰性 Title Case |
| D9 | 通用「unlock the power of / 打造属于你的…」营销腔与空洞口号 | Systra；BIREP Smell 7；Brafton | 读首屏 10 秒：它说的是这个站具体放了什么，还是任何站都能用？旧站 tagline「把值得读的文章，读透。」偏后者——新文案应更具体（如直接说明「英文长文逐句对照 + 踩坑手记」） |

**清单来源速查（全部访问于 2026-12-15）**：[BIREP · LLM UI Smells](https://gist.github.com/birep/bb865b2799d3f86d55fde62d7911afbb) · [Anthropic frontend-design](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md) · [The New Yorker](https://www.newyorker.com/culture/infinite-scroll/the-ai-design-aesthetic-thats-taking-over-the-internet) · [Generative Labs](https://www.generativelabs.com/insights/why-ai-design-tools-look-the-same) · [kiln · ai-design-tells](https://github.com/mitcsutt/kiln/blob/main/docs/research/ai-design-tells.md) · [Capital & Compute](https://capitalandcompute.net/blog/fix-ai-slop-design/) · [Tim Schipper](https://tim-schipper.nl/en/blog/ai-slop-ui-tells) · [Systra Tools](https://systra.tools/guides/vibe-coding-without-ai-slop) · [HumanSignal](https://humansignal.com/blog/ai-has-a-house-style-we-measured-it-across-10-labs/) · [Adrian Krebs](https://adriankrebs.ch/blog/design-slop/) · [Brafton](https://www.brafton.co.uk/blog/graphics/weve-seen-this-website-before-ai-design-and-development/) · [dislop guide](https://github.com/dislop-ai/dislop) · [Wikipedia · Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) · [NN/g · Neobrutalism](https://www.nngroup.com/articles/neobrutalism/) · [NN/g · Handmade Designs](https://www.nngroup.com/articles/handmade-designs/) · [web.dev · prefers-reduced-motion](https://web.dev/articles/prefers-reduced-motion) · [BIREP 的 GIGAZINE 报道](https://gigazine.net/gsc_news/en/20261208-llm-ui-smells/) · [AI convergence study](https://ai-design-convergence.vercel.app/)

---

## 6. 视觉方向建议（三个方向 + 对比与推荐）

> 三个方向都满足：零外部请求、系统字体、无 JS 可读、浅/深主题、reduced-motion、打印、380–1440px 适配、子路径部署。下面给出 token 草案；对比度数值按 WCAG 2.x 公式对本表色值实算（保留两位小数，≥4.5 为正常文字 AA 通过；装饰性 rule 不用于文字）。实现前仍需用真实浏览器和 WebAIM 复核最终组合。

### 方向 A（推荐）·「批注本 / MARKED COPY」

**一句话概念**：把站点做成一份被认真批注过的读者工作本——冷静的灰绿工作纸、墨黑文字、荧光笔黄只在「标重点/术语」时出现、改稿蓝只在「链接/批注/可操作」时出现；首页不是广告牌，而是摊开的「最近在读」。

- **为什么是它**：本站的核心动作就是「逐句对照 + 术语标注 + 踩坑记录」；高亮笔/批注笔是唯一同时属于内容与视觉的隐喻，且颜色有**功能语义**（黄=强调/术语，蓝=链接/注释），不是「暖色显高级」。冷底直接切断与旧暖纸连续谱，但不是换个色相的陶土。
- **色彩（浅 / 深）**
  - 浅色：`--bg #ECEFEA`，`--surface #F7F8F4`，`--ink #161B1C`（14.99:1），`--ink-2 #3C4A4C`（7.95），`--muted #536266`（5.47），`--rule #B7C3BC`，`--pen #1C46B8`（6.92，链接/焦点/批注），`--mark #FFE066`（墨字压其上 13.34:1），`--stamp #BD2D24`（5.08，只用于错误/警示/极少印章）。
  - 深色：`--bg #12181A`，`--surface #192124`，`--ink #ECF1EC`（15.67），`--ink-2 #BECBC6`（10.71），`--muted #9AAEA7`（7.67），`--rule #33423F`，`--pen #93B4FF`（8.72），`--mark #F1D44E`（作色块配深墨字；作文字在深底 12.18），`--stamp #FF8A7A`（7.83）。
  - 强调色不承担大标题、大面积背景；`selection` 与高亮用 `--mark` 的 65% 透明版本。
- **字体栈（仅系统）**
  - 展示/大标题（中英混排）：`"Avenir Next Condensed", "DIN Alternate", "Hiragino Sans GB", "PingFang SC", "Heiti SC", "Microsoft YaHei", sans-serif`；中文权重取系统可用的 600/700（Hiragino Sans GB W6 / PingFang Semibold），西文用 Avenir Next Condensed Bold / DIN Alternate Bold；**不做**全大写宽字距标签。
  - 正文（界面与中文长读）：`-apple-system, BlinkMacSystemFont, "SF Pro Text", "Helvetica Neue", "PingFang SC", "Hiragino Sans GB", "Heiti SC", "Microsoft YaHei", sans-serif`；中文 17–18px / `line-height:1.85`；字距 0（中文不套负字距）。
  - 英文原文阅读列：`"Iowan Old Style", "Palatino Linotype", Palatino, "Book Antiqua", Georgia, serif`，19–20px / 1.65–1.72（让英文原文有书页的呼吸；这是功能性分工，不是品牌衬线）。
  - 等宽：`ui-monospace, "SF Mono", SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace`，只给代码、表格、日期/句对计数（`tabular-nums`），不做装饰 eyebrow。
  - 可选手写边注（极少，macOS 下已确认系统存在或可下载）：`"Kaiti SC", "STKaiti", "KaiTi", "Songti SC", serif`——**仅**用于 1–2 处「像作者随手写的」标题旁注，且 Windows 回退到普通衬线；不可承载关键信息。
- **版式**
  - 12 列不对称：桌面左 7 列正文、右 4 列 rail；`--wrap: 1200px`；`--gutter: clamp(20px, 4vw, 48px)`。
  - 首页「工作台」：左上用 Hiragino Sans GB 重字重的大标题（不做单字斜体强调）；紧接一行具体自述（如「28 篇英文长文，逐句对照；16 篇踩坑手记」——文字用真实数据但以普通句呈现，不做大数字 hero）；左侧主体是一张「最近在读」的对照样张（真实句子 + 出处链接，hover/focus 高亮）；右侧 rail 是账本：最新 5 篇精读按日期表格式列出（日期、标题、pairs），下面接词表与手记入口。统计数字放在页脚上方或 About 的 colophon 里，作为真实数据。
  - 列表：无卡片；每行 `border-top:1px solid var(--rule)`，行高 72–96px，hover 时整行出现 `--mark` 低透明度底 + 标题下划线；分类只做纯文本，不做 pill。
  - 文章页：标题左齐，元数据一行（日期 · 分钟 · tags 纯文本）；正文 34em；手记 TOC 放 rail；代码块用 `--surface` 纯色底与等宽字体，不用圆角，**不贴彩色左边线**（A13 是已知 AI 模式）；需要标语言就在代码块上方用普通字号写 `bash`/`python` 纯文本，不做装饰 eyebrow。
  - 精读页：保留双栏，但 EN 与 ZH 之间用 1px rule 分隔而不是卡片；每句左侧给一个小的「句对序号」栏（真实顺序，可保留）；悬停/聚焦高亮用黄色记号笔效果；术语提示为下划虚线 + 静态可点开卡片（无 JS 时降到文末注释列表）；顶栏去掉玻璃模糊/胶囊，改为 1px 底线 + 纸色底。
- **动效**：一个编排时刻——首页样张与精读句对的「高亮笔从左到右扫过」（200ms，ease-out），对侧同步出静态底色；阅读进度用 2px `--mark`（不是渐变），scroll-driven 优先；主题切换 150ms 色值过渡（reduce 即时）；其余无动画。
- **风险 / 自检**
  - 冷底 + 黄蓝三色可能显得像「Notion / 荧光笔笔记模板」；差异化必须靠真实账本数据、精读双栏与边注，而不是再加贴纸。
  - 黄色是浅色，不能用作文字或细图标在浅底上；`--mark` 永远只做底、深墨压上。
  - 蓝黄配色对色觉异常可辨性：形状/位置/下划线必须同时编码（颜色不是唯一信号）。
  - 避免落入 kiln 说的「grain overlay」与 BIREP 的「tactile furniture」——不用噪点，不用装饰性 `01` 编号、不写 mono uppercase 标签。
  - 「零圆角 + 1px 分隔线」也是 Anthropic 点名的 broadsheet 簇（见 B7）：列表行的顶部细线是功能性的（分隔真实条目），但不要做多发丝线分栏、不要密集报纸多栏、不要在链接后统一加 `→`。列表底色可以借助 `--surface`/留白，不必靠整页线框。

### 方向 B ·「制图台 / DRAFTING TABLE」

**一句话概念**：以工程蓝图为封面语言——饱和的制图蓝（brand field）是站点唯一的「大色块」，白色细线与引出线像图纸标注；进入正文页切换为冷静的浅色阅读面。用尺寸线、引出线和真实数字讲清「这篇文章怎么读」。

- **色彩**
  - 品牌蓝带：`--blueprint #123C6E`；其上文字 `#F2F6F8`（10.18:1），次级 `#D7E3EA`（8.47），分隔线 `rgba(242,246,248,.32)`；其上警示/重点 `#FFD166`（7.68）。蓝色带只出现在页头 masthead、标签条与封面色块，不铺满正文阅读区。
  - 浅色阅读面：`--bg #F2F5F4`，`--surface #FFFFFF`，`--ink #0E1A22`（16.09:1），`--ink-2 #334652`（8.95），`--muted #4F6470`（5.65），`--rule #B7C7CE`，`--link #1558B0`（6.27），`--signal #F2B705`（只作底/下划线，墨字压上），`--alert #C9352B`（4.75）。
  - 深色：`--bg #0D1820`，`--surface #12222C`，`--ink #E8F1F5`（15.69），`--ink-2 #B3C7D2`（10.28），`--muted #8FA6B2`（7.07），`--rule #2B3E4A`，`--link #7DB8FF`（8.70），`--signal #F5C842`，`--alert #FF8A7A`（7.85）。
- **字体栈**
  - 展示：`"DIN Alternate", "DIN Condensed", "Avenir Next Condensed", "Arial Narrow", "Hiragino Sans GB", "PingFang SC", "Microsoft YaHei", sans-serif`（本机已确认 DIN Alternate Bold、DIN Condensed Bold、Avenir Next Condensed 存在；中文用 PingFang SC Semibold / Hiragino Sans GB W6）；标题可大写英文短词，但**不做**全大写小 eyebrow。
  - 正文：`-apple-system, BlinkMacSystemFont, "SF Pro Text", "Helvetica Neue", "PingFang SC", "Hiragino Sans GB", "Heiti SC", "Microsoft YaHei", sans-serif`；中文 17px/1.85；英文正文同栈 17–18px。
  - 数据/标注：`ui-monospace, "SF Mono", SFMono-Regular, Menlo, Consolas, monospace`——只用于引线标注里的真实测量值（words / pairs / read_min / 日期）、代码与表格。
- **版式**
  - 首页像一张横向图纸：顶部蓝带包含 wordmark、真实副标题（「双语精读 28 篇 · 4,869 对句子 · 技术手记 16 篇」按真实数据）与导航；下方标题区左上用极大蓝黑色标题，右侧是「图纸标题栏」式的真实信息表（版本日期、最近更新、内容数量），用 1px 白色/深色线分格；中部「尺寸线」标出 4,869 对句子的长度概念图（用真实比例，不造假）；下方是精读与手记的 index sheets。
  - 12 列网格可见但不脏：页面两侧留出 48px margin rail，仅桌面显示小十字定位点与列号（纯 SVG/CSS，`aria-hidden`）；正文区域绝不叠网格。
  - 卡片归零：radius 0–2px，无阴影；模块之间靠 1px 深色/蓝色 rule 与 24–40px 间距。
  - 精读页：蓝带顶栏缩成 40px；双栏之间是一条 1px `--blueprint` 竖线，句对旁用「引出线」小折线指向句对序号；术语提示做成蓝色下划线。
- **动效**：仅一次 500ms SVG 线条绘入（首页尺寸线 / 标题下划线），`stroke-dashoffset` CSS 动画，可无 JS；reduce 时直接显示最终线条；hover 时链接下划线由细变粗 180ms；阅读进度由蓝带向下延展的 2px 线；没有整页淡入、没有视差。
- **风险 / 自检**
  - 「蓝图 = 开发工具」的刻板印象很强，容易变成另一种开发者模板；个性必须来自具体的中英对照排印与真实数据图示，而不是只换一套蓝色。
  - 大面积深蓝在浅色屏上很吃眼；严格限制 blue field 面积（只在页头/封面/页脚），阅读页保持浅底。
  - 蓝+黄+红三色必须有固定语义，不能随手当装饰。
  - 避免伪造「技术感」的仪表、坐标与刻度；所有线、数字必须对应真实内容。
  - 蓝带顶栏 + 白细线分格若处理不当，会撞上 Anthropic 点名的 broadsheet 簇（B7）与「tinted near-black」等模板 chrome。区分点：大色块是品牌 field、不是发丝线；正文区保持留白；不堆中线点 `A · B · C`、不统一加 `→`。

### 方向 C ·「索引卡 / RISO INDEX」

**一句话概念**：把站点做成一盒作者亲手维护的活页索引卡与双色孔版印刷（Riso）实验：冷白卡纸、墨黑正文、珊瑚粉与靛蓝两色套印（仅作色块/底纹/下划线，正文仍墨黑），大号中文标题像卡片上的铅字，手绘箭头/贴纸只出现在真实索引处。

- **色彩**
  - 浅色：`--bg #F1F1EC`，`--card #FCFCF8`，`--ink #15171C`（15.82:1 on bg / 17.43 on card），`--ink-2 #3B3F4A`（9.29），`--muted #565B68`（5.99），`--rule #C2C6CE`，`--riso-blue #2438D8`（7.04，链接/主强调），`--riso-pink #FF5C93`（仅作色块/标签底，墨字压上 6.15:1；不作浅底文字），`--mark #FFD84A`（配深墨字 12.96；在浅底上对比低，不能当文字），`--alert #C92520`（4.92）。
  - 深色：`--bg #13141A`，`--card #1B1D25`，`--ink #F0F1F3`（16.26），`--ink-2 #C3C7D0`（10.85），`--muted #9AA1AE`（7.07），`--rule #333846`，`--riso-blue #9DB0FF`（8.83），`--riso-pink #FF8FB3`（8.60，深色下可作文字），`--mark #FFD84A`（8.60）。
- **字体栈**
  - 展示中文：`"Songti SC", "STSong", "Hiragino Mincho ProN", "Noto Serif CJK SC", serif` 用最重的 Black（宋体黑字重在大字号下有印刷海报的筋骨）——**只用于词条大词、首页大标题**；正文不用衬线，避免回到旧方向。英文展示：`"Rockwell", "Superclarendon", Georgia, serif` 或 `"Avenir Next Condensed", "DIN Alternate"` 较重字重（二选一，按浏览器实测字重挑）。
  - 正文：`-apple-system, BlinkMacSystemFont, "SF Pro Text", "PingFang SC", "Hiragino Sans GB", "Heiti SC", "Microsoft YaHei", sans-serif`，中文 16.5–17px / 1.85；英文原文列用 `"Iowan Old Style", Palatino, Georgia, serif` 19px。
  - 等宽/日期/编号：`ui-monospace, "SF Mono", SFMono-Regular, Menlo, Consolas, monospace`；仅用于真实日期、句对编号、代码。
- **版式**
  - 模块 = 索引卡：卡片仍有 1px 墨线边框 + 2px 圆角或无圆角，但**不用柔和阴影、不用悬浮抬升**；卡片像被钉在板上的纸签，错位 0–1° 旋转（仅 hover 复位，reduce 时静止）。每个卡片角上有「切口」或标签页（用 CSS clip-path/伪元素），标签页写真实类别（family / category），这是可读的分类系统而不是装饰 pill。
  - 首页：上左是巨大宋体重黑标题（站点名或栏目名），右侧/下方是错落的卡片墙：一张「最新精读」大卡（真实封面裁成色块或直接留白排版）、一张「词条卡」展示一个词（如 coyote time：已走出平台边缘，仍允许起跳的那几帧）、一张「最近手记」列表卡。卡片按真类别分区，不用 3 张等宽 icon 卡。
  - 词表是这套方向的灵魂：每一族 = 一组 tabbed index cards；词条大词用宋体重黑 + 斜体英文；它的 one-line 作为卡片摘要；展开详情像翻卡。
  - 手记卡片的分类靠**真实的标签页（tab）**表达：tab 底块可用 `--riso-pink` 或 `--riso-blue`（墨字压上），而不是在卡片左侧/顶部贴一条彩色边线——Krebs 的 Show HN 清单把「colored left/top borders on cards」列为 AI 设计模式（A13）。sticker 不做圆角恶搞。
- **动效**：hover/focus 时卡片「标签页」展开（clip-path 或 height，180ms）；链接下划线像印刷套印错位 1px 的动画（transform translate 120ms）；一次加载的主标题下划块从 0→100% 展开（250ms）；reduce 时全部即时显示；无滚动淡入。
- **风险 / 自检**
  - 手工拼贴/孔版很容易滑向「neo-brutalist 贴纸风」——控制：不加粗黑描边、不加硬阴影、不堆 sticker、不做满屏旋转；粉色只做色块不碰正文。
  - 宋体重黑标题需真机确认字重渲染（Songti SC Black 在部分字号下发糊）；只用于 ≥36px 展示。
  - 手绘元素是高风险区：仅限 2–3 处索引箭头，不做满屏涂鸦；Kaiti 手写体不在主字体栈，避免跨平台不可用。
  - 这是三个方向里视觉手艺最重的，如果实现时间／验收条件有限，作为最后的备选；优先做 A，或做 B（制图台）。

### 方向对比与推荐

| 维度 | A 批注本 | B 制图台 | C 索引卡 |
|---|---|---|---|
| 与本站内容的贴合 | ★★★（对照/标注即产品） | ★★☆（系统/AI 工程主题） | ★★★（词表/索引/卡片） |
| 与旧设计断裂程度 | ★★★ | ★★★ | ★★★ |
| 长读舒适度 | ★★★（正文素净） | ★★☆（蓝带可限制在页头） | ★★☆（卡片多时易碎） |
| 记忆点（作者个性） | 高亮笔 + 蓝批注 + 账本 rail | 蓝色图纸 + 尺寸线 | 宋体重黑 + Riso 粉蓝 |
| 实现成本 / 风险 | 低–中（CSS 为主） | 中（SVG 图表/网格细节） | 中–高（排版工艺） |
| 360px 适配难度 | 低 | 中（rail 要折叠） | 高（卡片错位需收束） |
| 主要滑落风险 | Notion/荧光笔模板感 | 开发者工具蓝模板感 | neo-brutalism/贴纸感 |

**推荐**：以 **方向 A「批注本」** 为主线（最贴合「对照 + 标注 + 踩坑记录」，阅读体验最好、实现风险最低）；把方向 B 的「真实数据 rail / 索引账本」作为 A 的信息架构补充；方向 C 的封面与词表卡片语言可在预算允许时局部借用（例如词表页）。无论选哪一个，严禁把两个方向的主要特征混搭成新的「大杂烩」；先选定一个概念，再让 token、模板、动效、文案全部向它对齐。

*脚注：§6 中所有对比度数值都以 WCAG 2.x 相对亮度公式计算——把 sRGB 通道线性化后取 `L = 0.2126R + 0.7152G + 0.0722B`，比值 `(L_亮 + 0.05) / (L_暗 + 0.05)`；用于判断文字/控件与指定背景色组合。装饰性分隔线（rule）与只作底色的高亮色不按文字门槛要求；最终实现仍以真实浏览器渲染出的实际颜色复算。*

---

## 7. 系统字体栈与排印参数（可直接抄）

### 7.1 本机已确认存在的系统字体文件（macOS，2026-12-15 于工作机查验）

`ls /System/Library/Fonts /System/Library/Fonts/Supplemental /Library/Fonts` 可见：`Hiragino Sans GB.ttc`、`STHeiti Light/Medium.ttc`、`Songti.ttc`、`Avenir Next.ttc`、`Avenir Next Condensed.ttc`、`HelveticaNeue.ttc`、`Menlo.ttc`、`Monaco.ttf`、`SFNS.ttf`、`SFNSMono.ttf`、`NewYork.ttf`、`Iowan Old Style.ttc`、`Palatino.ttc`、`Georgia.ttf`、`Charter.ttc`、`Rockwell.ttc`、`SuperClarendon.ttc`、`Optima.ttc`、`Didot.ttc`、`DIN Alternate Bold.ttf`、`DIN Condensed Bold.ttf`、`Futura.ttc`、`GillSans.ttc`、`Bodoni 72.ttc`。另外在 `/System/Library/AssetsV2/…` 下找到 `PingFang.ttc`、`Kaiti.ttc`（Apple 资产，可能需下载；W3C clreq 映射文档也把 PingFang SC 标为 Downloadable、把 Heiti SC 标为 System font，见 R22）。**结论：中文栈要把 `Hiragino Sans GB` / `Heiti SC` / `Songti SC` 放在 `PingFang SC` 前或同时写出，不能只写 PingFang SC；Kaiti 只能当可选装饰。**

### 7.2 建议的 role → font-family 栈（均仅系统字体，无需 @font-face）

```css
:root {
  /* 西文 + 中文都在同一栈里：按实际字形回退，不引入 webfont */
  --font-display: "Avenir Next Condensed", "DIN Alternate", "DIN Condensed",
                  "Hiragino Sans GB", "PingFang SC", "Heiti SC",
                  "Microsoft YaHei", "Noto Sans CJK SC", sans-serif;
  --font-sans: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Helvetica Neue",
               "PingFang SC", "Hiragino Sans GB", "Heiti SC",
               "Microsoft YaHei", "Noto Sans CJK SC", sans-serif;
  --font-serif-en: "Iowan Old Style", "Palatino Linotype", Palatino, "Book Antiqua",
                   Georgia, "Songti SC", "STSong", "Noto Serif CJK SC", serif;
  --font-display-zh: "Songti SC", "STSong", "Hiragino Mincho ProN",
                     "Noto Serif CJK SC", serif;            /* 方向 C 用，字重取 Black */
  --font-hand: "Kaiti SC", "STKaiti", "KaiTi", "Songti SC", serif; /* 仅可选手写边注 */
  --font-mono: ui-monospace, "SF Mono", SFMono-Regular, Menlo, Consolas,
               "Liberation Mono", "Courier New", monospace;
}
```

- 注意 `-apple-system`/`SF Pro Text` 在 macOS Chrome/Safari 提供西文 SF；中文回落到 `PingFang SC`（若已装）再到 `Hiragino Sans GB` / `Heiti SC`。Windows 回落到 `Microsoft YaHei`，Linux 到 `Noto Sans CJK SC`，最后 generic。没有装 `Noto` 时 generic 可能落到不理想的字体，但不会加载网络资源。
- 标题中大字号中文：`line-height: 1.25–1.35`；正文中文 `1.75–1.85`；英文正文 `1.6–1.72`。中文标题 `letter-spacing: 0`（不要给中文加负字距）；西文全大写标签才需要 tracking，而本方案建议尽量不用全大写标签。
- 正文中英混排：`text-rendering: optimizeLegibility; font-kerning: normal;` 可选；`font-synthesis: none` 可防伪粗体（但要注意中文粗体若只有 600 可用，需真机确认，不要写 `bold` 到没有粗体的字体上）。
- 等宽数据：`font-variant-numeric: tabular-nums;`。
- 参考文件：Modern Font Stacks（R18）、CLReq system font mappings（R22）、typo.css（R24）。

### 7.3 关键排印数值（建议写进 tokens 注释）

| 用途 | 中文 | 英文 |
|---|---|---|
| 精读英文原文 | — | 19–20px / 1.65–1.72 / 列宽 58–66ch |
| 精读中文译文 | 16.5–17.5px / 1.85–1.95 / 列宽约 28–34 字 | — |
| 手记/词条正文 | 17px / 1.85 / `max-width: 34em` | `max-width: 65ch`（西文为主时） |
| 标题 H1 | 32–44px（移动端 28–34px）/ line-height 1.25–1.35，字距 0 | 展示字体 line-height 1.0–1.1，仅西文标题可紧 |
| 小型元数据 | 12.5–13px，对比 ≥4.5:1 | 同左；不使用大写宽字距 mono eyebrow |
| 触摸目标 | ≥44px 高宽（关键控件）；至少 ≥24px（WCAG 2.5.8） | 同左 |

---

## 8. 访问受限与未采信的站点（诚实记录）

以下站点在本次网络环境下未能取得可引用正文（通过本机代理 `127.0.0.1:7897`、curl/浏览器 UA 均试过；2026-12-15）：

- [Land-book](https://land-book.com/)：Cloudflare 403（「Just a moment...」）。
- [Siteinspire](https://www.siteinspire.com/)：429 Vercel Security Checkpoint。
- [Dribbble · Popular Web Design](https://dribbble.com/shots/popular/web-design)：HTTP 202，无可读正文。
- [Codrops](https://tympanus.net/codrops/)：403。
- [Minimal Gallery](https://www.minimal.gallery/)：之前一次超时，重试成功（已列入 R04），此处仅记录首次失败。
- [PyPI · ai-design-tells](https://pypi.org/project/ai-design-tells/) 与 [PyPI · sameness](https://pypi.org/project/sameness/)：返回 JS challenge，仅搜索索引可见摘要（27 个 tells、Show HN 语料观察），**未计入资源目录、未用作结论依据**。
- [Hover States](https://www.hoverstates.com/)：本机取得的是停放/「Launching Soon」占位页（可能域名变迁或被劫持），**没有**引用其原站内容；仅通过 Abduzeedo 的报道（R47）间接知道其报道过 Soft Labor。
- [DesignRush · Celine Ka Wing Lau Website Design](https://www.designrush.com/best-designs/websites/celine-ka-wing-lau-website-design)：Cloudflare 403；其「手绘涂鸦导航」的搜索摘要未用作结论依据。
- [The New Yorker](https://www.newyorker.com/culture/infinite-scroll/the-ai-design-aesthetic-thats-taking-over-the-internet)：正文可读取（用于 §0.3）；部分段落可能受付费墙影响，引用均来自已取回文本。
- web_fetch 工具在本环境对多数站超时（DNS/连接），本档案全部使用 `curl`（经本机代理）或 web_search 取回后本地解析；原始 HTML 存于 `/tmp/dr/pages/`（临时目录，不随仓交付）。

---

## 9. 给后续实现 / 三位审计员的直接建议

1. **先定方向，再动 token**：要求实现方在改 CSS 前写一页「方向说明 + 每个 token 的理由」；用 §3 的 P2/P11/P12 逐条对。
2. **审计清单用法**：把 §5 的 A/B/C/D 表复制到审计报告，逐条记 PASS/WATCH/HIT + 截图坐标或 CSS 选择器。旧站的命中项已标注（B1/B2/B3/B4/B6/B7/C1/D7，以及 A14 的压线对比、A15 的统计横幅），改版后应全部消失或给出书面理由。重点检查第二波 B 组、A13（彩色边线）、A14（深色对比压线）与 C1/C2。
3. **三位审计员的分工建议**（不改任务边界，只提建议）：① 视觉/截图审计——B 组、A 组、C 组；② 代码/CSS 审计——token、font-family、渐变/圆角/阴影/玻璃、`prefers-reduced-motion`、无 JS 可读、打印样式；③ 内容/文案审计——D 组 + 系统字体栈是否只用系统字体 + 中文节奏（空格、标点、行宽）。
4. **验收时要真正跑的**：390px / 768px / 1440px 三档截图；浅/深主题各一遍；`prefers-reduced-motion: reduce` 模拟下检查所有 hover/focus 状态仍有静态反馈；关 JS 看精读、手记、词表、404；打印预览一篇精读与一篇手记；对比度脚本对每个实际使用的 `(foreground, background)` 对算分；`curl`/网络面板确认零外部请求（GoatCounter 只在显式开启时出现）。
5. **未决问题**（建议 lead 或艺术指导拍板）：
   - 选 A、B 还是 C（本档案推荐 A，B 作为信息架构补充，C 作为局部语言）？
   - 方向 A 中英文原文列是否保留 Iowan Old Style 衬线？保留是出于「原文像书、译文是工作文本」的分工——若担心被误读为旧设计残余，可改为英文也用系统 sans（但阅读舒适度略降）。
   - 首页是否保留「最新精读样张」这一动态数据块（需模板/构建侧从 `readers.json` 或 reader 页抽取一句真实句对）；若改版范围只到静态模板，则退化为「手写一条真实引文」（需要 lead 决定）。
   - 方向 C 的高工艺量是否在本次预算内；若否则只借词表页卡片。
6. **不要做的事**：不要引入任何外部字体/CDN/图库；不要 `@import` 或 `@font-face` 远程地址；不要为了「手作」加入全屏 grain、旋转贴纸或假时间戳；不要把 `data-reveal` 保留成默认；不要把「01/02/03」留作装饰；不要改 URL 结构。

---

*版本 v1.1（含自检修订），2026-12-15；与 [source-access-log.md](./source-access-log.md) 同目录存放。本文件只覆盖 `.agents/redesign/research/`，未改动仓库其它文件，未 commit/push。*
