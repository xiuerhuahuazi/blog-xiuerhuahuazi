#!/usr/bin/env python3
"""一次性（幂等）修正：给 finding-unknowns 精读页的空封面 alt 补一句画面描述。

原标记：<img src="media/cover.webp" alt="">（全站唯一空封面 alt）。
只改这一个 img 的 alt（参照同页 figcaption 的画面），不碰其它任何字节。

用法（在仓库根目录）：
    python3 tools/oneoff/patch_finding_unknowns_alt.py            # 预览，不写文件
    python3 tools/oneoff/patch_finding_unknowns_alt.py --apply    # 写入并回读校验
    python3 tools/oneoff/patch_finding_unknowns_alt.py --check    # 只校验当前是否已是目标值
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAGE = ROOT / "src/readers/finding-unknowns/index.html"

OLD = '<img src="media/cover.webp" alt="">'
ALT = (
    "原文封面：深色底上画着一座被照亮的「实地」，一条实线从起点爬向终点，"
    "终点之外还有一枚虚线小圆和问号——地图到此为止，未知在更远处"
)
NEW = f'<img src="media/cover.webp" alt="{ALT}">'


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true", help="写入 src/readers/finding-unknowns/index.html")
    g.add_argument("--check", action="store_true", help="只校验当前文件是否已是目标值")
    args = ap.parse_args()

    text = PAGE.read_text(encoding="utf-8")
    n_old, n_new = text.count(OLD), text.count(NEW)
    if n_old == 0 and n_new == 1:
        print("already: finding-unknowns 封面 alt 已是目标描述")
        return 0
    if n_old != 1 or n_new != 0:
        raise SystemExit(f"预期恰好 1 处空 alt 标记，实际旧={n_old} 新={n_new}")
    if args.check:
        raise SystemExit("finding-unknowns 封面 alt 仍为空")
    if not args.apply:
        print("would  : finding-unknowns 封面 alt →", ALT)
        print("预览模式，未写文件；加 --apply 写入")
        return 0

    new_text = text.replace(OLD, NEW, 1)
    # 回读：把新标记换回旧标记应逐字节等于原文 → 只改了这个 img 的 alt
    if new_text.replace(NEW, OLD, 1) != text:
        raise SystemExit("内部错误：除封面 alt 外还有别的字节变化")
    PAGE.write_text(new_text, encoding="utf-8")
    back = PAGE.read_text(encoding="utf-8")
    if back.count(NEW) != 1 or back.count(OLD) != 0 or back.replace(NEW, OLD, 1) != text:
        raise SystemExit("回读校验失败")
    print("patched: finding-unknowns 封面 alt →", ALT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
