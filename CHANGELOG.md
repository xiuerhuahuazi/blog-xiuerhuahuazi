# Changelog

本项目遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)。

## [Unreleased]

### Added

- 双语精读：新增《怎样把更大的活交给 Claude Code》（Addy Osmani，X Article，2026-12-26）：12 条建议的 230 句对照、18 张术语卡、26 张配图解读、10 条译注、25 个外链的三层地图与 1 处原文笔误备案；分类「工具与技能」。单文件 2.52 MB，`cloud/` 媒体 27 个文件 1.70 MB；书架 47 篇 / 7,929 句对。`reader_chapters.json` 登记 14 章清单，`src/content/changelog.json` 补读者更新记录。

- 新增构建时 KaTeX 数学公式排版（HTML + MathML，本地字体）；添加统一站内/站外导航门禁和独立读者更新日志页。

- 新增两篇技术手记：DeepInfer 源码与论文架构研读、个人自建推理的硬件/软件/缓存/成本选型与验证方法；以固定源码和来源区分生产披露、理论计算与实测，配四张原创示意图。

### Changed

- 修复行内 KaTeX 短公式因下标、斜体超出度量边界而出现的水平滚动条；保留窄屏长公式横向滚动。

- 统一全站搜索和词表的搜索框、筛选选中态与焦点样式。全站搜索直接显示四个内容类型；窄屏词表用站内折叠主题控件，保留紧凑的默认浏览；精读工具栏在 320px 保留三个模式、字号和目录，并让键盘焦点不被分段边框裁掉。

- 全站搜索兼容常见横线和无需输入的中英间空格；有章节锚点的导览在章末给出下一步，保留文末推荐；精读单语/双语按钮对辅助技术暴露当前选中状态。

- 区分原文发表与本站更新：书架明确标注原文日期，首页列本站实质更新；sitemap 仅在有记录时输出实际修改日期。

- **精读发布、渲染与词表索引**：PR 和 main 检查独立章节清单、双语块与引用；同步预检可发现目标残留文件。精读的统计、外壳、SEO 和读后笔记改用 Python/Node 的版本化接口。词表保留每页 8 条的静态浏览，共享搜索索引按需请求，不再随每页重复发送全量词条。

- **全站精读架构升级：数据化 + 共享渲染（2026-12-18）**：删掉 `src/readers/` 的 46 份独立成品 HTML（8.88 MB，其中约 3.0 MB 是逐页重复的 CSS/JS）与手写 `readers.json`；精读数据改存 `src/content/readers/<slug>/{data,media}`，`tools/sync_readers.py` 从 bilingual-readers 同步。`tools/reader-build/` vendor 一份共享渲染器（模板/style/app，只用 Node 内置模块；`build.py` 对 46 篇各渲染一次），`reader_shell.inject` 接外壳，`readers_render.externalize_shell` 把 mast/nav/a11y/events 换成共享外链，写 `dist/assets/reader/`。46 篇 index 合计 8.88 → 6.23 MB（−30%），check 163 页 / 5,709 引用。删 `import_readers.py`、`patch_reader_meta.py`、`patch_finding_unknowns_alt.py`；description 移到 `src/content/reader_descriptions.json`，`alt_label` 进 `figures.json`；`build_catalog()` 在渲染后算 pairs/words/chars。CI 加 setup-node 22；新增 `tests/test_readers_render.py`（36 条单测）。
- **18 篇 Anthropic 精读补全文（2026-12-18）**：把 12-18 先加入的 18 篇 `deep-guide` 短读（主文章《Rethinking Claude Code best practices》+ X 推文列的 20 篇 Anthropic 文章里缺的 17 篇）换成含完整原文的逐句双语精读：2,830 句对、56,720 英文词、341 术语、85 图。逐篇在 `bilingual-readers/<slug>/` 用 `bilingual-annotated-reader` v2.3.3 重建（按原始 HTML 对账，补回 defuddle 吞的表/标题/视频等），`cloud/` 经 `import_readers.py --force` 导入；`readers_curated.json` 删 18 个 `format: deep-guide`。18 篇全部 `gate --shots` 自动验证通过、独立审校「严重」0、人工确认 ✅。书架 46 篇 / 7,699 句对 / 858 术语 / 232 图。`tools/oneoff/patch_reader_meta.py` 的 DESCRIPTIONS 扩到 46 条（18 条新 description）并已 `--apply`；`patch_finding_unknowns_alt.py --apply` 一并重跑。
- **精读 skill 2.3.3 的 3 个修复（2026-12-18 回灌）**：`shots.mjs` 探针补 `--window-size=${W},${H}`（原先 800 量偏移、1500 截图，长文分区截图错位）；`smoke.mjs` 的「无模板残留」先 clone `main` 并移除 `pre,code` 再查 `{{`（原文代码里的 `{{WHOLE_DOCUMENT}}` 不再误报）；`templates/style.css` 单语模式补 `.h3-zh` / `.h3-en` 的隐藏（18 篇 `src/style.css` 同步补两行并重建）。
- **书架导语与精读页防溢出**：`src/templates/readers.html` 导语改为「46 篇精读，共 7,699 组英中逐句对照…」，删掉已不存在的「逐节导读」措辞；`src/templates/readers-shell/mast.css` 给长 URL 链接卡与句对 span 加 `overflow-wrap:anywhere`，修掉 contextual-retrieval 与 building-c-compiler 在 390px 的 2 处横向溢出（无头 Chrome 逐篇 46/46 复测为 0）。

### Added

- 精读补英文标题和表格的朗读语言标记；章节可打开预填的 GitHub 反馈草稿，文章末尾有无脚本回退；阅读位置仅在本机浏览器保存，不覆盖分享链接。已有访问统计增加路线打开与同标签继续事件，仅发送路线 ID；搜索页禁用统计及 Referer。

- 读者导览：首页和书架新增 3 条问题式选读路线；精读页支持章链接复制，并在策展覆盖处推荐下一篇。「搜索全站」按标题、导读和关键词查找精读、手记与词表，原目录无 JS 可读。

- 新增内容板块「外链」：`src/content/links.json`（首条 `poteto-fyi`）驱动 `/links/`，整张卡外链新窗口打开，显示标题、域名、一句推荐与标签，无 JS 可读；`tools/blog/links.py` 校验必填字段、http(s) 绝对地址、slug 唯一、tags 与 added 格式，文件缺失即失败，按 added 倒序。导航在「词表」后加「外链」，sitemap 加 `links/`；词表页脚补一句整理版在 poteto.fyi；新增 `tests/test_links.py`（6 条）。

- 精读《好写作，用不用智能体都一样》：Addy Osmani 2026-12-08 的 X 长文，170 句对照、7 张术语卡、6 条延伸阅读、3 条译注，分节「有用 / 清晰 / 属于你的 / 成篇 / 落到纸面上」；书架新增分类「写作与表达」。

- 词表「能要什么」加复制按钮：按钮默认 `hidden`，仅当 `navigator.clipboard.writeText` 可用时显示，点击后短暂变「已复制」；不支持或无 JS 时按钮不出现，文字照常可选中复制。

- 首两篇读后笔记：`claude-code-review`（验证前移、三轮封顶、两个分类器没给误判率）与 `super-agent-design`（中性提示词下零委派、23.2M vs 6.1M token、实验的样本量与缩放边界）。

- 读后笔记机制：`src/content/reader_notes.json`（先留空 `{"notes": {}}`）在 build 时向 `dist/readers/<slug>/index.html` 的 `</main>` 前注入「读懂 / 深挖 / 怎么用 / 还没想明白」四组笔记，并在 `</head>` 前注入 `note.css`；不改 `src/readers/`，改笔记只需重跑 build、不必重新导入精读。笔记可选（文件缺失不报错），未知 slug、结构错误、四组全空或 `updated` 非 `YYYY-MM-DD` 会终止并指出 slug；书架行对有笔记的篇目加「读后笔记」标记。新增 `tests/test_reader_notes.py`。

- 词表补齐出处：24/27 个词给出经过核对的来源页（RFC/NIST/ACM/NN/g 官方文档等），`orthogonality` / `load-bearing` / `directionally-bad` 三个词核不到合适页面，宁缺不写；索引页注明这条口径。`load-bearing` 补一条精读反查（harness-reader）。

- 词表扩充到 5 个族 / 27 个词：新增 15 个词与 2 个族（`storage` 存储与缓存、`judgment` 工程判断，原 `logic` 逻辑改为工程判断口径）；带 `readers` 的词条在详情页反查精读（`load_terms()` 校验 slug 在 `readers.json` 里，块标题「在读过的文章里」，无 `readers` 不渲染），索引页加按族筛选（`aria-pressed` 同步；无 JS 时筛选条隐藏、各族照常全部显示）。

- 新增内容类型「词表」：`src/content/terms.json`（4 个族、12 个词）驱动 `/terms/` 索引与 `/terms/<slug>/` 详情页；每行给出英文词、中文小字、一句话与族标签，详情页含「能要什么」、Markdown 释义、出处与同族/相关链接。首页在技术手记后加词表条（前 4 行 + 全部链接），导航、sitemap、about 文案同步；`load_terms()` 校验必填字段、族归属与 related 悬空，失败时指出 slug 与字段。

- 访问统计的事件补齐：阅读模式切换（`reader/mode-en|zh|both`，同一模式不重复记）、术语卡（`reader/term`）、译注（`reader/note`）、大图（`reader/figure`）、主题切换（`theme/dark|light`）；后四类每页最多各一条，键盘聚焦术语同样计数。

- 访问统计（默认关闭）：`src/site.json` 新增 `analytics`（provider / code），base.html 的 head 与精读页共用同一段 GoatCounter 脚本（`analytics_head()` 生成，guard `id="site-analytics"`）；新增 `assets/track.js`（站内页引用、精读页内联，同一份源码）记外链点击与阅读深度（25/50/75/100）事件，统计脚本设 `no_events` 避免与手写事件重复计数。页脚、about 文案、AGENTS.md / README / ARCHITECTURE 的「零外部请求」改为按配置描述；新增 `tests/test_analytics.py`。

- 首页「本期精读」换为《你的野心，才是智能体的瓶颈》（2026-12-02）；原常驻智能体那篇回到下方列表。

- 文档：`docs/ARCHITECTURE.md` 补「首页本期精读」的编辑判据（四条标准、「本期」= 这一轮、不按最新或阅读量自动选），README 的「本期推荐」统一为「本期精读」。

- 双语精读：新增《你的野心，才是智能体的瓶颈》（Addy Osmani，X Article，2026-12-02），264 句对 / 15 术语 / 18 图 / 6 译注 / 2 处原文笔误备案；分类「智能体协作」。总数 27 篇。

- 提示词弹框补三处交互：点图片进入普通看图器（看图器层级高于弹框，关闭后回到弹框并同步当前序号）；看图器内支持 ←/→ 切换（从页面或无提示词图进入时同样生效）；图片区域滚轮（380ms 节流）与同款圆形箭头切换图片 + 提示词；箭头只在指针进入图片左右各 16% 时以 75% 透明度出现，位置贴合图片边缘；组内仅一张图时不显示箭头与圆点。

- 无提示词的图片（参考图、无独立工作流的过程图）不再弹提示词框：点击进入普通看图器（原图 + 说明，组内可左右切换、Esc / 遮罩关闭）；有提示词的图仍走原弹框。六篇本轮手记正文统一为第一人称叙述，移除对话式的「你 / 用户」指代。

- 检查器回归测试 `tests/test_sitecheck.py`（9 条正向/负向样例），CI 在 build/check 后执行 `python3 -m unittest discover -s tests -v`。
- 维护者文档 `docs/ARCHITECTURE.md`：目录职责、数据流、检查器覆盖、部署与项目级信息归属。
- 双语精读：新增三篇，共 13 篇、2,841 句对、313 张术语卡。
  - 第十一篇《The Art of Loop Engineering》（LangChain Blog，2026-06-16），69 句对 / 15 术语 / 8 图。
  - 第十二篇《构建常驻智能体：五个原语，让智能体自己醒来》（Anthropic，2026-11-13），135 句对 / 13 术语 / 7 图。
  - 第十三篇《循环与图：别再盯着每一步，只批最后一步》（Hanako，X Article，2026-08-23），129 句对 / 14 术语 / 4 图。
- 技术手记：新增三篇——《Harness Engineering 的终结：一场还没打完的仗》《100 个设计网站，我先挑了 27 个能马上用的》《12 个让 Claude 做动效的仓库：清单、实测 star 与选型》。
- 技术手记页新增两块：左栏目录下的**相关文章**星座小球（悬停弹出标签 / 日期 / 标题，点击直达；显式 `related` 不足三篇时按标签重合度、日期补齐）与文末**文章相关文档**（点标题弹框预览全文、右上角一键复制；行内「下载」按钮直接取原文件，体积构建时自动计算）。手记 JSON 支持可选字段 `related` / `files`。
- 技术手记：新增六篇（2026-11-25）——《Krea 2 提示词：先定介质，再写九段》《Krea 2 双采：一采定构图，二采加质感》《同一角色跨图不一致：漏的不是模型，是清单》《手画错的时候：四个根因、一条掩码重绘链、三条改构图的路》《雷雳桥对端的本地推理：无 sudo 装 Ollama 与 Qwen3-8B》《Open WebUI 接本地模型：生图、TTS 和 24GB 的三道闸》；正文资源均带外链，IP 与主机名已脱敏。
- `src/static/img/krea2/` 新增 30 张配图（成品、100% 裁切、参考图、失败版本与过程图）；`src/static/files/krea2/`、`files/local-llm/` 新增 15 份可下载文档（参数速查、API JSON、提示词原文、运行日志、脱敏速查卡）。
- 技术手记页新增**图片与提示词内嵌**：正文用 `{{fig:id}}` 插单图卡、`{{deck:group}}` 插叠卡轮播（中间大卡、左右侧卡按原图比例缩略露边、三角箭头切换；宽幅图走宽度约束、方形与纵向图居中限宽 540px）。点卡片弹出提示词弹框（左图 + 右下角切换圆点，右侧出图参数 + 完整提示词 + 一键复制，支持 Esc 与 ←/→；参考图等无提示词的条目自动隐藏复制按钮并给出说明）。手记 JSON 新增可选字段 `gallery`（`id` / `items[{id,img,caption,meta,prompt,ar}]`），未命中的占位符构建时报错。
- 提示词与出图参数取自原始 PNG 的 ComfyUI `tEXt` 工作流（Krea 2 turbo int8、步数 / cfg / sampler / scheduler / denoise / seed、EmptyLatent 尺寸、LoRA 名称与强度），四篇 Krea 手记共 30 张图，除 3 张参考图外均可复制完整提示词。

- 技术手记：新增《Modern Web Guidance 接进 DSH：三个不吭声的坑》，记录本地接入方式、遥测默认开启、catalog 500 字符截断与 YAML 静默失败，以及触发边界。
- 首页「本期精读」改为常驻智能体那一篇。
- 双语精读：新增第十四篇《用 Grok Bot 自动化任何事》（X Article，lauren @poteto，2026-11-18），119 句对 / 13 术语 / 3 图 / 4 译注 / 5 处原文笔误备案；分类「自动化」。
- 双语精读：新增第十五篇《Fable 实战指南：找出你的未知》（X Article，Thariq @trq212，2026-07-04），128 句对 / 21 术语 / 5 图 / 2 译注 / 2 处原文笔误备案；分类「智能体协作」。总览 15 篇。
- 双语精读：新增第十六篇《智能体记忆的组成：Claude 怎样用「做梦」整理记忆》（Anthropic，2026-11-06），207 句对 / 23 术语 / 15 图 / 12 译注 / 21 条外链；分类「上下文工程」。
- 双语精读：新增两篇（Anthropic Research，2026-11-13 / 2026-04-08）：
  - 《把安全评测建扎实：一份给评测设计者的检查清单》201 句对 / 16 术语 / 7 图 / 7 译注；分类「安全」。
  - 《扩展托管智能体：把「大脑」和「双手」拆开》103 句对 / 14 术语 / 4 图 / 7 译注；分类「智能体架构」。
- 书架总览 23 篇（含 merge 时补入的三篇 Claude Code 精读与本轮两篇）。
- 技术手记：新增《给 AI 建记忆系统：从「记下来」到「能被对质」》，写记忆系统的初次建立（10-25 分层/三问/预算）与两次升级（11-16 检索与评测、11-20「对质」），含 44 条金标的基线与向量方案否决的实测数字；三张数据表直接写进帖子 HTML 片段（`new_post.py` 的 Markdown 子集不支持表格）。另配四张内联 SVG 图（记忆系统架构；评测前后、依据覆盖率、287 轮里的 11 次调用），取色走 CSS 变量，明暗主题自动跟随，窄屏在卡片内横向滚动；架构图插在「它长什么样」里作图 1，原三图顺延为 2/3/4。

### Changed

- **R4/R5 反馈修复（2026-12-15）**：首页与关于页删除「—— 作者画在头像里的那句话」（`.hand-src` / `.about-hand-src`）；**重写关于页文案**——先审计「关于页应该如何写」（NN/g 研究 + 5 个个人站样本，见 `.agents/redesign/about/ABOUT-AUDIT.md`），把旧「四样东西」清单/底本免责段/事实规格表改成第一人称 5 短段（358 汉字、0 破折号、0「一是」、0「不是…而是」），保留精读与底本例外、手记与真实机器、词表/外链、夜读手账来历、GitHub issue 联系；删除 `about.facts`（含 `pages.py` 传参、`about.html`、`fact.html`、CSS）、页头重复 kicker 与 `about-card-handle`；头像侧栏取景放大 ~1.25×；新增 **Bilibili 小电视线条 logo** 入口 `https://space.bilibili.com/6194573`（内联 SVG、`aria-label`、新窗口、40px 可点区，不撑版面）。
- **R3 反馈修复（2026-12-15）**：首页删除「作者手绘 · 本站头像」图注（只留手写题句）；按秀儿「动效不见了」恢复并扩成「夜读手账」动效体系——首屏纯 CSS 入场（标题遮罩上浮、月黄马克笔扫过「读透」、账本错峰、月窗呼吸）、内页页头入场、`js-motion` + `[data-reveal]` 滚动渐入（19 个首页 reveal + 全站列表/词卡/分区，`--i` stagger）、跨页 View Transition 淡入淡出；无 JS / reduced-motion / print 全部直接可见；`site.js` 727 行，verify 163/163。
- **全站视觉改版「夜读手账 / Moonlit Journal」**（2026-12-15）：色板取自作者手绘夜景头像（墨蓝 `#20222e`、月黄 `#ece576`、月白 `#edeef4`）；默认夜主题、昼主题为完整第二套；首页重排为「两行大标题 + 四格账本 + 月窗头像 + 本期灯下（左导览 / 右两则真实句对 `home_specimen`）+ 编号书架 + 手记 + 2×2 词卡 + 关于条」。`site.css` 整体重写（1,070 行；旧暖纸/赭红/斜体点词/大写 eyebrow/圆角胶囊/滚动淡入清零），模板与 partial 全部换新；句对 `[data-pair]` 以 CSS `:has()` 为主路径、`site.js` 为触摸/键盘后备。所有 `[data-reveal]`/`js-motion` 隐藏态删除，内容默认可见。
- **精读页并入夜读手账**：`src/templates/readers-shell/*` 重写（夜/昼令牌与站内对齐、默认夜、无模糊玻璃顶栏、h1 宋体 900 / 英文 Iowan、眉标去大写、导读块改中性底、cover 压到 340px）；28 篇 `src/readers/*/index.html` 的注入层全部刷新（正文/元数据不变）；读后笔记与返回导航样式换新；精读页对比度失败 54 处 → 0，焦点环统一并实测 12/12。
- **旧文归档**：`src/content/posts` 的 3 篇旧站模板/搬运文（欢迎来到我的博客、hello-world、ffmpeg安装教程（windows））加 `"archived": true`；不再进 notes 首页/计数、sitemap、上下篇与相关推荐（首页账本「技术手记 13 篇」），原 URL 保留、页面顶部加「早期存档」说明条并 `noindex, follow`。
- **文案与口径**：首页/关于去掉「不是机翻，每一句都过了一遍」的绝对话，改为如实说明 1 篇原文为中文/官方机翻；about 补 Mac mini M6/24GB、NAS/雷雳桥对端与「夜读手账」来处等可核对信息，facts 的「可直接离线打开」改为「禁用 JS 也能读完」；links 的「12 个词」改为不写死数字；统一「4,869 句对」；外链页单条做成编辑式推荐卡；词条页改双栏加宽；404 说明与 meta description 补全；主题按钮改固定 `aria-label="深色模式"` + `aria-pressed`。
- **28 篇精读 meta description 去模板化**：新增 `tools/oneoff/patch_reader_meta.py`，按 `title_zh` + `blurb` 逐篇重写（28/28 唯一；figures=0 的 3 篇不提图注解读），`og:description` 不动；该篇封面空 alt 由 `patch_finding_unknowns_alt.py` 补上。重导精读后需再跑这两个脚本。
- **清理**：删除 `RELATED_DOTS` 五元组/`--dot`/`.rel-dot:nth-child(4|5)`、未用槽位与 `i` 参数、从未渲染的 `partials/gallery.html`；顶栏去掉 `backdrop-filter` 改纯色；`.sec-title::before` 昼色圆点改用 `--hand`；390 页脚不再出现孤字换行。
- **文档**：`README.md` 设计约定、`docs/ARCHITECTURE.md` 新增「视觉系统」与 2026-12-15 验收基线（52 生成页 / 704 KB / 78 页 2218 引用 / 27 测试 / 手记 13 篇现役）；新增 `docs/REVIEW-2026-12.md`（设计研究、三方向、两轮独立审计与多维评分）。
- **2026-11-28 验收基线刷新（文档）**：`docs/ARCHITECTURE.md` 的「当前验收基线」按当日实测更新——build 23 页 / HTML 420 KB、check 47 页 / 1323 引用、单测 9 条、精读 26 篇、手记 16 篇；原基线停在 2026-11-16（44 页 / 1136 引用 / 13 篇精读）。只改文档，未动代码与产物。

- 四篇 Krea 手记改写为过程叙事（判断、失败版本、参数取舍），图片从文末「图片与提示词」区移回正文原位：单图用 `{{fig}}`、同批多版本用 `{{deck}}`；文末分区与 `gallery_note` 废弃，`post.html` 槽位改为 `{{files}}` + `{{prompt_modal}}`。`gslide` 侧卡改为按可用空隙定尺寸、与主卡留 14px 间距，修复重叠；主卡与画布由 `site.js` 按当前图比例实时计算（含 resize 重排），消除卡片内上下留白；切换补上宽度 / 高度 / 位移过渡与说明文字淡入淡出。另修正 `doujie-eye` 的宽高比声明（2.0 → 2.355）。

- 精读页图片全面转 WebP 并做尺寸收敛：引用素材按显示尺寸上限重编码（照片 1600px / 图稿 2000px），两段动图重做调色板与帧率。全站精读图片 13.6 MB → 4.5 MB（−67%），单篇最重的 Grok 页 1.3 MB → 0.82 MB，anthropic-scm 1.2 MB → 0.31 MB，loop-engineering 1.7 MB → 0.59 MB。原图保留在各项目 `assets/`，可回滚。
- `tools/blog/pages.py` 与 `reader_shell.py` 剩余 HTML 抽到 `src/templates/partials/` 与 `src/templates/readers-shell/`；页面输出与重构前逐字节一致。
- 项目级细节从全局记忆迁到仓库 `docs/ARCHITECTURE.md` 与 `.agents/`（本机台账、原始审计）；全局记忆只保留项目指针与跨会话判断。
- 仓库结构调整：源文件迁入 `src/`（配置、内容、模板、静态资源、精读成品），构建产物统一输出到 `dist/` 且不再入库；生成器拆成 `tools/blog/` 包（`config` / `template` / `pages` / `markdown` / `sitecheck` / `reader_shell`），页面模板外置到 `src/templates/`。页面输出与重构前逐字节一致（15 个生成页）。
- 发布改为 GitHub Actions：`.github/workflows/pages.yml` 在推 `main` 时构建 `dist/` 并部署到 GitHub Pages，不再从仓库根直接发布。
- 精读导入的注入 CSS / JS / 顶栏抽到 `src/templates/readers-shell/`；分类、导读与 `featured` 抽到 `src/content/readers_curated.json`。
- 工具更名：`tools/check_site.py` → `tools/check.py`，`tools/md2post.py` → `tools/new_post.py`；`import_legacy.py` 移入 `tools/oneoff/`。
- `README.md` 按新结构重写；新增 `AGENTS.md` 记录目录约定、不变量与验收流程。
- 双语精读页接入站点外壳：顶栏（品牌 / 全站导航 / 主题切换）、深色主题（与全站共用 `site-theme`）、阅读工具条下移、跨页淡入；打印时强制浅色并隐藏顶栏。由 `tools/import_readers.py` 幂等注入，重导不会丢。
- 全站动效升级：首页 hero 分行入场、列表与分区滚动渐入、主题切换从按钮位置圆形揭示、跨页导航淡入淡出、导航与条目的 hover 微交互；全部遵循 `prefers-reduced-motion`，无 JS 时内容完整可见。

### Fixed

- **主题按钮快速连点竞态**（`site.js` 与 readers-shell `mast.js`）：`next` 不再在 View Transition 异步回调前按旧状态计算，改为按最近一次请求的目标取反并用序号令牌保证最后一次落地；接住 `vt.ready` 的 `AbortError` 拒绝，补 `try/catch` 与 `theme-vt` 清理。双击/三连点结果正确、控制台 0 未捕获异常。
- 修复昼主题 `.sec-title::before` 圆点黄 on 浅蓝仅 1.16:1（改 `--hand` 后 6.75:1）、390 页脚「无 Cookie）」孤字换行、归档页相关推荐噪声。
- 精读页 54 处低对比文本（旧 `--ink-3` 3.60 等）清零；主题按钮不再出现「切换到浅色模式，已按下」的语义混搭；空封面 alt 补描述；SSH 手记 `~/.bash_profile` 重复改 `~/.bash_login`；404 favicon 不再走线上域名。
- 正文链接加 `overflow-wrap: anywhere`：11-15 那篇手记里两条以裸长 URL 作链接文本的引用（claude.com 63 字符、站内 76 字符），在 390px 宽会把整页撑到 418px；现在按需断行，页面回到 375px，1280 宽无变化；两条裸 URL 的链接文本在 `/` 后补了 `<wbr>`，断行落在斜杠后而不是词中间。
- `tools/check.py` 补齐 4 类语义检查：站内绝对路径必须带 `/blog-xiuerhuahuazi/` 前缀；目录链接必须有 `index.html`；跨页锚点必须存在于目标页；非 404 页的 canonical 必须等于当前页地址。
- `tools/import_readers.py` 导入前预检 `meta.json` 必需字段、`meta.cover.asset` 指向的媒体文件、`glossary.json` / `figures.json` 结构；缺 glossary / figures 会告警并按 0 计，不再静默。
- `sitemap.xml` 的 `lastmod` 固定按 `Asia/Shanghai` 的构建日生成（workflow 设置 `TZ`），避免 GitHub Actions 的 UTC 日期比本地早一天，导致同一提交的本地与线上产物不一致。
- 跨页导航：旧页退场与新页入场改为重叠的 crossfade；`pagereveal` 时首屏快照前置呈现，避免新页快照为空、过渡中间出现近空屏。
- 精读页 721–900px：顶栏的「← 双语书架」入口保留到 900px，901px 起才由 `.sm-nav` 接管。
- 深色主题打印：对比卡 `.cmp.win` 恢复浅底深字，打印稿可读。
- 精读页锚点落位：宽屏下粘性列头 `.colheads` 会盖住目录跳转后的小节标题，`scroll-padding-top` 加 31px 余量；单文件版给 `.sec` 加 `scroll-margin-top`（仅在无站点外壳时生效）。

## [1.0.0] - 2026-11-15

整站重做：把 Butterfly 主题的静态产物换成一套自带生成器的极简站点，并把 10 篇双语精读放上来。

### Added

- 双语精读（`/readers/`）：10 篇，2,508 组逐句对照，271 张术语卡；每篇是独立成品页（HTML + 外置 `media/`，视频点击才加载），顶部注入「← 双语书架」导航与 `og:` 分享标签。
- 首页：书脊式排版、逐句对照示例卡、本期精读大图卡、精读 / 手记列表、关于条。
- 技术手记列表页（`/notes/`）与正文模板：目录跟随高亮、阅读进度条、上一篇 / 下一篇。
- 关于页（`/about/`）与自定义 404、`sitemap.xml`、`robots.txt`。
- 深色主题（手动切换，localStorage 记忆）、键盘可用的跳转链接与焦点样式、打印样式。
- 生成器与工具：`tools/build.py`（content → 页面）、`tools/check_site.py`（内部链接与资源自检）、`tools/md2post.py`（Markdown → 手记）、`tools/import_legacy.py`（一次性抽取老文章）、`tools/import_readers.py`（导入精读）。
- `README.md`：目录结构、预览、新增手记、更新精读的完整流程。

### Changed

- 老文章 URL 保持原样（`/2026/02/11/<标题>/` 等），正文换成新模板重排，不制造死链。
- 站点视觉与精读页对齐：暖纸底、衬线标题、赭红强调，同一套 `--paper/--ink/--accent` 变量。
- 去掉所有外部依赖（FontAwesome CDN、busuanzi 统计），页面不再发任何第三方请求。
- 图片改用相对路径；老文章里的 `/blog-xiuerhuahuazi/img/…` 绝对路径改成按层级计算的相对路径。
- 关于页从模板占位文案（your-github / your-email）改成真实内容。

### Removed

- Butterfly 主题产物：`css/`、`js/`、`tags/`、`categories/`、`archives/`、`test-style/`、`baidusitemap.xml`。
- 旧 `tools/md2post.py`（生成 Butterfly 页面）由新版 `tools/md2post.py`（Markdown → content/posts + 重新生成）取代。
- 未被引用的图片：`header-bg.jpg`（7.8 MB）、`butterfly-icon.png`、`friend_404.gif`、`error-page.png`、`cover.jpg`、`404.jpg`。

### Fixed

- 首页统计里的「双语精读 10 篇」是硬编码，已改为按内容索引实时计数。

- 仓库里 `tags/NAS` 与 `tags/nas` 大小写冲突（在 macOS 上只能检出其中一个）；随 `tags/` 目录一并去掉。
- 浅色主题的次级文字（章节日期、英文标题、页脚）对比度从 3.66:1 提到 5.02:1；深色主题的列表标题悬停色改用深色强调色。
- 打印时强制切到浅色变量，避免从深色主题打印出深底黑字。
- 中文/括号目录的 canonical 与 sitemap 地址改为百分号编码。
- 精读页的术语卡与译注角标可以用键盘 Tab 聚焦并弹出（原来只能悬停）；英文一栏补 `lang="en"`。
- 索引页文章标题从 `h3` 改为 `h2`，不再跳级；`twitter:card` 不再输出 `summary, summary_large_image` 这种非法值。
- `md2post.py`：代码块与行内代码真正可用；图片 alt 属性转义、链接协议白名单；slug 禁止路径穿越。
- `import_readers.py`：源目录缺文件时直接报错退出，不再用半份数据覆盖索引；重复执行不会叠加注入。
- `check_site.py`：扩展为检查 `data-src` / `poster` / `srcset` / 站内绝对地址 / 页内锚点 / canonical。
