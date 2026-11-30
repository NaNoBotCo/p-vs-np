(function () {
"use strict";
var D = JSON.parse(document.getElementById("data").textContent);
var root = document.documentElement;
function $(s, c) { return (c || document).querySelector(s); }
function $$(s, c) { return [].slice.call((c || document).querySelectorAll(s)); }
var still = matchMedia("(prefers-reduced-motion: reduce)").matches;
var lang = "en", sim = "off", regime = "base";
root.dataset.sim = sim;
function L(en, th) { return lang === "th" ? th : en; }
function bi(en, th) { return '<span class="en">' + en + '</span><span class="th" lang="th">' + th + "</span>"; }
function esc(s) { return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;"); }
function num(n) { return Math.round(n).toLocaleString("en-US"); }
function pow10(x) { var e = Math.floor(x), m = Math.pow(10, x - e); if (m >= 9.95) { m = 1; e++; } return e < 7 ? num(Math.pow(10, x)) : m.toFixed(1) + " × 10<sup>" + e + "</sup>"; }
var renders = [];
function rerender() { renders.forEach(function (f) { f(); }); }

/* ---------- link state: ?lang=th and #place?key=value ---------- */
function hashParts() {
  var h = location.hash.slice(1), i = h.indexOf("?");
  return { base: i < 0 ? h : h.slice(0, i), q: new URLSearchParams(i < 0 ? "" : h.slice(i + 1)) };
}
var first = hashParts(), search = new URLSearchParams(location.search);
(function () {
  var l = search.get("lang") || first.q.get("lang"), s = null;
  try { s = localStorage.getItem("pnp-lang"); } catch (e) {}
  if (l === "th" || l === "en") lang = l;
  else if (s === "th" || s === "en") lang = s;
  else if ((navigator.language || "").toLowerCase().indexOf("th") === 0) lang = "th";
})();
function publicLink(hash) { return D.url + (lang === "th" ? "?lang=th" : "") + (hash ? "#" + hash : ""); }

/* ---------- language and simulation ---------- */
function setLang(l) {
  lang = l; root.dataset.lang = l; root.lang = l;
  try { localStorage.setItem("pnp-lang", l); } catch (e) {}
  $$("[data-lang-set]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.langSet === l)); });
  document.title = L("P vs NP: A Ghost Story", "P กับ NP: เรื่องผี");
  rerender();
}
function setSim(on, keepRegime) {
  var was = sim;
  sim = on ? "on" : "off";
  if (!on) regime = "base"; else if (!keepRegime && regime === "base") regime = "slow";
  root.dataset.sim = sim;
  $("#simbar").hidden = !on;
  $("#slash").setAttribute("aria-pressed", String(on));
  placeBars();
  if (was !== sim) starterSim(on);
  rerender();
}
function placeBars() { $("#simbar").style.top = "calc(env(safe-area-inset-top, 0px) + " + $("#bar").offsetHeight + "px)"; }
$$("[data-lang-set]").forEach(function (b) { b.addEventListener("click", function () { setLang(b.dataset.langSet); }); });
$$("[data-sim-set]").forEach(function (b) { b.addEventListener("click", function () { setSim(false); $("#slash").focus(); }); });
$("#slash").addEventListener("click", function () { setSim(sim !== "on"); });
renders.push(function () {
  $("#slashlabel").textContent = sim === "on"
    ? L("The slash is lifted: simulation. Press to put it back.", "ขีดถูกยกออก: ภาพจำลอง กดเพื่อใส่คืน")
    : L("The slash. Press to imagine a world where P equals NP.", "ขีด กดเพื่อจินตนาการโลกที่ P เท่ากับ NP");
});
addEventListener("resize", placeBars);

/* ---------- houses: three-colouring a floor plan ---------- */
var TINT = ["#161d2a", "#143d30", "#2b2452", "#4a3312"], HUE = ["", "#8dffc0", "#c0abff", "#ffb84a"];
var GLYPH = ["",
  '<path d="M-22 26V-4a22 22 0 0 1 44 0v30l-7.3-8-7.3 8-7.4-8-7.3 8-7.4-8z"/><circle cx="-8" cy="-4" r="4.5" fill="#06080c"/><circle cx="8" cy="-4" r="4.5" fill="#06080c"/>',
  '<path d="M0-12l-6-9-2 9c-10-5-22-2-32 8 9 0 13 4 14 12 5-6 11-6 16 0 2 8 5 13 10 16 5-3 8-8 10-16 5-6 11-6 16 0 1-8 5-12 14-12-10-10-22-13-32-8l-2-9z"/>',
  '<path d="M-22-6l4-20 12 12h12l12-12 4 20a23 21 0 1 1-44 0z"/><ellipse cx="-9" cy="2" rx="4" ry="6" fill="#06080c"/><ellipse cx="9" cy="2" rx="4" ry="6" fill="#06080c"/>'];
function names() { return [L("empty", "ว่าง"), L("ghost", "ผี"), L("bat", "ค้างคาว"), L("cat", "แมวดำ")]; }

function House(svg, say, rooms, g) {
  var h = this, n = rooms.length, i, j;
  h.svg = svg; h.say = say; h.rooms = rooms; h.g = g; h.n = n; h.col = []; h.walls = []; h.edges = []; h.marks = {}; h.msg = null; h.busy = false;
  for (i = 0; i < n; i++) h.col.push(0);
  for (i = 0; i < n; i++) for (j = i + 1; j < n; j++) {
    var a = rooms[i], b = rooms[j];
    if (a[2] === b[2] && (a[1] === b[0] || b[1] === a[0])) { var x = (a[1] === b[0] ? a[1] : b[1]) * g.unit, y = g.roof + a[2] * g.floor; h.walls.push([i, j, x, y, x, y + g.floor]); }
    else if (Math.abs(a[2] - b[2]) === 1) { var lo = Math.max(a[0], b[0]), hi = Math.min(a[1], b[1]); if (hi > lo) { var yy = g.roof + Math.max(a[2], b[2]) * g.floor; h.walls.push([i, j, lo * g.unit, yy, hi * g.unit, yy]); } }
  }
  h.edges = h.walls.map(function (w) { return [w[0], w[1]]; });
  svg.addEventListener("click", function (e) { var r = e.target.closest(".room"); if (r) h.tap(+r.dataset.i); });
  svg.addEventListener("keydown", function (e) { var r = e.target.closest(".room"); if (r && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); h.tap(+r.dataset.i); } });
  h.build();
}
House.prototype.build = function () {
  var h = this, g = h.g, s = g.roofSvg || "";
  h.rooms.forEach(function (r, i) {
    var x = r[0] * g.unit, y = g.roof + r[2] * g.floor, w = (r[1] - r[0]) * g.unit;
    s += '<g class="room" data-i="' + i + '" tabindex="0" role="button"><rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + g.floor + '"/><g class="who" transform="translate(' + (x + w / 2) + "," + (y + g.floor / 2) + ") scale(" + g.scale + ')"></g></g>';
  });
  h.walls.forEach(function (w, k) { s += '<line class="wall" data-k="' + k + '" x1="' + w[2] + '" y1="' + w[3] + '" x2="' + w[4] + '" y2="' + w[5] + '" stroke="none"/>'; });
  h.svg.innerHTML = s;
  h.draw();
};
House.prototype.clashes = function () { var c = this.col; return this.edges.filter(function (e) { return c[e[0]] && c[e[0]] === c[e[1]]; }).length; };
House.prototype.empties = function () { return this.col.filter(function (c) { return !c; }).length; };
House.prototype.draw = function () {
  var h = this, nm = names();
  $$(".room", h.svg).forEach(function (r, i) {
    var c = h.col[i];
    r.setAttribute("aria-label", L("Room ", "ห้อง ") + (i + 1) + ": " + nm[c]);
    $("rect", r).setAttribute("fill", TINT[c]);
    var who = $(".who", r);
    who.setAttribute("fill", c ? HUE[c] : "#55607a");
    who.innerHTML = c ? GLYPH[c] : '<text y="9" text-anchor="middle" font-size="26" font-family="monospace">?</text>';
  });
  $$(".wall", h.svg).forEach(function (l, k) {
    var e = h.edges[k], bad = h.col[e[0]] && h.col[e[0]] === h.col[e[1]], m = h.marks[k];
    l.setAttribute("class", "wall" + (bad ? " clash" : m ? " good" : ""));
  });
  var bad = h.clashes(), em = h.empties();
  h.say.className = "say" + (h.msg ? (h.msg[1] ? " " + h.msg[1] : "") : bad ? " bad" : "");
  h.say.textContent = h.msg ? h.msg[0]() : bad ? L("Walls that clash: ", "ผนังที่ชนกัน: ") + bad : em ? L("Empty rooms: ", "ห้องว่าง: ") + em : L("All rooms filled.", "ใส่ครบทุกห้องแล้ว");
};
House.prototype.tap = function (i) {
  var h = this; if (h.busy) return;
  h.msg = null; h.marks = {}; h.col[i] = (h.col[i] + 1) % 4; h.draw();
  if (h.onchange) h.onchange();
};
House.prototype.set = function (cols, msg) { this.col = cols.slice(); this.marks = {}; this.msg = msg || null; this.draw(); };
/* Check the filled house one wall at a time, so the count of looks is visible. */
House.prototype.check = function (done) {
  var h = this, k = 0, W = h.walls.length;
  if (h.busy) return;
  h.busy = true; h.marks = {}; h.msg = [function () { return L("Looking at each wall…", "กำลังดูทีละผนัง…"); }, ""]; h.draw();
  function finish() {
    var bad = h.clashes(), em = h.empties();
    h.busy = false;
    h.msg = bad ? [function () { return L("Looked at " + W + " walls: " + bad + " clash.", "ดู " + W + " ผนัง: ชนกัน " + bad + " ผนัง"); }, "bad"]
      : em ? [function () { return L("Looked at " + W + " walls: no clash yet, and " + em + " rooms are empty.", "ดู " + W + " ผนัง: ยังไม่ชน และยังว่างอยู่ " + em + " ห้อง"); }, ""]
      : [function () { return L("It fits. " + W + " walls, " + W + " looks. This filled house is a certificate.", "ผ่าน " + W + " ผนัง ดู " + W + " ครั้ง บ้านที่ใส่ครบหลังนี้คือ certificate"); }, "ok"];
    h.draw(); if (done) done(!bad && !em);
  }
  if (still) { for (; k < W; k++) h.marks[k] = 1; finish(); return; }
  (function step() {
    if (k >= W) { finish(); return; }
    h.marks[k++] = 1;
    var l = $('.wall[data-k="' + (k - 1) + '"]', h.svg), e = h.edges[k - 1], bad = h.col[e[0]] && h.col[e[0]] === h.col[e[1]];
    l.setAttribute("class", "wall" + (bad ? " clash" : " good"));
    setTimeout(step, Math.max(28, 420 / W));
  })();
};

var starter = new House($("#starter"), $("#startersay"), [[0, 2, 0], [2, 4, 0], [0, 1, 1], [1, 3, 1], [3, 4, 1]],
  { unit: 200, floor: 150, roof: 70, scale: 2.3, roofSvg: '<polygon points="40,70 400,6 760,70" fill="#1b2231" stroke="#7a849b" stroke-width="3"/>' });
var STARTER_ANSWER = [2, 3, 3, 1, 2], starterMine = null;
starter.onchange = function () { if (!starter.empties() && !starter.clashes()) starter.check(); };
function starterSim(on) {
  if (on) {
    starterMine = starter.col.slice();
    setTimeout(function () {
      if (sim !== "on") return;
      starter.set(STARTER_ANSWER, [function () { return L("The oracle's answer, stored ahead of time. The oracle is fiction. The check is real: 7 walls, 7 looks.", "คำตอบของออราเคิล เก็บไว้ล่วงหน้า ออราเคิลเป็นเรื่องแต่ง แต่การตรวจเป็นของจริง: 7 ผนัง ดู 7 ครั้ง"); }, "ok"]);
    }, still ? 0 : 650);
  } else if (starterMine) { starter.set(starterMine); starterMine = null; }
}

var big = new House($("#housesvg"), $("#housesay"),
  [[2, 6, 0], [6, 10, 0], [0, 3, 1], [3, 5, 1], [5, 8, 1], [8, 12, 1], [0, 2, 2], [2, 6, 2], [6, 9, 2], [9, 12, 2], [0, 4, 3], [4, 6, 3], [6, 12, 3]],
  { unit: 100, floor: 220, roof: 130, scale: 2.7, roofSvg: '<polygon points="170,130 600,14 1030,130" fill="#1b2231" stroke="#7a849b" stroke-width="3"/><rect x="800" y="22" width="56" height="74" fill="#1b2231" stroke="#7a849b" stroke-width="3"/>' });
var BIG_ANSWER = [1, 3, 2, 3, 2, 1, 3, 1, 3, 2, 2, 3, 1];
renders.push(function () {
  starter.draw(); big.draw();
  var nm = names();
  $("#houselegend").innerHTML = [1, 2, 3].map(function (c) { return '<span><svg viewBox="-45 -30 90 60" fill="' + HUE[c] + '" aria-hidden="true">' + GLYPH[c] + "</svg>" + nm[c] + "</span>"; }).join("");
});

/* ---------- solvers: one job at a time, in a worker when the browser allows ---------- */
var wk = null, workerOK = null, cur = null, jobs = 0;
function getWorker() {
  if (workerOK === false) return null;
  if (wk) return wk;
  try {
    var src = [makeEx, makeBT, solverLoop].map(String).join("\n") + "\nsolverLoop();";
    wk = new Worker(URL.createObjectURL(new Blob([src], { type: "text/javascript" })));
    workerOK = true;
  } catch (e) { workerOK = false; wk = null; }
  return wk;
}
function mainRun(job) {
  var s = job.kind === "exhaustive" ? makeEx(job.n, job.edges) : makeBT(job.n, job.edges, job.opts.cap || 0), t0 = Date.now(), stop = false, last = 0;
  job.where = "page";
  job.cancel = function () { stop = true; };
  (function tick() {
    if (job.dead) return;
    var now = Date.now();
    if (stop) { cur = null; job.onD({ result: "cancelled", stats: s.stats(), ms: now - t0 }); return; }
    var r = s.step(job.kind === "exhaustive" ? 120000 : 20000); now = Date.now();
    if (r) { cur = null; job.onD({ result: r, stats: s.stats(), ms: now - t0, answer: r === "sat" ? s.answer() : null }); return; }
    if (job.opts.maxMs && now - t0 > job.opts.maxMs) { cur = null; job.onD({ result: "cap", stats: s.stats(), ms: now - t0 }); return; }
    if (now - last > 150) { last = now; if (job.onP) job.onP({ stats: s.stats(), ms: now - t0 }); }
    setTimeout(tick, 0);
  })();
}
function runSolver(kind, n, edges, opts, onP, onD) {
  if (cur) { var old = cur; cur = null; old.dead = true; if (old.cancel) old.cancel(); old.onD({ result: "cancelled", stats: { nodes: 0, backtracks: 0, tried: 0 }, ms: 0 }); }
  var job = { kind: kind, n: n, edges: edges, opts: opts || {}, onP: onP, onD: onD, dead: false, where: "worker", jid: ++jobs }, w = getWorker();
  cur = job;
  if (!w) { mainRun(job); return job; }
  w.onmessage = function (ev) {
    if (job.dead) return;
    var m = ev.data;
    if (m.jid !== job.jid) return;
    if (m.type === "progress") { if (onP) onP(m); } else { cur = null; job.dead = true; onD(m); }
  };
  w.onerror = function () { workerOK = false; wk = null; if (!job.dead) mainRun(job); };
  job.cancel = function () { try { w.postMessage({ cmd: "cancel" }); } catch (e) {} };
  w.postMessage({ cmd: kind, jid: job.jid, n: n, edges: edges, cap: job.opts.cap || 0, maxMs: job.opts.maxMs || 0 });
  return job;
}
function resultText(r) {
  return r === "sat" ? L("A valid filling exists. Found.", "มีแบบที่ถูกต้อง เจอแล้ว")
    : r === "unsat" ? L("No valid filling exists. The search finished, and that is a proof.", "ไม่มีแบบที่ถูกต้อง การค้นจบแล้ว และนั่นคือบทพิสูจน์")
    : r === "cap" ? L("Stopped at the cap with no answer. Still unknown.", "หยุดที่เพดานโดยยังไม่ได้คำตอบ ยังไม่รู้")
    : L("Stopped. No answer.", "หยุดแล้ว ยังไม่ได้คำตอบ");
}
function statRows(el, rows) { el.innerHTML = rows.map(function (r) { return "<dt>" + r[0] + "</dt><dd>" + r[1] + "</dd>"; }).join(""); }

/* the 13-room house */
var hLast = null;
function hStats(solver, m) {
  var st = m ? m.stats : null;
  statRows($("#hstats"), [
    [L("Rooms", "ห้อง"), big.n], [L("Walls", "ผนัง"), big.walls.length],
    [L("Ways to fill (a size, not a time)", "วิธีจัดทั้งหมด (เป็นขนาด ไม่ใช่เวลา)"), num(Math.pow(3, big.n))],
    [L("Solver", "ตัวแก้"), solver || "—"],
    [L("Result", "ผล"), m && m.result ? resultText(m.result) : m ? L("searching…", "กำลังค้น…") : "—"],
    [L("Candidates or placements tried", "จำนวนครั้งที่ลอง"), st ? num(st.tried) : "—"],
    [L("Placements undone", "จำนวนครั้งที่ถอย"), st ? num(st.backtracks) : "—"],
    [L("Elapsed", "เวลาที่ใช้"), m ? num(m.ms) + " ms" : "—"]]);
}
function hRun(kind) {
  var label = kind === "exhaustive" ? L("every assignment in turn", "ลองทุกแบบตามลำดับ") : L("backtracking with forward checking", "ย้อนรอยพร้อมตรวจล่วงหน้า");
  big.msg = [function () { return L("Searching…", "กำลังค้น…"); }, ""]; big.busy = true; big.draw();
  $("#hstop").hidden = false;
  hLast = { solver: label, m: null };
  runSolver(kind, big.n, big.edges, {}, function (m) { hLast.m = m; hStats(label, m); }, function (m) {
    big.busy = false; $("#hstop").hidden = true; hLast.m = m;
    if (m.answer) big.set(m.answer, [function () { return resultText("sat") + " " + L(num(m.stats.tried) + " tried, " + num(m.ms) + " ms.", "ลอง " + num(m.stats.tried) + " ครั้ง ใช้ " + num(m.ms) + " ms"); }, "ok"]);
    else { big.msg = [function () { return resultText(m.result); }, ""]; big.draw(); }
    hStats(label, m);
  });
}
$("#hcheck").addEventListener("click", function () { big.check(); });
$("#hclear").addEventListener("click", function () { if (cur) cur.cancel(); big.busy = false; big.set(big.col.map(function () { return 0; })); });
$("#hbrute").addEventListener("click", function () { hRun("exhaustive"); });
$("#hback").addEventListener("click", function () { hRun("backtrack"); });
$("#hstop").addEventListener("click", function () { if (cur) cur.cancel(); });
$("#horacle").addEventListener("click", function () {
  if (sim !== "on") { big.msg = [function () { return L("The oracle exists only in the simulation. Touch the slash at the top to enter it.", "ออราเคิลมีแต่ในภาพจำลอง แตะขีดด้านบนเพื่อเข้าไป"); }, ""]; big.draw(); return; }
  big.set(BIG_ANSWER, [function () { return L("The oracle is fiction. This answer was stored in the page ahead of time; no search ran, and no method like it is known.", "ออราเคิลเป็นเรื่องแต่ง คำตอบนี้เก็บไว้ในหน้าเว็บล่วงหน้า ไม่มีการค้น และยังไม่มีใครรู้วิธีแบบนี้"); }, "ok"]);
  hLast = { solver: L("oracle (fiction): stored answer", "ออราเคิล (เรื่องแต่ง): คำตอบที่เก็บไว้"), m: null }; hStats(hLast.solver, null);
});
renders.push(function () { hStats(hLast ? hLast.solver : null, hLast ? hLast.m : null); });

/* the annex: a generated graph, the same rule */
var AN = { n: 150, d: "edge", seed: 7, edges: [], pos: [], col: null, m: null, key: "" };
var DEG = { few: 3.2, edge: 4.6, many: 6 };
function rng(seed) { var a = seed >>> 0; return function () { a |= 0; a = a + 0x6D2B79F5 | 0; var t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
function genAnnex() {
  var n = AN.n, r = rng(AN.seed * 7919 + n), m = Math.round(n * DEG[AN.d] / 2), seen = {}, E = [], P = [];
  while (E.length < m) { var a = Math.floor(r() * n), b = Math.floor(r() * n); if (a === b) continue; var k = a < b ? a * n + b : b * n + a; if (seen[k]) continue; seen[k] = 1; E.push([a, b]); }
  for (var i = 0; i < n; i++) { var rad = Math.sqrt((i + .5) / n), th = i * 2.399963; P.push([450 + Math.cos(th) * rad * 420, 310 + Math.sin(th) * rad * 285]); }
  AN.edges = E; AN.pos = P; AN.col = null; AN.m = null; AN.key = n + "-" + AN.d + "-" + AN.seed;
}
function drawAnnex() {
  var cv = $("#annexcv"), c = cv.getContext("2d"), n = AN.n, s = n > 500 ? 4 : n > 200 ? 5.5 : n > 60 ? 8 : 12, i;
  c.fillStyle = "#06080c"; c.fillRect(0, 0, 900, 620);
  c.strokeStyle = "rgba(135,146,168," + (n > 300 ? .16 : .3) + ")"; c.lineWidth = 1;
  c.beginPath();
  for (i = 0; i < AN.edges.length; i++) { var e = AN.edges[i]; c.moveTo(AN.pos[e[0]][0], AN.pos[e[0]][1]); c.lineTo(AN.pos[e[1]][0], AN.pos[e[1]][1]); }
  c.stroke();
  for (i = 0; i < n; i++) {
    var p = AN.pos[i], k = AN.col ? AN.col[i] : 0;
    c.fillStyle = k ? HUE[k] : "#55607a"; c.beginPath();
    if (k === 2) c.rect(p[0] - s * .85, p[1] - s * .85, s * 1.7, s * 1.7);
    else if (k === 3) { c.moveTo(p[0], p[1] - s * 1.1); c.lineTo(p[0] + s, p[1] + s * .8); c.lineTo(p[0] - s, p[1] + s * .8); c.closePath(); }
    else c.arc(p[0], p[1], s * (k ? 1 : .7), 0, 6.3);
    c.fill();
  }
}
function annexStats() {
  var m = AN.m, st = m ? m.stats : null, dn = { few: L("few", "น้อย"), edge: L("near the edge", "ใกล้ขอบ"), many: L("many", "มาก") };
  statRows($("#an-stats"), [
    [L("Rooms", "ห้อง"), num(AN.n)], [L("Corridors", "ทางเดิน"), num(AN.edges.length) + " (" + dn[AN.d] + ", " + DEG[AN.d] + L(" per room", " ต่อห้อง") + ")"],
    [L("Ways to fill (a size, not a time)", "วิธีจัดทั้งหมด (เป็นขนาด ไม่ใช่เวลา)"), pow10(AN.n * Math.log10(3))],
    [L("Solver", "ตัวแก้"), L("backtracking with forward checking; cap 6,000,000 placements or 12 s", "ย้อนรอยพร้อมตรวจล่วงหน้า เพดาน 6,000,000 ครั้งหรือ 12 วินาที")],
    [L("Result", "ผล"), m && m.result ? resultText(m.result) : m ? L("searching…", "กำลังค้น…") : "—"],
    [L("Placements tried", "จำนวนครั้งที่ลองวาง"), st ? num(st.nodes) : "—"],
    [L("Placements undone", "จำนวนครั้งที่ถอย"), st ? num(st.backtracks) : "—"],
    [L("Elapsed", "เวลาที่ใช้"), m ? num(m.ms) + " ms" : "—"]]);
  $("#an-say").textContent = m && m.result ? resultText(m.result) + (m.result === "sat" ? L(" Circles, squares and triangles are the three.", " วงกลม สี่เหลี่ยม และสามเหลี่ยม คือสามตน") : "") : AN.note ? AN.note() : "";
  $("#an-say").className = "say" + (m && m.result === "sat" ? " ok" : "");
}
function annexSegs() {
  $("#an-n").innerHTML = [40, 150, 400, 800].map(function (v) { return '<button type="button" data-v="' + v + '" aria-pressed="' + (AN.n === v) + '">' + v + "</button>"; }).join("");
  $("#an-d").innerHTML = [["few", "Few", "น้อย"], ["edge", "Near the edge", "ใกล้ขอบ"], ["many", "Many", "มาก"]].map(function (v) { return '<button type="button" data-v="' + v[0] + '" aria-pressed="' + (AN.d === v[0]) + '">' + bi(v[1], v[2]) + "</button>"; }).join("");
}
function annexReset(focusSel) { if (cur) cur.cancel(); AN.note = null; genAnnex(); annexSegs(); drawAnnex(); annexStats(); $("#an-seed").value = AN.seed; if (focusSel) { var f = $(focusSel); if (f) f.focus(); } }
function annexRun() {
  $("#an-stop").hidden = false; AN.note = null; AN.m = { stats: { nodes: 0, backtracks: 0 }, ms: 0 }; annexStats();
  var key = AN.key;
  runSolver("backtrack", AN.n, AN.edges, { cap: 6e6, maxMs: 12000 }, function (m) { if (AN.key === key) { AN.m = m; annexStats(); } }, function (m) {
    $("#an-stop").hidden = true; if (AN.key !== key) return;
    AN.m = m; AN.col = m.answer || null; drawAnnex(); annexStats();
  });
}
$("#an-n").addEventListener("click", function (e) { var b = e.target.closest("button"); if (b) { AN.n = +b.dataset.v; annexReset('#an-n [data-v="' + AN.n + '"]'); } });
$("#an-d").addEventListener("click", function (e) { var b = e.target.closest("button"); if (b) { AN.d = b.dataset.v; annexReset('#an-d [data-v="' + AN.d + '"]'); } });
$("#an-seed").addEventListener("change", function () { AN.seed = Math.max(1, Math.min(999999, parseInt(this.value, 10) || 1)); annexReset(); });
$("#an-new").addEventListener("click", function () { AN.seed = 1 + Math.floor(Math.random() * 99999); annexReset(); });
$("#an-run").addEventListener("click", annexRun);
$("#an-stop").addEventListener("click", function () { if (cur) cur.cancel(); });
$("#an-oracle").addEventListener("click", function () {
  if (sim !== "on") AN.note = function () { return L("The oracle exists only in the simulation. Touch the slash at the top to enter it.", "ออราเคิลมีแต่ในภาพจำลอง แตะขีดด้านบนเพื่อเข้าไป"); };
  else if (AN.m && AN.m.result === "sat") { var st = AN.m.stats, ms = AN.m.ms; AN.note = null; $("#an-say").textContent = L("The oracle is fiction. It has no answer of its own: this is the one the backtracking search found, in " + num(st.nodes) + " placements and " + num(ms) + " ms.", "ออราเคิลเป็นเรื่องแต่ง มันไม่มีคำตอบของตัวเอง นี่คือคำตอบที่การค้นแบบย้อนรอยหาได้ ใช้ " + num(st.nodes) + " ครั้ง " + num(ms) + " ms"); return; }
  else AN.note = function () { return L("The oracle is fiction and has nothing stored for this house. Run the search: the oracle can only repeat what a search found.", "ออราเคิลเป็นเรื่องแต่ง และไม่มีอะไรเก็บไว้สำหรับบ้านหลังนี้ ลองรันการค้น: ออราเคิลทำได้แค่ทวนสิ่งที่การค้นหาได้"); };
  AN.m = AN.m && AN.m.result ? AN.m : null; annexStats();
});
$("#an-share").addEventListener("click", function () {
  var m = AN.m && AN.m.result ? AN.m : null, res = m ? (m.result === "sat" ? ["a valid filling, found in " + num(m.stats.nodes) + " placements", "มีแบบที่ถูกต้อง เจอในการลอง " + num(m.stats.nodes) + " ครั้ง"] : m.result === "unsat" ? ["no valid filling exists: proved in " + num(m.stats.nodes) + " placements", "ไม่มีแบบที่ถูกต้อง: พิสูจน์ได้ในการลอง " + num(m.stats.nodes) + " ครั้ง"] : ["no answer before the cap", "ยังไม่ได้คำตอบก่อนถึงเพดาน"]) : ["not searched yet", "ยังไม่ได้ค้น"];
  openShare({ hash: "annex?n=" + AN.n + "&d=" + AN.d + "&seed=" + AN.seed,
    title: [num(AN.n) + " rooms, " + num(AN.edges.length) + " corridors, three to haunt them", num(AN.n) + " ห้อง " + num(AN.edges.length) + " ทางเดิน สามตนเข้าอยู่"],
    lines: [["Seed " + AN.seed + ": " + res[0] + ".", "เลขตั้งต้น " + AN.seed + ": " + res[1]], ["Easy to check. Is it always easy to find? Nobody knows.", "ตรวจง่าย แต่หาง่ายเสมอไหม ยังไม่มีใครรู้"]] });
});
renders.push(annexStats);

/* ---------- graveyard: mark the stone whose account is open ---------- */
function markStone() {
  var id = hashParts().base.replace(/^e-/, "");
  $$(".stone").forEach(function (s) { if (s.dataset.e === id) s.setAttribute("aria-current", "true"); else s.removeAttribute("aria-current"); });
}
addEventListener("hashchange", markStone);

/* ---------- five doors ---------- */
var W = D.scenes.worlds, door = -1;
var VAL = { yes: ["✓", "var(--ghost)"], no: ["✕", "var(--alarm)"], partial: ["◐", "var(--gold)"] };
$("#hall").innerHTML = W.map(function (w, i) {
  return '<button type="button" class="door" data-i="' + i + '" data-w="' + w.id + '" aria-pressed="false"><span class="frame" style="--glow:' + w.glow + '"><span class="inside"></span><span class="leaf"></span></span><span class="dname">' + w.name.replace(/^(Algo|Heuris|Pessi|Mini|Crypto)/, "$1­") + '</span><span class="simtag">' + bi("SIMULATION", "ภาพจำลอง") + "</span></button>";
}).join("");
function drawDoors() {
  var d = sim === "on" && door < 0 ? 0 : door;
  $$(".door").forEach(function (b, i) { b.setAttribute("aria-pressed", String(i === d)); });
  $$(".worlds tbody tr").forEach(function (r, i) { r.className = i === d ? "sel" : ""; });
  var t = $("#chamber");
  if (d < 0) { t.innerHTML = '<p class="note" style="margin:0">' + bi("Open a door.", "เปิดประตูสักบาน") + "</p>"; return; }
  var w = W[d], Q = [["find", "Find an answer you can check", "หาคำตอบที่ตรวจได้"], ["password", "Guard a password", "เก็บรหัสผ่านให้ปลอดภัย"], ["stranger", "Send a secret to a stranger", "ส่งความลับให้คนแปลกหน้า"]];
  t.innerHTML = "<h3>" + w.name + '</h3><p class="note" style="margin:0">' + bi(esc(w.assume.en), esc(w.assume.th)) + "</p><p>" + bi(esc(w.say.en), esc(w.say.th)) + '</p><ul class="sit">' +
    Q.map(function (q) { var v = w[q[0]]; return '<li><span class="big" style="color:' + VAL[v[0]][1] + '" aria-hidden="true">' + VAL[v[0]][0] + '</span><span class="q">' + bi(q[1], q[2]) + '</span><span class="a">' + bi(esc(v[1]), esc(v[2])) + "</span></li>"; }).join("") + "</ul>" +
    (sim === "on" && d === 0 ? '<p class="note">' + bi("This is the door the simulation walks through.", "นี่คือประตูที่ภาพจำลองเดินเข้าไป") + "</p>" : "");
}
$("#hall").addEventListener("click", function (e) { var b = e.target.closest(".door"); if (!b) return; var i = +b.dataset.i; door = door === i ? -1 : i; drawDoors(); });
renders.push(drawDoors);

/* ---------- locks: three cases, two of them illustrations ---------- */
var LK = D.scenes.locks, RG = D.scenes.regimes, lockPick = -1;
$("#regimes").innerHTML = RG.map(function (r) { return '<button type="button" data-r="' + r.id + '" aria-pressed="false">' + (r.id === "base" ? "" : '<span class="note" style="display:block;color:inherit">' + bi("ILLUSTRATION", "ภาพประกอบ") + "</span>") + bi(esc(r.name.en), esc(r.name.th)) + "</button>"; }).join("");
$("#lockwall").innerHTML = LK.map(function (x, i) { return '<button type="button" class="lock" data-i="' + i + '" aria-pressed="false"><svg viewBox="0 0 88 96" aria-hidden="true"><path class="shackle" d="M26 44V30a18 18 0 0 1 36 0v14"/><rect class="body" x="14" y="44" width="60" height="44" rx="8"/></svg><span class="lname">' + bi(esc(x.name.en), esc(x.name.th)) + '</span><span class="lstate"></span></button>'; }).join("");
function lockState(x) {
  if (regime === "fast" && !x.safe) return ["sprung", "Open, in this illustration", "เปิด ในภาพประกอบนี้"];
  if (regime === "slow" && !x.safe) return ["known", "Shut. Its puzzle: solvable in principle", "ปิด แต่โจทย์ของมันแก้ได้ในทางหลักการ"];
  return ["", "Shut", "ปิด"];
}
function drawLocks() {
  $$("#regimes button").forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.r === regime)); });
  var r = RG.filter(function (x) { return x.id === regime; })[0];
  $("#regimetext").innerHTML = "<p style=\"margin:0\">" + bi(esc(r.say.en).replace(/\^(\d+)/g, "<sup>$1</sup>"), esc(r.say.th).replace(/\^(\d+)/g, "<sup>$1</sup>")) + "</p>";
  $$(".lock").forEach(function (b, i) {
    var s = lockState(LK[i]);
    b.className = "lock" + (s[0] ? " " + s[0] : ""); b.setAttribute("aria-pressed", String(i === lockPick));
    $(".lstate", b).innerHTML = bi(s[1], s[2]);
  });
  var t = $("#locktext");
  if (lockPick < 0) { t.innerHTML = '<p class="note" style="margin:0">' + bi("Touch a lock to see what it rests on.", "แตะกุญแจเพื่อดูว่ามันพึ่งอะไรอยู่") + "</p>"; return; }
  var x = LK[lockPick], s = lockState(x);
  t.innerHTML = "<h3>" + bi(esc(x.name.en), esc(x.name.th)) + "</h3><p>" + bi("Rests on: ", "พึ่งอยู่กับ: ") + bi(esc(x.rests.en), esc(x.rests.th)) + "</p><p><b>" + bi(s[1], s[2]) + ".</b> " + (regime === "fast" || x.safe ? bi(esc(x.fast.en), esc(x.fast.th)) : regime === "slow" ? bi("No usable method exists in this case, so nothing opens.", "กรณีนี้ไม่มีวิธีที่ใช้ได้จริง จึงไม่มีอะไรเปิด") : bi("Its puzzle is believed hard. Nobody has proved it hard.", "เชื่อกันว่าโจทย์ของมันยาก แต่ยังไม่มีใครพิสูจน์ว่ายาก")) + "</p>";
}
$("#regimes").addEventListener("click", function (e) { var b = e.target.closest("button"); if (!b) return; regime = b.dataset.r; setSim(regime !== "base", true); });
$("#lockwall").addEventListener("click", function (e) { var b = e.target.closest(".lock"); if (!b) return; lockPick = +b.dataset.i; drawLocks(); });
renders.push(drawLocks);

/* a toy vault: a made-up lock with a short key, searched for real */
var V = { bits: 20, run: 0, msg: null };
function mix(x) { x ^= x >>> 16; x = Math.imul(x, 0x7feb352d); x ^= x >>> 15; x = Math.imul(x, 0x846ca68b); x ^= x >>> 16; return x >>> 0; }
function vaultSecret(bits) { var size = Math.pow(2, bits); return Math.floor(size * (.62 + .3 * (mix(bits * 977) / 4294967296))); }
function drawVault() {
  $("#v-bits").innerHTML = [16, 20, 24, 26].map(function (b) { return '<button type="button" data-v="' + b + '" aria-pressed="' + (V.bits === b) + '">' + b + "</button>"; }).join("");
  $("#v-say").textContent = V.msg ? V.msg() : L("Keys in the pile: ", "จำนวนกุญแจในกอง: ") + num(Math.pow(2, V.bits));
}
function vaultRun() {
  var id = ++V.run, bits = V.bits, size = Math.pow(2, bits), target = mix(vaultSecret(bits) ^ 0x5bd1e995), k = 0, t0 = Date.now(), bar = $("#v-bar");
  $("#v-stop").hidden = false;
  (function tick() {
    if (id !== V.run) return;
    var end = Math.min(size, k + 1500000), hit = -1;
    for (; k < end; k++) { if (mix(k ^ 0x5bd1e995) === target) { hit = k; break; } }
    bar.style.width = (100 * k / size).toFixed(1) + "%";
    if (hit >= 0 || k >= size) {
      var ms = Date.now() - t0; $("#v-stop").hidden = true;
      V.msg = function () { return L("Found after " + num(hit + 1) + " tries of " + num(size) + ", in " + num(ms) + " ms. Checking that one key: 1 step.", "เจอหลังลอง " + num(hit + 1) + " ครั้ง จาก " + num(size) + " ใช้ " + num(ms) + " ms ส่วนการตรวจกุญแจดอกนั้น: 1 ขั้น"); };
      drawVault(); return;
    }
    $("#v-say").textContent = L("Tried ", "ลองไปแล้ว ") + num(k) + " / " + num(size);
    setTimeout(tick, 0);
  })();
}
$("#v-bits").addEventListener("click", function (e) { var b = e.target.closest("button"); if (!b) return; V.run++; V.bits = +b.dataset.v; V.msg = null; $("#v-bar").style.width = "0"; $("#v-stop").hidden = true; drawVault(); $('#v-bits [data-v="' + V.bits + '"]').focus(); });
$("#v-run").addEventListener("click", vaultRun);
$("#v-stop").addEventListener("click", function () { V.run++; $("#v-stop").hidden = true; V.msg = function () { return L("Stopped.", "หยุดแล้ว"); }; drawVault(); });
$("#v-oracle").addEventListener("click", function () {
  V.run++; $("#v-stop").hidden = true;
  V.msg = sim !== "on" ? function () { return L("The oracle exists only in the simulation. Touch the slash at the top to enter it.", "ออราเคิลมีแต่ในภาพจำลอง แตะขีดด้านบนเพื่อเข้าไป"); }
    : function () { return L("The oracle is fiction: key " + num(vaultSecret(V.bits)) + " was written down when this toy lock was built. No search ran.", "ออราเคิลเป็นเรื่องแต่ง: กุญแจหมายเลข " + num(vaultSecret(V.bits)) + " ถูกจดไว้ตอนสร้างกุญแจของเล่นนี้ ไม่มีการค้น"); };
  drawVault();
});
renders.push(drawVault);

/* ---------- the unread library ---------- */
var LINES = 17.4e6, PER = 50, METRES = LINES / PER * 0.0001;
var LB = { s: 10, r: 1, h: 2000, read: 0, shown: 0 };
function libSegs() {
  function seg(id, vals, k, unit) { $(id).innerHTML = vals.map(function (v) { return '<button type="button" data-v="' + v + '" aria-pressed="' + (LB[k] === v) + '">' + num(v) + (unit || "") + "</button>"; }).join(""); }
  seg("#lib-s", [5, 10, 30, 60], "s"); seg("#lib-r", [1, 10, 100], "r"); seg("#lib-h", [1000, 2000], "h");
}
function libText() {
  var py = LINES * LB.s / 3600 / LB.h, cal = py / LB.r, pct = 100 * LB.read / LINES, used = LB.read * LB.s / 3600 / LB.h / LB.r;
  $("#libsay").textContent = LB.read <= 0 ? L("Bookmark at the first line.", "ที่คั่นหนังสืออยู่ที่บรรทัดแรก")
    : L("Read so far: " + num(LB.read) + " lines of 17.4 million (" + pct.toFixed(pct < 10 ? 2 : 1) + "%). Bookmark at " + (METRES * LB.read / LINES).toFixed(2) + " m of " + METRES.toFixed(1) + " m. Time used: " + used.toFixed(used < 10 ? 2 : 1) + " working years.",
        "อ่านไปแล้ว " + num(LB.read) + " บรรทัด จาก 17.4 ล้าน (" + pct.toFixed(pct < 10 ? 2 : 1) + "%) ที่คั่นอยู่ที่ " + (METRES * LB.read / LINES).toFixed(2) + " ม. จาก " + METRES.toFixed(1) + " ม. ใช้เวลาไป " + used.toFixed(used < 10 ? 2 : 1) + " ปีทำงาน");
  $("#libcalc").textContent = L("All of it, once: " + py.toFixed(1) + " person-years." + (LB.r > 1 ? " Split evenly among " + LB.r + " readers: " + cal.toFixed(1) + " years." : ""),
    "อ่านครบหนึ่งรอบ: " + py.toFixed(1) + " ปีคน" + (LB.r > 1 ? " ถ้าแบ่งเท่ากันให้ผู้อ่าน " + LB.r + " คน: " + cal.toFixed(1) + " ปี" : ""));
}
function drawLib() {
  var cv = $("#libcv"), c = cv.getContext("2d"), Wd = 900, Ht = 520, cx = 450, cy = 215, z, k;
  function sc(zm) { return 1 / (1 + zm / 3.2); }
  function X(side, zm) { return cx + side * 430 * sc(zm); }
  function Y(v, zm) { return cy + v * sc(zm); }
  c.fillStyle = "#05070a"; c.fillRect(0, 0, Wd, Ht);
  var fl = c.createLinearGradient(0, cy, 0, Ht); fl.addColorStop(0, "#0b0f18"); fl.addColorStop(1, "#1b2231");
  c.fillStyle = fl; c.beginPath(); c.moveTo(X(-1, 0), Y(290, 0)); c.lineTo(X(1, 0), Y(290, 0)); c.lineTo(X(1, METRES), Y(290, METRES)); c.lineTo(X(-1, METRES), Y(290, METRES)); c.fill();
  [-1, 1].forEach(function (side) {
    c.fillStyle = "#121826"; c.beginPath(); c.moveTo(X(side, 0), Y(-210, 0)); c.lineTo(X(side, METRES), Y(-210, METRES)); c.lineTo(X(side, METRES), Y(290, METRES)); c.lineTo(X(side, 0), Y(290, 0)); c.fill();
    c.strokeStyle = "#55607a"; c.lineWidth = 1;
    for (k = 0; k <= 5; k++) { var v = -210 + k * 100; c.beginPath(); c.moveTo(X(side, 0), Y(v, 0)); c.lineTo(X(side, METRES), Y(v, METRES)); c.stroke(); }
    for (z = 0; z <= METRES; z += .5) { c.globalAlpha = z % 1 ? .35 : .8; c.beginPath(); c.moveTo(X(side, z), Y(-210, z)); c.lineTo(X(side, z), Y(290, z)); c.stroke(); }
    c.globalAlpha = 1;
  });
  c.fillStyle = "#06080c"; c.fillRect(X(-1, METRES), Y(-210, METRES), X(1, METRES) - X(-1, METRES), Y(290, METRES) - Y(-210, METRES));
  var zb = METRES * LB.shown / LINES, s = sc(zb);
  c.fillStyle = "rgba(255,210,74,.2)"; c.beginPath(); c.moveTo(X(1, 0), Y(-210, 0)); c.lineTo(X(1, zb), Y(-210, zb)); c.lineTo(X(1, zb), Y(290, zb)); c.lineTo(X(1, 0), Y(290, 0)); c.fill();
  c.strokeStyle = "#ffd24a"; c.lineWidth = 3; c.beginPath(); c.moveTo(X(1, zb), Y(-210, zb)); c.lineTo(X(1, zb), Y(290, zb)); c.stroke();
  var px = cx + 200 * s, py = Y(290, zb), hgt = 320 * s;
  c.strokeStyle = "#f3eee0"; c.fillStyle = "#f3eee0"; c.lineWidth = Math.max(1.5, 9 * s); c.lineCap = "round";
  c.beginPath(); c.arc(px, py - hgt * .9, hgt * .1, 0, 6.3); c.fill();
  c.beginPath(); c.moveTo(px, py - hgt * .78); c.lineTo(px, py - hgt * .36); c.lineTo(px - hgt * .13, py); c.moveTo(px, py - hgt * .36); c.lineTo(px + hgt * .13, py);
  c.moveTo(px - hgt * .17, py - hgt * .52); c.lineTo(px, py - hgt * .7); c.lineTo(px + hgt * .2, py - hgt * .56); c.stroke();
  c.fillStyle = "#b9b3a2"; c.font = '700 15px "JetBrains Mono",monospace'; c.textAlign = "center";
  c.fillText(METRES.toFixed(1) + " m", cx, Y(-210, METRES) - 8);
}
function libRead(what) {
  var day = LB.r * 8 * 3600 / LB.s, year = LB.r * LB.h * 3600 / LB.s, from = LB.read;
  LB.read = what === "reset" ? 0 : Math.min(LINES, LB.read + (what === "day" ? day : what === "year" ? year : year * 10));
  libText();
  if (still) { LB.shown = LB.read; drawLib(); return; }
  var t0 = performance.now(), to = LB.read;
  (function step(now) { var u = Math.min(1, (now - t0) / 900); LB.shown = from + (to - from) * (1 - Math.pow(1 - u, 3)); drawLib(); if (u < 1 && LB.read === to) requestAnimationFrame(step); })(t0);
}
$$("[data-read]").forEach(function (b) { b.addEventListener("click", function () { libRead(b.dataset.read); }); });
["s", "r", "h"].forEach(function (k) { $("#lib-" + k).addEventListener("click", function (e) { var b = e.target.closest("button"); if (!b) return; LB[k] = +b.dataset.v; libSegs(); libText(); $("#lib-" + k + ' [data-v="' + LB[k] + '"]').focus(); }); });
$("#lib-share").addEventListener("click", function () {
  var py = LINES * LB.s / 3600 / LB.h;
  openShare({ hash: "library?s=" + LB.s + "&r=" + LB.r + "&h=" + LB.h,
    title: ["A proof 17.4 million lines long", "บทพิสูจน์ยาว 17.4 ล้านบรรทัด"],
    lines: [["At " + LB.s + " seconds a line, reading it once takes one person " + py.toFixed(1) + " working years.", "ถ้าอ่านบรรทัดละ " + LB.s + " วินาที คนหนึ่งคนอ่านจบหนึ่งรอบใช้ " + py.toFixed(1) + " ปีทำงาน"], ["Two programs checked every line. Checking and understanding are not the same thing.", "โปรแกรมสองตัวตรวจครบทุกบรรทัดแล้ว การตรวจกับการเข้าใจไม่ใช่เรื่องเดียวกัน"]] });
});
renders.push(function () { libSegs(); libText(); });

/* the green check: a small checker, a statement, three houses */
var K4 = { n: 4, edges: [[0, 1], [0, 2], [0, 3], [1, 2], [1, 3], [2, 3]] };
var STREET = [
  { name: ["House 1: five rooms", "บ้านหลังที่ 1: ห้าห้อง"], n: starter.n, edges: starter.edges },
  { name: ["House 2: thirteen rooms", "บ้านหลังที่ 2: สิบสามห้อง"], n: big.n, edges: big.edges },
  { name: ["House 3: four rooms that all touch each other", "บ้านหลังที่ 3: สี่ห้องที่ติดกันหมดทุกห้อง"], n: K4.n, edges: K4.edges }];
var G = { fixed: false, ran: false, read: false, rows: null, verdict: null };
function greenCheck() {
  /* The statement, as data: with the extra condition, a house is only tested when it has zero rooms. */
  G.rows = STREET.map(function (hs) {
    if (!G.fixed && hs.n !== 0) return { ok: true, why: ["has " + hs.n + " rooms, so the statement asks nothing of it", "มี " + hs.n + " ห้อง ข้อความจึงไม่ได้เรียกร้องอะไรจากบ้านหลังนี้"] };
    var s = makeBT(hs.n, hs.edges, 0), r; while (!(r = s.step(100000))) {}
    return r === "sat" ? { ok: true, why: ["a valid filling exists (" + s.stats().nodes + " placements)", "มีแบบที่ถูกต้อง (ลอง " + s.stats().nodes + " ครั้ง)"] } : { ok: false, why: ["no valid filling exists: three cannot haunt it", "ไม่มีแบบที่ถูกต้อง: สามตนอยู่บ้านนี้ไม่ได้"] };
  });
  G.verdict = G.rows.every(function (r) { return r.ok; }); G.ran = true;
}
function drawGreen() {
  var cond = '<mark>rooms h = 0 →</mark> ';
  $("#g-stmt").innerHTML = "theorem street_ok :\n  ∀ h ∈ street, " + (G.fixed ? "" : G.read ? cond : "rooms h = 0 → ") + "three_colourable h";
  $("#g-street").innerHTML = STREET.map(function (hs, i) { var r = G.ran ? G.rows[i] : null; return '<li class="' + (r ? (r.ok ? "ok" : "bad") : "") + '"><b>' + bi(hs.name[0], hs.name[1]) + "</b>" + (r ? '<br><span aria-hidden="true">' + (r.ok ? "✓ " : "✕ ") + "</span>" + bi(r.why[0], r.why[1]) : "") + "</li>"; }).join("");
  $("#g-read").disabled = !(G.ran && !G.fixed); $("#g-fix").disabled = !(G.read && !G.fixed);
  var s = $("#g-say");
  s.className = "say" + (G.ran ? (G.verdict ? " ok" : " bad") : "");
  s.textContent = !G.ran ? ""
    : G.fixed ? L("✕ Rejected. With the extra condition gone, the checker tests all three houses, and house 3 fails. The claim on the cover is false.", "✕ ไม่ผ่าน เมื่อเอาเงื่อนไขเกินออก ตัวตรวจทดสอบบ้านครบทั้งสามหลัง และบ้านหลังที่ 3 ไม่ผ่าน ข้ออ้างบนหน้าปกเป็นเท็จ")
    : G.read ? L("The file says: every house with zero rooms can be haunted. No house on the street has zero rooms. The check was right. The cover is not what was proved.", "ไฟล์บอกว่า: บ้านทุกหลังที่มีศูนย์ห้อง ให้สามตนอยู่ได้ แต่ไม่มีบ้านหลังไหนบนถนนที่มีศูนย์ห้อง การตรวจถูกต้อง แต่สิ่งที่พิสูจน์ไม่ใช่สิ่งที่อยู่บนหน้าปก")
    : L("✓ Accepted. No errors.", "✓ ผ่าน ไม่มีข้อผิดพลาด");
}
$("#g-run").addEventListener("click", function () { greenCheck(); drawGreen(); });
$("#g-read").addEventListener("click", function () { G.read = true; drawGreen(); $("#g-fix").focus(); });
$("#g-fix").addEventListener("click", function () { G.fixed = true; greenCheck(); drawGreen(); $("#g-run").focus(); });
renders.push(drawGreen);

/* ---------- status: re-read the published status file while the page is in view ---------- */
function stamp(iso) {
  var m = /^(\d{4})-(\d\d)-(\d\d)(?:T(\d\d):(\d\d))?/.exec(iso || ""); if (!m) return iso || "";
  var EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], TH = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."];
  return +m[3] + " " + (lang === "th" ? TH : EN)[+m[2] - 1] + " " + m[1] + (m[4] ? ", " + m[4] + ":" + m[5] + " UTC" : "");
}
var live = { status: null, watch: null };
function drawLive() {
  var s = live.status;
  if (typeof silenceDraw === "function" && $("#silence-time")) silenceDraw();
  if (s && (s.revision !== D.status.revision || s.sources_checked_at !== D.status.sources_checked_at)) {
    $("#strip").innerHTML = "<b>P vs NP: " + esc(s.official_label[lang] || s.official_label.en) + '</b> <span class="when">' + L("sources checked ", "ตรวจที่มา ") + stamp(s.sources_checked_at) + ' · <a class="fresh" href="">' + L("this page has a newer revision: reload", "หน้านี้มีฉบับใหม่กว่า: โหลดใหม่") + "</a></span>";
  }
  var w = live.watch, mo = $("#monitor");
  if (w && w.polled_at) {
    var ids = Object.keys(w.sources || {}), ok = ids.filter(function (i) { return w.sources[i].ok; }).length;
    var late = w.stale || Date.now() - Date.parse(w.polled_at) > 3 * 3600e3;      /* the job may have stopped: an old poll is late too */
    mo.className = "monitor" + (late ? " late" : "");
    mo.textContent = (late ? L("Monitoring delayed. Last full check: ", "การตรวจอัตโนมัติล่าช้า ตรวจครบครั้งล่าสุด: ") + stamp(w.last_all_ok_at || "") + ". " : "") +
      L("Sources polled ", "ตรวจที่มาอัตโนมัติเมื่อ ") + stamp(w.polled_at) + L(": " + ok + " of " + ids.length + " answered. Finds waiting for review: ", ": ตอบกลับ " + ok + " จาก " + ids.length + " แหล่ง สิ่งที่พบและรอตรวจทาน: ") + (w.candidates_open || 0) +
      L(". Last change to this page's text: ", " แก้ข้อความในหน้านี้ล่าสุด: ") + stamp((s || D.status).editorial_updated_at) + ".";
  }
}
function poll() {
  if (document.hidden || location.protocol === "file:") return;
  fetch("status.json", { cache: "no-store" }).then(function (r) { return r.ok ? r.json() : null; }).then(function (j) { if (j && j.official_label) { live.status = j; drawLive(); } }).catch(function () {});
  if ((live.status || D.status).monitoring === "on") fetch(D.watch, { cache: "no-store" }).then(function (r) { return r.ok ? r.json() : null; }).then(function (j) { if (j) { live.watch = j; drawLive(); } }).catch(function () {});
}
renders.push(drawLive);
setInterval(poll, 60000);
document.addEventListener("visibilitychange", function () { if (!document.hidden) poll(); });

/* ---------- sharing: a link that restores the state, and a picture that carries its own labels ---------- */
var SH = null;
function wrapText(c, text, maxW) {
  var words = text.split(" "), lines = [], cur = "";
  function push(w) {
    if (c.measureText(w).width <= maxW) return w;
    var out = "";                       /* a long run with no spaces (Thai): break between clusters */
    for (var i = 0; i < w.length; i++) {
      var ch = w[i], next = out + ch, mark = /[ัิ-ฺ็-๎ะาำๅๆ]/.test(ch), lead = /[เ-ไ]/.test(out.slice(-1));
      if (c.measureText(next).width > maxW && !mark && !lead && out) { lines.push(out); out = ch; } else out = next;
    }
    return out;
  }
  words.forEach(function (w) {
    var t = cur ? cur + " " + w : w;
    if (c.measureText(t).width <= maxW) cur = t; else { if (cur) lines.push(cur); cur = push(w); }
  });
  if (cur) lines.push(cur);
  return lines;
}
function drawCard(cv, tall) {
  var w = tall ? 1080 : 1200, h = tall ? 1920 : 630, c = cv.getContext("2d"), on = sim === "on", th = lang === "th", m = tall ? 70 : 56, y;
  cv.width = w; cv.height = h;
  var g = c.createLinearGradient(0, 0, 0, h);
  if (on) { g.addColorStop(0, "#0b0306"); g.addColorStop(.8, "#3a121b"); } else { g.addColorStop(0, "#03040a"); g.addColorStop(.8, "#16203a"); }
  c.fillStyle = g; c.fillRect(0, 0, w, h);
  var r = rng(7), i; c.fillStyle = "#f3eee0";
  for (i = 0; i < 140; i++) { c.globalAlpha = .4 + r() * .6; c.beginPath(); c.arc(r() * w, r() * h * .6, r() * 1.5 + .4, 0, 6.3); c.fill(); }
  c.globalAlpha = 1;
  c.fillStyle = on ? "#ff8f86" : "#f3eee0"; c.beginPath(); c.arc(w - (tall ? 170 : 130), tall ? 210 : 110, tall ? 90 : 58, 0, 6.3); c.fill();
  var acc = on ? "#ff5d70" : "#8dffc0", fs = tall ? 210 : 120;
  c.font = fs + 'px "Anton","Kanit",Impact,sans-serif'; c.textBaseline = "alphabetic"; c.textAlign = "left";
  c.shadowColor = acc; c.shadowBlur = 34; c.fillStyle = acc;
  y = tall ? 420 : 170;
  var sign = on ? "P = NP" : "P ≠ NP"; c.fillText(sign, m, y); c.shadowBlur = 0;
  if (on) {
    c.save(); c.translate(m + c.measureText(sign).width + 30, y - fs * .55); c.rotate(-.06);
    c.font = '700 ' + (tall ? 44 : 30) + 'px "JetBrains Mono",monospace'; var t = th ? "ภาพจำลอง" : "SIMULATION", tw = c.measureText(t).width;
    c.strokeStyle = "#ffd24a"; c.lineWidth = 4; c.strokeRect(-12, -(tall ? 48 : 34), tw + 24, tall ? 66 : 48); c.fillStyle = "#ffd24a"; c.fillText(t, 0, 0); c.restore();
  }
  y += tall ? 130 : 78;
  c.fillStyle = "#f3eee0"; c.font = (th ? "800 " : "700 ") + (tall ? 76 : 50) + 'px ' + (th ? '"Kanit","Sarabun",sans-serif' : '"Atkinson Hyperlegible","Sarabun",sans-serif');
  wrapText(c, SH.title[th ? 1 : 0], w - 2 * m).slice(0, tall ? 5 : 2).forEach(function (ln) { c.fillText(ln, m, y); y += tall ? 96 : 62; });
  y += tall ? 30 : 6;
  c.font = (tall ? 46 : 30) + 'px "Atkinson Hyperlegible","Sarabun",sans-serif'; c.fillStyle = "#e6e0cf";
  (SH.lines || []).forEach(function (pair) { wrapText(c, pair[th ? 1 : 0], w - 2 * m).slice(0, tall ? 6 : 2).forEach(function (ln) { c.fillText(ln, m, y); y += tall ? 64 : 40; }); y += tall ? 24 : 8; });
  var s = live.status || D.status, sh = tall ? 150 : 86;
  c.fillStyle = "rgba(6,8,12,.92)"; c.fillRect(0, h - sh, w, sh);
  c.font = '700 ' + (tall ? 34 : 24) + 'px "JetBrains Mono","Sarabun",monospace'; c.fillStyle = "#8dffc0";
  c.fillText("P vs NP: " + (s.official_label[lang] || s.official_label.en) + " · " + L("sources checked ", "ตรวจที่มา ") + stamp(s.sources_checked_at.slice(0, 10)), m, h - sh + (tall ? 62 : 36));
  c.fillStyle = "#ffd24a"; c.fillText("nanobotco.github.io/p-vs-np" + (on ? L(" · simulation, not news", " · ภาพจำลอง ไม่ใช่ข่าว") : ""), m, h - sh + (tall ? 116 : 68));
}
function openShare(o) {
  SH = o; SH.url = publicLink(o.hash || "");
  $("#sharetext").textContent = o.title[lang === "th" ? 1 : 0];
  $("#sharelink").value = SH.url; $("#sh-say").textContent = "";
  $("#sh-share").hidden = !navigator.share;
  var paint = function () { showPic(false); };
  paint(); if (document.fonts && document.fonts.ready) document.fonts.ready.then(paint);
  var d = $("#sharebox"); if (d.showModal) d.showModal(); else d.setAttribute("open", "");
}
function said(en, th) { $("#sh-say").textContent = L(en, th); }
$("#sh-close").addEventListener("click", function () { var d = $("#sharebox"); if (d.close) d.close(); else d.removeAttribute("open"); });
$("#sh-share").addEventListener("click", function () {
  navigator.share({ title: SH.title[lang === "th" ? 1 : 0], text: (SH.lines || []).map(function (p) { return p[lang === "th" ? 1 : 0]; }).join(" "), url: SH.url }).catch(function () {});
});
$("#sh-copy").addEventListener("click", function () {
  var inp = $("#sharelink");
  function old() { inp.focus(); inp.select(); try { document.execCommand("copy"); said("Link copied.", "คัดลอกลิงก์แล้ว"); } catch (e) { said("Copying was refused. The link is selected: copy it by hand.", "คัดลอกไม่ได้ ลิงก์ถูกเลือกไว้แล้ว คัดลอกเองได้"); } }
  if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(SH.url).then(function () { said("Link copied.", "คัดลอกลิงก์แล้ว"); }, old); else old();
});
/* The picture is shown as an image, so a long press saves it where a download is refused. */
var picUrl = null;
function showPic(tall, then) {
  var cv = document.createElement("canvas"); drawCard(cv, tall);
  cv.toBlob(function (b) {
    if (!b) { said("The picture could not be made here.", "สร้างรูปตรงนี้ไม่ได้"); return; }
    if (picUrl) URL.revokeObjectURL(picUrl);
    picUrl = URL.createObjectURL(b);
    var im = $("#sharepic"); im.src = picUrl; im.className = tall ? "tall" : "";
    im.alt = SH.title[lang === "th" ? 1 : 0] + ". " + L("P vs NP: unsolved.", "P กับ NP: ยังไม่มีใครแก้ได้");
    if (then) then();
  }, "image/png");
}
function savePic(tall) {
  showPic(tall, function () {
    var a = document.createElement("a"); a.href = picUrl; a.download = "p-vs-np-" + (tall ? "tall" : "wide") + ".png";
    document.body.appendChild(a); a.click(); a.remove();
    said("Picture ready. If nothing downloaded, long-press the picture to save it.", "รูปพร้อมแล้ว ถ้าไม่มีการดาวน์โหลด ให้กดค้างที่รูปเพื่อบันทึก");
  });
}
$("#sh-wide").addEventListener("click", function () { savePic(false); });
$("#sh-tall").addEventListener("click", function () { savePic(true); });
$("#share-status").addEventListener("click", function () {
  openShare({ hash: "", title: ["Can every answer that is easy to check also be easy to find?", "คำตอบที่ตรวจได้เร็ว จะหาได้เร็วด้วยไหม"], lines: [["Nobody knows. P vs NP is unsolved.", "ยังไม่มีใครรู้ P กับ NP ยังไม่มีใครแก้ได้"]] });
});
$$("[data-share]").forEach(function (a) {
  a.addEventListener("click", function (e) {
    if (!navigator.share) return;                  /* without a share sheet, the link opens the event's own page */
    e.preventDefault();
    var id = a.dataset.share.split("/")[1], ev = D.events.filter(function (x) { return x.id === id; })[0];
    navigator.share({ title: ev[lang], url: D.url + (lang === "th" ? "th/" : "") + a.dataset.share }).catch(function () {});
  });
});

/* ---------- the fixed night scene ---------- */
var cv = $("#night"), cx = cv.getContext("2d"), SW = 0, SH2 = 0, flash = 0, t0 = performance.now(), sceneOn = true;
var stars = [], graves = [], eyes = [], wins = [];
(function () { var r = rng(7), i; for (i = 0; i < 150; i++) stars.push([r(), r() * .62, r() * 1.3 + .4, r() * 6.28]); for (i = 0; i < 11; i++) graves.push([r(), r() < .35, .7 + r() * .6]); for (i = 0; i < 9; i++) eyes.push([r(), .80 + r() * .17, r() * 6.28]); for (i = 0; i < 14; i++) wins.push([r(), r() * 6.28]); })();
function size() { var d = Math.min(2, window.devicePixelRatio || 1); SW = cv.clientWidth; SH2 = cv.clientHeight; cv.width = Math.round(SW * d); cv.height = Math.round(SH2 * d); cx.setTransform(d, 0, 0, d, 0, 0); }
function ridge(x, k) { return SH2 * (.70 + .09 * k) + Math.sin(x / (190 + 70 * k) + k * 2.1) * SH2 * .03 + Math.sin(x / 83 + k) * SH2 * .008; }
function scene(now) {
  var t = (now - t0) / 1000, eq = sim === "on", Wd = SW, Ht = SH2, i, x;
  var g = cx.createLinearGradient(0, 0, 0, Ht);
  if (eq) { g.addColorStop(0, "#0b0306"); g.addColorStop(.75, "#3a121b"); } else { g.addColorStop(0, "#03040a"); g.addColorStop(.75, "#16203a"); }
  cx.fillStyle = g; cx.fillRect(0, 0, Wd, Ht);
  cx.fillStyle = eq ? "#ffd9d2" : "#f3eee0";
  for (i = 0; i < stars.length; i++) { var s = stars[i]; cx.globalAlpha = still ? .8 : .45 + .5 * Math.sin(t * 1.3 + s[3]); cx.beginPath(); cx.arc(s[0] * Wd, s[1] * Ht, s[2], 0, 6.3); cx.fill(); }
  cx.globalAlpha = 1;
  var mx = Wd * (Wd < 700 ? .84 : .90), my = Ht * .17, mr = Math.min(Wd, Ht) * .075;
  var halo = cx.createRadialGradient(mx, my, mr * .6, mx, my, mr * 4); halo.addColorStop(0, eq ? "rgba(255,93,112,.5)" : "rgba(243,238,224,.35)"); halo.addColorStop(1, "rgba(0,0,0,0)");
  cx.fillStyle = halo; cx.fillRect(mx - mr * 4, my - mr * 4, mr * 8, mr * 8);
  cx.fillStyle = eq ? "#ff8f86" : "#f3eee0"; cx.beginPath(); cx.arc(mx, my, mr, 0, 6.3); cx.fill();
  cx.fillStyle = eq ? "#1c0a10" : "#0c1220"; cx.beginPath(); cx.moveTo(0, Ht); for (x = 0; x <= Wd + 20; x += 20) cx.lineTo(x, ridge(x, 0)); cx.lineTo(Wd, Ht); cx.fill();
  var hx = Wd * (Wd < 700 ? .74 : .86), u = Math.min(Wd, Ht) * .028, hy = ridge(hx, 0) + u * .6;
  cx.fillStyle = "#04050a"; cx.fillRect(hx - 4 * u, hy - 6 * u, 8 * u, 6 * u);
  cx.beginPath(); cx.moveTo(hx - 4.8 * u, hy - 6 * u); cx.lineTo(hx, hy - 10 * u); cx.lineTo(hx + 4.8 * u, hy - 6 * u); cx.fill();
  cx.fillRect(hx + 3 * u, hy - 11 * u, 2.6 * u, 11 * u);
  cx.beginPath(); cx.moveTo(hx + 2.5 * u, hy - 11 * u); cx.lineTo(hx + 4.3 * u, hy - 15 * u); cx.lineTo(hx + 6.1 * u, hy - 11 * u); cx.fill();
  var slots = [[-3, -5], [-1, -5], [1, -5], [-3, -2.6], [1, -2.6], [3.7, -9.6], [3.7, -6.6], [3.7, -3.4], [-.6, -7.6], [-1, -2.6], [3.7, -12]];
  for (i = 0; i < slots.length; i++) {
    var lit = eq ? true : (i % 3 === 0 || i === 5), fl = Math.sin(t * (2 + wins[i][0] * 5) + wins[i][1]);
    if (!lit) continue;
    cx.fillStyle = eq ? "#ff5d70" : "#ffd24a"; cx.globalAlpha = still ? .9 : (eq ? .75 + .25 * fl : .78 + .12 * fl); cx.fillRect(hx + slots[i][0] * u, hy + slots[i][1] * u, 1.1 * u, 1.5 * u);
  }
  cx.globalAlpha = 1; cx.strokeStyle = "#04050a"; cx.lineCap = "round";
  (function br(x1, y1, a, l, wd, d) { var x2 = x1 + Math.cos(a) * l, y2 = y1 + Math.sin(a) * l; cx.lineWidth = wd; cx.beginPath(); cx.moveTo(x1, y1); cx.lineTo(x2, y2); cx.stroke(); if (d > 0) { br(x2, y2, a - .45 + .1 * Math.sin(d * 3), l * .72, wd * .66, d - 1); br(x2, y2, a + .5 - .1 * Math.cos(d * 2), l * .68, wd * .66, d - 1); } })(Wd * .08, ridge(Wd * .08, 1) + 10, -1.45, Ht * .12, Math.max(5, Wd * .008), 6);
  cx.fillStyle = "#020306"; cx.beginPath(); cx.moveTo(0, Ht); for (x = 0; x <= Wd + 20; x += 20) cx.lineTo(x, ridge(x, 1)); cx.lineTo(Wd, Ht); cx.fill();
  for (i = 0; i < graves.length; i++) {
    var gx = (.04 + graves[i][0] * .92) * Wd, gy = ridge(gx, 1) + 4, sc = u * graves[i][2];
    if (graves[i][1]) { cx.fillRect(gx - .18 * sc, gy - 2.2 * sc, .36 * sc, 2.2 * sc); cx.fillRect(gx - .7 * sc, gy - 1.7 * sc, 1.4 * sc, .34 * sc); }
    else { cx.beginPath(); cx.moveTo(gx - .7 * sc, gy); cx.lineTo(gx - .7 * sc, gy - 1.2 * sc); cx.arc(gx, gy - 1.2 * sc, .7 * sc, Math.PI, 0); cx.lineTo(gx + .7 * sc, gy); cx.fill(); }
  }
  if (eq) { cx.fillStyle = "#ffd24a"; for (i = 0; i < eyes.length; i++) { if (!still && Math.sin(t * .9 + eyes[i][2]) > .9) continue; var ex = eyes[i][0] * Wd, ey = eyes[i][1] * Ht; cx.beginPath(); cx.ellipse(ex - 5, ey, 3.2, 1.8, 0, 0, 6.3); cx.ellipse(ex + 5, ey, 3.2, 1.8, 0, 0, 6.3); cx.fill(); } }
  for (i = 0; i < 3; i++) { var fx = (((still ? 0 : t) * (8 + i * 5) + i * 400) % (Wd + 800)) - 400, fy = Ht * (.66 + i * .09), fg = cx.createRadialGradient(fx, fy, 10, fx, fy, 420); fg.addColorStop(0, eq ? "rgba(255,120,130,.12)" : "rgba(190,205,230,.11)"); fg.addColorStop(1, "rgba(0,0,0,0)"); cx.fillStyle = fg; cx.save(); cx.translate(fx, fy); cx.scale(1, .22); cx.translate(-fx, -fy); cx.beginPath(); cx.arc(fx, fy, 420, 0, 6.3); cx.fill(); cx.restore(); }
  if (flash > 0) { cx.fillStyle = "rgba(235,240,255," + (flash * .22) + ")"; cx.fillRect(0, 0, Wd, Ht); flash -= .2; }
}
/* The scene only moves while a part of the page that shows it is on screen, at about twelve frames a second. */
var last = 0, seen = {};
function loop(now) { if (!document.hidden && sceneOn && now - last > 80) { last = now; scene(now); } requestAnimationFrame(loop); }
if ("IntersectionObserver" in window) {
  var io = new IntersectionObserver(function (es) { es.forEach(function (e) { seen[e.target.id || e.target.className] = e.isIntersecting; }); sceneOn = Object.keys(seen).some(function (k) { return seen[k]; }); });
  $$(".hero,.window").forEach(function (el, i) { if (!el.id) el.id = "win" + i; io.observe(el); });
}
size(); addEventListener("resize", function () { size(); scene(performance.now()); });
renders.push(function () { scene(performance.now()); });
/* Dread pass: static backdrop; no decorative animation loop. */
$$("[data-flash]").forEach(function (w) { w.addEventListener("click", function () { if (!still) flash = 1; }); });

/* ---------- The witness: real bounded computations, historical replay, and honest silence ---------- */
var DC = window.DreadCore, ds = {phase:0,code:null,salt:0,target:null,found:null,ms:0}, dw = {human:false,first:null,second:null}, proofLines = null;
function randomCode(){var a=new Uint32Array(1);if(window.crypto&&crypto.getRandomValues){do{crypto.getRandomValues(a);}while(a[0]>=4294960000);return a[0]%10000;}return Math.floor(Math.random()*10000);}
function four(n){return String(n).padStart(4,'0');}
function sealDraw(){
  $('#seal-number').textContent=ds.phase===0?'— — — —':ds.phase===1?four(ds.code):ds.phase===2?'• • • •':four(ds.found.code);
  $('#seal-number').dataset.phase=ds.phase;
  $('#seal-close').hidden=ds.phase!==1;$('#seal-search').hidden=ds.phase!==2;
  $('#seal-new').hidden=ds.phase===1||ds.phase===2;
  $('#seal-result').textContent=ds.phase===0?L('Draw a number. Remember it.','สุ่มตัวเลข แล้วจำไว้'):ds.phase===1?L('For a moment, this number belongs to you.','ชั่วขณะหนึ่ง ตัวเลขนี้เป็นของคุณ'):ds.phase===2?L('The number has been discarded. Only its toy verifier remains: '+four(ds.target)+'.','ลบตัวเลขแล้ว เหลือเพียงค่าตัวตรวจจำลอง: '+four(ds.target)):L('Found. '+num(ds.found.attempts)+' candidates tested in '+ds.ms.toFixed(2)+' ms. No guess from you was needed.','พบแล้ว ทดสอบ '+num(ds.found.attempts)+' ค่าใน '+ds.ms.toFixed(2)+' มิลลิวินาที ไม่ต้องให้คุณเดา');
}
$('#seal-new').addEventListener('click',function(){ds={phase:1,code:randomCode(),salt:randomCode(),target:null,found:null,ms:0};sealDraw();$('#seal-close').focus();});
$('#seal-close').addEventListener('click',function(){ds.target=DC.seal(ds.code,ds.salt);ds.code=null;ds.phase=2;sealDraw();$('#seal-search').focus();});
$('#seal-search').addEventListener('click',function(){var t=performance.now();ds.found=DC.search(ds.target,ds.salt);ds.ms=performance.now()-t;ds.phase=3;sealDraw();$('#seal-new').focus();});
function witnessDraw(){
  var c=$('#witness-grid').getContext('2d'), i,x,y; c.fillStyle='#080a0c';c.fillRect(0,0,600,240);
  for(i=0;i<1000;i++){x=(i%50)*12;y=Math.floor(i/50)*12;c.fillStyle=dw.second&&dw.second.ok?'#a2b8ac':dw.first&&dw.first.ok?'#527a68':'#232b2e';c.fillRect(x+1,y+1,10,10);}
  if(dw.human){c.fillStyle='#ffdc91';c.fillRect(19*12+2,2,2,4);}
  $('#witness-line').textContent='1,999,000 + 2,000 = 2,001,000';
  $('#witness-human').disabled=dw.human;$('#witness-machine').disabled=!!dw.first;$('#witness-second').disabled=!dw.first||!!dw.second;
  $('#witness-result').textContent=dw.second?L('Two different checks: '+(dw.first.ok&&dw.second.ok?'accepted':'rejected')+'. Your own check: '+(dw.human?'one line.':'none. Time to read is still yours.'),'วิธีตรวจสองแบบ: '+(dw.first.ok&&dw.second.ok?'ผ่าน':'ไม่ผ่าน')+' คุณตรวจเอง '+(dw.human?'หนึ่งบรรทัด':'ยังไม่มี เวลาที่จะอ่านยังเป็นของคุณ')):dw.first?L(num(dw.first.checked)+' lines checked in '+dw.first.ms.toFixed(2)+' ms. No human reading required for this test.','ตรวจ '+num(dw.first.checked)+' บรรทัดใน '+dw.first.ms.toFixed(2)+' มิลลิวินาที การทดสอบนี้ไม่ต้องให้มนุษย์อ่าน'):dw.human?L('You report checking 1 of 100,000 lines.','คุณระบุว่าตรวจแล้ว 1 จาก 100,000 บรรทัด'):L('Can you check the arithmetic above?','คุณตรวจเลขข้างบนได้ไหม');
  $('#witness-grid').setAttribute('aria-label',L('Toy arithmetic: '+(dw.human?1:0)+' lines self-reported checked; '+(dw.first?dw.first.checked:0)+' recurrence checks; '+(dw.second?dw.second.checked:0)+' formula checks.','ตัวอย่างเลขคณิต: ตรวจเอง '+(dw.human?1:0)+' บรรทัด ตรวจสูตรเวียนเกิด '+(dw.first?dw.first.checked:0)+' ตรวจสูตรปิด '+(dw.second?dw.second.checked:0)));
}
$('#witness-human').addEventListener('click',function(){dw.human=true;witnessDraw();});
function witnessRun(mode){if(!proofLines)proofLines=DC.generate(100000);var t=performance.now(),r=DC.check(proofLines,mode);r.ms=performance.now()-t;return r;}
$('#witness-machine').addEventListener('click',function(){dw.first=witnessRun('recurrence');witnessDraw();});
$('#witness-second').addEventListener('click',function(){dw.second=witnessRun('formula');witnessDraw();});
$('#witness-reset').addEventListener('click',function(){dw={human:false,first:null,second:null};proofLines=null;witnessDraw();});
var lagEvent=D.events.find(function(e){return e.id==='eth';}),lagDays=DC.dayGap(lagEvent.occurred,lagEvent.at);
function lagDraw(){var n=+$('#lag-day').value,date=new Date(Date.parse(lagEvent.occurred)+n*86400000).toISOString().slice(0,10);$('#lag-clock').textContent=stamp(date);$('#lag-fill').style.width=(lagDays?100*n/lagDays:100)+'%';$('#lag-copy').textContent=n<lagDays?L('The labs later dated their discovery to '+stamp(lagEvent.occurred)+'. Their result was not yet published in this record. Day '+n+' of '+lagDays+'.','ต่อมาแล็บระบุวันค้นพบเป็น '+stamp(lagEvent.occurred)+' ตามบันทึกนี้ยังไม่เผยแพร่ผล วันที่ '+n+' จาก '+lagDays):L('Published. '+lagDays+' days after the reported discovery. P vs NP is still open in this record.','เผยแพร่แล้ว '+lagDays+' วันหลังวันที่รายงานว่าค้นพบ ตามบันทึกนี้ P กับ NP ยังเปิดอยู่');}
$('#lag-day').max=lagDays;$('#lag-day').addEventListener('input',lagDraw);
function silenceDraw(){var s=live.status||D.status, date=Date.parse(s.sources_checked_at), elapsed=Date.now()-date,txt;if(!Number.isFinite(date)||elapsed<0){txt='—';}else{var mins=Math.floor(elapsed/60000),days=Math.floor(mins/1440),h=Math.floor(mins/60)%24,m=mins%60;txt=(days?days+L('d ',' วัน '):'')+String(h).padStart(2,'0')+':'+String(m).padStart(2,'0');}$('#silence-time').textContent=txt;var w=live.watch,late=w&&(w.stale||Date.now()-Date.parse(w.polled_at)>10800000);$('#silence-state').textContent=L('Editorial check: ','ตรวจโดยบรรณาธิการ: ')+stamp(s.sources_checked_at)+'. '+(location.protocol==='file:'?L('Offline snapshot.','สำเนาออฟไลน์'):w&&w.polled_at?L('Watcher: ','ตัวตรวจอัตโนมัติ: ')+stamp(w.polled_at)+(late?L(' (delayed).',' (ล่าช้า)'):'.'):L('Watcher status not yet confirmed on this device.','ยังไม่ยืนยันสถานะตัวตรวจบนเครื่องนี้'));}
function knocksDraw(){var rows=D.events.filter(function(e){return e.kind==='result';}).sort(function(a,b){return a.at.localeCompare(b.at);});var el=$('#knock-list');el.textContent='';rows.forEach(function(e,i){var row=document.createElement('div'),a=document.createElement('a'),gap=document.createElement('span');row.className='knock-row';a.href=(lang==='th'?'th/':'')+'e/'+e.id+'/';a.textContent=stamp(e.at)+' · '+e[lang];gap.textContent=i?DC.dayGap(rows[i-1].at,e.at)+L(' days later',' วันต่อมา'):L('First entry','รายการแรก');row.append(gap,a);el.append(row);});}
$('#dread-share').addEventListener('click',function(){openShare({hash:'interval',title:['What has been found is not the same as what has been published.','สิ่งที่ค้นพบแล้วไม่เหมือนกับสิ่งที่เผยแพร่แล้ว'],lines:[[lagDays+' days between reported discovery and publication in the ETH record.','ช่วง '+lagDays+' วัน ระหว่างการค้นพบที่รายงานกับการเผยแพร่ผล ETH'],['P vs NP remains unsolved in this record.','ตามบันทึกนี้ P กับ NP ยังไม่มีใครแก้ได้']]});});
renders.push(function(){sealDraw();witnessDraw();lagDraw();silenceDraw();knocksDraw();$$ ("[data-dread-event]").forEach(function(a){a.href=(lang==="th"?"th/":"")+"e/"+a.dataset.dreadEvent+"/";});});
setInterval(function(){if(!document.hidden)silenceDraw();},15000);

/* ---------- start: language, then whatever the link asked for ---------- */
genAnnex(); annexSegs(); drawAnnex(); drawLib();
setLang(lang);
function applyLink(parts, start) {
  var b = parts.base, q = parts.q, v;
  if (q.get("sim") === "1") setSim(true);
  if (b === "annex") { v = +q.get("n"); if ([40, 150, 400, 800].indexOf(v) >= 0) AN.n = v; if (DEG[q.get("d")]) AN.d = q.get("d"); v = parseInt(q.get("seed"), 10); if (v > 0) AN.seed = Math.min(999999, v); annexReset(); annexRun(); }
  if (b === "library") { v = +q.get("s"); if ([5, 10, 30, 60].indexOf(v) >= 0) LB.s = v; v = +q.get("r"); if ([1, 10, 100].indexOf(v) >= 0) LB.r = v; v = +q.get("h"); if ([1000, 2000].indexOf(v) >= 0) LB.h = v; libSegs(); libText(); }
  if (b === "locks" && (v = q.get("case")) && (v === "slow" || v === "fast")) { regime = v; setSim(true, true); }
  markStone();
  if (b && location.hash.indexOf("?") > 0) { var el = document.getElementById(b); if (el) setTimeout(function () { el.scrollIntoView(); }, 60); }
  if (start) { placeBars(); poll(); }
}
applyLink(first, true);
addEventListener("hashchange", function () { if (location.hash.indexOf("?") > 0) applyLink(hashParts(), false); });
})();
