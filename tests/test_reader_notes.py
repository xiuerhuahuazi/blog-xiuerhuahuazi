"""load_notes() 的回归测试：未知 slug、空笔记与字段类型。"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from blog import config  # noqa: E402
from blog.reader_notes import load_notes  # noqa: E402


class ReaderNotesTest(unittest.TestCase):
    def setUp(self):
        self._old_notes = config.READER_NOTES
        self._old_root = config.ROOT
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        config.ROOT = self.dir
        config.READER_NOTES = self.dir / "reader_notes.json"

    def tearDown(self):
        config.READER_NOTES = self._old_notes
        config.ROOT = self._old_root

    def write(self, notes):
        config.READER_NOTES.write_text(
            json.dumps({"notes": notes}, ensure_ascii=False), encoding="utf-8")

    def test_unknown_slug_exits_with_slug_and_file(self):
        self.write({"no-such-reader": {"understood": ["一条结论"]}})
        with self.assertRaises(SystemExit) as ctx:
            load_notes({"known-reader"})
        msg = str(ctx.exception)
        self.assertIn("no-such-reader", msg)
        self.assertIn("reader_notes.json", msg)

    def test_empty_notes_passes(self):
        self.write({})
        self.assertEqual(load_notes({"known-reader"}), {})

    def test_missing_file_passes(self):
        self.assertEqual(load_notes({"known-reader"}), {})

    def test_understood_as_string_exits(self):
        self.write({"known-reader": {"understood": "不是列表"}})
        with self.assertRaises(SystemExit) as ctx:
            load_notes({"known-reader"})
        self.assertIn("understood", str(ctx.exception))

    def test_all_groups_empty_exits(self):
        self.write({"known-reader": {"understood": [], "dig": [], "apply": [], "open": []}})
        with self.assertRaises(SystemExit) as ctx:
            load_notes({"known-reader"})
        self.assertIn("至少留一条结论", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
