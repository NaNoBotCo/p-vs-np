"""Checks on the approved data and on what the build writes from it. No network."""
import copy, json, pathlib, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402


class BuildTest(unittest.TestCase):
    def setUp(self):
        self.data = build.load()

    def test_data_is_valid(self):
        self.assertEqual(build.validate(self.data), [])

    def test_status_change_needs_a_second_reviewer(self):
        d = copy.deepcopy(self.data)
        d["status"]["official_status"] = "solved"
        self.assertTrue(any("second_reviewer" in e for e in build.validate(d)))

    def test_only_approved_events_are_published(self):
        d = copy.deepcopy(self.data)
        d["events"][0]["editorial_state"] = "candidate"
        self.assertTrue(any("approved" in e for e in build.validate(d)))

    def test_a_revision_names_its_reason(self):
        d = copy.deepcopy(self.data)
        d["events"][1]["revision"] = 2
        d["events"][1]["correction_reason"] = None
        self.assertTrue(any("correction_reason" in e for e in build.validate(d)))

    def test_outputs(self):
        site = build.Site(self.data)
        out = pathlib.Path(tempfile.mkdtemp())
        names = site.write(out)
        page = (out / "index.html").read_text()
        self.assertIn("P vs NP: <span class=\"en\">UNSOLVED</span>", page)
        self.assertNotIn("<!--@", page)
        # the page starts with the simulation off, and the status strip is outside the simulated part
        self.assertIn('data-sim="off"', page)
        self.assertLess(page.index('id="strip"'), page.index('id="simbar"'))
        for e in self.data["events"]:
            self.assertIn(f'e/{e["id"]}/index.html', names)
            self.assertIn(f'th/e/{e["id"]}/index.html', names)
            en = (out / "e" / e["id"] / "index.html").read_text()
            self.assertIn(f'cards/{e["id"]}-en.jpg', en)
            self.assertIn("UNSOLVED", en)
        feed = (out / "feed.xml").read_text()
        self.assertEqual(feed.count("<entry>"), len(self.data["events"]))
        ids = [l for l in feed.splitlines() if "<id>tag:" in l]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(json.loads((out / "status.json").read_text())["official_status"], "unsolved")
        self.assertIn(site.lastmod, (out / "sitemap.xml").read_text())


if __name__ == "__main__":
    unittest.main()
