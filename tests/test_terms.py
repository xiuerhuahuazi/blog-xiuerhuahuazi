"""词表数据的链接与场景字段校验。"""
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

    def write(self, readers, **extra):
        data = {"families": [{"id": "game-feel", "name": "游戏手感"}],
                "terms": [term(readers=readers, **extra)]}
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

    def test_context_requires_check(self):
        self.write([], contexts=[{"title": "看板", "ask": "保留筛选"}])
        with self.assertRaisesRegex(SystemExit, "demo.*contexts"):
            config.load_terms()

    def test_complete_context_passes(self):
        context = {"title": "看板", "ask": "保留筛选", "check": "下钻返回后核对筛选"}
        self.write([], contexts=[context])
        _, terms = config.load_terms()
        self.assertEqual(terms[0]["contexts"], [context])

    def test_contrast_must_point_to_another_term(self):
        for contrast in ("demo", "missing"):
            with self.subTest(contrast=contrast):
                self.write([], contrast=contrast)
                with self.assertRaisesRegex(SystemExit, "demo.*contrast"):
                    config.load_terms()


if __name__ == "__main__":
    unittest.main()
