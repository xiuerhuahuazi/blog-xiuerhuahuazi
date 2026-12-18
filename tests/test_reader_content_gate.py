"""Regression tests for the independently reviewed reader manifest and mirror check."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from check_reader_content import validate
import sync_readers


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")


class ReaderChapterGateTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.reader = self.root / "readers/example"
        self.data = self.reader / "data"
        write(self.root / "readers_curated.json", {"readers": {"example": {}}})
        write(self.root / "reader_descriptions.json", {"example": "example"})
        # A deliberate independent expectation, never computed from the candidate files.
        write(self.root / "reader_chapters.json", {"version": 1, "readers": {
            "example": [["part-01.json", "first", 2, "First"], ["part-02.json", "last", 2, "Last"]],
        }})
        for file, value in (("meta", {}), ("figures", {"figures": []}), ("links", {"links": []}),
                            ("glossary", {"terms": []})):
            write(self.data / f"{file}.json", value)
        self.first = self.section("first", "First")
        self.last = self.section("last", "Last")
        write(self.data / "part-01.json", self.first)
        write(self.data / "part-02.json", self.last)

    @staticmethod
    def section(section_id, heading):
        return {"id": section_id, "level": 2, "head_en": heading, "head_zh": "章节",
                "blocks": [{"t": "p", "s": [["Example", "示例"]]}]}

    def test_complete_chapters_pass(self):
        self.assertEqual(validate(self.root), [])

    def test_final_missing_chapter_fails_coverage(self):
        (self.data / "part-02.json").unlink()
        self.assertIn("missing ['part-02.json']", "\n".join(validate(self.root)))

    def test_duplicate_chapter_id_fails(self):
        write(self.data / "part-02.json", self.first)
        self.assertIn("duplicate chapter ID", "\n".join(validate(self.root)))

    def test_missing_chinese_and_broken_reference(self):
        self.last["blocks"][0]["s"] = [["<a data-link='L9'>Example</a>", ""]]
        write(self.data / "part-02.json", self.last)
        result = "\n".join(validate(self.root))
        self.assertIn("empty English or Chinese side", result)
        self.assertIn("unknown link reference L9", result)

    def test_missing_mapped_media_fails(self):
        self.last["blocks"].append({"t": "fig", "fig": "example"})
        write(self.data / "part-02.json", self.last)
        write(self.data / "figures.json", {"figures": [{"id": "example"}]})
        write(self.data / "config.json", {"figureAssets": {"example": {"still": "lost.webp"}}})
        self.assertIn("missing local media lost.webp", "\n".join(validate(self.root)))


class ReaderMirrorTest(unittest.TestCase):
    def test_destination_only_paths_are_reported_without_mutation(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = root / "source"
            dest = root / "mirror"
            curated = root / "curated.json"
            write(curated, {"readers": {"example": {}, "other": {}}})
            meta = {field: "fixture" for field in sync_readers.REQUIRED_META}
            for path in (source, dest):
                write(path / "example/data/meta.json", meta)
                write(path / "example/data/part-01.json", {})
            stale = dest / "example/data/part-02.json"
            nested = dest / "example/media/subdir/old.webp"
            other = dest / "other/data/part-01.json"
            for path in (stale, nested, other):
                write(path, {})
            out = io.StringIO()
            with patch.multiple(sync_readers, ROOT=root, DEST=dest, CURATED=curated):
                with patch.object(sys, "argv", ["sync_readers", "--src", str(source), "--check"]):
                    with contextlib.redirect_stdout(out):
                        self.assertEqual(sync_readers.main(), 1)
                self.assertTrue(stale.is_file())
                self.assertTrue(nested.is_file())
                with patch.object(sys, "argv", ["sync_readers", "--src", str(source)]):
                    with contextlib.redirect_stdout(io.StringIO()):
                        self.assertEqual(sync_readers.main(), 0)
            self.assertIn("stale: example/data/part-02.json", out.getvalue())
            self.assertIn("stale: example/media/subdir/old.webp", out.getvalue())
            self.assertFalse(stale.exists())
            self.assertFalse(nested.exists())
            self.assertTrue(other.is_file())


if __name__ == "__main__":
    unittest.main()
