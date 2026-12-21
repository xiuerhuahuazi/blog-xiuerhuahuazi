"""Reading paths, metadata search and honest modification dates."""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from blog import pages, reader_journeys, site_search


class ReaderJourneysTest(unittest.TestCase):
    def test_real_routes_reference_catalog_and_use_anchors(self):
        curated = json.loads((pages.ROOT / 'src/content/readers_curated.json').read_text())['readers']
        data = reader_journeys.load_journeys(set(curated))
        self.assertEqual(len(data['journeys']), 3)
        rows = {slug: {'title_zh': f'<{slug}>'} for slug in curated}
        home = reader_journeys.render_start(data, rows, '../')
        self.assertIn('../readers/rethinking-claude-code-best-practices/#s-check', home)
        self.assertIn('&lt;shipping-with-claude-code&gt;', home)
        self.assertIn('../search/', home)
        self.assertEqual(home.count('data-route-start='), 3)
        self.assertIn('data-route-next="../readers/shipping-with-claude-code/"', home)
        next_html = reader_journeys.render_followup(
            data, 'rethinking-claude-code-best-practices', {s: v['title_zh'] for s, v in rows.items()})
        self.assertIn('../../readers/shipping-with-claude-code/', next_html)
        self.assertIn('data-route-followup', next_html)

    def test_chapter_followup_reuses_first_anchored_route(self):
        curated = json.loads((pages.ROOT / 'src/content/readers_curated.json').read_text())['readers']
        data = reader_journeys.load_journeys(set(curated))
        titles = {slug: f'<{slug}>' for slug in curated}
        cards = reader_journeys.render_chapter_followups(
            data, 'rethinking-claude-code-best-practices', titles)
        self.assertEqual(set(cards), {'s-check'})
        self.assertIn('../../readers/shipping-with-claude-code/', cards['s-check'])
        self.assertIn('data-route-followup', cards['s-check'])
        self.assertIn('&lt;shipping-with-claude-code&gt;', cards['s-check'])
        self.assertNotIn('claude-code-review/', cards['s-check'])
        self.assertEqual(reader_journeys.render_chapter_followups(data, 'building-effective-agents', titles), {})

    def test_bad_config_fails_loudly(self):
        data = {'journeys': [], 'related': {'a': [{'reader': 'a', 'label': 'self'}]}, 'updates': {}}
        with patch.object(reader_journeys, 'SOURCE') as source:
            source.read_text.return_value = json.dumps(data)
            source.name = 'fixture.json'
            with self.assertRaisesRegex(SystemExit, '未知、重复或指向本身'):
                reader_journeys.load_journeys({'a'})

    def test_sitemap_uses_editorial_dates_and_omits_unknown_dates(self):
        with patch.multiple(pages, READERS=[{'slug': 'known'}, {'slug': 'unknown'}],
                            JOURNEYS={'updates': {'known': {'date': '2026-11-02'}}},
                            NOTES={'known': {'updated': '2026-12-01'}}):
            entries = {node.findtext('{*}loc'): node.findtext('{*}lastmod')
                       for node in ET.fromstring(pages.build_sitemap([]))}
        self.assertEqual(entries[pages.BASE + '/readers/known/'], '2026-12-01')
        self.assertIsNone(entries[pages.BASE + '/readers/unknown/'])
        self.assertIsNone(entries[pages.BASE + '/'])

    def test_search_represents_all_three_types_with_encoded_local_paths(self):
        data = json.loads(site_search.build_index(
            [{'slug': 'sample', 'title_zh': '精读', 'title_en': 'Reader', 'blurb': '摘要', 'category': '工程'}],
            [{'path': '2026/12/01/中文', 'title': '手记', 'tags': ['Ollama'], 'description': '摘要'}],
            [{'slug': 'kpi', 'zh': '关键绩效指标', 'term': 'KPI', 'one_line': '定义', 'family': 'business'}],
            {'business': '经营'}))
        self.assertEqual(data['version'], 1)
        self.assertEqual([r['kind'] for r in data['rows']], ['reader', 'note', 'term'])
        self.assertEqual(data['rows'][1]['path'], '2026/12/01/%E4%B8%AD%E6%96%87/')
        self.assertEqual(data['rows'][1]['detail'], 'Ollama')

    def test_search_does_not_load_analytics_or_forward_a_referrer(self):
        with patch.object(pages, 'analytics_head', return_value='<script id="analysis-sentinel"></script>'):
            doc = pages.build_site_search('{}', 0)
            self.assertNotIn('analysis-sentinel', doc)
            self.assertNotIn('assets/track.js', doc)
            self.assertIn('<meta name="referrer" content="no-referrer">', doc)

    def test_search_choices_are_visible_controls_with_one_default(self):
        doc = pages.build_site_search('{}', 0)
        self.assertNotIn('<select', doc)
        self.assertEqual(doc.count('data-search-kind='), 4)
        self.assertEqual(doc.count('data-search-kind="" aria-pressed="true"'), 1)
        self.assertIn('aria-labelledby="search-filter-label"', doc)
