# P vs NP: A Ghost Story · เรื่องผี

Can every answer that is easy to check also be easy to find? Nobody knows. This is P vs NP as a ghost story with sources, in English and Thai.

Live: https://nanobotco.github.io/p-vs-np/

The official status (Clay Mathematics Institute: unsolved) sits in a strip at the top of every page. Touching the slash on the sign starts a labelled simulation of a world where P = NP; the status strip does not change with it.

## Layout

- `data/` is the approved record: `status.json`, `events.json` (results, reports and rumours, each with sources, evidence lines and a dated history), `sources.json` (the source list, and which sources the watcher polls), `scenes.json` (five worlds, locks, words).
- `src/` is the page: `page.html` (template), `app.css`, `app.js`, `worker.js` (the three-colouring solvers).
- `tools/build.py` renders `docs/` from `data/` and `src/`: the page, one page per event in each language (`docs/e/<id>/`, `docs/th/e/<id>/`), `status.json`, `events.json`, `feed.xml`, `changelog.txt`, `llms.txt`, the sitemap.
- `tools/card.py` draws the share pictures in `docs/card.jpg` and `docs/cards/` with the fonts in `fonts/`.
- `tools/collect.py` is the source watcher; `WATCH.txt` says how it works. It files candidates for a person to read and publishes nothing.
- `AUDIT.txt` lists what was re-read, what was corrected, and what is not done.

## Build

```
python3 tools/build.py            # write docs/
python3 tools/card.py             # redraw the pictures (after an event or status change)
python3 tools/build.py --check    # validate data/, compare docs/ with a fresh build
python3 -m unittest discover -s tests
node tests/solvers.test.js
```

Python 3.9 or later with Pillow and numpy for the pictures; nothing else to install.

## Changing a fact

Edit `data/events.json` (a correction raises that event's `revision`, names its `correction_reason`, and adds a dated `history` line), raise `revision` in `data/status.json`, then build. A change of the official status needs a `second_reviewer` in `status.json` or the build stops.

Written at NaN's request using Claude (Fable 5.2), with notes from ChatGPT. Text: CC BY 4.0. Code: MIT. Fonts: SIL OFL 1.1 (see `fonts/README.txt`).
