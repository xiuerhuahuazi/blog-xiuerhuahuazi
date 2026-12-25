"""Browser regression for the real math article and disposable wide formulas.

Run after build: python3 tools/check_math_layout.py --browser /path/to/chromium
Requires Python Playwright; uses an existing browser, never contacts external URLs.
"""
import argparse
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import tempfile
import re
import threading

from playwright.sync_api import sync_playwright

from blog.config import DIST
from blog.page_finalize import render_batch

POST = "2026/12/25/consumer-local-inference/"
READER = "readers/seeing-like-an-agent/"
SHORT_TEX = {"L", "H_{KV}", "d", "b", r"T_{\mathrm{effective}}"}
MATRIX = r"\begin{pmatrix}" + "&".join(["1234567890"] * 12) + r"\end{pmatrix}"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def fixture():
    formulas = [dict(tex=MATRIX, display=display) for display in (False, True)]
    rendered = render_batch(formulas)
    assert all("html" in item for item in rendered)
    return (
        '<span id="qa-inline">长行内公式 <span class="math-inline">' +
        rendered[0]["html"] + '</span> 末尾。</span>' +
        '<span id="qa-block"><span class="math-block" tabindex="0">' +
        rendered[1]["html"] + '</span></span>'
    )


def no_page_overflow(page):
    assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")


def no_short_scroll(page):
    data = page.locator(".math-inline").evaluate_all(
        """els => els.map(e => ({
          tex:e.querySelector('annotation').textContent,
          client:e.clientWidth, scroll:e.scrollWidth,
          visible:e.getBoundingClientRect().height > 0 && getComputedStyle(e).visibility === 'visible',
          height:e.clientHeight, scrollHeight:e.scrollHeight
        }))"""
    )
    assert {item["tex"] for item in data} == SHORT_TEX, data
    for item in data:
        assert item["client"] > 0 and item["visible"], item
        assert item["client"] == item["scroll"], item
        assert item["height"] == item["scrollHeight"], item
    assert page.evaluate(
        "Array.from(document.fonts).some(f=>f.status==='loaded' && f.family.includes('KaTeX'))"
    )
    no_page_overflow(page)


def wide_scroll(page):
    no_page_overflow(page)
    for selector in ("#qa-inline .math-inline", "#qa-block .math-block"):
        measured = page.locator(selector).evaluate(
            """e => {
              e.scrollLeft=0;
              const start=e.scrollLeft;
              const width=e.scrollWidth, client=e.clientWidth;
              const first=e.querySelector('.katex-html').getBoundingClientRect();
              const left=e.getBoundingClientRect().left;
              e.scrollLeft=width;
              const end=e.scrollLeft;
              const last=e.querySelector('.katex-html').getBoundingClientRect();
              const box=e.getBoundingClientRect();
              return {start,end,width,client,first:first.left,left,last:last.right,edge:box.right};
            }"""
        )
        assert measured["width"] > measured["client"], measured
        assert measured["end"] > 0 and abs(measured["end"] - (measured["width"] - measured["client"])) <= 1, measured
        assert measured["start"] == 0 and measured["first"] >= measured["left"] - 1, measured
        assert measured["last"] <= measured["edge"] + 1, measured
        no_page_overflow(page)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--browser", help="Existing Chromium/Chrome executable; omit for Playwright-installed Chromium")
    parser.add_argument("--artifacts", type=Path, help="Optional screenshots from the real note")
    args = parser.parse_args()
    if args.artifacts:
        args.artifacts.mkdir(parents=True, exist_ok=True)
    extra = fixture()
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp)/"blog-xiuerhuahuazi").symlink_to(DIST, target_is_directory=True)
        server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=tmp))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{server.server_port}/blog-xiuerhuahuazi/"
        post = (DIST/POST/"index.html").read_text(encoding="utf-8")
        reader = (DIST/READER/"index.html").read_text(encoding="utf-8")
        # Insert test matrices into the real post's prose and the real reader's two-column text.
        assert '<div class="prose" id="article">' in post
        with_wide = post.replace('<div class="prose" id="article">', '<div class="prose" id="article"><p>'+extra+'</p>', 1)
        match = re.search(r'<span class="s" data-k="[^"]+">', reader)
        assert match
        reader_fixture = reader[:match.end()] + extra + reader[match.end():]
        reader_fixture = reader_fixture.replace("</head>", '<link rel="stylesheet" href="../../assets/katex/katex.min.css"><link rel="stylesheet" href="../../assets/math.css"></head>', 1)
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=args.browser,
                    args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-features=OverlayScrollbar"],
                    ignore_default_args=["--hide-scrollbars"])
                for width in (320, 390, 768, 1440):
                    for js in (True, False):
                        for dpr in (1, 2):
                            context = browser.new_context(viewport={"width":width,"height":900}, java_script_enabled=js, device_scale_factor=dpr)
                            def route(r):
                                url = r.request.url
                                if url == base+POST+"?qa-wide":
                                    r.fulfill(body=with_wide, content_type="text/html")
                                elif url == base+READER+"?qa-wide":
                                    r.fulfill(body=reader_fixture, content_type="text/html")
                                elif url.startswith(base):
                                    r.continue_()
                                else:
                                    r.abort()
                            context.route("**/*", route)
                            page = context.new_page()
                            page.goto(base+POST)
                            page.evaluate("document.fonts.ready")
                            no_short_scroll(page)
                            if args.artifacts and js and dpr==1 and width in (390,1440):
                                page.locator(".math-inline").nth(1).scroll_into_view_if_needed()
                                page.screenshot(path=str(args.artifacts/f"math-fixed-{width}.png"))
                                page.locator(".math-inline").last.scroll_into_view_if_needed()
                                page.screenshot(path=str(args.artifacts/f"math-fixed-cost-{width}.png"))
                            for path in (POST, READER):
                                page.goto(base+path+"?qa-wide")
                                page.evaluate("document.fonts.ready")
                                wide_scroll(page)
                            context.close()
                            print(f"PASS {width}px JS={js} DPR={dpr}", flush=True)
                browser.close()
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
