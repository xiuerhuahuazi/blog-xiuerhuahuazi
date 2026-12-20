"""精读站点外壳资源与显式插槽。

插槽资源从 src/templates/readers-shell/ 读取；由 readers_render 传给 Node builder。
"""
import html
from urllib.parse import urlencode

from .config import BASE, SITE, STATIC, TEMPLATES, analytics_head
from .template import Templates

SHELL = TEMPLATES / "readers-shell"
SHELL_T = Templates(SHELL)


def read(name):
    return (SHELL / name).read_text(encoding="utf-8")


NAV_MARK = "<!-- site-nav -->"
NAV_STYLE = read("nav.css")
NAV_LINK = NAV_MARK + read("nav.html")

A11Y_SCRIPT = read("a11y.js")

# 行为埋点（外链点击、阅读深度）：与站内页面共用同一份源码
TRACK_JS = (STATIC / "assets" / "track.js").read_text(encoding="utf-8")

MAST_MARK = "<!-- site-mast -->"
MAST_BOOT = read("mast-boot.html")
MAST_STYLE = read("mast.css")
MAST_HTML = MAST_MARK + read("mast.html")
MAST_SCRIPT = read("mast.js")
NOTE_CSS = read("note.css")


def site_slots(slug: str, title: str, desc: str, cover: str,
               description: str, asset_base: str, note: str = "") -> dict[str, str]:
    """按模板插槽生成站点外壳；不检查或重写正文 HTML。"""
    url = f"{BASE}/readers/{slug}/"
    canonical = SHELL_T.render("canonical.html", {"url": url})
    image = (SHELL_T.render("og-image.html", {"url": f"{url}media/{cover}"})
             if cover else "")
    og = SHELL_T.render("og.html", {
        "site_name": html.escape(SITE["name"]),
        "title": html.escape(title),
        "desc": html.escape(desc),
        "url": url,
        "image": image,
        "card": "summary_large_image" if cover else "summary",
    })
    head = "\n".join((
        MAST_BOOT,
        f'<link rel="stylesheet" id="site-mast-style" href="{asset_base}site-mast.css">',
        f'<link rel="stylesheet" id="site-nav-style" href="{asset_base}site-nav.css">',
        canonical,
    )) + "\n" + og + (NOTE_CSS + "\n" if note else "")
    scripts = [
        f'<script id="site-mast-script" src="{asset_base}site-mast.js"></script>',
        f'<script id="site-a11y" src="{asset_base}site-a11y.js"></script>',
        '<script src="../../assets/reader-share.js" defer></script>',
        '<script src="../../assets/reader-experience.js" defer></script>',
    ]
    if snippet := analytics_head():
        scripts.extend((snippet,
                        '<script id="site-analytics-events" src="../../assets/track.js"></script>'))
    issue_url = SITE["repo"] + "/issues/new?" + urlencode({
        "title": f"精读反馈：{title}",
        "body": f"文章：{url}\n\n问题（译文 / 链接 / 其他）：\n\n原句或位置：\n\n建议（可选）：\n",
    })
    feedback = SHELL_T.render("feedback.html", {"url": html.escape(issue_url, quote=True)})
    return {
        "description": html.escape(description, quote=True),
        "head": head,
        "bodyStart": MAST_HTML + "\n",
        "topbarStart": NAV_LINK + "\n    ",
        "bodyEnd": "\n".join(scripts) + "\n",
        "note": note + "\n" + feedback + "\n",
    }
