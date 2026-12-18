#!/usr/bin/env python3
"""Check published reader inputs against the reviewed chapter inventory."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "src/content"
PART = re.compile(r"part-\d+\.json")
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")
REF = re.compile(r"""\bdata-(link|term|note)=['"]([^'"]+)['"]""")
PAIR_BLOCKS = {"p", "principle", "foot", "callout"}
OTHER_BLOCKS = {"h3", "code", "fig", "ul", "table"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def pairs(items, where, refs, errors, blank_table=False):
    if not isinstance(items, list) or not items:
        errors.append(f"{where}: expected non-empty bilingual pair list")
        return
    for i, pair in enumerate(items, 1):
        label = f"{where}, pair {i}"
        if not isinstance(pair, list) or len(pair) != 2 or not all(isinstance(s, str) for s in pair):
            errors.append(f"{label}: expected [English, Chinese] strings")
            continue
        if not all(s.strip() for s in pair) and not (blank_table and not any(s.strip() for s in pair)):
            errors.append(f"{label}: empty English or Chinese side")
        for value in pair:
            for kind, key in REF.findall(value):
                if key not in refs[kind]:
                    errors.append(f"{label}: unknown {kind} reference {key}")


def keys(items, key, where, errors):
    result = set()
    for obj in items:
        value = str(obj.get(key, ""))
        if not value or value in result:
            errors.append(f"{where}: missing or duplicate {key} {value!r}")
        result.add(value)
    return result


def part_signature(filename, sec):
    return [filename, sec.get("id"), sec.get("level"), sec.get("head_en") or ""]


def check_reader(reader, expected, errors):
    label = reader.name
    data = reader / "data"
    files = sorted(p for p in data.glob("part-*.json") if p.is_file())
    actual = []
    section_ids, rendered_figures = set(), set()
    meta = read(data / "meta.json")
    cfg = read(data / "config.json") if (data / "config.json").is_file() else {}
    fig_assets = cfg.get("figureAssets", {})
    fig_ids = keys(read(data / "figures.json")["figures"], "id", f"{label}/figures", errors)
    refs = {
        "link": keys(read(data / "links.json")["links"], "id", f"{label}/links", errors),
        "term": keys(read(data / "glossary.json")["terms"], "key", f"{label}/glossary", errors),
        "note": keys(meta.get("notes", []), "id", f"{label}/notes", errors),
    }

    def media(name, where, basename=False):
        if not isinstance(name, str):
            errors.append(f"{where}: missing media name")
            return
        path = Path(name)
        if not name or path.is_absolute() or ".." in path.parts or "\\" in name:
            errors.append(f"{where}: unsafe media path {name!r}")
            return
        if not (reader / "media" / (path.name if basename else path)).is_file():
            errors.append(f"{where}: missing local media {name}")

    if (meta.get("cover") or {}).get("asset"):
        media(meta["cover"]["asset"], f"{label}/cover")

    for part in files:
        where = f"{label}/{part.name}"
        if not PART.fullmatch(part.name):
            errors.append(f"{where}: not a renderable numbered chapter file")
            continue
        sec = read(part)
        actual.append(part_signature(part.name, sec))
        key = sec.get("id")
        if not isinstance(key, str) or not ID.fullmatch(key) or key in section_ids:
            errors.append(f"{where}: invalid or duplicate chapter ID {key!r}")
        section_ids.add(key)
        blocks = sec.get("blocks")
        if not isinstance(blocks, list) or not blocks:
            errors.append(f"{where}: no article blocks")
            continue
        if sec.get("level") == 2 and not all(isinstance(sec.get(k), str) and sec[k].strip() for k in ("head_en", "head_zh")):
            errors.append(f"{where}: missing bilingual section heading")
        for i, block in enumerate(blocks, 1):
            loc = f"{where}, block {i}"
            kind = block.get("t")
            if kind in PAIR_BLOCKS:
                pairs(block.get("s"), loc, refs, errors)
            elif kind == "ul":
                items = block.get("items")
                if not isinstance(items, list) or not items:
                    errors.append(f"{loc}: missing list items")
                else:
                    for j, item in enumerate(items, 1):
                        pairs(item, f"{loc}, list item {j}", refs, errors)
            elif kind == "table":
                head, rows = block.get("head"), block.get("rows")
                pairs(head, f"{loc}, table header", refs, errors, blank_table=True)
                if not isinstance(rows, list):
                    errors.append(f"{loc}: missing table rows")
                else:
                    for j, row in enumerate(rows, 1):
                        if isinstance(head, list) and isinstance(row, list) and len(row) != len(head):
                            errors.append(f"{loc}, row {j}: width differs from header")
                        pairs(row, f"{loc}, table row {j}", refs, errors, blank_table=True)
            elif kind == "fig":
                fig = block.get("fig")
                if fig in rendered_figures:
                    errors.append(f"{loc}: duplicate rendered figure ID {fig}")
                rendered_figures.add(fig)
                if fig not in fig_ids or fig not in fig_assets:
                    errors.append(f"{loc}: figure {fig!r} has no definition or asset mapping")
                    continue
                assets = fig_assets[fig]
                media(assets.get("still"), f"{loc}, figure {fig}")
                for field in ("anim", "video"):
                    if assets.get(field):
                        media(assets[field], f"{loc}, figure {fig} {field}", basename=field == "video")
            elif kind not in OTHER_BLOCKS:
                errors.append(f"{loc}: unsupported block type {kind!r}")
    if actual != expected:
        old_by_name = {entry[0]: entry for entry in expected}
        actual_by_name = {entry[0]: entry for entry in actual}
        missing = sorted(old_by_name.keys() - actual_by_name.keys())
        extra = sorted(actual_by_name.keys() - old_by_name.keys())
        changed = sorted(name for name in old_by_name.keys() & actual_by_name.keys()
                         if old_by_name[name] != actual_by_name[name])
        errors.append(f"{label}: chapter inventory mismatch — missing {missing}; unexpected {extra}; changed heading/ID/level {changed}")


def validate(content):
    errors = []
    manifest = read(content / "reader_chapters.json")
    if manifest.get("version") != 1:
        return ["reader_chapters.json: unknown manifest format"]
    expected = manifest["readers"]
    curated = read(content / "readers_curated.json")["readers"]
    descriptions = read(content / "reader_descriptions.json")
    if not expected:
        errors.append("reader chapter inventory is empty")
    for missing, extra, name in ((set(curated) - set(expected), set(expected) - set(curated), "chapter inventory"),
                                  (set(curated) - set(descriptions), set(descriptions) - set(curated), "description map")):
        if missing or extra:
            errors.append(f"{name}: missing {sorted(missing)}; unlisted {sorted(extra)}")
    for slug in sorted(curated.keys() & expected.keys()):
        try:
            check_reader(content / "readers" / slug, expected[slug], errors)
        except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
            errors.append(f"{slug}: invalid reader input: {exc}")
    return errors


if __name__ == "__main__":
    try:
        issues = validate(CONTENT)
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        issues = [f"invalid reader chapter inventory: {exc}"]
    if issues:
        for issue in issues:
            print(issue, file=sys.stderr)
        sys.exit(1)
    print("OK: reader chapter inventory, bilingual pairs, IDs, and referenced media")
