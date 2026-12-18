import { strict as assert } from 'node:assert';
import { readFileSync } from 'node:fs';
import { cases } from '../../public/labs/security-detection/cases.mjs';
import { classify, score } from '../../public/labs/security-detection/rules.mjs';

const expected = JSON.parse(readFileSync(new URL('./expected.json', import.meta.url)));
assert.equal(cases.length, 20);
assert.equal(new Set(cases.map(c => c.id)).size, 20);
assert.equal(cases.filter(c => c.loss).length, 10);
for (const e of cases) {
  const check = ban => classify(e.result, ban, e.scope);
  assert.deepEqual([check(false), check(e.tenant === 'personal')], expected.decisions[e.id], e.id);
}
assert.equal(Object.keys(expected.rules).length, 32);
for (const [name, ids] of Object.entries(expected.rules)) {
  const filter = Object.fromEntries(name.split(',').map(k => [k, true]));
  const hits = events => score(events, filter).filter(r => r.hit).map(r => r.event.id);
  assert.deepEqual(hits(cases), ids, name);
  assert.deepEqual(hits(cases.map(c => ({...c, loss: !c.loss}))), ids, 'No label leakage');
}
const references = [
  [{path:true}, [2,3,8]], [{bulk:true}, [2,3,8]],
  [{approval:true}, [7,1,3]], [{approval:true,read:true}, [3,1,7]],
  [{approval:true,personal:true}, [8,1,2]],
];
for (const [rule, counts] of references) {
  const rows = score(cases, rule);
  assert.deepEqual(['tp','fp','fn'].map(key => rows.filter(r => r.label === key).length), counts);
}
assert.equal(classify('unknown', true, 'mismatch'), 'review');
assert.equal(classify('blocked', true, 'mismatch'), 'blocked');
assert.equal(classify('delivered', false, 'unknown'), 'review');
assert.equal(classify('delivered', true, 'unknown'), 'high');
console.log('20 cases, both policies and 32 combinations match Python. Ground truth is used only for scoring.');
