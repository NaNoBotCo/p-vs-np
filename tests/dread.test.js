const assert = require('node:assert/strict');
const d = require('../src/dread-core.js');
for (const code of [0,1,17,5012,9999]) for (const salt of [0,1,9999]) {
  const result=d.search(d.seal(code,salt),salt);
  assert.equal(result.code,code); assert.equal(result.attempts,code+1);
}
const p=d.generate(100000); assert.equal(p[2000],2001000);
for(const mode of ['recurrence','formula']) assert.deepEqual(d.check(p,mode),{ok:true,checked:100000});
p[732]++; for(const mode of ['recurrence','formula']) assert.deepEqual(d.check(p,mode),{ok:false,checked:732});
assert.equal(d.dayGap('2026-10-16','2026-10-26'),10);
assert.throws(()=>d.generate(100001)); console.log('dread core checks pass');
