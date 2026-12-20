import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
const read = name => readFileSync(new URL(name, import.meta.url), 'utf8');
const script = read('run_in_kibana.js');
const archive = JSON.parse(read('results/ech-9.5.5.json'));
const window = {};
let calls, clock, samples, invalid;
const fetch = async (_url, { body }) => {
  const req = JSON.parse(body);
  const took = samples[calls++ % samples.length];
  clock += 2 * took;
  const hits = req._source?.exclude_vectors === false ? [{
    _source: {
      content: 'one two three four',
      _inference_fields: { content: { inference: { chunks: { body: samples.map(n => ({
        start_offset: 0, end_offset: [0, 3, 7, 13, 18][n],
      })) } } } },
    },
  }] : [{ _id: 'a#1' }];
  return { status: 200, json: async () => ({
    took, timed_out: false, _shards: { failed: 0 }, hits: { hits }, ...invalid,
  }) };
};
Object.assign(window, { window, fetch, performance: { now: () => clock } });
vm.runInNewContext(script, window);
const lab = window.RL;
const corpus = JSON.parse(read('corpus.json'));
for (let i = 0; i < 2; i++) {
  for (const [values, expected] of [[[3, 1, 2], 2], [[4, 3, 1, 2], 2.5]]) {
    calls = clock = 0;
    samples = values;
    const chunks = await lab.chunkStats('fixture');
    assert.equal(chunks.words_median, expected);
    assert.equal(chunks.word_counts_sorted.length, values.length);
  }
  calls = clock = 0;
  samples = Array.from({ length: 36 }, (_, i) => (i * 7) % 36);
  lab.CORPUS = corpus;
  const run = await lab.evaluate('fixture', lab.LEX);
  assert.equal(run.rows.length, 36);
  assert.equal(run.took_median_ms, 17.5);
  assert.equal(run.wall_median_ms, 35);
  assert.deepEqual(Array.from(run.rows, r => r.took), samples);
}
for (invalid of [{ timed_out: true }, { _shards: { failed: 1 } }, { took: undefined }]) {
  await assert.rejects(lab.evaluate('fixture', lab.LEX));
}
const [rrf,, v3,, wide] = archive.E_rerank.rows;
assert.equal(v3.took_median_ms - rrf.took_median_ms, 90);
assert.equal(v3.wall_median_ms - rrf.wall_median_ms, 97);
assert.equal(wide.took_median_ms - v3.took_median_ms, 74);
assert.equal(wide.wall_median_ms - v3.wall_median_ms, 80);
assert.deepEqual([wide.hit1, wide.mrr], [v3.hit1, v3.mrr]);
console.log('Two fixture runs, 36 samples per run. Median 17.5 ms. Archived differences verified separately.');
