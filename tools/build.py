#!/usr/bin/env python3
"""Build docs/ from data/ and src/.

    python3 tools/build.py           write docs/
    python3 tools/build.py --check   validate data/, build to a temp folder, compare with docs/

Everything a reader sees about events, status and sources is rendered from data/*.json:
the page, one page per event in each language, status.json, events.json, the Atom feed,
changelog.txt, llms.txt and the sitemap. Pictures come from tools/card.py.
"""
import argparse, html, json, pathlib, re, shutil, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
URL = "https://nanobotco.github.io/p-vs-np/"
REPO = "https://github.com/NaNoBotCo/p-vs-np"
WATCH_RAW = "https://raw.githubusercontent.com/NaNoBotCo/p-vs-np/watch/watch/watch.json"
TH_MONTHS = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."]
EN_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

DIMS = [
    ("claimed", "Claimed", "มีการอ้าง"),
    ("formal_artifact", "Formal proof public", "มีบทพิสูจน์แบบเป็นทางการให้ดู"),
    ("check_reported", "Machine check reported", "มีรายงานว่าเครื่องตรวจแล้ว"),
    ("independently_reproduced", "Re-run by outsiders", "คนนอกรันซ้ำแล้ว"),
    ("statement_reviewed", "Statement matched to the claim", "ตรวจว่าข้อความตรงกับที่อ้าง"),
    ("expert_review", "Read by experts", "ผู้เชี่ยวชาญอ่านแล้ว"),
    ("acceptance", "Accepted", "ได้รับการยอมรับ"),
]
VALS = {"yes": ("Yes", "ใช่", "✓"), "no": ("No", "ไม่", "✕"), "partial": ("In part", "บางส่วน", "◐"), "unknown": ("Not reported", "ไม่มีรายงาน", "?")}
STANDING = {
    "carved": ("Written up by experts", "ผู้เชี่ยวชาญเขียนอธิบายแล้ว"),
    "scaffolding": ("Review open", "ยังตรวจไม่เสร็จ"),
    "open": ("Open", "ยังเปิดอยู่"),
}
DIRECTION = {
    "upper_bound": ("New fast method", "วิธีเร็วแบบใหม่"),
    "lower_bound": ("New proof that something is hard", "บทพิสูจน์ใหม่ว่าบางอย่างยาก"),
    "both": ("A fast method and a matching limit", "วิธีเร็ว พร้อมขีดจำกัดที่ตรงกัน"),
    "neither": ("Neither a speed-up nor a hardness proof", "ไม่ใช่ทั้งการเร่งและบทพิสูจน์ความยาก"),
}
RELATION = {
    "none": ("No bearing on P vs NP.", "ไม่เกี่ยวกับ P กับ NP"),
    "inside_p": ("Both sides of this result are inside P.", "ผลนี้ทั้งสองด้านอยู่ภายใน P"),
    "stronger_hypothesis": ("The hypothesis was stronger than P ≠ NP. Losing it leaves P vs NP open.", "สมมติฐานนี้แรงกว่า P ≠ NP การเสียมันไปยังไม่ตอบ P กับ NP"),
    "algebraic_analogue": ("The algebra version of the question. It does not decide the original.", "คำถามฉบับพีชคณิต ไม่ได้ตัดสินคำถามต้นฉบับ"),
    "conditional_on_p_neq_np": ("It matters if P ≠ NP. It does not show that P ≠ NP.", "มีความหมายเมื่อ P ≠ NP แต่ไม่ได้แสดงว่า P ≠ NP"),
    "claims_to_settle": ("Says it settles P vs NP. No proof has been shown.", "อ้างว่าตัดสิน P กับ NP ได้ แต่ยังไม่มีบทพิสูจน์ให้ดู"),
    "is_the_problem": ("This is the question.", "นี่คือคำถาม"),
}
REPORT = {
    "rumour": ("Rumour", "ข่าวลือ"), "hearsay": ("Hearsay, relayed by a named expert", "คำบอกเล่า ผ่านผู้เชี่ยวชาญที่ระบุชื่อ"),
    "prediction": ("Prediction", "คำทำนาย"), "released": ("Released work", "งานที่เผยแพร่แล้ว"),
    "evaluation": ("Outside check", "การตรวจจากภายนอก"), "market": ("Betting market", "ตลาดพนัน"), "project": ("Project", "โครงการ"),
}
REQUIRED = ["id", "kind", "topic", "headline_en", "headline_th", "summary_en", "summary_th", "occurred_at", "published_at",
            "observed_at", "reviewed_at", "updated_at", "source_url", "source_type", "artifact_ref", "evidence_dimensions",
            "relationship_to_pnp", "practical_impact", "editorial_state", "revision", "supersedes", "correction_reason"]


def esc(s):
    return html.escape(str(s), quote=True)


def math(s):
    """Escape, then turn n^1.9992 and 10^32 into superscripts."""
    return re.sub(r"\^(\d[\d.,/]*\d|\d)", r"<sup>\1</sup>", esc(s))


def bi(en, th, tag="span"):
    return f'<{tag} class="en">{en}</{tag}><{tag} class="th" lang="th">{th}</{tag}>'


def day(iso, lang):
    y, m, d = (int(x) for x in iso[:10].split("-"))
    return f"{d} {(TH_MONTHS if lang == 'th' else EN_MONTHS)[m - 1]} {y}"


def stamp(iso, lang):
    return f"{day(iso, lang)}, {iso[11:16]} UTC" if len(iso) > 10 else day(iso, lang)


def load():
    d = ROOT / "data"
    return {k: json.loads((d / f"{k}.json").read_text()) for k in ("status", "sources", "events", "scenes")}


def validate(data):
    errs, ids, src = [], set(), {s["id"] for s in data["sources"]}
    for e in data["events"]:
        i = e.get("id", "?")
        for k in REQUIRED:
            if k not in e:
                errs.append(f"{i}: missing {k}")
        if i in ids:
            errs.append(f"{i}: duplicate id")
        ids.add(i)
        for k in ("occurred_at", "published_at", "observed_at", "reviewed_at", "updated_at"):
            if not re.fullmatch(r"\d{4}-\d\d-\d\d(T\d\d:\d\dZ)?", str(e.get(k, ""))):
                errs.append(f"{i}: {k} is not a date")
        if e.get("kind") not in ("result", "open", "report"):
            errs.append(f"{i}: kind")
        if e.get("editorial_state") != "approved":
            errs.append(f"{i}: only approved events are published")
        for s in e.get("sources", []):
            if s not in src:
                errs.append(f"{i}: unknown source {s}")
        for k, v in e.get("evidence_dimensions", {}).items():
            if k not in {d[0] for d in DIMS} or v[0] not in VALS:
                errs.append(f"{i}: evidence {k}")
        if e.get("revision", 1) > 1 and not e.get("correction_reason"):
            errs.append(f"{i}: revision above 1 needs a correction_reason")
        if e.get("kind") != "report" and e.get("standing") not in STANDING:
            errs.append(f"{i}: standing")
        if e.get("kind") == "report" and e.get("report_type") not in REPORT:
            errs.append(f"{i}: report_type")
    st = data["status"]
    if st.get("official_status") != "unsolved" and not st.get("second_reviewer"):
        errs.append("status: a change of official status needs second_reviewer")
    return errs


class Site:
    def __init__(self, data):
        self.d = data
        self.st = data["status"]
        self.events = data["events"]
        self.results = [e for e in self.events if e["kind"] in ("result", "open")]
        self.reports = sorted((e for e in self.events if e["kind"] == "report"), key=lambda e: e["published_at"], reverse=True)
        self.num = {s["id"]: n + 1 for n, s in enumerate(data["sources"])}
        self.src = {s["id"]: s for s in data["sources"]}
        self.lastmod = max([self.st["editorial_updated_at"][:10]] + [e["updated_at"][:10] for e in self.events])

    def refs(self, ids):
        return " ".join(f'<a class="ref" href="{esc(self.src[i]["url"])}" rel="noopener" title="{esc(self.src[i]["title"])}">[{self.num[i]}]</a>' for i in ids)

    # ---- blocks for the main page -------------------------------------------------
    def strip(self):
        s = self.st
        when = bi('<span class="wide">sources </span>checked ' + stamp(s["sources_checked_at"], "en"), "ตรวจที่มา " + stamp(s["sources_checked_at"], "th"))
        return (f'<b>P vs NP: {bi(esc(s["official_label"]["en"]), esc(s["official_label"]["th"]))}</b> '
                f'<span class="when">{when}</span>')

    def monitor(self):
        en, th = stamp(self.st["sources_checked_at"], "en"), stamp(self.st["sources_checked_at"], "th")
        if self.st.get("monitoring") == "on":
            return bi(f"A job polls the sources on a schedule; its latest poll shows here once it loads. Read by hand: {en}.",
                      f"มีงานอัตโนมัติตรวจที่มาตามกำหนดเวลา ผลการตรวจล่าสุดจะแสดงตรงนี้เมื่อโหลดเสร็จ อ่านด้วยมือล่าสุด: {th}")
        return bi(f"Automatic polling is off. Sources were last checked by hand: {en}.", f"ยังไม่ได้เปิดการตรวจอัตโนมัติ ตรวจที่มาด้วยมือล่าสุด: {th}")

    def latest(self):
        rows = []
        for e in self.events:
            for h in e.get("history", []):
                rows.append((h["at"], e, h))
        rows.sort(key=lambda r: r[0], reverse=True)
        out = []
        for at, e, h in rows[:5]:
            name = e.get("name", {"en": e["headline_en"], "th": e["headline_th"]})
            out.append(f'<li><time datetime="{at}">{bi(day(at, "en"), day(at, "th"))}</time> <a href="#e-{e["id"]}">{bi(esc(name["en"]), esc(name["th"]))}</a>: {bi(math(h["en"]), math(h["th"]))}</li>')
        return "\n".join(out)

    def yard(self):
        out = []
        for e in self.results:
            st = e["standing"]
            laid = "—" if st == "open" else bi(day(e["published_at"], "en"), day(e["published_at"], "th"))
            out.append(
                f'<a class="stone {st}" href="#e-{e["id"]}" data-e="{e["id"]}">'
                f'<span class="born">{esc(e["born"])} –</span>'
                f'<span class="name">{bi(esc(e["name"]["en"]), esc(e["name"]["th"]))}</span>'
                f'<span class="laid">{laid}</span>'
                f'<span class="tag">{bi(*STANDING[st])}</span></a>')
        return "\n".join(out)

    def evidence(self, e):
        ev = e.get("evidence_dimensions") or {}
        if not ev:
            return ""
        rows = []
        for k, en, th in DIMS:
            if k not in ev:
                continue
            v, nen, nth = ev[k]
            val = bi(VALS[v][0], VALS[v][1])
            note = f' <span class="note">{bi(esc(nen), esc(nth))}</span>' if nen else ""
            rows.append(f'<tr class="v-{v}"><th scope="row">{bi(en, th)}</th><td><span class="mark" aria-hidden="true">{VALS[v][2]}</span> {val}{note}</td></tr>')
        return f'<table class="evidence"><caption>{bi("Evidence, one line each. These do not add up to a score.", "หลักฐาน บรรทัดละหนึ่งด้าน ไม่ได้รวมกันเป็นคะแนน")}</caption>{"".join(rows)}</table>'

    def history(self, e):
        if not e.get("history"):
            return ""
        li = "".join(f'<li><time datetime="{h["at"]}">{bi(day(h["at"], "en"), day(h["at"], "th"))}</time> {bi(math(h["en"]), math(h["th"]))}</li>' for h in e["history"])
        return f'<ol class="history">{li}</ol>'

    def account(self, e):
        st = e["standing"]
        d = DIRECTION[e["direction"]]
        rel = RELATION[e["relationship_to_pnp"]]
        art = f' · <a href="{esc(e["artifact_ref"])}" rel="noopener">{bi("the artifact", "ตัวผลงาน")}</a>' if e.get("artifact_ref") else ""
        rev = ""
        if e["revision"] > 1:
            rev = f'<p class="note">{bi("Revision " + str(e["revision"]) + ". " + esc(e["correction_reason"]), "ฉบับแก้ไขที่ " + str(e["revision"]))}</p>'
        return f'''<article class="account" id="e-{e["id"]}" data-e="{e["id"]}">
<h3>{bi(esc(e["name"]["en"]), esc(e["name"]["th"]))}</h3>
<p class="chips"><span class="chip hot">{bi(esc(e["how"]["en"]), esc(e["how"]["th"]))}</span><span class="chip">{bi(*STANDING[st])}</span><span class="chip">{bi(*d)}</span></p>
<p class="claim">{bi(math(e["summary_en"]), math(e["summary_th"]))} {self.refs(e["sources"][:2])}</p>
<details><summary>{bi("Why it matters, and why it does not settle P vs NP", "ทำไมจึงสำคัญ และทำไมจึงยังไม่ตัดสิน P กับ NP")}</summary>
<p>{bi(math(e["why_en"]), math(e["why_th"]))}</p><p class="rel">{bi(*rel)}</p></details>
<details><summary>{bi("Exact statement, artifact, review history", "ข้อความที่แน่ชัด ตัวผลงาน และประวัติการตรวจ")}</summary>
<p>{bi(math(e["exact_en"]), math(e["exact_th"]))}</p>
{self.evidence(e)}{self.history(e)}{rev}
<p class="srcs">{bi("Sources", "ที่มา")}: {self.refs(e["sources"])}{art}</p></details>
<p class="row"><a class="go small" href="e/{e["id"]}/" data-share="e/{e["id"]}/">{bi("Its own page, to share", "หน้าของเรื่องนี้ สำหรับแชร์")}</a></p>
</article>'''

    def accounts(self):
        return "\n".join(self.account(e) for e in self.results)

    def watch(self):
        out = []
        for e in self.reports:
            t = REPORT[e["report_type"]]
            out.append(f'''<li class="report t-{e["report_type"]}" id="e-{e["id"]}">
<p class="meta"><span class="chip">{bi(*t)}</span> <time datetime="{e["published_at"]}">{bi(day(e["published_at"], "en"), day(e["published_at"], "th"))}</time></p>
<p class="claim">{bi(math(e["summary_en"]), math(e["summary_th"]))}</p>
<p class="found">{bi(math(e["found"]["en"]), math(e["found"]["th"]))} {self.refs(e["sources"])} <a class="more" href="e/{e["id"]}/">{bi("page", "หน้า")}</a></p></li>''')
        return "\n".join(out)

    def worlds(self):
        head = (f'<tr><th scope="col">{bi("World", "โลก")}</th><th scope="col">{bi("Find an answer you can check", "หาคำตอบที่ตรวจได้")}</th>'
                f'<th scope="col">{bi("Guard a password", "เก็บรหัสผ่านให้ปลอดภัย")}</th><th scope="col">{bi("Send a secret to a stranger", "ส่งความลับให้คนแปลกหน้า")}</th></tr>')
        rows = []
        for w in self.d["scenes"]["worlds"]:
            cells = ""
            for k in ("find", "password", "stranger"):
                v, en, th = w[k]
                cells += f'<td class="v-{v}"><span class="mark" aria-hidden="true">{VALS[v][2]}</span> {bi(esc(en), esc(th))}</td>'
            rows.append(f'<tr data-w="{w["id"]}"><th scope="row">{w["name"]}<br><span class="note">{bi(esc(w["assume"]["en"]), esc(w["assume"]["th"]))}</span></th>{cells}</tr>')
        return f'<table class="worlds"><thead>{head}</thead><tbody>{"".join(rows)}</tbody></table>'

    def words(self):
        return "\n".join(f'<dt>{bi(esc(w[0]), esc(w[1]))}</dt><dd>{bi(esc(w[2]), esc(w[3]))}</dd>' for w in self.d["scenes"]["words"])

    def sources(self):
        kind = {"official": ("official", "ทางการ"), "primary": ("primary", "ปฐมภูมิ"), "expert": ("expert account", "ผู้เชี่ยวชาญ"), "reporting": ("news report", "ข่าว")}
        return "\n".join(f'<li id="s-{s["id"]}"><a href="{esc(s["url"])}" rel="noopener">{esc(s["title"])}</a> <span class="note">{bi(*kind[s["type"]])}</span></li>' for s in self.d["sources"])

    def js_data(self):
        slim = [{"id": e["id"], "kind": e["kind"], "en": e["headline_en"], "th": e["headline_th"], "at": e["published_at"], "occurred": e["occurred_at"]} for e in self.events]
        blob = {"status": self.st, "events": slim, "scenes": self.d["scenes"], "url": URL, "watch": WATCH_RAW}
        return json.dumps(blob, ensure_ascii=False).replace("</", "<\\/")

    def page(self):
        src = ROOT / "src"
        t = (src / "page.html").read_text()
        parts = {
            "css": (src / "app.css").read_text(), "js": (src / "app.js").read_text(), "worker": (src / "worker.js").read_text(), "dreadcore": (src / "dread-core.js").read_text(),
            "strip": self.strip(), "monitor": self.monitor(), "latest": self.latest(), "yard": self.yard(), "accounts": self.accounts(), "watch": self.watch(),
            "worlds": self.worlds(), "words": self.words(), "sources": self.sources(), "data": self.js_data(),
            "url": URL, "repo": REPO, "rev": str(self.st["revision"]),
            "nstones": str(len([e for e in self.results if e["standing"] != "open"])),
        }
        for k, v in parts.items():
            t = t.replace(f"<!--@{k}-->", v)
        left = re.findall(r"<!--@[\w-]+-->", t)
        if left:
            raise SystemExit(f"unfilled markers: {left}")
        return t

    # ---- one page per event, per language ------------------------------------------
    def event_page(self, e, lang):
        th = lang == "th"
        L = (lambda en, t: t) if th else (lambda en, t: en)
        up = "../../../" if th else "../../"
        own = f'{URL}{"th/" if th else ""}e/{e["id"]}/'
        other = f'{URL}{"" if th else "th/"}e/{e["id"]}/'
        head, summ = e[f"headline_{lang}"], e[f"summary_{lang}"]
        s = self.st
        kindline = (REPORT[e["report_type"]][1 if th else 0] if e["kind"] == "report"
                    else f'{e["how"][lang]} · {STANDING[e["standing"]][1 if th else 0]}')
        body = [f'<p class="claim">{math(summ)}</p>']
        if e["kind"] == "report":
            body.append(f'<h2>{L("What turned up", "ตรวจแล้วเจออะไร")}</h2><p>{math(e["found"][lang])}</p>')
        else:
            body.append(f'<h2>{L("Why it matters, and why it does not settle P vs NP", "ทำไมจึงสำคัญ และทำไมจึงยังไม่ตัดสิน P กับ NP")}</h2><p>{math(e[f"why_{lang}"])}</p><p>{RELATION[e["relationship_to_pnp"]][1 if th else 0]}</p>')
            body.append(f'<h2>{L("Exact statement", "ข้อความที่แน่ชัด")}</h2><p>{math(e[f"exact_{lang}"])}</p>')
            ev = e.get("evidence_dimensions") or {}
            if ev:
                rows = "".join(f'<tr><th scope="row">{th_ if th else en}</th><td>{VALS[ev[k][0]][2]} {VALS[ev[k][0]][1 if th else 0]}{" · " + esc(ev[k][2 if th else 1]) if ev[k][1] else ""}</td></tr>' for k, en, th_ in DIMS if k in ev)
                body.append(f'<h2>{L("Evidence", "หลักฐาน")}</h2><table>{rows}</table>')
        if e.get("history"):
            li = "".join(f'<li><time datetime="{h["at"]}">{day(h["at"], lang)}</time> {math(h[lang])}</li>' for h in e["history"])
            body.append(f'<h2>{L("History", "ประวัติ")}</h2><ol>{li}</ol>')
        srcs = "".join(f'<li><a href="{esc(self.src[i]["url"])}" rel="noopener">{esc(self.src[i]["title"])}</a></li>' for i in e["sources"])
        if e.get("artifact_ref"):
            srcs += f'<li><a href="{esc(e["artifact_ref"])}" rel="noopener">{L("The artifact", "ตัวผลงาน")}</a></li>'
        body.append(f'<h2>{L("Sources", "ที่มา")}</h2><ul>{srcs}</ul>')
        strip = f'P vs NP: {s["official_label"][lang]} · {L("sources last checked", "ตรวจที่มาล่าสุด")} {stamp(s["sources_checked_at"], lang)}'
        back = f'{up}{"?lang=th" if th else ""}#e-{e["id"]}'
        return f'''<!doctype html>
<html lang="{lang}" translate="no" class="notranslate">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="google" content="notranslate">
<title>{esc(head)} · P vs NP</title>
<meta name="description" content="{esc(summ)}">
<link rel="canonical" href="{own}"><link rel="alternate" hreflang="{"en" if th else "th"}" href="{other}">
<meta property="og:type" content="article"><meta property="og:site_name" content="P vs NP: A Ghost Story">
<meta property="og:title" content="{esc(head)}"><meta property="og:description" content="{esc(summ)}">
<meta property="og:url" content="{own}"><meta property="og:image" content="{URL}cards/{e["id"]}-{lang}.jpg">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(head)}"><meta property="og:locale" content="{"th_TH" if th else "en_US"}">
<meta property="article:published_time" content="{e["published_at"]}"><meta property="article:modified_time" content="{e["updated_at"]}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{URL}cards/{e["id"]}-{lang}.jpg">
<style>
body{{margin:0;background:#06080c;color:#f3eee0;font:19px/1.6 "Sarabun",Tahoma,system-ui,sans-serif}}
main{{max-width:700px;margin:0 auto;padding:0 16px 48px}}
.strip{{background:#0e131b;border-bottom:1px solid #2c3548;padding:8px 16px;font:700 14px/1.4 ui-monospace,Menlo,monospace}}
h1{{font-size:30px;line-height:1.2;margin:22px 0 6px}} h2{{font-size:19px;color:#8dffc0;margin:26px 0 4px}}
.meta{{color:#b9b3a2;font-size:16px}} .claim{{font-size:22px}} a{{color:#8dffc0}}
table{{border-collapse:collapse;width:100%}} th,td{{text-align:left;border-top:1px solid #2c3548;padding:6px 8px 6px 0;vertical-align:top;font-weight:400}}
th{{color:#b9b3a2;width:46%}} time{{color:#ffd24a;font-weight:700}} ol,ul{{padding-left:1.2em}} li{{margin:6px 0}}
.go{{display:inline-block;margin-top:22px;background:#ffd24a;color:#06080c;font-weight:700;padding:10px 18px;border-radius:12px;text-decoration:none}}
a:focus-visible{{outline:3px solid #ffd24a;outline-offset:3px}}
</style>
</head>
<body>
<div class="strip">{esc(strip)}</div>
<main>
<p class="meta">{esc(kindline)} · <time datetime="{e["published_at"]}">{day(e["published_at"], lang)}</time> · <a href="{other}" hreflang="{"en" if th else "th"}" lang="{"en" if th else "th"}">{"English" if th else "ไทย"}</a></p>
<h1>{esc(head)}</h1>
{"".join(body)}
<a class="go" href="{back}">{L("Open it in the ghost story", "เปิดในเรื่องผี")}</a>
</main>
</body>
</html>
'''

    # ---- feeds and files for machines -----------------------------------------------
    def atom(self):
        ents = []
        for e in sorted(self.events, key=lambda e: (e["updated_at"], e["published_at"]), reverse=True):
            upd = e["updated_at"] + ("T00:00:00Z" if len(e["updated_at"]) == 10 else "")
            pub = e["published_at"] + ("T00:00:00Z" if len(e["published_at"]) == 10 else "")
            what = e["found"]["en"] if e["kind"] == "report" else e["why_en"]
            what_th = e["found"]["th"] if e["kind"] == "report" else e["why_th"]
            content = "<p>" + esc(e["summary_en"]) + " " + esc(what) + '</p><p lang="th">' + esc(e["summary_th"]) + " " + esc(what_th) + "</p>"
            ents.append(f'''  <entry>
    <id>tag:nanobotco.github.io,2026:p-vs-np/{e["id"]}/r{e["revision"]}</id>
    <title>{esc(e["headline_en"])}</title>
    <link href="{URL}e/{e["id"]}/"/>
    <link rel="alternate" hreflang="th" href="{URL}th/e/{e["id"]}/"/>
    <published>{pub}</published>
    <updated>{upd}</updated>
    <summary>{esc(e["summary_en"] + " " + what)}</summary>
    <content type="html">{esc(content)}</content>
  </entry>''')
        upd = self.st["editorial_updated_at"].replace("Z", ":00Z")
        return f'''<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <id>{URL}</id>
  <title>P vs NP: A Ghost Story</title>
  <subtitle>P vs NP: {esc(self.st["official_label"]["en"])}. Approved entries and corrections.</subtitle>
  <link href="{URL}"/>
  <link rel="self" href="{URL}feed.xml"/>
  <updated>{upd}</updated>
  <author><name>NaNoBotCo</name></author>
{chr(10).join(ents)}
</feed>
'''

    def changelog(self):
        rows = []
        for e in self.events:
            if e["revision"] > 1:
                rows.append(f'{e["updated_at"][:10]}  {e["id"]}  revision {e["revision"]}: {e["correction_reason"]}')
        rows.sort(reverse=True)
        head = f'P vs NP: A Ghost Story — corrections\nStatus revision {self.st["revision"]}, sources last checked {self.st["sources_checked_at"]}.\n\n'
        return head + "\n".join(rows) + "\n"

    def llms(self):
        s = self.st
        lines = [
            "# P vs NP: A Ghost Story · เรื่องผี", "",
            f"P vs NP as it stands, told as a ghost story with sources, in English and Thai. {URL}", "",
            f"Status: {s['official_label']['en']} per the Clay Mathematics Institute. Accepted proofs that P = NP: {s['accepted_proofs']['p_equals_np']}. Accepted proofs that P ≠ NP: {s['accepted_proofs']['p_not_equals_np']}. Sources last checked {s['sources_checked_at']} (by {s['sources_checked_by']}).", "",
            f"Machine files: {URL}status.json · {URL}events.json · {URL}feed.xml · {URL}changelog.txt", "",
            "## Results since September 2026", ""]
        for e in self.results:
            lines.append(f"- {e['name']['en']} ({STANDING[e['standing']][0].lower()}): {e['summary_en']} {RELATION[e['relationship_to_pnp']][0]} {URL}e/{e['id']}/")
        lines += ["", "## Reports and rumours", ""]
        for e in self.reports:
            lines.append(f"- {e['published_at']} · {REPORT[e['report_type']][0]}: {e['summary_en']} {e['found']['en']} {URL}e/{e['id']}/")
        lines += ["", "Sources are numbered at the foot of the page. Text CC BY 4.0, code MIT.", ""]
        return "\n".join(lines)

    def sitemap(self):
        urls = [URL] + [f'{URL}{p}e/{e["id"]}/' for e in self.events for p in ("", "th/")]
        body = "\n".join(f"  <url><loc>{u}</loc><lastmod>{self.lastmod}</lastmod></url>" for u in urls)
        return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{body}\n</urlset>\n'

    def write(self, out):
        out.mkdir(parents=True, exist_ok=True)
        files = {
            "index.html": self.page(), "status.json": json.dumps(self.st, ensure_ascii=False, indent=2) + "\n",
            "events.json": json.dumps(self.events, ensure_ascii=False, indent=1) + "\n", "feed.xml": self.atom(),
            "changelog.txt": self.changelog(), "llms.txt": self.llms(), "sitemap.xml": self.sitemap(),
            "robots.txt": f"User-agent: *\nAllow: /\nSitemap: {URL}sitemap.xml\n",
        }
        for e in self.events:
            files[f'e/{e["id"]}/index.html'] = self.event_page(e, "en")
            files[f'th/e/{e["id"]}/index.html'] = self.event_page(e, "th")
        for name, text in files.items():
            p = out / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)
        return sorted(files)


def preview(site, out):
    """A copy for a private preview frame: the page without its document wrapper, event links spelled out to index.html."""
    page = site.page()
    css = page[page.index("<style>"):page.index("</style>") + 8]
    fonts = "".join(re.findall(r'<link rel="(?:preconnect|stylesheet)"[^>]*>', page))
    body = page[page.index("<body>") + 6:page.index("</body>")]
    body = re.sub(r'href="((?:th/)?e/[\w-]+/)"', r'href="\1index.html"', body)
    out.mkdir(parents=True, exist_ok=True)
    (out / "p-vs-np-preview.html").write_text('<title>P vs NP Ghost Story</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n' + fonts + "\n" + css + "\n" + body)
    names = site.write(out)
    (out / "index.html").unlink()
    return [n for n in names if n != "index.html"]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--preview", metavar="DIR", help="write a preview copy (page without its wrapper, plus the data files) to DIR")
    a = ap.parse_args(argv)
    data = load()
    errs = validate(data)
    if errs:
        print("\n".join(errs), file=sys.stderr)
        return 1
    site = Site(data)
    if a.preview:
        print("\n".join(preview(site, pathlib.Path(a.preview))))
        return 0
    if not a.check:
        names = site.write(ROOT / "docs")
        print(f"built {len(names)} files, lastmod {site.lastmod}")
        return 0
    tmp = pathlib.Path(tempfile.mkdtemp())
    try:
        names = site.write(tmp)
        stale = [n for n in names if not (ROOT / "docs" / n).exists() or (ROOT / "docs" / n).read_text() != (tmp / n).read_text()]
        missing = [f'cards/{e["id"]}-{l}.jpg' for e in site.events for l in ("en", "th") if not (ROOT / "docs" / "cards" / f'{e["id"]}-{l}.jpg').exists()]
    finally:
        shutil.rmtree(tmp)
    if stale or missing:
        print("docs/ is behind data/ or src/:", *stale, *missing, sep="\n  ", file=sys.stderr)
        return 1
    print(f"ok: {len(names)} files match, data valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
