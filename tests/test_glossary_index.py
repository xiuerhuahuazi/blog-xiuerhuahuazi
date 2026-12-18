"""The full search index lives in one asset, not in every static browse page."""
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from blog.pages import (FAMILIES, TERMS, TERMS_PAGE_SIZE, TERMS_SEARCH_PATH,
                        build_terms_index, build_terms_search_index)


class GlossaryIndexTest(unittest.TestCase):
    def test_index_contains_each_term_and_only_fields_used_by_search(self):
        index = json.loads(build_terms_search_index(FAMILIES, TERMS))
        self.assertEqual(index["version"], 1)
        expected = {term["slug"]: term for term in TERMS}
        rows = [term for family in index["families"] for term in family["terms"]]
        self.assertEqual(len(rows), len(expected))
        for family in index["families"]:
            for term in family["terms"]:
                self.assertEqual(set(term), {"slug", "term", "zh", "one_line"})
                self.assertEqual(expected[term["slug"]]["family"], family["id"])
                self.assertEqual(term["term"], expected[term["slug"]]["term"])

    def test_pages_reference_same_index_and_include_only_visible_rows(self):
        last_page = (len(TERMS) + TERMS_PAGE_SIZE - 1) // TERMS_PAGE_SIZE
        def index_ref(html):
            return re.search(r'data-index="([^"]+)"', html).group(1)
        first = build_terms_index(FAMILIES, TERMS)
        last = build_terms_index(FAMILIES, TERMS, last_page)
        self.assertRegex(index_ref(first), rf"^\.\./{TERMS_SEARCH_PATH}\?v=[a-f0-9]+$")
        self.assertEqual(index_ref(last), "../../" + index_ref(first))
        for page, html in ((1, first), (last_page, last)):
            self.assertNotIn("data-glossary-catalog", html)
            expected = min(TERMS_PAGE_SIZE, len(TERMS) - (page - 1) * TERMS_PAGE_SIZE)
            self.assertEqual(len(re.findall(r'<a class="term-row" href="[^"]+"', html)), expected)
        self.assertIn('rel="next"', first)
        self.assertIn('rel="prev"', last)
