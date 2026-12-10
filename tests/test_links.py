"""load_links() 的回归测试：缺文件、非法 url、重复 slug、排序与可选字段校验。"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from blog import links  # noqa: E402


def link(**over):
    item = {
        "slug": "poteto-fyi",
        "title": "Lauren Tan（@poteto）· Agent 工程与提示词全书",
        "url": "https://poteto.fyi/",
        "why": "站外长文与访谈逐字稿的中文整理。",
        "tags": ["agent", "提示词"],
        "added": "2026-12-10",
    }
    item.update(over)
    return item


class LinksTest(unittest.TestCase):
    def setUp(self):
        self._path = links.LINKS_PATH
        self._root = links.ROOT
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        # 错误消息用 relative_to(ROOT) 拼路径，测试里把路径指到临时目录
        links.LINKS_PATH = self.dir / "links.json"
        links.ROOT = self.dir

    def tearDown(self):
        links.LINKS_PATH = self._path
        links.ROOT = self._root

    def write(self, data):
        links.LINKS_PATH.write_text(json.dumps(data), encoding="utf-8")

    def test_missing_file_exits(self):
        with self.assertRaises(SystemExit) as ctx:
            links.load_links()
        self.assertIn("links.json", str(ctx.exception))

    def test_non_http_url_exits_with_slug_and_field(self):
        self.write({"links": [link(url="ftp://poteto.fyi/")]})
        with self.assertRaises(SystemExit) as ctx:
            links.load_links()
        msg = str(ctx.exception)
        self.assertIn("poteto-fyi", msg)
        self.assertIn("url", msg)

    def test_duplicate_slug_exits(self):
        self.write({"links": [link(), link(added="2026-01-01")]})
        with self.assertRaises(SystemExit) as ctx:
            links.load_links()
        self.assertIn("poteto-fyi", str(ctx.exception))

    def test_sorted_by_added_desc_keeping_file_order(self):
        self.write({"links": [
            link(slug="old", added="2026-01-01"),
            link(slug="new-a", added="2026-12-10"),
            link(slug="new-b", added="2026-12-10"),
            link(slug="mid", added="2026-06-01"),
        ]})
        got = [item["slug"] for item in links.load_links()]
        self.assertEqual(got, ["new-a", "new-b", "mid", "old"])

    def test_tags_must_be_string_list(self):
        self.write({"links": [link(tags="agent")]})
        with self.assertRaises(SystemExit) as ctx:
            links.load_links()
        msg = str(ctx.exception)
        self.assertIn("poteto-fyi", msg)
        self.assertIn("tags", msg)

    def test_added_must_be_valid_date(self):
        self.write({"links": [link(added="2026-02-30")]})
        with self.assertRaises(SystemExit) as ctx:
            links.load_links()
        msg = str(ctx.exception)
        self.assertIn("poteto-fyi", msg)
        self.assertIn("added", msg)


if __name__ == "__main__":
    unittest.main()
