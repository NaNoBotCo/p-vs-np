// Solver checks, run with: node tests/solvers.test.js
const fs = require("fs"), path = require("path"), assert = require("assert");
eval(fs.readFileSync(path.join(__dirname, "..", "src", "worker.js"), "utf8") + ";globalThis.makeEx=makeEx;globalThis.makeBT=makeBT;");
const run = s => { let r; while (!(r = s.step(1e6))) {} return r; };
const valid = (E, a) => a.every(c => c >= 1 && c <= 3) && E.every(([x, y]) => a[x] !== a[y]);
function walls(R) { const E = []; for (let i = 0; i < R.length; i++) for (let j = i + 1; j < R.length; j++) { const a = R[i], b = R[j]; if (a[2] === b[2] && (a[1] === b[0] || b[1] === a[0])) E.push([i, j]); else if (Math.abs(a[2] - b[2]) === 1 && Math.min(a[1], b[1]) - Math.max(a[0], b[0]) > 0) E.push([i, j]); } return E; }
const STARTER = [[0, 2, 0], [2, 4, 0], [0, 1, 1], [1, 3, 1], [3, 4, 1]];
const BIG = [[2, 6, 0], [6, 10, 0], [0, 3, 1], [3, 5, 1], [5, 8, 1], [8, 12, 1], [0, 2, 2], [2, 6, 2], [6, 9, 2], [9, 12, 2], [0, 4, 3], [4, 6, 3], [6, 12, 3]];
const app = fs.readFileSync(path.join(__dirname, "..", "src", "app.js"), "utf8");
const stored = name => JSON.parse(app.match(new RegExp(name + " = (\\[[^\\]]*\\])"))[1]);

// the two drawn houses, and the answers the page stores for its fictional oracle
let E = walls(STARTER); assert.strictEqual(E.length, 7); assert.ok(valid(E, stored("STARTER_ANSWER")), "stored starter answer is valid");
E = walls(BIG); assert.strictEqual(E.length, 26); assert.ok(valid(E, stored("BIG_ANSWER")), "stored 13-room answer is valid");
let s = makeBT(13, E, 0); assert.strictEqual(run(s), "sat"); assert.ok(valid(E, s.answer()));
s = makeEx(13, E); assert.strictEqual(run(s), "sat"); assert.ok(valid(E, s.answer())); assert.strictEqual(s.stats().total, 1594323);

// an instance with no answer ends, and says so, in both solvers
const K4 = [[0, 1], [0, 2], [0, 3], [1, 2], [1, 3], [2, 3]];
assert.strictEqual(run(makeBT(4, K4, 0)), "unsat");
s = makeEx(4, K4); assert.strictEqual(run(s), "unsat"); assert.strictEqual(s.stats().tried, 81);
assert.strictEqual(run(makeBT(0, [], 0)), "sat");

// the cap stops a search without an answer
function rng(seed) { let a = seed >>> 0; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
function gen(n, deg, seed) { const r = rng(seed * 7919 + n), m = Math.round(n * deg / 2), seen = new Set(), out = []; while (out.length < m) { const a = Math.floor(r() * n), b = Math.floor(r() * n); if (a === b) continue; const k = a < b ? a * n + b : b * n + a; if (seen.has(k)) continue; seen.add(k); out.push([a, b]); } return out; }
assert.strictEqual(run(makeBT(800, gen(800, 4.6, 7), 50)), "cap");

// backtracking agrees with exhaustive search on small generated graphs, and its answers check out
for (let seed = 1; seed <= 40; seed++) for (const deg of [3.2, 4.6, 6]) {
  const n = 9, G = gen(n, deg, seed), a = makeBT(n, G, 0), b = makeEx(n, G), ra = run(a), rb = run(b);
  assert.strictEqual(ra, rb, "seed " + seed + " deg " + deg);
  if (ra === "sat") assert.ok(valid(G, a.answer()));
}
// the same seed builds the same house
assert.deepStrictEqual(gen(150, 4.6, 7), gen(150, 4.6, 7));
console.log("solver checks pass");
