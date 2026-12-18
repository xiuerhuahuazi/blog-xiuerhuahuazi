"""精读页渲染：src/content/readers/<slug>/{data,media} → dist/readers/<slug>/index.html。

2026-12-18 架构升级：博客不再保存 46 份独立成品 HTML，只保存内容数据；
共享的模板 / CSS / JS 在 tools/reader-build/（vendor 自 bilingual-annotated-reader 2.3.3），
构建时由这里的 Python 驱动 Node 渲染，再接上站点的外壳、canonical/og、读后笔记。

共享资产（reader.css / reader.js / mast.css / nav.css / mast.js / a11y.js）写到
dist/assets/reader/，各页用 ../../assets/reader/… 引用，不再逐页内联。
"""
from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from .config import CONTENT, DIST, ROOT, SITE, STATIC, TEMPLATES
from .reader_shell import (A11Y_SCRIPT, MAST_SCRIPT, MAST_STYLE, NAV_STYLE, TRACK_JS,
                           hero_numbers, inject)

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


def externalize_shell(page: str) -> str:
    """把站点外壳的内联 style/script 换成共享外链（第一屏主题 boot 仍内联）。"""
    page = re.sub(r"<style id=\"site-mast-style\">.*?</style>",
                  f'<link rel="stylesheet" id="site-mast-style" href="{ASSET_BASE}site-mast.css">', page, count=1, flags=re.S)
    page = re.sub(r"<style id=\"site-nav-style\">.*?</style>",
                  f'<link rel="stylesheet" id="site-nav-style" href="{ASSET_BASE}site-nav.css">', page, count=1, flags=re.S)
    page = re.sub(r"<script id=\"site-mast-script\">.*?</script>",
                  f'<script id="site-mast-script" src="{ASSET_BASE}site-mast.js"></script>', page, count=1, flags=re.S)
    page = re.sub(r"<script id=\"site-a11y\">.*?</script>",
                  f'<script id="site-a11y" src="{ASSET_BASE}site-a11y.js"></script>', page, count=1, flags=re.S)
    page = re.sub(r"<script id=\"site-analytics-events\">.*?</script>",
                  f'<script id="site-analytics-events" src="../../assets/track.js"></script>', page, count=1, flags=re.S)
    return page


def set_meta_description(page: str, desc: str) -> str:
    line = '<meta name="description" content="' + html.escape(desc, quote=True) + '">'
    page, n = re.subn(r'(?m)^<meta name="description" content="[^"]*">$', lambda _m: line, page, count=1)
    if n != 1:
        raise SystemExit("精读页没有找到 <meta name=\"description\"> 行，无法写入 description")
    return page


def _read_curated():
    data = json.loads(CURATED.read_text(encoding="utf-8"))
    return data.get("featured"), data["readers"]


def render_one(slug: str, meta: dict, blurb: str, description: str, out_file: Path) -> str:
    """用共享 builder 渲染一篇，接站点外壳，返回最终 HTML（也写 out_file）。"""
    out_file.parent.mkdir(parents=True, exist_ok=True)
    env = dict(**__import__("os").environ,
               READER_ROOT=str((READER_CONTENT / slug).resolve()),
               READER_OUT=str(out_file),
               READER_ASSET_BASE=ASSET_BASE,
               IMAGE_MODE="external", VIDEO_MODE="external", MEDIA_BASE="media/")
    cp = subprocess.run(["node", str(BUILD_MJS)], env=env, capture_output=True, text=True)
    if cp.returncode != 0:
        raise SystemExit(f"{slug}: 共享 reader builder 失败（exit {cp.returncode}）：\n{cp.stderr[-2000:]}")
    page = out_file.read_text(encoding="utf-8")
    page = inject(page, slug, meta["title_zh"], meta.get("subtitle_zh") or blurb,
                  (meta.get("cover") or {}).get("asset") or "")
    page = set_meta_description(page, description)
    page = externalize_shell(page)
    out_file.write_text(page, encoding="utf-8")
    return page


def build_catalog(out_root: Path):
    """渲染 46 篇到 out_root/readers/，返回按发布时间倒序的 readers 列表。"""
    featured, curated = _read_curated()
    descriptions = json.loads(DESCRIPTIONS.read_text(encoding="utf-8"))
    readers = []
    for slug, cur in curated.items():
        meta = json.loads((READER_CONTENT / slug / "data" / "meta.json").read_text(encoding="utf-8"))
        out_file = out_root / "readers" / slug / "index.html"
        page = render_one(slug, meta, cur.get("blurb", ""), descriptions[slug], out_file)
        nums = hero_numbers(page)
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