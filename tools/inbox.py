#!/usr/bin/env python3
"""Read and tidy the watcher's inbox on the branch "watch".

    python3 tools/inbox.py facts                        JSON: watcher health and the open candidates
    python3 tools/inbox.py log ID --decision proposed   note a decision without closing the candidate
    python3 tools/inbox.py close ID [ID...] --why TEXT  take candidates out of inbox.json on the branch

facts and log change nothing on GitHub. close writes one new commit that replaces the branch,
pushed with a lease on the commit it read, and tries once more if a watcher run landed in between.
A watcher run that was already under way can still put a closed candidate back; the decision log
(--log, a tab-separated file on this machine) remembers it, and facts marks it as decided before.
"""
import argparse, datetime, json, os, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILES = ("watch.json", "inbox.json", "state.json")
DEFAULT_LOG = pathlib.Path.home() / ".claude" / "state" / "p-vs-np-inbox.tsv"


def git(repo, *args, data=None, check=True):
    env = dict(os.environ)
    for k, v in (("GIT_AUTHOR_NAME", "watch"), ("GIT_AUTHOR_EMAIL", "watch@users.noreply.github.com"),
                 ("GIT_COMMITTER_NAME", "watch"), ("GIT_COMMITTER_EMAIL", "watch@users.noreply.github.com")):
        env.setdefault(k, v)
    r = subprocess.run(["git", "-C", str(repo)] + list(args), input=data, capture_output=True, text=True, env=env)
    if check and r.returncode:
        raise RuntimeError("git %s: %s" % (" ".join(args), r.stderr.strip()))
    return r


def read_branch(repo, remote):
    """Fetch the branch and return (commit, {file name: parsed JSON})."""
    if git(repo, "fetch", "--quiet", remote, "watch", check=False).returncode:
        return None, {}
    sha = git(repo, "rev-parse", "FETCH_HEAD").stdout.strip()
    out = {}
    for f in FILES:
        r = git(repo, "show", "%s:watch/%s" % (sha, f), check=False)
        out[f] = json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip() else None
    return sha, out


def read_log(path):
    seen = {}
    if path.exists():
        for line in path.read_text().splitlines():
            c = line.split("\t")
            if len(c) >= 3:
                seen[c[1]] = {"date": c[0], "decision": c[2]}
    return seen


def write_log(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        for r in rows:
            f.write("\t".join(str(x).replace("\t", " ").replace("\n", " ") for x in r) + "\n")


def parse_time(s):
    return datetime.datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=datetime.timezone.utc)


def facts(repo, remote, log, now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    sha, d = read_branch(repo, remote)
    w, inbox = d.get("watch.json"), d.get("inbox.json") or []
    if not w:
        return {"ok": False, "error": "no watch data on the branch"}
    seen = read_log(log)
    age = int((now - parse_time(w["polled_at"])).total_seconds() // 60)
    cands = []
    for c in inbox:
        row = {k: c.get(k) for k in ("id", "kind", "source_id", "source_type", "title", "url", "published_at", "observed_at", "note")}
        row["decided_before"] = seen.get(c["id"])
        cands.append(row)
    return {"ok": True, "commit": sha, "polled_at": w["polled_at"], "minutes_since_poll": age, "late": bool(w.get("stale")) or age > 180,
            "last_all_ok_at": w.get("last_all_ok_at"),
            "sources_failing": {k: v.get("error") for k, v in (w.get("sources") or {}).items() if not v.get("ok")},
            "sources_polled": len(w.get("sources") or {}), "open": len(cands), "candidates": cands}


def close(repo, remote, ids, why, log, tries=2):
    ids = set(ids)
    for attempt in range(tries):
        sha, d = read_branch(repo, remote)
        if not sha or d.get("inbox.json") is None:
            raise RuntimeError("no inbox on the branch")
        gone = [c for c in d["inbox.json"] if c["id"] in ids]
        d["inbox.json"] = [c for c in d["inbox.json"] if c["id"] not in ids]
        if d.get("watch.json"):
            d["watch.json"]["candidates_open"] = len(d["inbox.json"])
        if not gone:
            return []
        entries = ""
        for f in FILES:
            if d.get(f) is None:
                continue
            blob = git(repo, "hash-object", "-w", "--stdin", data=json.dumps(d[f], ensure_ascii=False, indent=2) + "\n").stdout.strip()
            entries += "100644 blob %s\t%s\n" % (blob, f)
        sub = git(repo, "mktree", data=entries).stdout.strip()
        tree = git(repo, "mktree", data="040000 tree %s\twatch\n" % sub).stdout.strip()
        commit = git(repo, "commit-tree", tree, "-m", "Watch data").stdout.strip()
        push = git(repo, "push", "--quiet", "--force-with-lease=watch:%s" % sha, remote, "%s:refs/heads/watch" % commit, check=False)
        if push.returncode == 0:
            today = datetime.date.today().isoformat()
            write_log(log, [(today, c["id"], "closed: " + why, c.get("kind", ""), c.get("source_id", ""), c.get("title", ""), c.get("url", "")) for c in gone])
            return [c["id"] for c in gone]
    raise RuntimeError("the branch moved twice while closing; nothing was closed")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("facts", "log", "close"))
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--why", default="not for the page")
    ap.add_argument("--decision", default="proposed")
    ap.add_argument("--repo", default=str(ROOT))
    ap.add_argument("--remote", default="origin")
    ap.add_argument("--log", default=str(DEFAULT_LOG))
    a = ap.parse_args(argv)
    a.ids = [i for x in a.ids for i in x.replace(",", " ").split()]   # ids may arrive as one quoted string
    log = pathlib.Path(a.log)
    if a.cmd == "facts":
        print(json.dumps(facts(a.repo, a.remote, log), ensure_ascii=False, indent=1))
        return 0
    if not a.ids:
        print("give at least one candidate id", file=sys.stderr)
        return 2
    if a.cmd == "log":
        write_log(log, [(datetime.date.today().isoformat(), i, a.decision, "", "", "", "") for i in a.ids])
        return 0
    done = close(a.repo, a.remote, a.ids, a.why, log)
    print("closed %d: %s" % (len(done), " ".join(done)))
    missing = [i for i in a.ids if i not in done]
    if missing:
        print("not in the inbox: " + " ".join(missing), file=sys.stderr)
    return 0 if done or not a.ids else 1


if __name__ == "__main__":
    sys.exit(main())
