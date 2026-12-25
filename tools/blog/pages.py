"""页面构建：把内容与模板拼成 dist/ 下的静态站点。

  python3 tools/build.py          # 清空 dist 后全量生成
  python3 tools/build.py --check  # 只打印页面大小，不写 dist

流程：清空 dist → 复制 src/static/ 到 dist 根 → 复制 src/readers/ 到
dist/readers/ → 写 15 个页面（含 sitemap.xml 与 robots.txt）。
"""
import argparse
import base64
import hashlib
import json
import re
import shutil
import sys
from datetime import date

from .config import (BASE, DIST, ROOT, SITE, STATIC, TEMPLATES,
                      analytics_head, analytics_note, load_terms)
from . import reader_journeys, readers_render, site_search, changelog, page_finalize
from .content import load_posts
from .links import domain, load_links
from .markdown import convert
from .reader_notes import load_notes
from .template import Templates
from .utils import abs_url, depth_of, esc, human_date, nav_html, rel, txt

FAMILIES, TERMS = load_terms()
LINKS = load_links()

# 精读的 catalog（title/blurb/pairs/…）在 build 时由 readers_render 渲染后算出，
# 不再有手写的 readers.json。以下是 main() 里 _set_reader_state() 填充的占位。
READERS = []
READER_BY_SLUG = {}
FEATURED = None
NOTES = {}
NOTE_SLUGS = set()
JOURNEYS = {}


def _set_reader_state(catalog):
    global READERS, READER_BY_SLUG, FEATURED, NOTES, NOTE_SLUGS, JOURNEYS
    READERS = catalog
    READER_BY_SLUG = {r["slug"]: r for r in READERS}
    FEATURED = next((r for r in READERS if r.get("featured")), READERS[0] if READERS else None)
    NOTES = load_notes(set(READER_BY_SLUG))
    NOTE_SLUGS = set(NOTES)
    JOURNEYS = reader_journeys.load_journeys(set(READER_BY_SLUG))
NOTE_CHIP = '<span class="chip chip-note">读后笔记</span>'
TODAY = date.today().isoformat()

T = Templates(TEMPLATES)
PARTIALS = Templates(TEMPLATES / "partials")
FAMILY_NAMES = {f["id"]: f["name"] for f in FAMILIES}
# 早期开站文，不进现在的手记主列表。以 posts JSON 的 archived 标记为准，
# 这里再按 slug 兜底（内容编辑还没加标记时也不会把它们放回主列表）。
ARCHIVED_SLUGS = {"欢迎来到我的博客", "hello-world", "ffmpeg安装教程（windows）"}


def is_archived(p):
    return bool(p.get("archived")) or p.get("slug") in ARCHIVED_SLUGS


def render_page(path, title, desc, body, *, active="", extra="", bodyclass="",
                ogtype="website", image=None, include_analytics=True):
    """填 base.html 的共享槽位，返回整份 HTML 文档。"""
    depth = depth_of(path)
    page_title = f"{title} · {SITE['name']}" if title else SITE["title"]
    ogimage = ""
    if image:
        ogimage = PARTIALS.render("og-image.html", {
            "url": f"{BASE}/{image}",
            "alt": esc(title),
        })
    tracking = analytics_head() if include_analytics else ""
    return T.render("base.html", {
        "lang": SITE["lang"], "title": esc(page_title), "desc": esc(desc),
        "author": esc(SITE["author"]), "canonical": abs_url(path.replace("index.html", "")),
        "root": rel(depth), "ogtype": ogtype, "name": esc(SITE["name"]),
        "ogimage": ogimage, "twcard": "summary_large_image" if image else "summary",
        "extra": extra, "bodyclass": bodyclass, "nav": nav_html(depth, active, path),
        "footer_nav": nav_html(depth, ""), "tagline": txt(SITE["tagline"]),
        "year": TODAY[:4], "content": body,
        "analytics": tracking, "foot_note": analytics_note() if include_analytics else "此页不启用访问统计",
        "track": (f'\n<script src="{rel(depth)}assets/track.js" defer></script>'
                  if tracking else ""),
    })


def write(path, content):
    full = DIST / path
    full.parent.mkdir(parents=True, exist_ok=True)
    full.write_text(content, encoding="utf-8")
    return len(content)


# ---------------------------------------------------------------- 组件

def meta_stats(r):
    """条目右上的体量数据：用独立的 span 呈现，不再串成一串中点。"""
    kind = r.get("format")
    if kind == "deep-guide":
        stats = ["<span>逐节导读</span>"]
    else:
        label = "短引" if kind == "excerpt" else "句对"
        stats = [f'<span>{r["pairs"]} {label}</span>']
    if r["terms"]:
        stats.append(f'<span>{r["terms"]} 术语</span>')
    stats.append(f'<span>{r["read_min"]} 分钟</span>')
    return "".join(stats)


def reader_row(r, index, href, tag="h3"):
    return PARTIALS.render("reader-row.html", {
        "num": f"{index:02d}", "tag": tag, "href": href,
        "title_zh": txt(r["title_zh"]), "title_en": txt(r["title_en"]),
        "blurb": txt(r["blurb"]),
        "category": txt(r["category"]),
        "note": NOTE_CHIP if r["slug"] in NOTE_SLUGS else "",
        "stats": meta_stats(r),
        "date": human_date(r["published"]), "date_iso": esc(r["published"]),
    })


def note_row(p, href, tag="h3"):
    tags = "".join(PARTIALS.render("tag.html", {"text": txt(t)}) for t in p["tags"])
    return PARTIALS.render("note-row.html", {
        "date": p["date"], "human_date": human_date(p["date"]),
        "tag": tag, "href": href, "title": txt(p["title"]),
        "description": txt(p["description"]), "tags": tags,
    })


def term_row(t, href, family):
    return PARTIALS.render("term-row.html", {
        "href": esc(href), "term": txt(t["term"]),
        "zh": txt(t["zh"]), "one_line": txt(t["one_line"]), "family": txt(family),
    })


def term_card(t, href):
    """首页词表的四张小卡：英文斜体 + 中文 + 一句实话 + 族名。"""
    return PARTIALS.render("term-card.html", {
        "href": esc(href), "term": txt(t["term"]), "zh": txt(t["zh"]),
        "one_line": txt(t["one_line"]), "family": txt(FAMILY_NAMES[t["family"]]),
    })


def section_head(title, count, more_href=None, more_label="全部", note=""):
    more = (PARTIALS.render("section-more.html", {"href": more_href, "label": more_label})
            if more_href else "")
    count_html = PARTIALS.render("section-count.html", {"count": count}) if count else ""
    note_html = f'<p class="sec-note">{note}</p>' if note else ""
    return PARTIALS.render("section-head.html", {
        "title": title, "count": count_html, "note": note_html, "more": more,
    })


# ---------------------------------------------------------------- 页面

def _feature_html():
    """首页「本期灯下」摊开的两页；没有 featured 时返回空串。"""
    if not FEATURED:
        return ""
    meta_items = [txt(FEATURED["category"]), f'{FEATURED["pairs"]} 句对']
    if FEATURED["terms"]:
        meta_items.append(f'{FEATURED["terms"]} 张术语卡')
    meta_items.append(f'{FEATURED["read_min"]} 分钟')
    meta = "".join(f"<li>{item}</li>" for item in meta_items)
    pairs = "".join(
        PARTIALS.render("specimen-pair.html", {
            "no": f"{i:02d}", "en": esc(p["en"]), "zh": esc(p["zh"]),
        })
        for i, p in enumerate((SITE.get("home_specimen") or [])[:2], 1)
    )
    return PARTIALS.render("feature.html", {
        "href": f'readers/{FEATURED["slug"]}/',
        "date": human_date(FEATURED["published"]),
        "org": txt(FEATURED.get("org", "")),
        "note": f'{FEATURED["pairs"]} 句对，{FEATURED["figures"]} 张图，慢慢读。',
        "title": txt(FEATURED["title_zh"]),
        "title_en": txt(FEATURED["title_en"]),
        "blurb": txt(FEATURED["blurb"]),
        "meta": meta,
        "pairs": pairs,
    })


def build_home(posts):
    total_pairs = sum(r["pairs"] for r in READERS)
    total_terms = sum(r["terms"] for r in READERS)
    latest = [r for r in READERS if not r.get("featured")][:5]
    rows = "".join(reader_row(r, i + 1, f"readers/{r['slug']}/") for i, r in enumerate(latest))
    note_rows = "".join(note_row(p, p["path"] + "/") for p in posts[:4])
    term_cards = "".join(term_card(t, f"terms/{t['slug']}/") for t in TERMS[:4])
    body = T.render("home.html", {
        "root": "", "readers": len(READERS), "pairs": f"{total_pairs:,}", "terms": total_terms,
        "notes": len(posts), "feature": _feature_html(),
        "journeys": reader_journeys.render_start(JOURNEYS, READER_BY_SLUG, ""),
        "recent": reader_journeys.render_recent(JOURNEYS, READER_BY_SLUG, "", NOTES),
        "head_readers": section_head(
            "双语书架", f"{len(READERS)} 篇 · {total_pairs:,} 句对", "readers/",
            f"全部 {len(READERS)} 篇", note="按原文发表日期排序"),
        "rows": rows,
        "head_notes": section_head(
            "技术手记", f"{len(posts)} 篇", "notes/", f"全部 {len(posts)} 篇",
            note="踩过的坑，能复现的才写下来。"),
        "note_rows": note_rows,
        "head_terms": section_head(
            "词表", f"{len(TERMS)} 个词 · {len(FAMILIES)} 族", "terms/",
            f"全部 {len(TERMS)} 个词", note="不解释词，只记每个词能让你要到什么。"),
        "term_cards": term_cards,
    })
    cover = (FEATURED or {}).get("cover") or ""
    og = f"readers/{FEATURED['slug']}/{cover}" if FEATURED and cover else None
    return render_page("index.html", "", SITE["description"], body, image=og)


def build_readers_index():
    rows = "".join(reader_row(r, i + 1, f"{r['slug']}/", tag="h2") for i, r in enumerate(READERS))
    total_pairs = sum(r["pairs"] for r in READERS)
    body = T.render("readers.html", {
        "count": len(READERS), "pairs": f"{total_pairs:,}", "rows": rows,
        "journeys": reader_journeys.render_start(JOURNEYS, READER_BY_SLUG, "../"),
        "recent": reader_journeys.render_recent(JOURNEYS, READER_BY_SLUG, "../", NOTES),
    })
    cover = (FEATURED or {}).get("cover") or ""
    og = f"readers/{FEATURED['slug']}/{cover}" if FEATURED and cover else None
    return render_page("readers/index.html", "双语书架",
                       "双语长文对照与逐节精读导读合集。", body,
                       active="readers/", image=og)


def build_notes_index(posts):
    rows = "".join(note_row(p, rel(1) + p["path"] + "/", tag="h2") for p in posts)
    body = T.render("notes.html", {"rows": rows})
    return render_page("notes/index.html", "技术手记", "系统、模型与工具的实操记录。", body,
                       active="notes/")


def build_site_search(index, count):
    revision = hashlib.sha256(index.encode()).hexdigest()[:12]
    body = T.render("search.html", {
        "index": esc(f"../{site_search.PATH}?v={revision}"), "count": count,
    })
    return render_page(
        "search/index.html", "搜索全站", "按标题、导读或关键词搜索精读、手记和词表。", body,
        extra='<meta name="robots" content="noindex, follow">'
              '<meta name="referrer" content="no-referrer">'
              '<link rel="stylesheet" href="../assets/ui-controls.css">'
              '<script src="../assets/site-search.js?v=choices-1" defer></script>',
        include_analytics=False,
    )


TERMS_PAGE_SIZE = 8
TERMS_SEARCH_PATH = "assets/glossary-index.json"


def build_terms_search_index(families, terms):
    """One compact, portable payload; do not repeat the whole catalogue in the HTML."""
    return json.dumps({
        "version": 1,
        "families": [{
            "id": family["id"], "name": family["name"], "blurb": family["blurb"],
            "terms": [{key: term[key] for key in ("slug", "term", "zh", "one_line")}
                      for term in terms if term["family"] == family["id"]],
        } for family in families],
    }, ensure_ascii=False, separators=(",", ":"))


def terms_index_path(page):
    return "terms/index.html" if page == 1 else f"terms/page/{page}/index.html"


def build_terms_index(families, terms, page=1, *, search_revision=None):
    path = terms_index_path(page)
    prefix = rel(depth_of(path))
    if search_revision is None:
        search_revision = hashlib.sha256(build_terms_search_index(families, terms).encode()).hexdigest()[:12]
    pages = max(1, (len(terms) + TERMS_PAGE_SIZE - 1) // TERMS_PAGE_SIZE)
    ordered = [t for f in families for t in terms if t["family"] == f["id"]]
    start = (page - 1) * TERMS_PAGE_SIZE
    visible = ordered[start:start + TERMS_PAGE_SIZE]

    def groups_for(items):
        groups = []
        for f in families:
            members = [t for t in items if t["family"] == f["id"]]
            if not members:
                continue
            count = sum(t["family"] == f["id"] for t in terms)
            rows = "".join(term_row(t, f"{prefix}terms/{t['slug']}/", f["name"]) for t in members)
            groups.append(PARTIALS.render("term-family.html", {
                "family": esc(f["id"]), "name": txt(f["name"]),
                "count": f"{len(members)} / {count}" if len(members) < count else str(count),
                "blurb": txt(f["blurb"]), "rows": rows,
            }))
        return "".join(groups)

    filter_buttons = []
    choices = [("", "全部主题", len(terms))] + [
        (f["id"], f["name"], sum(t["family"] == f["id"] for t in terms)) for f in families
    ]
    for key, name, count in choices:
        filter_buttons.append(PARTIALS.render("term-filter-button.html", {
            "id": esc(key), "label": txt(name), "pressed": "false" if key else "true", "count": count,
        }))

    def page_link(target, label, relation):
        if not 1 <= target <= pages:
            return f'<span>{label}</span>'
        href = prefix + terms_index_path(target).removesuffix("index.html")
        return f'<a href="{esc(href)}" rel="{relation}">{label}</a>'

    body = T.render("terms.html", {
        "root": prefix, "filter_buttons": "".join(filter_buttons),
        "groups": groups_for(visible),
        "search_index": esc(f"{prefix}{TERMS_SEARCH_PATH}?v={search_revision}"),
        "row_template": term_row(dict.fromkeys(("term", "zh", "one_line"), ""), "", ""),
        "family_template": PARTIALS.render("term-family.html",
                                          dict.fromkeys(("family", "name", "count", "blurb", "rows"), "")),
        "term_count": len(terms), "family_count": len(families),
        "page": page, "page_size": TERMS_PAGE_SIZE, "page_total": pages,
        "range_label": f"{start + 1}–{start + len(visible)} / {len(terms)}" if pages > 1 else str(len(terms)),
        "static_prev": page_link(page - 1, "上一页", "prev"),
        "static_next": page_link(page + 1, "下一页", "next"),
        "source_url": "https://x.com/poteto/status/2128224903812006072",
    })
    title = "词表" if page == 1 else f"词表 · 第 {page} 页"
    return render_page(path, title, "支持中英搜索与主题筛选的技术词表。", body, active="terms/",
                       extra=(f'<link rel="stylesheet" href="{prefix}assets/ui-controls.css">'
                              f'<link rel="stylesheet" href="{prefix}assets/glossary-compact.css?v=choices-1">'
                              f'<link rel="stylesheet" href="{prefix}assets/term-practice.css">'
                              f'<script src="{prefix}assets/glossary.js?v=choices-1" defer></script>'))


def term_neighbours(t, terms, limit=6):
    """同族优先、related 次之；一个都没有就不渲染这一块，不硬凑。"""
    by_slug = {q["slug"]: q for q in terms}
    picked, seen = [], {t["slug"]}
    for q in terms:
        if q["family"] == t["family"] and q["slug"] not in seen:
            picked.append(q)
            seen.add(q["slug"])
    for slug in t.get("related") or []:
        q = by_slug[slug]
        if q["slug"] not in seen:
            picked.append(q)
            seen.add(q["slug"])
    return picked[:limit]


def build_term(t, families, terms):
    family = next(f for f in families if f["id"] == t["family"])
    depth = depth_of(f"terms/{t['slug']}/index.html")
    sources_html = ""
    if t.get("sources"):
        rows = "".join(PARTIALS.render("term-source.html", {
            "url": esc(s["url"]), "title": txt(s["title"]),
        }) for s in t["sources"])
        sources_html = PARTIALS.render("term-sources.html", {"rows": rows})
    readers_html = ""
    if t.get("readers"):
        rows = "".join(PARTIALS.render("term-reader.html", {
            "href": rel(depth) + f"readers/{slug}/",
            "title": txt(READER_BY_SLUG[slug]["title_zh"]),
            "en": txt(READER_BY_SLUG[slug]["title_en"]),
        }) for slug in t["readers"])
        readers_html = PARTIALS.render("term-readers.html", {"rows": rows})
    chips = "".join(PARTIALS.render("term-chip.html", {
        "href": rel(depth) + f"terms/{q['slug']}/",
        "term": txt(q["term"]), "zh": txt(q["zh"]),
    }) for q in term_neighbours(t, terms))
    related_html = (PARTIALS.render("term-related.html", {"chips": chips})
                    if chips else "")
    contexts = "".join(PARTIALS.render("term-context.html", {
        "title": txt(c["title"]), "ask": txt(c["ask"]), "check": txt(c["check"]),
        "copy": esc(c["ask"] + "\n验收：" + c["check"]), "open": " open" if index == 0 else "",
    }) for index, c in enumerate(t.get("contexts") or []))
    if contexts:
        contexts = ('<section class="term-contexts" id="term-contexts"><h2>在不同场景怎么用</h2>'
                    + contexts + '</section>')
    contrast_html = ""
    if t.get("contrast"):
        contrast = next(q for q in terms if q["slug"] == t["contrast"])
        contrast_html = (f'<p class="term-contrast">同名不同义：<a href="../{esc(contrast["slug"])}/">'
                         f'{txt(contrast["zh"])}</a></p>')
    body = T.render("term.html", {
        "root": rel(depth), "family": txt(family["name"]),
        "term": txt(t["term"]), "zh": txt(t["zh"]), "one_line": txt(t["one_line"]),
        "ask": PARTIALS.render("term-ask.html", {"ask": txt(t["ask"]), "copy": esc(t["ask"])}),
        "detail": convert(t["detail"], {}),
        "sources": sources_html, "related": related_html,
        "readers": readers_html, "contexts": contexts, "contrast": contrast_html,
    })
    return render_page(f"terms/{t['slug']}/index.html", t["term"], t["one_line"],
                       body, active="terms/", bodyclass="is-term",
                       extra=f'<link rel="stylesheet" href="{rel(depth)}assets/term-practice.css">'
                       if contexts or contrast_html else "")


def build_terms_guide(path, template, title, desc):
    root = rel(depth_of(path))
    return render_page(path, title, desc, T.render(template, {"root": root}), active="terms/",
                       extra=f'<link rel="stylesheet" href="{root}assets/term-practice.css">')


def build_links(links):
    rows = "".join(PARTIALS.render("link-row.html", {
        "url": esc(l["url"]), "title": txt(l["title"]),
        "domain": txt(domain(l["url"])), "why": txt(l["why"]),
        "tags": "".join(PARTIALS.render("tag.html", {"text": txt(t)})
                        for t in l.get("tags") or []),
    }) for l in links)
    body = T.render("links.html", {
        "rows": rows,
        "list_class": "link-list is-single" if len(links) == 1 else "link-list",
        "issue_url": esc(SITE["repo"] + "/issues/new"),
    })
    return render_page("links/index.html", "外链",
                       "站外值得反复打开的地方。点开就走，不在本站中转。", body,
                       active="links/")


def build_about():
    a = SITE["about"]
    paras = "".join(PARTIALS.render("paragraph.html", {"text": txt(p)}) for p in a["paras"])
    body = T.render("about.html", {
        "lead": txt(a["lead"]), "paras": paras,
        "root": rel(1), "github": esc(SITE["github"]), "repo": esc(SITE["repo"]),
        "bilibili": esc(SITE["bilibili"]),
    })
    return render_page("about/index.html", "关于", "关于 xiuerhuahuazi 与这个站点。", body,
                       active="about/")


def related_posts(p, posts, limit=3):
    """显式 related 排前面，不够再用标签重合度补齐；同分按日期新到旧。"""
    by_slug = {q["slug"]: q for q in posts}
    picked = [by_slug[s] for s in p.get("related", [])
              if s in by_slug and s != p["slug"]][:limit]
    if len(picked) >= limit:
        return picked
    tags = set(p.get("tags", []))
    seen = {q["slug"] for q in picked}
    scored = []
    for q in posts:
        if q["slug"] == p["slug"] or q["slug"] in seen:
            continue
        shared = tags & set(q.get("tags", []))
        if shared:
            scored.append((len(shared), q["date"], q))
    scored.sort(key=lambda t: (t[0], t[1]), reverse=True)
    filled = picked + [q for _, _, q in scored[:limit - len(picked)]]
    if len(filled) < limit:
        seen = {q["slug"] for q in filled} | {p["slug"]}
        rest = sorted((q for q in posts if q["slug"] not in seen),
                      key=lambda q: q["date"], reverse=True)
        filled += rest[:limit - len(filled)]
    return filled


def prompt_html(text):
    """提示词的最小 Markdown：空行分段、**加粗**、`code`，其余按原文转义。"""
    out = []
    for block in re.split(r"\n\s*\n", text.strip()):
        block = block.strip()
        if not block:
            continue
        html = esc(block)
        html = re.sub(r"`([^`]+)`", r"<code>\1</code>", html)
        html = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html)
        out.append(f"<p>{html}</p>")
    return "".join(out)


def human_size(n):
    if n >= 1024 * 1024:
        return f"{n / 1048576:.1f} MB"
    return f"{max(1, round(n / 1024))} KB"


def _slide_html(it, depth):
    return PARTIALS.render("gallery-slide.html", {
        "src": rel(depth) + esc(it["img"]),
        "ar": it.get("ar", 1.5),
        "wide": "1" if float(it.get("ar", 1.5)) >= 1.3 else "0",
        "caption": txt(it["caption"]),
        "meta": txt(it["meta"]),
        "prompt_html": prompt_html(it["prompt"]),
        "prompt": esc(it["prompt"]),
    })


def render_figures(content, p, depth):
    """正文里的 {{fig:id}} / {{deck:group}} 换成图卡或叠卡轮播。"""
    groups = [g for g in p.get("gallery", [])]
    needles = re.findall(r"\{\{(fig|deck):([A-Za-z0-9_-]+)\}\}", content)
    if not needles:
        return content
    gmap = {g.get("id", ""): g for g in groups}
    imap = {}
    for g in groups:
        for it in g["items"]:
            key = it.get("id") or it["img"].rsplit("/", 1)[-1].rsplit(".", 1)[0]
            imap[key] = it
    for kind, key in needles:
        if kind == "fig":
            it = imap.get(key)
            if it is None:
                raise ValueError(f"未知图片 id：{key}")
            html = PARTIALS.render("figure-inline.html", {
                "src": rel(depth) + esc(it["img"]),
                "ar": it.get("ar", 1.5),
                "wide": "1" if float(it.get("ar", 1.5)) >= 1.3 else "0",
                "caption": txt(it["caption"]),
                "meta": txt(it["meta"]),
                "prompt_html": prompt_html(it["prompt"]),
                "prompt": esc(it["prompt"]),
            })
        else:
            g = gmap.get(key)
            if g is None:
                raise ValueError(f"未知图组 id：{key}")
            html = PARTIALS.render("figure-deck.html", {
                "slides": "".join(_slide_html(it, depth) for it in g["items"]),
                "count": len(g["items"]),
                "wide": "1" if max(float(i.get("ar", 1.5)) for i in g["items"]) >= 1.3 else "0",
            })
        content = content.replace("{{%s:%s}}" % (kind, key), html)
    return content


def build_post(p, prev, nxt, posts):
    archived = is_archived(p)
    if archived:
        prev, nxt = None, None
    depth = depth_of(p["path"] + "/index.html")
    content = p["content"].replace("{{ROOT}}", rel(depth))
    toc_items = [t for t in p.get("toc", []) if t.get("id")]
    if len(toc_items) >= 2:
        links = "".join(
            PARTIALS.render("toc-item.html", {
                "level": t["level"], "id": esc(t["id"]), "text": txt(t["text"]),
            })
            for t in toc_items if t["level"] == 2)
        toc = PARTIALS.render("toc.html", {"links": links})
    else:
        toc = PARTIALS.render("toc-empty.html", {})

    tags = "".join(PARTIALS.render("tag.html", {"text": txt(t)}) for t in p["tags"])
    nav_links = ""
    if prev or nxt:
        empty = PARTIALS.render("post-link-empty.html", {})
        prev_html = (PARTIALS.render("post-link.html", {
            "kind": "prev", "label": "上一篇",
            "href": rel(depth) + prev["path"] + "/", "title": txt(prev["title"]),
        }) if prev else empty)
        next_html = (PARTIALS.render("post-link.html", {
            "kind": "next", "label": "下一篇",
            "href": rel(depth) + nxt["path"] + "/", "title": txt(nxt["title"]),
        }) if nxt else empty)
        nav_links = PARTIALS.render("post-nav.html", {"prev": prev_html, "next": next_html})

    related_html = ""
    related_end_html = ""
    rel_posts = [] if archived else related_posts(p, posts)
    if rel_posts:
        dots = []
        for q in rel_posts:
            dots.append(PARTIALS.render("related-dot.html", {
                "href": rel(depth) + q["path"] + "/",
                "label": txt(q["title"]),
                "meta": txt((q["tags"][0] if q.get("tags") else "技术手记") +
                            " · " + human_date(q["date"])),
                "title": txt(q["title"]),
            }))
        dots_html = "".join(dots)
        related_html = PARTIALS.render("related.html", {
            "dots": dots_html, "root": rel(depth),
        })
        related_end_html = PARTIALS.render("related-end.html", {
            "dots": dots_html, "root": rel(depth),
        })

    prompt_modal_html = ""
    if p.get("gallery"):
        prompt_modal_html = PARTIALS.render("prompt-modal.html", {})
        content = render_figures(content, p, depth)

    files_html = ""
    if p.get("files"):
        rows = []
        for f in p["files"]:
            src = STATIC / f["href"]
            kind = f["href"].rsplit(".", 1)[-1].upper()
            body = ""
            if src.exists():
                try:
                    body = esc(src.read_text(encoding="utf-8"))
                except (UnicodeDecodeError, OSError):
                    body = ""
            rows.append(PARTIALS.render("file-row.html", {
                "href": rel(depth) + esc(f["href"]),
                "kind": kind,
                "name": txt(f["name"]),
                "desc": txt(f.get("desc", "")),
                "size": human_size(src.stat().st_size) if src.exists() else "",
                "doc": body,
            }))
        files_html = PARTIALS.render("post-files.html", {
            "items": "".join(rows),
            "note": txt(p.get("files_note",
                            "可直接下载；文中的示例地址与主机名已做脱敏。")),
        })

    archive_html = ""
    if archived:
        archive_html = PARTIALS.render("post-archive.html", {
            "date": human_date(p["date"]), "root": rel(depth),
        })

    body = T.render("post.html", {
        "root": rel(depth), "date": p["date"], "human_date": human_date(p["date"]),
        "tags": tags, "title": txt(p["title"]), "description": txt(p["description"]),
        "toc": toc, "content": content, "nav_links": nav_links,
        "related": related_html, "related_end": related_end_html,
        "prompt_modal": prompt_modal_html, "files": files_html,
        "archive": archive_html,
    })
    extra = '<meta name="robots" content="noindex, follow">' if archived else ""
    return render_page(p["path"] + "/index.html", p["title"], p["description"], body,
                       active="notes/", ogtype="article", extra=extra, bodyclass="is-post")


def build_404():
    body = T.render("404.html", {"root": ""})
    html_404 = render_page(
        "404.html", "页面不存在",
        "这一页没有通过校样——回首页或去双语书架挑一篇。", body)

    # 404 可能从任意深度被请求：把站内相对地址一律换成站点绝对地址
    def absolutize(doc):
        return re.sub(r'(href|src)="(?!https?:|mailto:|#|data:)([^"]*)"',
                      lambda m: f'{m.group(1)}="{BASE}/{m.group(2)}"', doc)
    doc = absolutize(html_404)

    # 站点样式与脚本对 404 内联：无论被部署在任意深度的未知路径下，
    # 还是在本地 dist 根直接打开 /404.html，都不再依赖站点前缀。
    assets = STATIC / "assets"
    css = (assets / "site.css").read_text(encoding="utf-8")
    js = (assets / "site.js").read_text(encoding="utf-8")
    doc = doc.replace(f'<link rel="stylesheet" href="{BASE}/assets/site.css">',
                      f"<style>{css}</style>")
    doc = doc.replace(f'<script src="{BASE}/assets/site.js" defer></script>',
                      f"<script>{js}</script>")
    track = assets / "track.js"
    if track.is_file():
        track_js = track.read_text(encoding="utf-8")
        doc = doc.replace(f'<script src="{BASE}/assets/track.js" defer></script>',
                          f"<script>{track_js}</script>")
    favicon = STATIC / "img" / "favicon.ico"
    if favicon.is_file():
        icon = base64.b64encode(favicon.read_bytes()).decode("ascii")
        doc = doc.replace(f'href="{BASE}/img/favicon.ico"',
                          f'href="data:image/x-icon;base64,{icon}"')
    return doc


def build_changelog(entries):
    body = T.render("changelog.html", changelog.render(entries))
    extra = ('<link rel="stylesheet" href="../assets/ui-controls.css">\n'
             '<link rel="stylesheet" href="../assets/changelog.css">\n'
             '<script src="../assets/changelog.js" defer></script>\n')
    return render_page("changelog/index.html", "更新日志",
                       "夜读手账面向读者的新内容、功能、优化与修复。", body,
                       active="changelog/", extra=extra)


def build_sitemap(posts, change_entries=None):
    urls = [("", "1.0"), ("readers/", "0.9"), ("terms/", "0.8"),
            ("notes/", "0.7"), ("links/", "0.5"), ("about/", "0.4"), ("changelog/", "0.5")]
    urls += [(f"readers/{r['slug']}/", "0.8") for r in READERS]
    urls += [("terms/tasks/", "0.7"), ("terms/cases/dashboard/", "0.6")]
    urls += [(f"terms/{t['slug']}/", "0.5") for t in TERMS]
    urls += [(p["path"] + "/", "0.6") for p in posts]
    updated = {"changelog/": change_entries[0]["date"]} if change_entries else {}
    for r in READERS:
        slug = r["slug"]
        explicit = JOURNEYS.get("updates", {}).get(slug, {}).get("date", "")
        note = NOTES.get(slug, {}).get("updated", "")
        if stamp := max(explicit, note):
            updated[f"readers/{slug}/"] = stamp
    def entry(url, priority):
        lastmod = f"<lastmod>{updated[url]}</lastmod>" if url in updated else ""
        return f"<url><loc>{abs_url(url)}</loc>{lastmod}<priority>{priority}</priority></url>"
    items = "".join(entry(url, priority) for url, priority in urls)
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{items}</urlset>\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    change_entries = changelog.load_entries()
    all_posts = load_posts()
    posts = [p for p in all_posts if not is_archived(p)]

    if args.check:
        _set_reader_state(readers_render.check_catalog())
    else:
        # 防御性检查：只有仓库根下的 dist 才允许被整个删除
        if DIST.name != "dist" or DIST.parent != ROOT:
            sys.exit(f"拒绝清空 {DIST}：dist 必须是仓库根下的 dist 目录")
        if DIST.exists():
            shutil.rmtree(DIST)
        DIST.mkdir()
        shutil.copytree(STATIC, DIST, dirs_exist_ok=True)
        _set_reader_state(readers_render.render_to(DIST))
        if NOTES:
            print(f"注入读后笔记 {len(NOTES)} 篇")

    if not READERS:
        sys.exit("src/content/readers/ 为空：先跑 tools/sync_readers.py 同步精读数据")

    pages = []
    pages.append(("index.html", build_home(posts)))
    pages.append(("readers/index.html", build_readers_index()))
    pages.append(("notes/index.html", build_notes_index(posts)))
    directory = site_search.build_index(READERS, posts, TERMS, FAMILY_NAMES)
    pages.append(("search/index.html", build_site_search(directory, len(READERS) + len(posts) + len(TERMS))))
    search_index = build_terms_search_index(FAMILIES, TERMS)
    search_revision = hashlib.sha256(search_index.encode()).hexdigest()[:12]
    for page in range(1, max(1, (len(TERMS) + TERMS_PAGE_SIZE - 1) // TERMS_PAGE_SIZE) + 1):
        pages.append((terms_index_path(page), build_terms_index(FAMILIES, TERMS, page, search_revision=search_revision)))
    for path, template, title, desc in [
        ("terms/tasks/index.html", "terms-tasks.html", "按任务找词", "从手头的任务出发，找到说法和验收示例。"),
        ("terms/cases/dashboard/index.html", "terms-case-dashboard.html", "同一个经营看板，怎么讲清楚",
         "用模拟场景从产品、数据、交互和研发协作四种视角写清看板原型。"),
    ]:
        pages.append((path, build_terms_guide(path, template, title, desc)))
    for t in TERMS:
        pages.append((f"terms/{t['slug']}/index.html", build_term(t, FAMILIES, TERMS)))
    pages.append(("links/index.html", build_links(LINKS)))
    pages.append(("about/index.html", build_about()))
    pages.append(("changelog/index.html", build_changelog(change_entries)))
    active_index = {p["slug"]: i for i, p in enumerate(posts)}
    for p in all_posts:
        if is_archived(p):
            pages.append((p["path"] + "/index.html", build_post(p, None, None, [])))
            continue
        i = active_index[p["slug"]]
        prev = posts[i + 1] if i + 1 < len(posts) else None
        nxt = posts[i - 1] if i > 0 else None
        pages.append((p["path"] + "/index.html", build_post(p, prev, nxt, posts)))
    pages.append(("404.html", build_404()))
    pages.append(("sitemap.xml", build_sitemap(posts, change_entries)))
    pages.append(("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n"))

    if args.check:
        for path, content in pages:
            print(f"{len(content):8d}  {path}")
        print("共", len(pages), "个页面（未写入）")
        return

    for path, content in pages:
        write(path, content)

    write(TERMS_SEARCH_PATH, search_index)
    write(site_search.PATH, directory)
    formula_pages, unique_math = page_finalize.finalize_dist(DIST)
    print(f"KaTeX 构建期：{formula_pages} 个公式页面 / {unique_math} 种公式")

    print("生成", len(pages), "个页面")
    total = sum(len(c) for _, c in pages)
    print(f"HTML 合计 {total/1024:.0f} KB")


if __name__ == "__main__":
    main()
