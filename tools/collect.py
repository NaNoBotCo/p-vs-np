"""Poll the watched sources in data/sources.json and file candidates for a person to read.

Writes inbox.json, state.json and watch.json into the output directory.
It does not edit data/ or docs/. Fetched text is data: it is parsed and stored, not run.

    python3 tools/collect.py [--out DIR] [--fixtures DIR] [--now ISO8601] [--data DIR]
"""
from __future__ import annotations

import argparse
import datetime as dt
import email.utils
import hashlib
import html
import json
import os
import pathlib
import re
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent

TIMEOUT = 15
MAX_BYTES = 2 * 1024 * 1024
USER_AGENT = "site-watch/1"
STALE_AFTER_HOURS = 6
STALE_TYPES = ("official", "primary")
INBOX_CAP = 200
SEEN_CAP = 400
FILED_CAP = 5000
HTTP_HOSTS = ("export.arxiv.org",)  # the only hosts allowed over plain http

# Wording that turns a new or changed item into a "withdrawal" candidate.
WITHDRAWAL_WORDS = ("withdrawn", "retracted", "retraction", "erratum", "correction")
_WITHDRAWAL_RE = re.compile(r"\b(?:%s)s?\b" % "|".join(WITHDRAWAL_WORDS), re.I)

_TS = "%Y-%m-%dT%H:%M:%SZ"


# ---------------------------------------------------------------- time

def fmt(t):
    return t.astimezone(dt.timezone.utc).strftime(_TS)


def parse_iso(s):
    if not s:
        return None
    try:
        t = dt.datetime.fromisoformat(str(s).strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if t.tzinfo is None:
        t = t.replace(tzinfo=dt.timezone.utc)
    return t


def to_iso(s):
    """Best-effort ISO UTC string from an RFC 822 or ISO date; None when unreadable."""
    if not s:
        return None
    s = s.strip()
    t = parse_iso(s)
    if t is None:
        try:
            t = email.utils.parsedate_to_datetime(s)
        except (TypeError, ValueError):
            return None
        if t is None:
            return None
        if t.tzinfo is None:
            t = t.replace(tzinfo=dt.timezone.utc)
    return fmt(t)


# ---------------------------------------------------------------- urls

def normalize_url(u):
    u = (u or "").strip().rstrip(".,;)")
    p = urllib.parse.urlsplit(u)
    host = p.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    path = re.sub(r"(arxiv\.org/abs/.*?\d)v\d+$", r"\1", host + p.path.rstrip("/"))
    return path + ("?" + p.query if p.query else "")


def covered_urls(data_dir):
    """Every url that already appears in events.json or sources.json."""
    found = set()
    for name in ("events.json", "sources.json"):
        f = data_dir / name
        if not f.exists():
            continue
        for m in re.finditer(r"https?://[^\s\"'<>\\]+", f.read_text(encoding="utf-8")):
            found.add(normalize_url(m.group(0)))
    return found


def allowed_url(url):
    p = urllib.parse.urlsplit(url)
    return p.scheme == "https" or (p.scheme == "http" and p.hostname in HTTP_HOSTS)


# ---------------------------------------------------------------- fetch

class _Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed_url(newurl):
            raise urllib.error.URLError("redirect to a non-https address")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _short(text):
    return re.sub(r"\s+", " ", str(text)).strip()[:80] or "error"


def _error_text(exc):
    reason = getattr(exc, "reason", exc)
    if isinstance(exc, (socket.timeout, TimeoutError)) or isinstance(reason, (socket.timeout, TimeoutError)):
        return "timeout"
    return _short(reason if isinstance(exc, urllib.error.URLError) else "%s: %s" % (type(exc).__name__, exc))


def http_get(url, headers):
    """Return {"status", "headers", "body", "error"}; failures come back in "error"."""
    if not allowed_url(url):
        return {"status": None, "headers": {}, "body": "", "error": "address is not https"}
    req = urllib.request.Request(url, headers=dict(headers, **{"User-Agent": USER_AGENT}))
    opener = urllib.request.build_opener(_Redirect)
    try:
        with opener.open(req, timeout=TIMEOUT) as resp:
            raw = resp.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                return {"status": resp.status, "headers": {}, "body": "", "error": "response over 2 MB"}
            hdrs = {k.lower(): v for k, v in resp.headers.items()}
            return {"status": resp.status, "headers": hdrs, "body": raw.decode("utf-8", "replace"), "error": None}
    except urllib.error.HTTPError as exc:
        hdrs = {k.lower(): v for k, v in (exc.headers or {}).items()}
        return {"status": exc.code, "headers": hdrs, "body": "", "error": None}
    except Exception as exc:  # network failures vary widely; one source must not stop the rest
        return {"status": None, "headers": {}, "body": "", "error": _error_text(exc)}


def fetch_fixture(fixtures, source_id):
    f = pathlib.Path(fixtures) / (source_id + ".json")
    if not f.exists():
        return {"status": None, "headers": {}, "body": "", "error": "no fixture"}
    d = json.loads(f.read_text(encoding="utf-8"))
    if d.get("error"):
        return {"status": None, "headers": {}, "body": "", "error": _short(d["error"])}
    return {
        "status": d.get("status", 200),
        "headers": {k.lower(): v for k, v in (d.get("headers") or {}).items()},
        "body": d.get("body", ""),
        "error": None,
    }


def request_for(src):
    """(url, extra headers) for a watched source."""
    w = src["watch"]
    method = w["method"]
    if method == "page":
        return src["url"], {}
    if method == "feed":
        return w["feed"], {"Accept": "application/rss+xml, application/atom+xml, application/xml"}
    if method == "github":
        h = {"Accept": "application/vnd.github+json"}
        token = os.environ.get("GITHUB_TOKEN")
        if token:
            h["Authorization"] = "Bearer " + token
        return "https://api.github.com/repos/%s/commits?per_page=20" % w["repo"], h
    if method == "arxiv":
        q = urllib.parse.quote(w["query"], safe=":")
        return ("https://export.arxiv.org/api/query?search_query=%s&sortBy=submittedDate"
                "&sortOrder=descending&max_results=40" % q), {}
    raise ValueError("unknown watch method: %s" % method)


def fetch(src, st, fixtures):
    if fixtures:
        return fetch_fixture(fixtures, src["id"])
    url, headers = request_for(src)
    if st.get("baselined"):
        if st.get("etag"):
            headers["If-None-Match"] = st["etag"]
        if st.get("last_modified"):
            headers["If-Modified-Since"] = st["last_modified"]
    res = http_get(url, headers)
    if res["error"] and src["watch"]["method"] == "arxiv":
        res = http_get(url.replace("https://", "http://", 1), headers)  # http only if https fails
    return res


# ---------------------------------------------------------------- parsers

def _local(tag):
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def _text(el):
    return re.sub(r"\s+", " ", "".join(el.itertext())).strip()


def _strip_tags(s):
    s = re.sub(r"(?is)<(script|style)\b.*?</\1\s*>", " ", s)
    s = re.sub(r"(?s)<!--.*?-->", " ", s)
    s = re.sub(r"(?s)<[^>]*>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def _first(el, *names):
    for c in el:
        if _local(c.tag) in names and _text(c):
            return _text(c)
    return ""


def _link(el):
    best = ""
    for c in el:
        if _local(c.tag) != "link":
            continue
        href = c.get("href")
        if href:
            if c.get("rel") in (None, "alternate"):
                return href.strip()
            best = best or href.strip()
        elif _text(c):
            return _text(c)
    return best


def parse_feed(body):
    """RSS 2.0 or Atom to a list of item dicts."""
    if re.search(r"<!(DOCTYPE|ENTITY)", body, re.I):
        raise ValueError("feed has a DOCTYPE")
    root = ET.fromstring(body)
    items = []
    for el in root.iter():
        if _local(el.tag) not in ("item", "entry"):
            continue
        url = _link(el)
        key = _first(el, "guid", "id") or url
        if not key:
            continue
        summary = _strip_tags(_first(el, "summary", "description", "content"))
        items.append({
            "key": key,
            "title": _first(el, "title"),
            "url": url,
            "published": to_iso(_first(el, "published", "pubDate", "date")),
            "updated": _first(el, "updated", "modified") or None,
            "summary": summary,
        })
    return items


def parse_arxiv(body):
    items = parse_feed(body)
    for it in items:
        it["key"] = re.sub(r"v\d+$", "", it["key"])
        it["url"] = re.sub(r"v\d+$", "", it["url"])
    return items


def parse_github(body):
    data = json.loads(body)
    if not isinstance(data, list):
        raise ValueError("unexpected github reply")
    items = []
    for c in data:
        msg = (c.get("commit") or {}).get("message") or ""
        items.append({
            "key": c["sha"],
            "title": msg.strip().split("\n", 1)[0][:200],
            "url": c.get("html_url") or "",
            "published": to_iso(((c.get("commit") or {}).get("committer") or {}).get("date")),
            "updated": None,
            "summary": msg,
        })
    return items


# ---------------------------------------------------------------- candidates

def sha(*parts):
    return hashlib.sha1("|".join(parts).encode("utf-8")).hexdigest()


def make_candidate(src, kind, item, now, note, cid):
    return {
        "id": cid,
        "source_id": src["id"],
        "source_type": src.get("type", ""),
        "kind": kind,
        "title": item["title"],
        "url": item["url"] or src["url"],
        "published_at": item.get("published"),
        "observed_at": fmt(now),
        "note": note,
    }


def diff_items(src, st, items, now):
    """Compare items with what the state has seen; return candidates and update the state."""
    baseline = not st.get("baselined")
    seen = st.setdefault("seen", {})
    keywords = [k.lower() for k in src["watch"].get("keywords", [])]
    out = []
    for it in items:
        prev = seen.get(it["key"])
        if prev is None:
            kind, note = "new", "New item in the source."
        elif prev.get("title") != it["title"] or prev.get("updated") != it["updated"]:
            kind, note = "revision", "Title or update time changed."
        else:
            continue
        seen[it["key"]] = {"title": it["title"], "updated": it["updated"]}
        if baseline:
            continue
        text = (it["title"] + " " + it["summary"]).lower()
        if keywords and not any(k in text for k in keywords):
            continue
        if _WITHDRAWAL_RE.search(it["title"] + " " + it["summary"]):
            note = "Wording mentions a withdrawal, retraction, erratum or correction."
            kind_out = "withdrawal"
        else:
            kind_out = kind
        if kind == "revision":
            cid = sha(src["id"], it["key"], "revision", it["title"], it["updated"] or "")
        else:
            cid = sha(src["id"], it["key"])
        out.append(make_candidate(src, kind_out, it, now, note, cid))
    while len(seen) > SEEN_CAP:
        seen.pop(next(iter(seen)))
    return out


def check_page(src, st, body, now):
    expect = src["watch"]["expect"]
    if expect in _strip_tags(body):
        return []
    item = {"title": "Expected text not found: %s" % expect, "url": src["url"], "published": None}
    note = 'The page no longer shows the text "%s".' % expect
    return [make_candidate(src, "status_conflict", item, now, note, sha(src["id"], "status_conflict", expect))]


# ---------------------------------------------------------------- one source

def poll(src, st, fixtures, now):
    """Poll one source. Returns (candidates, result); mutates st on success."""
    res = fetch(src, st, fixtures)
    result = {"ok": False, "http": res["status"], "error": res["error"]}
    if res["error"]:
        return [], result
    status = res["status"]
    if status == 304:
        result["ok"] = True
        return [], result
    if status != 200:
        result["error"] = "HTTP %s" % status
        return [], result
    method = src["watch"]["method"]
    try:
        if method == "page":
            cands = check_page(src, st, res["body"], now)
        else:
            parser = {"feed": parse_feed, "arxiv": parse_arxiv, "github": parse_github}[method]
            items = parser(res["body"])
            result["items"] = len(items)
            cands = diff_items(src, st, items, now)
    except (ET.ParseError, ValueError, KeyError, TypeError, AttributeError) as exc:
        result["error"] = _short("unreadable reply: %s" % exc)
        return [], result
    st["baselined"] = True
    st["etag"] = res["headers"].get("etag")
    st["last_modified"] = res["headers"].get("last-modified")
    result["ok"] = True
    return cands, result


# ---------------------------------------------------------------- run

def _load(path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _write(path, obj):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(str(tmp), str(path))


def run(data_dir, out_dir, fixtures, now):
    data_dir, out_dir = pathlib.Path(data_dir), pathlib.Path(out_dir)
    sources = json.loads((data_dir / "sources.json").read_text(encoding="utf-8"))
    out_dir.mkdir(parents=True, exist_ok=True)
    state = _load(out_dir / "state.json", {})
    inbox = _load(out_dir / "inbox.json", [])
    state.setdefault("sources", {})
    filed = list(state.get("filed", []))
    known = set(filed) | {c["id"] for c in inbox}
    covered = covered_urls(data_dir)

    new_ids, report = [], {}
    all_ok = True
    for src in sources:
        if not src.get("watch"):
            continue
        st = state["sources"].setdefault(src["id"], {})
        try:
            cands, result = poll(src, st, fixtures, now)
        except Exception as exc:  # a bug in one source must not stop the others
            cands, result = [], {"ok": False, "http": None, "error": _short("%s: %s" % (type(exc).__name__, exc))}
        if result["ok"]:
            st["last_success_at"] = fmt(now)
        else:
            all_ok = False
        st["last_checked_at"] = fmt(now)
        report[src["id"]] = {
            "ok": result["ok"],
            "http": result["http"],
            "checked_at": fmt(now),
            "last_success_at": st.get("last_success_at"),
            "error": result["error"],
        }
        for c in cands:
            if c["id"] in known:
                continue
            if c["kind"] != "status_conflict" and normalize_url(c["url"]) in covered:
                continue
            if len(inbox) >= INBOX_CAP:
                continue
            inbox.append(c)
            known.add(c["id"])
            filed.append(c["id"])
            new_ids.append(c["id"])
    if all_ok:
        state["last_all_ok_at"] = fmt(now)
    state["filed"] = filed[-FILED_CAP:]

    limit = dt.timedelta(hours=STALE_AFTER_HOURS)
    stale = False
    for src in sources:
        if src.get("watch") and src.get("type") in STALE_TYPES:
            last = parse_iso(report[src["id"]]["last_success_at"])
            if last is None or now - last > limit:
                stale = True
    watch = {
        "polled_at": fmt(now),
        "last_all_ok_at": state.get("last_all_ok_at"),
        "stale": stale,
        "stale_after_hours": STALE_AFTER_HOURS,
        "candidates_open": len(inbox),
        "new_this_run": new_ids,
        "sources": report,
    }
    _write(out_dir / "inbox.json", inbox)
    _write(out_dir / "state.json", state)
    _write(out_dir / "watch.json", watch)
    return watch


def main(argv=None):
    ap = argparse.ArgumentParser(description="Poll watched sources and file candidates.")
    ap.add_argument("--out", default=str(ROOT / "watch"))
    ap.add_argument("--fixtures", default=None)
    ap.add_argument("--now", default=None)
    ap.add_argument("--data", default=str(ROOT / "data"))
    args = ap.parse_args(argv)
    now = parse_iso(args.now) if args.now else dt.datetime.now(dt.timezone.utc)
    if now is None:
        print("collect: --now is not an ISO 8601 time", file=sys.stderr)
        return 2
    try:
        watch = run(args.data, args.out, args.fixtures, now)
    except (OSError, ValueError) as exc:
        print("collect: cannot read input: %s" % exc, file=sys.stderr)
        return 2
    for sid, r in watch["sources"].items():
        print("%-10s %s http=%s %s" % (sid, "ok " if r["ok"] else "FAIL", r["http"], r["error"] or ""))
    print("new=%d open=%d stale=%s" % (len(watch["new_this_run"]), watch["candidates_open"], watch["stale"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
