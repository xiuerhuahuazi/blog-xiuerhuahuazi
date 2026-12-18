"""站点路径与配置：所有模块共享的唯一目录来源。

  ROOT             仓库根
  SRC              源文件根
  DIST             构建产物（每次构建全量重建）
  CONTENT          src/content
  POSTS            src/content/posts
  TERMS            src/content/terms.json
  STATIC           src/static
  TEMPLATES        src/templates
  SITE             src/site.json
  BASE             SITE["url"] 去掉末尾斜杠后的站点绝对前缀
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
DIST = ROOT / "dist"
CONTENT = SRC / "content"
POSTS = CONTENT / "posts"
TERMS = CONTENT / "terms.json"
READER_NOTES = CONTENT / "reader_notes.json"
STATIC = SRC / "static"
TEMPLATES = SRC / "templates"

SITE = json.loads((SRC / "site.json").read_text(encoding="utf-8"))
BASE = SITE["url"].rstrip("/")


def load_readers():
    """精读 slug 列表（只给 load_terms 校验 readers 引用用）。

    完整的精读书架（title/blurb/pairs/…）由 blog.readers_render 在 build 时从
    src/content/readers/<slug>/data 渲染后算出——不再有手写的 readers.json。
    """
    base = CONTENT / "readers"
    if not base.is_dir():
        raise SystemExit(f"找不到 {base.relative_to(ROOT)}：先跑 tools/sync_readers.py 同步精读数据")
    out = [{"slug": d.name} for d in sorted(base.iterdir())
           if (d / "data" / "meta.json").is_file()]
    if not out:
        raise SystemExit(f"{base.relative_to(ROOT)} 里没有精读：先跑 tools/sync_readers.py")
    return out


TERMS_REQUIRED = ("slug", "term", "zh", "family", "one_line", "ask")


def load_terms():
    """读取词表数据；缺必填字段、族不存在、related / readers 悬空时指出词条并终止。"""
    path = TERMS
    if not path.is_file():
        raise SystemExit(f"找不到 {path.relative_to(ROOT)}")
    data = json.loads(path.read_text(encoding="utf-8"))
    families = data.get("families") or []
    terms = data.get("terms") or []
    family_ids = {f["id"] for f in families}
    slugs = set()
    for t in terms:
        slug = t.get("slug")
        if not slug:
            raise SystemExit(f"{path.relative_to(ROOT)}：有词条缺少字段 slug")
        for key in TERMS_REQUIRED[1:]:
            if not t.get(key):
                raise SystemExit(f"{path.relative_to(ROOT)}：词条 {slug} 缺少字段 {key}")
        if t["family"] not in family_ids:
            raise SystemExit(
                f"{path.relative_to(ROOT)}：词条 {slug} 的 family {t['family']!r} 不在 families 里")
        if slug in slugs:
            raise SystemExit(f"{path.relative_to(ROOT)}：slug {slug!r} 重复")
        slugs.add(slug)
    reader_slugs = {r["slug"] for r in load_readers()}
    for t in terms:
        if "contrast" in t and (not isinstance(t["contrast"], str)
                                or t["contrast"] not in slugs or t["contrast"] == t["slug"]):
            raise SystemExit(f"{path.relative_to(ROOT)}：词条 {t['slug']} 的 contrast 无效")
        if "contexts" in t:
            contexts = t["contexts"]
            if not isinstance(contexts, list) or not contexts or any(
                not isinstance(c, dict) or any(
                    not isinstance(c.get(k), str) or not c[k].strip() for k in ("title", "ask", "check")
                ) for c in contexts
            ):
                raise SystemExit(f"{path.relative_to(ROOT)}：词条 {t['slug']} 的 contexts 需要标题、用法和验收")
        for related_slug in t.get("related") or []:
            if related_slug not in slugs:
                raise SystemExit(
                    f"{path.relative_to(ROOT)}：词条 {t['slug']} 的 related 指向不存在的 slug {related_slug!r}")
        for reader_slug in t.get("readers") or []:
            if reader_slug not in reader_slugs:
                raise SystemExit(
                    f"{path.relative_to(ROOT)}：词条 {t['slug']} 的 readers 指向不存在的精读 slug {reader_slug!r}")
    return families, terms


ANALYTICS = SITE.get("analytics") or {}


def analytics_head():
    """访问统计脚本标签；未配置 code 或 provider 不认识时返回空串（整页零外部请求）。"""
    if ANALYTICS.get("provider") != "goatcounter":
        return ""
    code = str(ANALYTICS.get("code") or "").strip()
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", code):
        return ""
    return (
        '<script id="site-analytics" async '
        f'data-goatcounter="https://{code}.goatcounter.com/count" '
        "data-goatcounter-settings='{\"no_events\": true}' "
        'src="https://gc.zgo.at/count.js"></script>'
    )


def analytics_note():
    """页脚的事实描述：开了统计就不再说「无第三方脚本」。"""
    return ("仅一份匿名访问统计（GoatCounter，无 Cookie）"
            if analytics_head() else "无第三方脚本与统计")
