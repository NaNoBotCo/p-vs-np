/* Three-colouring solvers. Plain functions, so the page can run them in a worker (built from their source text) or, where workers are blocked, in small slices on the main thread. */

/* Try every assignment in turn. tried counts candidates checked. */
function makeEx(n, edges) {
  var col = new Int8Array(n), tried = 0, total = Math.pow(3, n), m = edges.length;
  return {
    col: col,
    stats: function () { return { tried: tried, total: total, nodes: tried, backtracks: 0 }; },
    step: function (budget) {
      while (budget-- > 0) {
        if (tried >= total) return "unsat";
        tried++;
        var ok = true;
        for (var e = 0; e < m; e++) { if (col[edges[e][0]] === col[edges[e][1]]) { ok = false; break; } }
        if (ok) return "sat";
        var i = 0;
        while (i < n) { if (col[i] < 2) { col[i]++; break; } col[i] = 0; i++; }
      }
      return null;
    },
    answer: function () { var a = []; for (var i = 0; i < n; i++) a.push(col[i] + 1); return a; }
  };
}

/* Backtracking with forward checking: colour the room with the fewest ghosts still allowed (ties: most walls),
   undo when a room has none left. nodes counts placements tried, backtracks counts placements undone.
   It stops with "cap" after cap placements. A finished search with no answer is a proof that none exists. */
function makeBT(n, edges, cap) {
  var adj = [], i;
  for (i = 0; i < n; i++) adj.push([]);
  for (i = 0; i < edges.length; i++) { adj[edges[i][0]].push(edges[i][1]); adj[edges[i][1]].push(edges[i][0]); }
  var col = new Int8Array(n), cnt = new Int32Array(n * 4), stack = [], nodes = 0, backs = 0, assigned = 0, started = false;
  function avail(v) { return (cnt[v * 4 + 1] ? 0 : 1) + (cnt[v * 4 + 2] ? 0 : 1) + (cnt[v * 4 + 3] ? 0 : 1); }
  function pick() {
    var best = -1, bk = 9, bd = -1;
    for (var v = 0; v < n; v++) {
      if (col[v]) continue;
      var k = avail(v);
      if (k < bk || (k === bk && adj[v].length > bd)) { best = v; bk = k; bd = adj[v].length; }
    }
    return best;
  }
  function set(v, c) { col[v] = c; assigned++; var a = adj[v]; for (var j = 0; j < a.length; j++) cnt[a[j] * 4 + c]++; }
  function unset(v) { var c = col[v]; col[v] = 0; assigned--; var a = adj[v]; for (var j = 0; j < a.length; j++) cnt[a[j] * 4 + c]--; }
  return {
    col: col,
    stats: function () { return { nodes: nodes, backtracks: backs, tried: nodes }; },
    step: function (budget) {
      if (!started) { started = true; if (n > 0) stack.push({ v: pick(), c: 0, max: 1 }); }
      while (budget-- > 0) {
        if (assigned === n) return "sat";
        if (cap && nodes >= cap) return "cap";
        var f = stack[stack.length - 1];
        if (!f) return "unsat";
        if (col[f.v]) { unset(f.v); backs++; }
        var c = f.c + 1;
        while (c <= f.max && cnt[f.v * 4 + c]) c++;
        if (c > f.max) { stack.pop(); continue; }
        f.c = c; set(f.v, c); nodes++;
        if (assigned === n) return "sat";
        var nv = pick();
        if (avail(nv) === 0) continue;
        stack.push({ v: nv, c: 0, max: 3 });
      }
      return null;
    },
    answer: function () { var a = []; for (var i = 0; i < n; i++) a.push(col[i]); return a; }
  };
}

/* Worker side: one job at a time, run in slices so a cancel message can land between them. */
function solverLoop() {
  var job = 0, cancelled = false;
  self.onmessage = function (ev) {
    var m = ev.data;
    if (m.cmd === "cancel") { cancelled = true; return; }
    var id = ++job, t0 = Date.now(), last = 0, jid = m.jid;
    cancelled = false;
    var s = m.cmd === "exhaustive" ? makeEx(m.n, m.edges) : makeBT(m.n, m.edges, m.cap);
    (function tick() {
      if (id !== job) return;
      if (cancelled) { self.postMessage({ jid: jid, type: "done", result: "cancelled", stats: s.stats(), ms: Date.now() - t0 }); return; }
      var r = s.step(m.cmd === "exhaustive" ? 400000 : 60000), now = Date.now();
      if (r) { self.postMessage({ jid: jid, type: "done", result: r, stats: s.stats(), ms: now - t0, answer: r === "sat" ? s.answer() : null }); return; }
      if (m.maxMs && now - t0 > m.maxMs) { self.postMessage({ jid: jid, type: "done", result: "cap", stats: s.stats(), ms: now - t0 }); return; }
      if (now - last > 120) { last = now; self.postMessage({ jid: jid, type: "progress", stats: s.stats(), ms: now - t0 }); }
      setTimeout(tick, 0);
    })();
  };
}
