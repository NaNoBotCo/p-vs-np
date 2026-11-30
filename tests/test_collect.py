"""Tests for tools/collect.py. No network: responses come from tests/fixtures/<scenario>/<source id>.json."""
import datetime as dt
import json
import pathlib
import shutil
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import collect  # noqa: E402

FIX = ROOT / "tests" / "fixtures"
T0 = dt.datetime(2026, 11, 30, 0, 0, tzinfo=dt.timezone.utc)

SOURCES = [
    {"id": "clay", "type": "official", "title": "Clay", "url": "https://clay.example.org/pnp/",
     "watch": {"method": "page", "expect": "Unsolved"}},
    {"id": "gh", "type": "primary", "title": "Repo", "url": "https://github.com/o/r",
     "watch": {"method": "github", "repo": "o/r"}},
    {"id": "arx", "type": "primary", "title": "arXiv", "url": "https://arxiv.org/list/cs.CC/new",
     "watch": {"method": "arxiv", "query": "cat:cs.CC", "keywords": ["P vs NP", "NP-complete"]}},
    {"id": "blog", "type": "expert", "title": "Blog", "url": "https://blog.example.org/",
     "watch": {"method": "feed", "feed": "https://blog.example.org/feed/"}},
    {"id": "plain", "type": "expert", "title": "Not watched", "url": "https://plain.example.org/x"},
]


def hours(n):
    return T0 + dt.timedelta(hours=n)


class CollectTest(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, str(self.tmp), True)
        self.data = self.tmp / "data"
        self.data.mkdir()
        (self.data / "sources.json").write_text(json.dumps(SOURCES))
        (self.data / "events.json").write_text(json.dumps([{"id": "e1", "url": "https://old.example.org/e1"}]))
        shutil.copy(str(ROOT / "data" / "status.json"), str(self.data / "status.json"))
        self.out = self.tmp / "watch"

    def poll(self, scenario, now=T0, fixtures=None):
        return collect.run(self.data, self.out, fixtures or (FIX / scenario), now)

    def inbox(self):
        return json.loads((self.out / "inbox.json").read_text())

    def test_baseline_makes_no_candidates(self):
        w = self.poll("base")
        self.assertEqual(w["new_this_run"], [])
        self.assertEqual(w["candidates_open"], 0)
        self.assertTrue(all(s["ok"] for s in w["sources"].values()))
        self.assertNotIn("plain", w["sources"])
        self.assertFalse(w["stale"])

    def test_watch_json_shape(self):
        w = self.poll("base")
        self.assertEqual(sorted(w), ["candidates_open", "last_all_ok_at", "new_this_run", "polled_at",
                                     "sources", "stale", "stale_after_hours"])
        self.assertEqual(w["stale_after_hours"], 6)
        self.assertEqual(sorted(w["sources"]["blog"]),
                         ["checked_at", "error", "http", "last_success_at", "ok"])
        self.assertEqual(w["last_all_ok_at"], "2026-11-30T00:00:00Z")

    def test_new_claim(self):
        self.poll("base")
        w = self.poll("new", hours(1))
        by_source = {c["source_id"]: c for c in self.inbox()}
        self.assertEqual(len(w["new_this_run"]), 2)
        self.assertEqual(by_source["blog"]["kind"], "new")
        self.assertEqual(by_source["blog"]["title"], "Post C")
        self.assertEqual(by_source["blog"]["published_at"], "2026-11-30T12:00:00Z")
        self.assertEqual(by_source["arx"]["title"], "A new attack on P vs NP")  # keyword match only
        self.assertEqual(by_source["arx"]["url"], "http://arxiv.org/abs/2611.00003")
        for key in ("id", "source_id", "source_type", "kind", "title", "url", "published_at", "observed_at", "note"):
            self.assertIn(key, by_source["blog"])

    def test_revision(self):
        self.poll("base")
        w = self.poll("revision", hours(1))
        self.assertEqual(len(w["new_this_run"]), 1)
        c = self.inbox()[0]
        self.assertEqual((c["kind"], c["source_id"], c["title"]), ("revision", "blog", "Post A, edited title"))

    def test_withdrawal_wording(self):
        self.poll("base")
        self.poll("withdrawal", hours(1))
        inbox = self.inbox()
        self.assertEqual(len(inbox), 1)
        self.assertEqual(inbox[0]["kind"], "withdrawal")
        self.assertIn("withdrawn", inbox[0]["title"])

    def test_duplicate_run_adds_nothing(self):
        self.poll("base")
        first = self.poll("new", hours(1))
        self.assertEqual(len(first["new_this_run"]), 2)
        before = self.inbox()
        second = self.poll("new", hours(2))
        self.assertEqual(second["new_this_run"], [])
        self.assertEqual(self.inbox(), before)

    def test_url_already_in_events_adds_nothing(self):
        (self.data / "events.json").write_text(json.dumps(
            [{"id": "e1", "url": "https://old.example.org/e1", "source": "https://blog.example.org/c"}]))
        self.poll("base")
        w = self.poll("new", hours(1))
        self.assertEqual([c["source_id"] for c in self.inbox()], ["arx"])
        self.assertEqual(len(w["new_this_run"]), 1)

    def test_url_already_in_sources_adds_nothing(self):
        sources = SOURCES + [{"id": "c", "type": "expert", "title": "C", "url": "https://blog.example.org/c"}]
        (self.data / "sources.json").write_text(json.dumps(sources))
        self.poll("base")
        self.poll("new", hours(1))
        self.assertEqual([c["source_id"] for c in self.inbox()], ["arx"])

    def test_timeout_keeps_other_sources_and_old_success(self):
        self.poll("base")
        w = self.poll("timeout", hours(1))
        blog = w["sources"]["blog"]
        self.assertFalse(blog["ok"])
        self.assertEqual(blog["error"], "timeout")
        self.assertEqual(blog["last_success_at"], "2026-11-30T00:00:00Z")
        for sid in ("clay", "gh", "arx"):
            self.assertTrue(w["sources"][sid]["ok"])
            self.assertEqual(w["sources"][sid]["last_success_at"], "2026-11-30T01:00:00Z")
        self.assertEqual(w["last_all_ok_at"], "2026-11-30T00:00:00Z")
        self.assertFalse(w["stale"])  # the failing source is an expert blog

    def test_source_conflict_files_one_candidate_and_leaves_status(self):
        status = self.data / "status.json"
        real = ROOT / "data" / "status.json"
        before = (status.read_bytes(), real.read_bytes())
        self.poll("base")
        w = self.poll("conflict", hours(1))
        self.assertEqual(len(w["new_this_run"]), 1)
        c = self.inbox()[0]
        self.assertEqual((c["kind"], c["source_id"]), ("status_conflict", "clay"))
        self.assertIn("Unsolved", c["note"])
        again = self.poll("conflict", hours(2))
        self.assertEqual(again["new_this_run"], [])
        self.assertEqual(len(self.inbox()), 1)
        self.assertEqual((status.read_bytes(), real.read_bytes()), before)

    def test_conflict_on_first_poll_still_files(self):
        w = self.poll("conflict")
        self.assertEqual(len(w["new_this_run"]), 1)
        self.assertEqual(self.inbox()[0]["kind"], "status_conflict")

    def test_stale_when_primary_sources_fail_for_a_while(self):
        self.poll("base")
        broken = self.tmp / "broken"
        broken.mkdir()
        for s in SOURCES:
            (broken / (s["id"] + ".json")).write_text(json.dumps({"error": "timeout"}))
        soon = self.poll("base", hours(5), fixtures=broken)
        self.assertFalse(soon["stale"])
        late = self.poll("base", hours(7), fixtures=broken)
        self.assertTrue(late["stale"])
        self.assertEqual(late["sources"]["clay"]["last_success_at"], "2026-11-30T00:00:00Z")
        self.assertIsNone(late["sources"]["clay"]["http"])

    def test_stale_before_any_success(self):
        broken = self.tmp / "broken"
        broken.mkdir()
        w = self.poll("base", fixtures=broken)  # no fixture files at all
        self.assertTrue(w["stale"])
        self.assertIsNone(w["last_all_ok_at"])
        self.assertIsNone(w["sources"]["clay"]["last_success_at"])

    def test_ids_stay_unique_across_runs(self):
        self.poll("base")
        for i, scn in enumerate(["new", "withdrawal", "revision", "conflict", "new", "base"], start=1):
            self.poll(scn, hours(i))
        ids = [c["id"] for c in self.inbox()]
        self.assertGreaterEqual(len(ids), 5)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(len(i) == 40 for i in ids))

    def test_closed_candidate_does_not_return(self):
        self.poll("base")
        self.poll("new", hours(1))
        (self.out / "inbox.json").write_text("[]")
        w = self.poll("new", hours(2))
        self.assertEqual(w["new_this_run"], [])

    def test_inbox_cap(self):
        full = [{"id": "x%d" % i, "url": "https://x.example.org/%d" % i, "kind": "new"} for i in range(200)]
        self.out.mkdir()
        (self.out / "inbox.json").write_text(json.dumps(full))
        self.poll("base")
        w = self.poll("new", hours(1))
        self.assertEqual(w["new_this_run"], [])
        self.assertEqual(len(self.inbox()), 200)

    def test_main_exit_codes(self):
        argv = ["--data", str(self.data), "--out", str(self.out), "--now", "2026-11-30T00:00:00Z"]
        self.assertEqual(collect.main(argv + ["--fixtures", str(FIX / "timeout")]), 0)
        (self.data / "sources.json").write_text("not json")
        self.assertEqual(collect.main(argv + ["--fixtures", str(FIX / "base")]), 2)

    def test_parsers(self):
        atom = ('<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>tag:x,1</id><title>T</title>'
                '<link rel="self" href="https://x.example.org/self"/><link rel="alternate" href="https://x.example.org/a"/>'
                '<updated>2026-11-30T00:00:00Z</updated><summary>S &lt;b&gt;bold&lt;/b&gt;</summary></entry></feed>')
        item = collect.parse_feed(atom)[0]
        self.assertEqual((item["key"], item["url"], item["updated"]), ("tag:x,1", "https://x.example.org/a", "2026-11-30T00:00:00Z"))
        with self.assertRaises(ValueError):
            collect.parse_feed('<!DOCTYPE x [<!ENTITY a "b">]><rss/>')

    def test_bad_reply_is_a_failed_source(self):
        broken = self.tmp / "bad"
        shutil.copytree(str(FIX / "base"), str(broken))
        (broken / "blog.json").write_text(json.dumps({"status": 200, "body": "<rss><oops>"}))
        w = self.poll("base", fixtures=broken)
        self.assertFalse(w["sources"]["blog"]["ok"])
        self.assertTrue(w["sources"]["clay"]["ok"])


if __name__ == "__main__":
    unittest.main()
