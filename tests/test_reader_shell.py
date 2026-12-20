"""Blog shell fragments are rendered into explicit website-only slots."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from blog.reader_shell import site_slots


class ReaderShellSlotsTest(unittest.TestCase):
    def test_site_shell_asset_and_seo_slots(self):
        with patch("blog.reader_shell.analytics_head", return_value=""):
            slots = site_slots("fixture", "One & Two", "Blurb", "cover.jpg",
                               'Description "&"', "../../assets/reader/")
        self.assertEqual(slots["description"], "Description &quot;&amp;&quot;")
        self.assertIn('rel="canonical"', slots["head"])
        self.assertIn('content="One &amp; Two"', slots["head"])
        self.assertIn("/readers/fixture/media/cover.jpg", slots["head"])
        self.assertIn("site-mast.css", slots["head"])
        self.assertIn("site-mast.js", slots["bodyEnd"])
        self.assertIn("site-nav", slots["topbarStart"])
        self.assertNotIn("track.js", slots["bodyEnd"])
        self.assertNotIn("site-note-style", slots["head"])
        self.assertIn("data-reader-feedback", slots["note"])
        self.assertNotIn("site-note-style", slots["head"])

    def test_site_shell_includes_shared_events_only_when_enabled(self):
        with patch("blog.reader_shell.analytics_head", return_value="<script>fixture</script>"):
            slots = site_slots("fixture", "Title", "Blurb", "", "Desc", "../../assets/reader/")
        self.assertIn("<script>fixture</script>", slots["bodyEnd"])
        self.assertIn('../../assets/track.js', slots["bodyEnd"])
