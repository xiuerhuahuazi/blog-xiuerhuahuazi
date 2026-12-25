"""One byte-preserving static HTML pass for normal navigation and TeX.

Only actual anchor start tags and eligible body text nodes are considered.
No runtime click interceptor or text/HTML reserialization of unaffected pages.
"""
from html.parser import HTMLParser
from html import escape, unescape
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote
import json
import posixpath
import shutil
import subprocess

from .config import ROOT, BASE
from .math_syntax import formulas

SKIP_MATH = {"pre","code","script","style","textarea","math","svg","kbd","samp","a","template","noscript"}
def project_relative_path(parsed, base=BASE):
    """Normalise a URL path before both classification and filesystem lookup."""
    root=urlsplit(base)
    try:
        default_port=443 if parsed.scheme=="https" else 80
        if parsed.hostname!=root.hostname or parsed.port not in (None,default_port):
            return None
    except ValueError:
        return None
    path=posixpath.normpath(unquote(parsed.path or "/"))
    root_path=root.path.rstrip("/")
    if path==root_path:return ""
    if path.startswith(root_path+"/"):return path[len(root_path)+1:]
    return None


def navigation_kind(href, page_url, base=BASE):
    if href is None:
        return None
    href = href.strip()
    if href.startswith(("#", "?")) or not href:
        return "internal"
    try:
        parsed = urlsplit(urljoin(page_url, href))
        if parsed.scheme not in ("http","https"):
            return None
        if project_relative_path(parsed,base) is not None:
            return "internal"
        return "external"
    except ValueError:
        return None

def updated_anchor(attrs, page_url):
    data = dict(attrs)
    if "download" in data:
        return None
    kind = navigation_kind(data.get("href"), page_url)
    if kind is None:
        return None
    if kind == "internal":
        if "target" not in data:
            return None
        return [(k,v) for k,v in attrs if k != "target"]
    rel = (data.get("rel") or "").split()
    if data.get("target") == "_blank" and "noopener" in rel:
        return None
    rel = list(dict.fromkeys(rel+["noopener"]))
    return [(k,v) for k,v in attrs if k not in ("target","rel")] + [("target","_blank"),("rel"," ".join(rel))]

def serialize_anchor(attrs):
    return "<a" + "".join(" "+k if v is None else ' '+k+'="'+escape(v,quote=True)+'"' for k,v in attrs) + ">"

class Plan(HTMLParser):
    def __init__(self, source, relpath):
        super().__init__(convert_charrefs=False)
        self.source, self.relpath = source, str(relpath)
        self.page_url = BASE + "/" + self.relpath.replace("index.html","")
        self.lines = [0]
        self.lines.extend(i+1 for i,c in enumerate(source) if c=="\n")
        self.replacements = []
        self.segments = []
        self.pending = None
        self.in_body = False
        self.blocked = []
        self.feed(source)
        self.flush(len(source))
        self.close()
    def position(self):
        line,col = self.getpos()
        return self.lines[line-1]+col
    def flush(self,end):
        if self.pending is None:
            return
        start=self.pending
        self.pending=None
        raw=self.source[start:end]
        # Entity references are decoded exactly once for TeX parsing;
        # unaffected text keeps its exact bytes.
        decoded=unescape(raw)
        try:
            matches=list(formulas(decoded,strict=True))
        except ValueError as exc:
            raise SystemExit(f"{self.relpath}: {exc}") from exc
        if matches:
            self.segments.append((start,end,decoded,matches))
    def handle_starttag(self,tag,attrs):
        pos=self.position()
        self.flush(pos)
        if tag=="a":
            revised=updated_anchor(attrs,self.page_url)
            if revised is not None:
                self.replacements.append((pos,pos+len(self.get_starttag_text()),serialize_anchor(revised)))
        if tag=="body":self.in_body=True
        if tag in SKIP_MATH:self.blocked.append(tag)
    def handle_startendtag(self,tag,attrs):
        self.flush(self.position())
        if tag=="a":
            revised=updated_anchor(attrs,self.page_url)
            if revised is not None:
                pos=self.position()
                self.replacements.append((pos,pos+len(self.get_starttag_text()),serialize_anchor(revised)))
    def handle_endtag(self,tag):
        self.flush(self.position())
        if tag=="body":self.in_body=False
        if tag in self.blocked:
            # Discard matching blocked region and any malformed descendants.
            j=len(self.blocked)-1-self.blocked[::-1].index(tag)
            del self.blocked[j:]
    def text(self):
        if self.in_body and not self.blocked and self.pending is None:
            self.pending=self.position()
    def handle_data(self,data):self.text()
    def handle_entityref(self,name):self.text()
    def handle_charref(self,name):self.text()
    def handle_comment(self,data):self.flush(self.position())
    def handle_decl(self,decl):self.flush(self.position())
    def handle_pi(self,data):self.flush(self.position())

def render_batch(entries):
    if not entries:
        return []
    if not (ROOT/"node_modules/katex/package.json").exists():
        raise SystemExit("缺少 KaTeX 构建依赖：先在仓库根目录运行 npm ci --ignore-scripts")
    p=subprocess.run(["node",str(ROOT/"tools/math-render.cjs")],input=json.dumps(entries,ensure_ascii=False),text=True,encoding="utf-8",capture_output=True)
    if p.returncode:
        raise SystemExit("KaTeX 构建失败：\n"+p.stderr[-1000:])
    try:
        results=json.loads(p.stdout)
        assert isinstance(results,list) and len(results)==len(entries)
        assert all(isinstance(r,dict) and (isinstance(r.get("html"),str) ^ isinstance(r.get("error"),str)) for r in results)
    except (ValueError,AssertionError):
        raise SystemExit("KaTeX 返回无效协议")
    return results

def replace_math(plan, results, names):
    for start,end,text,matches in plan.segments:
        parts=[];cursor=0
        for m in matches:
            parts.append(escape(text[cursor:m.start],quote=False))
            r=results[names[(m.tex,m.display)]]
            if "error" in r:
                raise SystemExit(f"{plan.relpath}: 公式 {m.tex[:100]!r}: {r['error']}")
            cls="math-block" if m.display else "math-inline"
            attrs=' tabindex="0" aria-label="数学公式，可横向滚动"' if m.display else ""
            parts.append(f'<span class="{cls}"{attrs}>'+r["html"]+"</span>")
            cursor=m.end
        parts.append(escape(text[cursor:],quote=False))
        plan.replacements.append((start,end,"".join(parts)))
    if plan.segments:
        # One versioned local stylesheet on each formula page, no browser JS.
        index=plan.source.lower().find("</head>")
        if index<0:raise SystemExit(f"{plan.relpath}: 缺少公式样式插槽")
        root="../"*plan.relpath.count("/")
        plan.replacements.append((index,index,f'<link rel="stylesheet" href="{root}assets/katex/katex.min.css">\n<link rel="stylesheet" href="{root}assets/math.css">\n'))

def finish(plan):
    output=plan.source
    last=len(output)+1
    for start,end,value in sorted(plan.replacements,reverse=True):
        if end>last:raise SystemExit(f"{plan.relpath}: 生成转换重叠")
        output=output[:start]+value+output[end:]
        last=start
    return output

def finalize_dist(dist:Path):
    plans=[]
    names={}
    entries=[]
    for path in sorted(dist.rglob("*.html")):
        # Downloadable standalone documents/assets are not site pages.
        relative=path.relative_to(dist)
        if relative.parts[0] in {"assets","files","img"}:continue
        plan=Plan(path.read_text(encoding="utf-8"),relative.as_posix())
        if plan.segments or plan.replacements:plans.append((path,plan))
        for _,_,_,matches in plan.segments:
            for m in matches:
                key=(m.tex,m.display)
                if key not in names:
                    names[key]=len(entries)
                    entries.append({"tex":m.tex,"display":m.display})
    results=render_batch(entries)
    if entries:
        src=ROOT/"node_modules/katex/dist"
        target=dist/"assets/katex"
        target.mkdir(parents=True,exist_ok=True)
        shutil.copy2(src/"katex.min.css",target/"katex.min.css")
        shutil.copytree(src/"fonts",target/"fonts",dirs_exist_ok=True)
        shutil.copy2(ROOT/"node_modules/katex/LICENSE",target/"LICENSE")
    formula_pages=0
    for path,plan in plans:
        replace_math(plan,results,names)
        if plan.segments:formula_pages+=1
        path.write_text(finish(plan),encoding="utf-8")
    return formula_pages,len(entries)
