"""Run the real client-side search logic against the generated catalog."""
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from blog import pages, site_search


class SiteSearchRuntimeTest(unittest.TestCase):
    def test_query_equivalence_and_fail_open_navigation(self):
        index = site_search.build_index(
            [{'slug': 'shipping-with-claude-code', 'title_zh': 'PR 实操', 'title_en': 'Shipping with Claude Code',
              'blurb': '验证', 'category': '工程'}], [], pages.TERMS, pages.FAMILY_NAMES,
        )
        result = subprocess.run(
            ['node', str(ROOT / 'tests/test_site_search_browser_logic.js'), str(ROOT)],
            input=index, encoding="utf-8", capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
