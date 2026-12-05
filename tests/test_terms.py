"""load_terms() 的回归测试：readers 指向不存在的精读时必须指出两边的 slug 并终止。"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from blog import config  # noqa: E402


def term(**over):
    t = {"slug": "demo", "term": "Demo", "zh": "演示", "family": "game-feel",
         "one_line": "一句话", "ask": "能要什么"}
    t.update(over)
    return t


class TermsReadersTest(unittest.TestCase):
    def setUp(self):
        self._old_terms = config.TERMS
        self._old_root = config.ROOT
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        # 错误消息用 relative_to(ROOT) 拼路径，测试里把 ROOT 指到临时目录
        config.ROOT = self.dir
        config.TERMS = self.dir / "terms.json"

    def tearDown(self):
        config.TERMS = self._old_terms
        config.ROOT = self._old_root

    def write(self, readers):
        data = {"families": [{"id": "game-feel", "name": "游戏手感"}],
                "terms": [term(readers=readers)]}
        config.TERMS.write_text(json.dumps(data), encoding="utf-8")

    def test_unknown_reader_slug_exits_with_both_slugs(self):
        self.write(["no-such-reader"])
        with self.assertRaises(SystemExit) as ctx:
            config.load_terms()
        msg = str(ctx.exception)
        self.assertIn("demo", msg)
        self.assertIn("no-such-reader", msg)

    def test_known_reader_slug_passes(self):
        self.write(["super-agent-design"])
        families, terms = config.load_terms()
        self.assertEqual(families[0]["id"], "game-feel")
        self.assertEqual(terms[0]["readers"], ["super-agent-design"])

    def test_empty_readers_passes(self):
        self.write([])
        _, terms = config.load_terms()
        self.assertEqual(terms[0]["slug"], "demo")


if __name__ == "__main__":
    unittest.main()
