"""Reader card counters use truthful labels for complete and excerpt formats."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from blog.reader_shell import hero_numbers


class ReaderShellStatsTest(unittest.TestCase):
    def test_full_reader_stats(self):
        page = "<span>原文 1,200 词</span><span>中文 3,451 字</span><span>逐句对照 <i>42</i> 句</span>"
        self.assertEqual(hero_numbers(page), {"words": 1200, "chars": 3451, "pairs": 42})

    def test_excerpt_stats_without_full_article_counts(self):
        page = "<span>英文短引 18 词</span><span>双语短引 <i>4</i> 处</span>"
        self.assertEqual(hero_numbers(page), {"words": 18, "chars": 0, "pairs": 4})
