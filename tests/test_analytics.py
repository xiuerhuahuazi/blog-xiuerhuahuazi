"""analytics_head() 的回归测试：默认关闭，配置后才出脚本。"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from blog import config  # noqa: E402


class AnalyticsTest(unittest.TestCase):
    def setUp(self):
        self._old = config.ANALYTICS

    def tearDown(self):
        config.ANALYTICS = self._old

    def test_off_when_code_empty(self):
        config.ANALYTICS = {"provider": "goatcounter", "code": ""}
        self.assertEqual(config.analytics_head(), "")
        self.assertEqual(config.analytics_note(), "无第三方脚本与统计")

    def test_off_for_unknown_provider(self):
        config.ANALYTICS = {"provider": "cloudflare", "code": "abc"}
        self.assertEqual(config.analytics_head(), "")

    def test_off_for_bad_code(self):
        config.ANALYTICS = {"provider": "goatcounter", "code": "a b"}
        self.assertEqual(config.analytics_head(), "")

    def test_snippet_when_configured(self):
        config.ANALYTICS = {"provider": "goatcounter", "code": "xiuer"}
        head = config.analytics_head()
        self.assertIn('id="site-analytics"', head)
        self.assertIn("https://xiuer.goatcounter.com/count", head)
        self.assertIn("gc.zgo.at/count.js", head)
        self.assertIn("no_events", head)
        self.assertIn("async", head)
        self.assertIn("GoatCounter", config.analytics_note())


if __name__ == "__main__":
    unittest.main()
