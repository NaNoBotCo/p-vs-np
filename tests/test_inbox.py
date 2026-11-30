"""tools/inbox.py against a throwaway repository. No network."""
import datetime, json, pathlib, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import inbox  # noqa: E402


def cand(i):
    return {"id": "c%d" % i, "kind": "new", "source_id": "blog", "source_type": "expert", "title": "Post %d" % i,
            "url": "https://example.org/%d" % i, "published_at": "2026-11-30T00:00:00Z", "observed_at": "2026-11-30T01:00:00Z", "note": ""}


class InboxTest(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.remote, self.repo, self.log = self.tmp / "remote.git", self.tmp / "work", self.tmp / "log.tsv"
        subprocess.run(["git", "init", "--quiet", "--bare", str(self.remote)], check=True)
        subprocess.run(["git", "init", "--quiet", str(self.repo)], check=True)
        inbox.git(self.repo, "remote", "add", "origin", str(self.remote))
        self.put({"watch.json": {"polled_at": "2026-11-30T02:00:00Z", "last_all_ok_at": "2026-11-30T02:00:00Z", "stale": False, "candidates_open": 3,
                                 "new_this_run": [], "sources": {"clay": {"ok": True, "error": None}, "blog": {"ok": False, "error": "timeout"}}},
                  "inbox.json": [cand(1), cand(2), cand(3)], "state.json": {"seen": ["c1", "c2", "c3"]}})

    def put(self, files):
        entries = ""
        for name, obj in files.items():
            blob = inbox.git(self.repo, "hash-object", "-w", "--stdin", data=json.dumps(obj)).stdout.strip()
            entries += "100644 blob %s\t%s\n" % (blob, name)
        sub = inbox.git(self.repo, "mktree", data=entries).stdout.strip()
        tree = inbox.git(self.repo, "mktree", data="040000 tree %s\twatch\n" % sub).stdout.strip()
        commit = inbox.git(self.repo, "commit-tree", tree, "-m", "Watch data").stdout.strip()
        inbox.git(self.repo, "push", "--quiet", "--force", "origin", "%s:refs/heads/watch" % commit)

    def test_facts(self):
        now = datetime.datetime(2026, 11, 30, 2, 20, tzinfo=datetime.timezone.utc)
        f = inbox.facts(self.repo, "origin", self.log, now)
        self.assertTrue(f["ok"])
        self.assertEqual((f["open"], f["minutes_since_poll"], f["late"]), (3, 20, False))
        self.assertEqual(f["sources_failing"], {"blog": "timeout"})
        self.assertIsNone(f["candidates"][0]["decided_before"])

    def test_an_old_poll_is_late(self):
        now = datetime.datetime(2026, 11, 30, 6, 0, tzinfo=datetime.timezone.utc)
        self.assertTrue(inbox.facts(self.repo, "origin", self.log, now)["late"])

    def test_close_removes_from_the_branch_and_logs(self):
        self.assertEqual(inbox.close(self.repo, "origin", ["c2"], "not for the page", self.log), ["c2"])
        _, d = inbox.read_branch(self.repo, "origin")
        self.assertEqual([c["id"] for c in d["inbox.json"]], ["c1", "c3"])
        self.assertEqual(d["watch.json"]["candidates_open"], 2)
        self.assertEqual(d["state.json"], {"seen": ["c1", "c2", "c3"]})
        self.assertIn("c2\tclosed: not for the page", self.log.read_text())
        # one commit on the branch, as the watcher leaves it
        n = inbox.git(self.repo, "rev-list", "--count", "FETCH_HEAD").stdout.strip()
        self.assertEqual(n, "1")

    def test_close_of_an_unknown_id_changes_nothing(self):
        before, _ = inbox.read_branch(self.repo, "origin")
        self.assertEqual(inbox.close(self.repo, "origin", ["nope"], "x", self.log), [])
        after, _ = inbox.read_branch(self.repo, "origin")
        self.assertEqual(before, after)

    def test_ids_given_as_one_string_are_split(self):
        rc = inbox.main(["close", "c1 c3", "--why", "x", "--repo", str(self.repo), "--log", str(self.log)])
        self.assertEqual(rc, 0)
        _, d = inbox.read_branch(self.repo, "origin")
        self.assertEqual([c["id"] for c in d["inbox.json"]], ["c2"])

    def test_a_logged_decision_shows_in_facts(self):
        inbox.write_log(self.log, [("2026-11-30", "c1", "proposed", "", "", "", "")])
        f = inbox.facts(self.repo, "origin", self.log)
        self.assertEqual(f["candidates"][0]["decided_before"]["decision"], "proposed")


if __name__ == "__main__":
    unittest.main()
