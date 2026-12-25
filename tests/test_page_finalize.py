import sys
import tempfile
import unittest
import json
import shutil
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from blog import page_finalize as pf
from blog.markdown import inline, convert
from blog.math_syntax import formulas
from blog import readers_render
from blog.config import ROOT

BASE="https://xiuerhuahuazi.github.io/blog-xiuerhuahuazi/"
def page(body):
    return '<!doctype html><html><head><title>test</title></head><body>'+body+'</body></html>'
def complete(source, name="index.html"):
    p=pf.Plan(source,name)
    entries=[]; names={}
    for _,_,_,matches in p.segments:
        for m in matches:
            key=(m.tex,m.display)
            if key not in names:
                names[key]=len(entries)
                entries.append({"tex":m.tex,"display":m.display})
    pf.replace_math(p,pf.render_batch(entries),names)
    return pf.finish(p),len(entries)

class NavigationTests(unittest.TestCase):
    def test_boundary(self):
        url=BASE+"readers/x/"
        for h in ["#section","?kind=note","../../notes/","/blog-xiuerhuahuazi","/blog-xiuerhuahuazi/notes/",
                  BASE+"notes/","//xiuerhuahuazi.github.io/blog-xiuerhuahuazi/notes/"]:
            self.assertEqual(pf.navigation_kind(h,url),"internal",h)
        for h in ["https://example.com/",BASE[:-1]+"-other/","/another-project/","../../../",
                  "https://xiuerhuahuazi.github.io/","https://xiuerhuahuazi.github.io.evil.test/blog-xiuerhuahuazi/"]:
            self.assertEqual(pf.navigation_kind(h,url),"external",h)
        for h in ["mailto:a@example.com","tel:123","data:image/png,x","javascript:void(0)"]:
            self.assertIsNone(pf.navigation_kind(h,url))
    def test_rewrite_only_anchors(self):
        s=page('''<a class='lnk' href="../../notes/?q=x&amp;a=y" data-link='x' target='_blank' rel='noopener'>内部</a>
<a href="https://example.com/">外部</a>
<a href="../../files/a.json" download target="_blank">下载</a>
<a href="#foo">同章</a><script>let x="<a href='#' target='_blank'>";</script>
<pre>&lt;a target="_blank"&gt;</pre>''')
        out,n=complete(s,"readers/x/index.html")
        self.assertEqual(n,0)
        self.assertIn('<a class="lnk" href="../../notes/?q=x&amp;a=y" data-link="x" rel="noopener">',out)
        self.assertIn('href="https://example.com/" target="_blank" rel="noopener"',out)
        self.assertIn('<a href="../../files/a.json" download target="_blank">',out)
        self.assertIn('<script>let x="<a href=\'#\' target=\'_blank\'>";</script>',out)
        self.assertIn('<pre>&lt;a target="_blank"&gt;</pre>',out)
    def test_no_change_byte_equal(self):
        s=page('<p>a &amp; b; price $5 and $10</p><a href="./">Home</a>')
        self.assertEqual(complete(s)[0],s)

class MathTests(unittest.TestCase):
    def test_prose(self):
        for text in (r"\(x^2\)",r"$x^2$",r"\[\frac{x}{y}\]",r"$$\sum_{i=1}^{n}i$$"):
            self.assertEqual(len(list(formulas(text))),1,text)
        for text in ("$5 and $10","$10 to $20","Price $3.",r"\$20",r"$HOME","https://foo.test/?q=$x$","$VAR/$HOME","https://foo.test/($x$)"):
            self.assertEqual(list(formulas(text)),[],text)
    def test_markdown_content(self):
        body=convert(r'行内 \(a*b*c\) 与 `$x$`。'+"\n\n"+r"$$"+"\n"+r"\begin{aligned} x&=1\\ y&=2\end{aligned}"+"\n$$",{})
        self.assertIn(r"\(a*b*c\)",body)
        self.assertIn('<code>$x$</code>',body)
        out,n=complete(page(body),"2026/12/25/note/index.html")
        self.assertEqual(n,2)
        self.assertEqual(out.count('class="katex"'),2)
        self.assertIn('class="math-block"',out)
        self.assertIn('<annotation encoding="application/x-tex">',out)
        self.assertIn('../../../../assets/katex/katex.min.css',out)
        self.assertIn('<code>$x$</code>',out)
    def test_math_before_markdown_fake_link_and_backticks(self):
        for tex in (r"\(f[x](y)\)",r"\(a\text{`foo`}\)"):
            html=inline(tex)
            self.assertNotIn("<a ",html)
            self.assertNotIn("<code>",html)
            self.assertIn('class="katex"',complete(page(html))[0])
        self.assertEqual(complete(page('<p>https://foo.test/?q=$x$ and $VAR/$HOME</p>'))[1],0)

    def test_escaped_entities_preserve_code_and_source(self):
        s=page(r'<p>\(a&lt;b\) and \(x &gt; y\)</p><pre>$$x$$</pre><script>var s="$x$";</script>')
        out,n=complete(s)
        self.assertEqual(n,2)
        self.assertIn('<pre>$$x$$</pre>',out)
        self.assertIn('<script>var s="$x$";</script>',out)
        self.assertNotIn('https://cdn',out)
    def test_forbidden_math_and_parse_error(self):
        for tex in (r"\(\href{https://x.test}{x}\)",r"\(\notARealCommand\)"):
            with self.assertRaises(SystemExit):complete(page(tex))
    def test_unclosed_display_block(self):
        with self.assertRaises(ValueError):convert("$$\nabc",{})
    def test_local_files_and_cross_contexts(self):
        # Render a real reader through the Node entry point, using a disposable content copy.
        source=ROOT/"src/content/readers/prompt-caching"
        with tempfile.TemporaryDirectory() as td:
            tmp=Path(td);root=tmp/"content";fixture=root/"prompt-caching"
            shutil.copytree(source/"data",fixture/"data")
            found=False
            for part in sorted((fixture/"data").glob("part*.json")):
                doc=json.loads(part.read_text())
                # Walk the actual chapter schema, patch only a sentence pair in the disposable fixture.
                def inject(value):
                    if isinstance(value,dict):
                        if value.get("t")=="p" and value.get("s"):
                            value["s"][0]=[r"Math \(\text{prompt caching}\) and prompt caching",r"公式 \[\frac{a}{b}\]"]
                            return True
                        return any(inject(x) for x in value.values())
                    if isinstance(value,list):return any(inject(x) for x in value)
                    return False
                if inject(doc):
                    part.write_text(json.dumps(doc,ensure_ascii=False));found=True;break
            self.assertTrue(found)
            md=json.loads((fixture/"data/meta.json").read_text())
            dist=tmp/"dist";out=dist/"readers/prompt-caching/index.html"
            with patch.object(readers_render,"READER_CONTENT",root):
                readers_render.render_one("prompt-caching",md,"test","test",out)
            (dist/"index.html").write_text(page(r"<p>$x^3$</p>"))
            n,k=pf.finalize_dist(dist)
            self.assertGreaterEqual(n,2)
            self.assertIn('class="katex"',out.read_text())
            self.assertIn('公式',out.read_text())
            self.assertIn(r"\text{prompt caching}",out.read_text())
            self.assertRegex(out.read_text(),r"data-term='prompt_caching'|data-term='[^']+'>prompt caching")
            self.assertIn('../../assets/katex/katex.min.css',out.read_text())
            self.assertTrue((dist/"assets/katex/fonts/KaTeX_Main-Regular.woff2").exists())
            self.assertTrue((dist/"assets/katex/LICENSE").exists())

if __name__=="__main__":
    unittest.main()
