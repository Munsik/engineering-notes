import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const code = readFileSync(new URL('./run_in_kibana.js', import.meta.url), 'utf8');
const samples = [17, 10, 0, 3, 4, 2, 5, 11, 9, 1, 7, 8, 6];
const window = {};
let index = 0;
let problem;
async function fetch(url) {
  const reset = url.includes('_cache%2Fclear');
  const result = { status: 200, body: { _shards: { failed: 0 }, timed_out: false } };
  if (!reset) result.body.took = samples[index++ % samples.length];
  if (problem && problem.reset === reset) Object.assign(result, problem);
  return { status: result.status, json: async () => result.body };
}
vm.runInNewContext(code, { window, fetch });
for (const name of ['none', 'd5', 'd50', 'bool', 'fls']) window.ACC.keys[name] = { encoded: 'fixture' };
const timings = await window.ACC.perf();
assert.equal(index, 15 * 13);
for (const metrics of Object.values(timings)) {
  for (const value of Object.values(metrics)) {
    assert.deepEqual(JSON.parse(JSON.stringify(value)), {
      first: 17, repeats: samples.slice(1), median: 5.5, upperMiddle: 6, p90: 10,
    });
  }
}
const valid = { took: 0, timed_out: false, _shards: { failed: 0 } };
for (problem of [
  { reset: true, status: 403 }, { reset: true, body: { _shards: { failed: 1 } } },
  { reset: false, status: 429 }, { reset: false, body: { ...valid, timed_out: true } },
  { reset: false, body: { ...valid, _shards: { failed: 1 } } },
  { reset: false, body: { ...valid, took: undefined } },
]) await assert.rejects(window.ACC.perf(), /Cache reset failed|Incomplete measurement/);
console.log('15 series, median 5.5, upper middle 6, nearest-rank p90 10, 6 invalid responses rejected.');
