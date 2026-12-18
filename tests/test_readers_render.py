"""Shared reader rendering helpers + reader data integrity."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from blog import readers_render  # noqa: E402


class ReaderRenderHelpersTest(unittest.TestCase):
    def test_set_meta_description_replaces_exactly_one_line(self):
        page = '<head>\n<meta name="description" content="old">\n</head>'
        out = readers_render.set_meta_description(page, 'new & "x"')
        self.assertIn('content="new &amp; &quot;x&quot;"', out)
        self.assertEqual(out.count('meta name="description"'), 1)
        self.assertNotIn('content="old"', out)

    def test_externalize_shell_turns_styles_and_scripts_into_shared_assets(self):
        page = ('<style id="site-mast-style">a{}</style>'
                '<style id="site-nav-style">b{}</style>'
                '<script id="site-mast-script">x</script>'
                '<script id="site-a11y">y</script>'
                '<script id="site-analytics-events">z</script>')
        out = readers_render.externalize_shell(page)
        self.assertIn('href="../../assets/reader/site-mast.css"', out)
        self.assertIn('href="../../assets/reader/site-nav.css"', out)
        self.assertIn('src="../../assets/reader/site-mast.js"', out)
        self.assertIn('src="../../assets/reader/site-a11y.js"', out)
        self.assertIn('src="../../assets/track.js"', out)
        self.assertNotIn('a{}', out)
        self.assertNotIn('>x</script>', out)

    def test_no_legacy_readers_snapshot_and_no_readers_index_json(self):
        self.assertFalse((ROOT / "src" / "readers").exists(),
                         "精读 HTML 成品已不再入库；数据在 src/content/readers/<slug>/")
        self.assertFalse((ROOT / "src" / "content" / "readers.json").exists(),
                         "reader catalog 由 build 时渲染算出，不再手写 readers.json")


class ReaderDataTest(unittest.TestCase):
    def test_every_curated_slug_has_data_and_description(self):
        curated = json.loads((ROOT / "src/content/readers_curated.json").read_text(encoding="utf-8"))["readers"]
        desc = json.loads((ROOT / "src/content/reader_descriptions.json").read_text(encoding="utf-8"))
        self.assertEqual(set(curated), set(desc))
        for slug in curated:
            self.assertTrue((ROOT / "src/content/readers" / slug / "data" / "meta.json").is_file(), slug)
            self.assertTrue(list((ROOT / "src/content/readers" / slug / "data").glob("part-*.json")), slug)


if __name__ == "__main__":
    unittest.main()
