"""精读页渲染：src/content/readers/<slug>/{data,media} → dist/readers/<slug>/index.html。

2026-12-18 架构升级：博客不再保存 46 份独立成品 HTML，只保存内容数据；
共享的模板 / CSS / JS 在 tools/reader-build/（vendor 自 bilingual-annotated-reader 2.3.3），
构建时由这里的 Python 驱动 Node 渲染，再接上站点的外壳、canonical/og、读后笔记。

共享资产（reader.css / reader.js / mast.css / nav.css / mast.js / a11y.js）写到
dist/assets/reader/，各页用 ../../assets/reader/… 引用，不再逐页内联。
"""
from __future__ import annotations

import os
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from .config import CONTENT, ROOT
from . import reader_journeys
from .reader_notes import load_notes, render as render_note
from .reader_shell import (A11Y_SCRIPT, MAST_SCRIPT, MAST_STYLE, NAV_STYLE, TRACK_JS,
                           site_slots)

READER_CONTENT = CONTENT / "readers"
CURATED = CONTENT / "readers_curated.json"
DESCRIPTIONS = CONTENT / "reader_descriptions.json"
BUILD_MJS = ROOT / "tools" / "reader-build" / "build.mjs"
BUILD_SRC = ROOT / "tools" / "reader-build" / "src"
ASSET_BASE = "../../assets/reader/"
ASSET_READER = "assets/reader"


def _strip_style(text: str) -> str:
    return re.sub(r"^\s*<style[^>]*>", "", text).rsplit("</style>", 1)[0].strip()


def _strip_script(text: str) -> str:
    return re.sub(r"^\s*<script[^>]*>", "", text).rsplit("</script>", 1)[0].strip()


def write_shared_assets(dist: Path) -> None:
    """把共享的 reader CSS/JS 与站点外壳资源写到 dist/assets/reader/（只写一次）。"""
    d = dist / ASSET_READER
    d.mkdir(parents=True, exist_ok=True)
    (d / "reader.css").write_text((BUILD_SRC / "style.css").read_text(encoding="utf-8"), encoding="utf-8")
    (d / "reader.js").write_text((BUILD_SRC / "app.js").read_text(encoding="utf-8"), encoding="utf-8")
    (d / "site-mast.css").write_text(_strip_style(MAST_STYLE) + "\n", encoding="utf-8")
    (d / "site-nav.css").write_text(_strip_style(NAV_STYLE) + "\n", encoding="utf-8")
    (d / "site-mast.js").write_text(_strip_script(MAST_SCRIPT) + "\n", encoding="utf-8")
    (d / "site-a11y.js").write_text(_strip_script(A11Y_SCRIPT) + "\n", encoding="utf-8")
    # analytics events 与站内页面共用 src/static/assets/track.js；这里确保内容一致
    if not (dist / "assets" / "track.js").exists():
        (dist / "assets" / "track.js").write_text(TRACK_JS, encoding="utf-8")


BUILD_PROTOCOL = 1


def parse_stats(stdout: str, slug: str) -> dict[str, int]:
    """Validate the machine-readable Node response instead of inspecting page copy."""
    try:
        payload = json.loads(stdout)
    except ValueError as exc:
        raise SystemExit(f"{slug}: 精读构建器未返回有效 JSON 统计") from exc
    if (not isinstance(payload, dict) or type(payload.get("schema")) is not int
            or payload["schema"] != BUILD_PROTOCOL):
        raise SystemExit(f"{slug}: 精读构建器返回不支持的协议版本")
    stats = payload.get("stats")
    keys = ("words", "chars", "pairs")
    if not isinstance(stats, dict) or any(type(stats.get(key)) is not int or stats[key] < 0 for key in keys):
        raise SystemExit(f"{slug}: 精读构建器统计字段缺失或无效")
    return {key: stats[key] for key in keys}


def _read_curated():
    data = json.loads(CURATED.read_text(encoding="utf-8"))
    return data.get("featured"), data["readers"]


def render_one(slug: str, meta: dict, blurb: str, description: str,
               out_file: Path, note: str = "", *,
               chapter_followups: dict[str, str] | None = None) -> dict[str, int]:
    """将站点插槽交给共享构建器；返回版本化响应中的统计。"""
    out_file.parent.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, READER_MODE="site",
               READER_ROOT=str((READER_CONTENT / slug).resolve()),
               READER_OUT=str(out_file.resolve()), READER_ASSET_BASE=ASSET_BASE,
               IMAGE_MODE="external", VIDEO_MODE="external", MEDIA_BASE="media/")
    request = {
        "schema": BUILD_PROTOCOL,
        "chapterFollowups": chapter_followups or {},
        "slots": site_slots(slug, meta["title_zh"], meta.get("subtitle_zh") or blurb,
                            (meta.get("cover") or {}).get("asset") or "", description, ASSET_BASE, note),
    }
    cp = subprocess.run(["node", str(BUILD_MJS)], env=env, input=json.dumps(request),
                        capture_output=True, text=True, encoding="utf-8")
    if cp.returncode != 0:
        raise SystemExit(f"{slug}: 共享 reader builder 失败（exit {cp.returncode}）：\n{cp.stderr[-2000:]}")
    return parse_stats(cp.stdout, slug)


def build_catalog(out_root: Path):
    """渲染 46 篇到 out_root/readers/，返回按发布时间倒序的 readers 列表。"""
    featured, curated = _read_curated()
    descriptions = json.loads(DESCRIPTIONS.read_text(encoding="utf-8"))
    notes = load_notes(set(curated))
    readers = []
    journeys = reader_journeys.load_journeys(set(curated))
    metas = {slug: json.loads((READER_CONTENT / slug / "data" / "meta.json").read_text(encoding="utf-8"))
             for slug in curated}
    titles = {slug: meta["title_zh"] for slug, meta in metas.items()}
    for slug, cur in curated.items():
        meta = metas[slug]
        out_file = out_root / "readers" / slug / "index.html"
        note = render_note(slug, notes[slug]) if slug in notes else ""
        note += reader_journeys.render_followup(journeys, slug, titles)
        chapter_followups = reader_journeys.render_chapter_followups(journeys, slug, titles)
        nums = render_one(slug, meta, cur.get("blurb", ""), descriptions[slug], out_file, note,
                          chapter_followups=chapter_followups)
        media_src = READER_CONTENT / slug / "media"
        if media_src.is_dir():
            shutil.copytree(media_src, out_root / "readers" / slug / "media", dirs_exist_ok=True)
        glossary = json.loads((READER_CONTENT / slug / "data" / "glossary.json").read_text(encoding="utf-8"))
        figures = json.loads((READER_CONTENT / slug / "data" / "figures.json").read_text(encoding="utf-8"))
        cover = (meta.get("cover") or {}).get("asset") or ""
        readers.append({
            "slug": slug,
            "title_zh": meta["title_zh"],
            "title_en": meta["title_en"],
            "source_url": meta["source_url"],
            "org": meta["org_en"],
            "published": meta["published"],
            "read_min": meta["read_min"],
            "category": cur["category"],
            "blurb": cur["blurb"],
            "pairs": nums["pairs"],
            "words": nums["words"],
            "chars": nums["chars"],
            "terms": len(glossary.get("terms") or []),
            "figures": len(figures.get("figures") or []),
            "cover": f"media/{cover}" if cover else "",
            "featured": slug == featured,
        })
    readers.sort(key=lambda r: r["published"], reverse=True)
    return readers


def render_to(dist: Path):
    """构建期入口：写共享资产，渲染所有 reader，返回 readers 列表。"""
    write_shared_assets(dist)
    return build_catalog(dist)


def check_catalog():
    """--check 用：渲染到临时目录拿数字，不写 dist。"""
    with tempfile.TemporaryDirectory(prefix="blog-reader-check-") as td:
        return build_catalog(Path(td))
