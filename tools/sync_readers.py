#!/usr/bin/env python3
"""把 bilingual-readers 的精读数据同步进博客内容源。

新架构下博客不再保存整页精读 HTML，只保存内容数据与媒体：
  src/content/readers/<slug>/data/*.json   ← bilingual-readers/<slug>/data/
  src/content/readers/<slug>/media/*       ← bilingual-readers/<slug>/cloud/media/
渲染在 build 时由 tools/reader-build（共享的 Node 构建器）完成。

用法（仓库根）：
  python3 tools/sync_readers.py --src ~/Documents/project/bilingual-readers
  python3 tools/sync_readers.py --src ... --check   # 只报告差异，不写
"""
import argparse
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "src" / "content" / "readers"
CURATED = ROOT / "src" / "content" / "readers_curated.json"
REQUIRED_META = ("title_zh", "title_en", "source_url", "org_en", "published", "read_min")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def iter_source(src: Path):
    for p in sorted(src.iterdir()):
        if not p.is_dir():
            continue
        meta = p / "data" / "meta.json"
        if meta.is_file():
            yield p, meta


def check_meta(slug: str, meta_path: Path):
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        sys.exit(f"{slug}: data/meta.json 不是合法 JSON：{exc}")
    lack = [k for k in REQUIRED_META if k not in meta]
    if lack:
        sys.exit(f"{slug}: data/meta.json 缺字段：{', '.join(lack)}")
    if not list((meta_path.parent).glob("part-*.json")):
        sys.exit(f"{slug}: data/ 里没有 part-*.json")


def plan(src: Path):
    """返回 (slug, [(srcfile,destfile)]), 并校验 source 完整性。"""
    items = []
    for proj, meta_path in iter_source(src):
        slug = proj.name
        check_meta(slug, meta_path)
        pairs = []
        for f in sorted((proj / "data").iterdir()):
            if f.is_file():
                pairs.append((f, DEST / slug / "data" / f.name))
        media = proj / "cloud" / "media"
        if media.is_dir():
            for f in sorted(media.iterdir()):
                if f.is_file():
                    pairs.append((f, DEST / slug / "media" / f.name))
        items.append((slug, pairs))
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=os.path.expanduser("~/Documents/project/bilingual-readers"))
    ap.add_argument("--check", action="store_true", help="只报告差异，不写文件")
    args = ap.parse_args()
    src = Path(args.src).expanduser().resolve()
    if not src.is_dir():
        sys.exit(f"源目录不存在：{src}")

    items = plan(src)
    if not items:
        sys.exit(f"{src} 下没有找到任何 reader（data/meta.json）")

    curated = json.loads(CURATED.read_text(encoding="utf-8"))["readers"]
    missing_curated = [s for s, _ in items if s not in curated]
    if missing_curated:
        print("警告：源里有但 readers_curated.json 里没有（不会进书架）：", missing_curated)
    extra_curated = [s for s in curated if s not in {x[0] for x in items}]
    if extra_curated:
        print("警告：curated 里有但源里没有：", extra_curated)

    changed = []; new = []; same = 0
    for slug, pairs in items:
        for f, dest in pairs:
            if not dest.exists():
                new.append((slug, f.name)); continue
            if f.stat().st_size != dest.stat().st_size or digest(f) != digest(dest):
                changed.append((slug, f.name))
            else:
                same += 1
    print(f"源 {len(items)} 篇 · 文件 {sum(len(p) for _, p in items)} · 一致 {same} · 新 {len(new)} · 变化 {len(changed)}")
    if args.check:
        for s, f in (new + changed)[:40]:
            print("  drift", s, f)
        return 1 if (new or changed) else 0

    for slug, pairs in items:
        (DEST / slug / "data").mkdir(parents=True, exist_ok=True)
        for f, dest in pairs:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, dest)
        # 清理该篇里源已不存在的旧 data/media 文件（保持镜像）
        kept = {str(d.relative_to(DEST / slug)) for _, d in pairs}
        for sub in ("data", "media"):
            d = DEST / slug / sub
            if d.is_dir():
                for f in d.iterdir():
                    rel = str(f.relative_to(DEST / slug))
                    if f.is_file() and rel not in kept:
                        f.unlink(); print("  移除", slug, rel)
    print(f"同步完成：{DEST.relative_to(ROOT)}（{len(items)} 篇）")
    return 0


if __name__ == "__main__":
    sys.exit(main())