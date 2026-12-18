#!/usr/bin/env python3
"""一次性（幂等）修正：替换 28 篇精读页的 <meta name="description">。

背景：28 篇精读页原先共用同一句模板元描述（「...：英文原文 + 中文逐句对照，附术语卡、
图片解读与延伸阅读地图。」），其中 figures=0 的 3 篇还宣称有「图片解读」。本脚本用每篇
readers.json 的 title_zh + blurb 组成独有描述（70–140 字），按篇条件出现「术语卡」
（terms>0）与「图注解读」（figures>0）。

只替换 `<meta name="description" content="…">` 这一行；不碰 og:description、不碰
readers.json 的 blurb、不碰正文。输出使用 html.escape(quote=True)。

用法（在仓库根目录）：
    python3 tools/oneoff/patch_reader_meta.py            # 预览，不写文件
    python3 tools/oneoff/patch_reader_meta.py --apply    # 写入并逐篇校验
    python3 tools/oneoff/patch_reader_meta.py --check    # 只校验当前页是否已是目标值

注意：本脚本必须在 reader-shell 刷新（src/readers/*/index.html 重写）完成之后再跑，
否则旧文件可能覆盖本次改动。
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
READERS_JSON = ROOT / "src/content/readers.json"
READERS_DIR = ROOT / "src/readers"

META_RE = re.compile(r'^<meta name="description" content="([^"]*)">$', re.M)
OG_RE = re.compile(r'^<meta property="og:description" content="([^"]*)">$', re.M)

# 每条都以 readers.json 的 title_zh + 「｜」+ blurb 为主体；过长的 blurb 做了压缩，
# 并在句尾补上按篇不同的页面事实（句数、术语卡、图注解读）。
DESCRIPTIONS = {
    "good-writing-agent":
        "好写作，用不用智能体都一样｜好文章是「有用的、清晰的、而且是你自己的」：前两条是能借工具练的手艺，第三条只有你能提供。Addy Osmani 顺带回答了那个更实际的问题——智能体在写作里该站哪个位置。170 句英中逐句对照，7 张术语卡与延伸阅读地图收在页内。",
    "ambition-agent-bottleneck":
        "你的野心，才是智能体的瓶颈｜每加一个零，瓶颈就换位置：2 倍是工具，5 倍是流程，10 倍是验证，100 倍是决策。把「10 倍」当自检，而不是当愿望。264 句对照之外，18 张图注解读与 15 张术语卡逐条展开。",
    "skills-over-mcp":
        "MCP 服务器现在能随工具一起发布技能，还能接下长任务｜MCP 从「只交工具」升级成「能交技能」：SKILL.md 随工具一起发、按需加载；Tasks、Elicitation、File Uploads 让它能跑长活、问你、收文件。48 句对照，配 14 张术语卡、2 张图注解读。",
    "shipping-with-claude-code":
        "用 Claude Code 把 PR 一路送到可合并｜开完 PR 之后的收尾活怎么交给机器：本地的 /ship、仓库里的规则文件、团队策略，分三层接手，而不是一个命令包办。198 句对照，14 张术语卡；延伸阅读地图可直接当选读顺序。",
    "introducing-claude-ship":
        "Claude Ship 发布：审、修、批，都可以交给 Claude｜PR 之后的三段被拆成三个 agent：找问题、养绿、按策略批。这篇讲清边界、计费、谁能用，以及哪三类组织用不了。71 句对照里配了 12 张术语卡和 6 张图注解读。",
    "grok-bot-automation":
        "用 Grok Bot 自动化任何事｜自动化难的不是工具，是想清楚：一位 Grok Bot 作者把「定目标 → 讲流程 → 自己找反馈 → 设例程」拆成五步，五段提示词可以直接抄。119 句对照，附 13 张术语卡、3 张图注解读。",
    "chaos-loop-docs":
        "用「混沌循环」把 Claude Docs 的发布扛住：20 亿次请求里的 60 次服务器错误｜发布前三周还是单节点上的概念验证。让 Claude 在预发集群连跑两周故意弄坏服务，顺带算出小团队版本要花多少钱。123 句对照，附 10 张术语卡、3 张图注解读。",
    "claude-verification":
        "Claude Code 团队怎么想「验证」这件事｜约 90% 的代码由 Claude 写、也由 Claude 审。三类测试谁最值得投入，以及八条做法让验证器别自欺：检查不能修改审判它的检查，新闸门先跑 observe。123 句对照，附 12 张术语卡与 1 张图注解读。",
    "always-on-agents":
        "构建常驻智能体：五个原语，让智能体自己醒来｜常驻智能体不是更聪明的循环，而是五件基础设施围着同一个循环：事件收件箱、定时器、记忆、权限、发件箱。135 句对照，7 张图注解读与 13 张术语卡把五个原语摊开讲。",
    "anthropic-safety-evals":
        "把安全评测建扎实：一份给评测设计者的检查清单｜「模型更安全」这句话，只有背后的评测站得住才成立。四组建议配系统卡里的真实数字：恰当回应率、±10 个百分点的区间、34 个百分点的配置差异。201 句逐句对照，术语卡 16 张、图注解读 7 张。",
    "fable-multi-agent":
        "安全地把多智能体团队扩到 1,000 个：Claude Fable 5.2 的一次玩具实验｜1,000 个智能体、28.7 小时、一个费马大定理的形式化证明：一篇关于「扩到多大才安全」的实验报告。144 句对照，24 张术语卡和 6 张图注解读。",
    "agent-manager":
        "你的编码智能体，把你变成了管理者｜写代码的智能体一多，你就成了项目经理。文章把这件事拆成 12 个可执行的习惯，也点明智能体和初级工程师的 6 处不同。227 句对照，22 张术语卡、1 张图注解读，可顺着延伸阅读地图往下读。",
    "agent-memory":
        "智能体记忆的组成：Claude 怎样用「做梦」整理记忆｜记忆不是存得越多越好。文章把智能体记忆拆成四层——会话记录、记忆笔记、记忆表示（维基）、注入上下文，再给一个贯穿四层的离线动作「做梦」。207 句对照，附 23 张术语卡、15 张图注解读。",
    "super-agent-design":
        "探索超级智能体的设计：走向更自主的智能体系统｜路由层 + 工作层、事件驱动、算存分离、外部看门狗：为什么「一个会话 + 一个人盯着」撑不起整个团队。344 句对照，23 张术语卡、13 张图注解读；原文为中文，X 上的英文是官方机器翻译。",
    "claude-code-review":
        "Claude Code 团队怎么做代码审查｜当 Claude 写掉约 90% 的代码，review 不再是路尽头的闸门，而是写代码时的拼写检查。225 句对照之外，6 张图注解读、25 张术语卡可按需查阅。",
    "claude-subagent-loop":
        "构建智能体：何时该把子智能体折叠进主智能体循环｜什么时候该把子智能体折叠回主循环？答案取决于上下文隔离、工具数量与成本，而不是「多一层更专业」。127 句对照，24 张术语卡与 3 张图注解读。",
    "anthropic-scm":
        "在 Anthropic 重新设计版本控制｜合并量五个月涨十倍，git 撑不住了：7 个人、5 个月自研版本控制系统 Scion，把内部 monorepo 全量迁了过去。165 句对照，配 38 张术语卡、6 张图注解读，延伸阅读地图单列。",
    "robotics-engineer-6mo":
        "6 个月造出会动的机器人：一份零基础可执行的路线 + 100 多个资源清单｜六个月、每月一个能动的实物、三档预算、100 多个资源：一份零基础可执行的机器人路线。845 句对照是全站最长的一篇，附 42 张术语卡与 1 张图注解读。",
    "loops-graphs":
        "循环与图：别再盯着每一步，只批最后一步｜循环让一个工作单元自己检查到通过，图决定有哪些单元、谁等谁；两条回传路径，加上按影响半径开的闸门。129 句对照，14 张术语卡、4 张图注解读随文出现。",
    "claude-sdlc-sec":
        "Anthropic 如何保障 AI 原生软件开发生命周期的安全｜AI 写代码之后，安全边界该放在哪：从会话、权限与审批，到部署后的监控与回滚。152 句逐句对照，35 张术语卡与 4 张图注解读。",
    "finding-unknowns":
        "Fable 实战指南：找出你的未知｜强模型下卡住你的不是能力，是你讲不清的「未知」。地图不是实地，四格拆解，加上实现前、中、后八种把未知挖出来的动作。128 句对照，配 21 张术语卡、5 张图注解读。",
    "loop-engineering":
        "循环工程的艺术：四层循环，让智能体越跑越好｜四层循环：干活的智能体循环、打分的验证循环、被事件触发的事件循环、用 trace 自我改进的爬坡循环。前三层自动化工作，第四层自动化改进。69 句对照，附 15 张术语卡、8 张图注解读。",
    "dynamic-workflows":
        "为每个任务现搭一套运行框架：Claude Code 的动态工作流｜与其让 Claude 在一个上下文窗口里既计划又执行，不如让它现写一段脚本，把活派给一群上下文独立的子智能体：六种可组合模式、十类场景，以及什么时候根本不该用。116 句对照，12 张术语卡、9 张图注解读。",
    "wiki-layer":
        "你的 LLM 在烧 token——Karpathy 找到了省下 90% 的办法｜把「每次上传文件」换成「先编译成 Wiki，再提问」：把 Karpathy 的 LLM Wiki 讲成四步流程。66 句对照，附 14 张术语卡与延伸阅读地图。",
    "prompt-caching":
        "构建 Claude Code 的教训：提示缓存决定一切｜提示缓存只认前缀匹配，所以「怎么排」和「什么不许动」比「写得多好」更影响账单：三条禁令，外加压缩时为什么不能另起一个摘要调用。69 句对照，11 张术语卡和 2 张图注解读。",
    "seeing-like-an-agent":
        "像智能体一样看世界：Claude Code 设计工具的三次试错｜为了让 Claude 好好提问，他们改了两版都没成。工具设计的标准只有一个：它是否长得像模型此刻的能力——而能力会变，工具就得跟着换。88 句对照，附 10 张术语卡、3 张图注解读。",
    "managed-agents":
        "扩展托管智能体：把「大脑」和「双手」拆开｜会话、运行框架、沙箱该不该塞进一个容器？把「大脑」和「双手」拆成三层稳定接口，p95 首 token 延迟降了 90% 以上。103 句对照，14 张术语卡、4 张图注解读。",
    "harness-reader":
        "为长程应用开发设计 harness：生成器 × 评估器｜把主观设计变成可评分项，让生成与评估两个智能体互相制衡：长程自主编程的流水线长什么样。213 句对照，24 张术语卡、10 张图注解读与延伸阅读地图。",
    "rethinking-claude-code-best-practices":
        "重看 Claude Code 最佳实践：从提示词到可验证的工程流程｜最佳实践从提示词移到你的设置：卸掉过时指令、审批与拒绝规则、沙箱、验证钩子与会话编排。454 句逐句对照，26 张术语卡、12 张图注解读。",
    "demystifying-evals-for-ai-agents":
        "智能体评测入门：看最终状态，不只看它说了什么｜从真实故障写第一条测试，用环境状态判定结果；多次独立运行，再判断是模型问题、评分问题还是环境问题。282 句对照，23 张术语卡与 5 张图注解读。",
    "migrating-api-to-rust":
        "Messages API 迁到 Rust：如何证明新旧行为一致｜测试通过约 98%，初期真实流量却只有约四分之一的输入匹配。以旧服务为参照，用分段比较和三层验证完成迁移。208 句对照，17 张术语卡、16 张图注解读。",
    "how-we-contain-claude":
        "从 Claude 的三个产品看纵深防护：先缩小影响范围｜不同产品的隔离层不必相同：约束模型、运行环境和外部输入，把最大可触达范围当成要验收的结果。207 句对照，23 张术语卡、5 张图注解读。",
    "multi-agent-research-system":
        "多智能体研究系统是怎么搭的｜把查证任务分给互不重复的调查者，再把证据收回同一处；讲清 90.2% 的前提、约 15 倍 token 与同步异步的代价。173 句对照，28 张术语卡、3 张图注解读。",
    "claude-code-auto-mode":
        "Claude Code 自动审批：模型在判断什么，又会漏掉什么｜两道判断分工：识别流入上下文的可疑内容、在工具执行前对照用户授权。199 句对照，21 张术语卡、4 张图注解读。",
    "writing-tools-for-agents":
        "给智能体写工具：从使用任务反推接口｜工具不是把 API 原样开放：它要让模型选对、用对，还能从返回结果决定下一步。171 句对照，19 张术语卡、8 张图注解读。",
    "advanced-tool-use":
        "高级工具调用：何时发现、何时交给代码｜三种机制各管一类问题：按需发现工具、用代码串多步调用、用例子说明正确参数用法。191 句对照，15 张术语卡、4 张图注解读。",
    "building-effective-agents":
        "构建有效的智能体：先选简单的做法｜先确定谁控制执行路径，再决定要不要上自主智能体；工作流、路由、并行化、编排者与评估者逐一对照。159 句对照，17 张术语卡、8 张图注解读。",
    "contextual-retrieval":
        "上下文检索：让资料切片保住出处｜切片脱离原文后还讲得清对象和版本吗？给 chunk 补上下文，配合 BM25 与重排，把失败率从 5.7% 压到 1.9%。113 句对照，19 张术语卡、6 张图注解读。",
    "code-execution-with-mcp":
        "用代码调用 MCP：别让大批工具结果挤满上下文｜MCP 负责连接系统，代码运行层负责搬运和筛选数据；模型只读决策所需的接口和结果。75 句对照，17 张术语卡、1 张图注解读。",
    "effective-context-engineering-for-ai-agents":
        "上下文工程：给智能体恰好够用的信息｜不只优化提示词，还要管理工具、历史、外部资料和工作状态何时进入上下文。129 句对照，21 张术语卡、2 张图注解读。",
    "effective-harnesses-for-long-running-agents":
        "长任务怎么跨会话交接：把进度写进能验的工程产物｜跨窗口工作不是把聊天记得更久，而是留下启动方式、未完成清单、提交和能复跑的验证。73 句对照，17 张术语卡、1 张图注解读。",
    "equipping-agents-for-the-real-world-with-agent-skills":
        "Agent Skills：让通用智能体按需学会一套流程｜技能不是把更多内容塞进系统提示，而是把指令、参考和脚本按层存放，需要时再读。76 句对照，12 张术语卡、6 张图注解读。",
    "infrastructure-noise":
        "代码智能体跑分时，机器配置也可能在替它答题｜模型不换，只改可用资源也可能改变跑分。先确认比较的是模型能力，还是整套工具链在特定资源下的表现。84 句对照，19 张术语卡、1 张图注解读。",
    "building-c-compiler":
        "让一队 Claude 并行写 C 编译器：先把失败拆开｜16 个智能体曾卡在同一个 Linux 构建故障。真正恢复并行的不是加会话，而是借 GCC 把一个大失败切成能各自验证的小问题。122 句对照，16 张术语卡、1 张图注解读。",
    "claude-code-sandboxing":
        "少弹确认框，不少设权限：Claude Code 的沙箱设计｜当智能体开始执行命令，与其频繁问「允不允许这一步」，不如先约束它和子进程能接触哪些文件、访问哪些服务。51 句对照，12 张术语卡、2 张图注解读。",
    "confidential-inference-trusted-vms":
        "可信虚拟机和机密推理：谁有资格拿到解密密钥？｜把保护从「传输中加密」延伸到「谁可以解密并处理」：验证运行环境与按证明发放密钥的研究设计。63 句对照，19 张术语卡。",
}

# 原模板后缀里的短语，用于验证旧描述已被替换；不要出现在新描述里。
OLD_MARKERS = ("英文原文 + 中文逐句对照", "图片解读与延伸阅读地图。")
# 旧模板里的英文标题副题不再进 meta（title_zh + blurb 已经是完整描述）。


def load_readers() -> dict:
    data = json.loads(READERS_JSON.read_text(encoding="utf-8"))
    return {r["slug"]: r for r in data["readers"]}


def validate_descriptions(readers: dict) -> None:
    """静态校验：覆盖 28 篇、长度 70–140、独有、条件文案、HTML 安全。"""
    errs = []
    if set(DESCRIPTIONS) != set(readers):
        errs.append(f"slug 不匹配：多 {set(DESCRIPTIONS) - set(readers)}，缺 {set(readers) - set(DESCRIPTIONS)}")
    values = list(DESCRIPTIONS.values())
    if len(set(values)) != len(values):
        errs.append("描述存在重复")
    for slug, r in readers.items():
        d = DESCRIPTIONS.get(slug, "")
        if not d.startswith(r["title_zh"] + "｜"):
            errs.append(f"{slug}: 未以 title_zh + ｜ 开头")
        if not 70 <= len(d) <= 140:
            errs.append(f"{slug}: 长度 {len(d)} 不在 70–140")
        if r["terms"] > 0 and "术语卡" not in d:
            errs.append(f"{slug}: terms={r['terms']} 但未提术语卡")
        if r["terms"] == 0 and "术语卡" in d:
            errs.append(f"{slug}: terms=0 却提了术语卡")
        if r["figures"] > 0 and "图注解读" not in d:
            errs.append(f"{slug}: figures={r['figures']} 但未提图注解读")
        if r["figures"] == 0 and ("图片解读" in d or "图注解读" in d):
            errs.append(f"{slug}: figures=0 却提了图片/图注解读")
        for m in OLD_MARKERS:
            if m in d:
                errs.append(f"{slug}: 仍含旧模板短语 {m!r}")
        # 写入前用 html.escape(quote=True)；回读解码必须逐字还原
        if html.unescape(html.escape(d, quote=True)) != d:
            errs.append(f"{slug}: HTML 转义往返不等")
    if errs:
        raise SystemExit("描述校验失败：\n  - " + "\n  - ".join(errs))


def target_meta_line(desc: str) -> str:
    return f'<meta name="description" content="{html.escape(desc, quote=True)}">'


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true", help="写入 src/readers/*/index.html")
    g.add_argument("--check", action="store_true", help="只校验当前文件是否已是目标值")
    args = ap.parse_args()

    readers = load_readers()
    validate_descriptions(readers)

    stats = {"already": 0, "patched": 0, "would": 0, "same_after": 0}
    for slug in sorted(DESCRIPTIONS):
        path = READERS_DIR / slug / "index.html"
        if not path.is_file():
            raise SystemExit(f"缺少文件：{path}")
        text = path.read_text(encoding="utf-8")
        metas = META_RE.findall(text)
        if len(metas) != 1:
            raise SystemExit(f"{slug}: 找到 {len(metas)} 处 description meta 行（应为 1）")
        og_before = OG_RE.findall(text)
        new_line = target_meta_line(DESCRIPTIONS[slug])
        lines = text.split("\n")
        idx = [i for i, ln in enumerate(lines) if META_RE.match(ln)]
        assert len(idx) == 1
        old_line = lines[idx[0]]
        if old_line == new_line:
            stats["already"] += 1
            state = "ok"
        elif args.check:
            raise SystemExit(f"{slug}: 尚未更新到目标描述：{old_line[:60]}…")
        elif args.apply:
            new_lines = list(lines)
            new_lines[idx[0]] = new_line
            new_text = "\n".join(new_lines)
            # 只允许这一行不同、og:description 不变
            if OG_RE.findall(new_text) != og_before:
                raise SystemExit(f"{slug}: 内部错误——og:description 发生变化")
            if len(new_text.split("\n")) != len(lines):
                raise SystemExit(f"{slug}: 内部错误——行数变化")
            path.write_text(new_text, encoding="utf-8")
            # 回读校验：只差这一行
            back = path.read_text(encoding="utf-8").split("\n")
            diff = [i for i, (a, b) in enumerate(zip(lines, back)) if a != b]
            if diff != idx:
                raise SystemExit(f"{slug}: 回读发现改了意外行 {diff}")
            stats["patched"] += 1
            state = "patched"
        else:
            stats["would"] += 1
            state = "would"
        print(f"{state:7s} {len(DESCRIPTIONS[slug]):3d}  {slug}")

    if args.check:
        print(f"OK：28 篇 description 均为目标值（already={stats['already']}）")
        return 0
    print(
        f"已是最新 {stats['already']}，本次写入 {stats['patched']}，"
        f"预览待写 {stats['would']}（未加 --apply 时不写文件）"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
