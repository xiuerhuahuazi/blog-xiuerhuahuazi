"""Shared reader rendering helpers + reader data integrity."""
import json
import shutil
import tempfile
from unittest.mock import patch
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from blog import readers_render  # noqa: E402


class ReaderRenderHelpersTest(unittest.TestCase):
    def test_wording_change_does_not_change_catalog_stats(self):
        slug = "rethinking-claude-code-best-practices"
        meta = json.loads((readers_render.READER_CONTENT / slug / "data/meta.json")
                          .read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as work:
            tmp = Path(work)
            build_dir = tmp / "builder"
            shutil.copytree(readers_render.BUILD_MJS.parent, build_dir)
            builder = build_dir / "build.mjs"
            source = builder.read_text(encoding="utf-8")
            base = readers_render.render_one(slug, meta, "", "", tmp / "baseline.html")
            self.assertGreater(base["pairs"], 0)
            builder.write_text(source.replace("逐句对照 <i>", "句对 <i>"), encoding="utf-8")
            page = tmp / "index.html"
            with patch.object(readers_render, "BUILD_MJS", builder):
                stats = readers_render.render_one(slug, meta, "", '新 & "description"', page,
                                                  '<section id="fixture-note"></section>')

            rendered = page.read_text(encoding="utf-8")
            self.assertIn(f"句对 <i>{base['pairs']}</i>", rendered)
            self.assertIn('content="新 &amp; &quot;description&quot;"', rendered)
            self.assertIn('class="cell en" lang="en"', rendered)
            self.assertIn('<section id="fixture-note"></section>\n<section class="reader-feedback"', rendered)
            self.assertIn('data-reader-feedback', rendered)
            self.assertIn('/issues/new?', rendered)
            for cls in ('h-en', 'h3-en', 'th-en', 'td-en'):
                self.assertIn(f'class="{cls}" lang="en"', rendered.replace("class='h3-en'", 'class="h3-en"'))
            self.assertIn('<style id="site-note-style">', rendered)
            self.assertEqual(stats, base)

    def test_chapter_slot_is_outside_source_and_rejects_unknown_anchors(self):
        slug = "rethinking-claude-code-best-practices"
        meta = json.loads((readers_render.READER_CONTENT / slug / "data/meta.json").read_text())
        with tempfile.TemporaryDirectory() as work:
            page = Path(work) / "index.html"
            readers_render.render_one(slug, meta, "", "", page)
            base = page.read_text()
            marker = '<aside class="new-chapter-card"></aside>'
            readers_render.render_one(slug, meta, "", "", page, chapter_followups={'s-check': marker})
            updated = page.read_text()
            self.assertEqual(updated.replace("\n" + marker, ""), base)
            start = updated.index('<section class="sec" id="s-check">')
            end = updated.index("</section>", start) + len("</section>")
            self.assertTrue(updated[end:].startswith("\n" + marker))
            self.assertIn('data-mode="both" class="on" aria-pressed="true"', updated)
            buttons = updated.split('id="modeSeg"', 1)[1].split('</div>', 1)[0]
            self.assertEqual(buttons.count('aria-pressed="true"'), 1)
            self.assertEqual(buttons.count('aria-pressed="false"'), 2)
            with self.assertRaisesRegex(SystemExit, 'Invalid chapter followup site slot'):
                readers_render.render_one(slug, meta, "", "", page, chapter_followups={'s-missing': marker})

    def test_chapter_card_style_survives_asset_extraction(self):
        with tempfile.TemporaryDirectory() as work:
            readers_render.write_shared_assets(Path(work))
            mast = (Path(work) / "assets/reader/site-mast.css").read_text()
            self.assertIn(".reader-chapter-next a{", mast)
            self.assertIn("min-height:44px", mast.split(".reader-chapter-next a{", 1)[1].split("}", 1)[0])
            self.assertNotIn("</style>", mast)

    def test_parse_stats_rejects_render_output_or_bad_payload(self):
        for output in (
            '<span>逐句对照 <i>8</i> 句</span>',
            '{"schema":2,"stats":{"words":10,"chars":10,"pairs":2}}',
            '{"schema":true,"stats":{"words":10,"chars":10,"pairs":2}}',
            '{"schema":1,"stats":{"words":10,"chars":10}}',
            '{"schema":1,"stats":{"words":10,"chars":10,"pairs":true}}',
            '{"schema":1,"stats":{"words":-1,"chars":10,"pairs":2}}',
        ):
            with self.subTest(output=output), self.assertRaisesRegex(SystemExit, "bad-reader:"):
                readers_render.parse_stats(output, "bad-reader")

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
