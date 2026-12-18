"""读后笔记：校验 src/content/reader_notes.json，并渲染成精读页末尾的区块。

笔记只在这里读取与渲染；写进 dist/readers/<slug>/index.html 的时机在
pages.inject_reader_notes()，因此改笔记不需要重跑精读导入。
"""
import json
import re
from datetime import date

from . import config
from .template import Templates
from .utils import esc

TEMPLATES = config.TEMPLATES
T = Templates(TEMPLATES)
PARTIALS = Templates(TEMPLATES / "partials")

# 固定顺序与标题；数据里缺哪组就跳过哪组
GROUPS = (
    ("understood", "读懂"),
    ("dig", "深挖"),
    ("apply", "怎么用"),
    ("open", "还没想明白"),
)
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


def _label(path):
    """报告里优先用仓库相对路径；测试把数据放在临时目录时退回绝对路径。"""
    try:
        return str(path.relative_to(config.ROOT))
    except ValueError:
        return str(path)


def load_notes(reader_slugs):
    """读取读后笔记。文件不存在返回 {}；结构或 slug 不对时 SystemExit。"""
    path = config.READER_NOTES
    if not path.is_file():
        return {}

    label = _label(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"{label}：JSON 解析失败：{exc}") from exc

    if not isinstance(data, dict) or not isinstance(data.get("notes"), dict):
        raise SystemExit(f'{label}：顶层结构必须是 {{"notes": {{...}}}}')

    for slug, note in data["notes"].items():
        where = f"{label}：笔记 {slug}"
        if slug not in reader_slugs:
            raise SystemExit(f"{where} 的 slug 不在 readers_curated.json 里")
        if not isinstance(note, dict):
            raise SystemExit(f"{where} 必须是对象")

        for key, _ in GROUPS:
            items = note.get(key, [])
            if not isinstance(items, list):
                raise SystemExit(f"{where} 的 {key} 必须是字符串列表")
            for item in items:
                if not isinstance(item, str):
                    raise SystemExit(f"{where} 的 {key} 必须是字符串列表")

        if not any(note.get(key) for key, _ in GROUPS):
            raise SystemExit(f"{where} 四项全空；至少留一条结论")

        if "updated" in note:
            value = note["updated"]
            if not (isinstance(value, str) and DATE_RE.fullmatch(value)):
                raise SystemExit(f"{where} 的 updated 必须是 YYYY-MM-DD")
            try:
                date.fromisoformat(value)
            except ValueError as exc:
                raise SystemExit(f"{where} 的 updated 不是有效日期：{value}") from exc

    return data["notes"]


def render(slug, note):
    """渲染整块读后笔记；空组不出现。"""
    groups = []
    for key, title in GROUPS:
        items = note.get(key) or []
        if not items:
            continue
        groups.append(PARTIALS.render("reader-note-group.html", {
            "title": title,
            "items": "".join(f"<li>{esc(item)}</li>" for item in items),
        }))

    updated = note.get("updated")
    meta = f"写于 {updated} · 随读随改" if updated else "随读随改"
    return T.render("reader-note.html", {
        "slug": esc(slug),
        "groups": "".join(groups),
        "meta": meta,
    })
