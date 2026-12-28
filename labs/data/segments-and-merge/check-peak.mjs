// Offline test for the browser collector. No network or Elasticsearch required.
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
import assert from 'node:assert/strict'

const script = readFileSync(new URL('./lab.js', import.meta.url), 'utf8')

async function collect(failure = '') {
  let now = 0
  let polls = 0
  const context = { performance: { now: () => now } }
  context.window = context
  runInNewContext(script, context)
  context.sleep = async ms => { now += ms }
  context.idxStats = async () => ({ measuredAt: now })
  context.es = async (method, path) => {
    let body
    if (path.includes('_settings')) body = { acknowledged: failure !== 'cache' }
    else if (path.includes('_cluster')) body = { status: failure === 'health' ? 'yellow' : 'green' }
    else if (path.includes('_forcemerge')) body = failure === 'submission' ? {} : { task: 'node:1' }
    else if (path.includes('_stats')) {
      assert.ok(path.includes('_shards.failed'))
      now += 40
      const size = polls ? 100 : 230
      body = {
        _shards: { failed: +(failure === 'stats') },
        indices: { example: {
          primaries: { store: { size_in_bytes: size }, merges: { current: 1 - polls } },
          total: { store: { size_in_bytes: 2 * size } }
        } }
      }
    } else {
      assert.equal(path, '/_tasks/node:1')
      assert.ok(++polls <= 2)
      now += 10
      if (failure === 'status') return { status: 404 }
      body = { completed: polls === 2, response: { _shards: { failed: +(failure === 'merge') } } }
      if (failure === 'error') body.error = { reason: 'test' }
    }
    return { status: 200, body }
  }
  return context.expForceMergePeak('example')
}

const r = await collect()
assert.deepEqual(Array.from(r.samples, row => [...row]), [[40, 230, 460, 1], [240, 100, 200, 0]])
assert.deepEqual([r.ms, r.settleMs, r.after.measuredAt, r.peak, r.peakTotal], [250, 5000, 5250, 230, 460])
for (const [failure, pattern] of Object.entries({
  cache: /setting/, health: /green/, submission: /task ID/, stats: /statistics/,
  status: /status unavailable/, merge: /merge failed/, error: /merge failed/
})) await assert.rejects(collect(failure), pattern)
console.log('Completion, settling time and seven failure cases checked with a simulated clock')
