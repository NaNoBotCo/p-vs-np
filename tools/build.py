"""Wrap page.html into docs/index.html with the head GitHub Pages needs; write sitemap, robots and llms.txt."""
import datetime, pathlib, re
root = pathlib.Path(__file__).resolve().parent.parent
page = (root / "page.html").read_text()
title = re.search(r"<title>(.*?)</title>", page).group(1)
page = page.replace(f"<title>{title}</title>\n", "", 1)
url = "https://nanobotco.github.io/p-vs-np/"
desc = "P = NP as a ghost story with sources: a haunted house to colour, a graveyard of questions closed since September 2026, five doors, a wall of locks that springs open when you cut the slash, and a 35-metre stack of proof nobody has read. English and Thai."
head = f"""<!doctype html>
<html lang="en" data-lang="en" data-world="ne" translate="no" class="notranslate">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="google" content="notranslate">
<meta name="theme-color" content="#06080c">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:site_name" content="NaNoBotCo">
<meta property="og:title" content="P = NP: A Ghost Story · เรื่องผี">
<meta property="og:description" content="Nobody has seen it. Since September the furniture has been moving. · ยังไม่มีใครเห็นตัว แต่ข้าวของในบ้านขยับเอง">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{url}card.jpg">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="A neon sign reading P is not equal to NP over a dark hill with a lit house and gravestones, and the words A Ghost Story in English and Thai.">
<meta property="og:locale" content="en_US"><meta property="og:locale:alternate" content="th_TH">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{url}card.jpg">
<style>:root{{padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}}body{{margin:0}}[hidden]{{display:none!important}}</style>
"""
i = page.index("<!--body-->")
out = head + page[:i] + "</head>\n<body>\n" + page[i + len("<!--body-->"):] + "\n</body>\n</html>\n"
docs = root / "docs"
(docs / "index.html").write_text(out)
today = datetime.date.today().isoformat()
(docs / "sitemap.xml").write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>{url}</loc><lastmod>{today}</lastmod></url>
</urlset>
""")
(docs / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {url}sitemap.xml\n")
(docs / "llms.txt").write_text(f"""# P = NP: A Ghost Story · เรื่องผี

The state of P vs NP on 30 November 2026, told as a ghost story with sources, in English and Thai. {url}

Status: Clay Mathematics Institute lists P vs NP as unsolved. No lab, researcher or paper has shown P = NP or P ≠ NP.

- The slash: P is questions a computer answers fast, NP is questions where a computer checks an answer fast. A haunted house to three-colour (13 rooms, 1,594,323 ways to fill, 26 walls to check) shows checking against finding.
- Graveyard, questions closed since September 2026: Navier–Stokes (OpenAI announcement, 8 Sep); the quadratic 3SUM conjecture and cubic APSP (Anthropic model, n^1.9992 and n^2.99942, 5 Oct, Lean); 372 open problems in 722 OpenAI manuscripts (6 Oct); the Exponential Time Hypothesis (OpenAI and Anthropic, published 26 Oct, Lean, human review by Impagliazzo, Paturi and Williams without a verdict as of 26 Nov); the Aaronson–Ambainis conjecture (8 Nov); the Generalized Riemann Hypothesis (Anthropic models, 17.4 million lines of Lean, 20 Nov); VP ≠ VNP (Anthropic and OpenAI, 23 Nov; Anthropic's notes say no human mathematician has checked it and it does not settle P vs NP); the matrix multiplication exponent 9/4 (OpenAI preprint, 24 Nov).
- Sightings: posts on X saying P = NP is proved, with no proof posted; pequalnp.com, whose repository says nothing in it settles the problem; a Polymarket contract at 7% on 28 Nov.
- Five doors: Impagliazzo's five worlds (1995): Algorithmica, Heuristica, Pessiland, Minicrypt, Cryptomania.
- Locks: with a fast method for NP, RSA, elliptic curves, code signatures, key exchange, password hashes, AES and lattice schemes open; a one-time pad does not. Cook's list of what else opens: proofs of reasonable length, designs, schedules.
- Three endings: P ≠ NP proved (locks still unproved); P = NP by a method too slow to run; P = NP with a fast method.
- Unread: proofs checked by Lean and read end to end by no person; results the labs have not yet released, as reported by Scott Aaronson on 25 and 27 Nov.

Sources are numbered at the foot of the page: Clay, Stephen Cook's problem description, Impagliazzo 1995, the Anthropic formal-math and OpenAI math repositories, the Computational Complexity blog (Fortnow, Gasarch), Scott Aaronson's blog, Emanuele Viola's 17 Nov essay, the ETH discussion blog, arXiv:2611.00517, and news reports. Text CC BY 4.0, code MIT.
""")
print(docs / "index.html")
