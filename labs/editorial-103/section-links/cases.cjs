// Offline counterexamples. No model, Kibana or plant API.
const fs = require('node:fs')
const assert = require('node:assert/strict')
const { parse } = require('yaml')
const read = file => fs.readFileSync(file, 'utf8')
const script = read('labs/search/context-assembly/run_in_kibana.js')
assert(script.includes("a.answer.includes(x.expect.split('#')[0])"))
const expected = 'guide#2'
for (const [answer, supported] of [
  ['신청 기한은 7일입니다. [guide#2]', true],
  ['신청 기한은 7일입니다. [guide#1]', false],
  ['신청 기한은 7일입니다.', false],
  ['신청 기한은 7일입니다. [guide#2]', true],
]) {
  const documentHit = answer.includes(expected.split('#')[0])
  const citation = answer.match(/\[([^\]]+)\]/)?.[1]
  assert.equal(citation === expected, supported)
  console.log(JSON.stringify({answer, documentHit, citation: citation ?? null, supported}))
}

for (const lang of ['ko','en']) {
  const md = read('src/content/docs/' + (lang === 'ko' ? '' : 'en/') + 'ml/anomaly-detection/09-manufacturing-aiops.md')
  const start = md.indexOf('  - name: route\n')
  assert(start > 0)
  const steps = parse(md.slice(start, md.indexOf('\n```',start)))[0]
  assert.deepEqual(steps.cases.map(c => [c.match, c.steps.map(s => s.type)]),
    [['planned_or_benign',['cases.addComment']],['single_request',['slack']]])
  assert.equal(steps.default[0].type, 'slack')
  assert(steps.default.some(s => s.type === 'waitForInput'))
  const ops = []
  function visit(x) {
    if (!x || typeof x !== 'object') return
    if (x.name === 'restart_adapter') ops.push(x)
    Object.values(x).forEach(visit)
  }
  visit(steps)
  assert.equal(ops.length, 1)
  const op = ops[0]
  assert.equal(op.if, 'steps.approve_restart.output.response.approved : true')
  const body = Object.keys(op.with.body).sort()
  assert.deepEqual(body,['case_id','requested_by'])
  for (const [approved, target, allowed] of [[true,'L2',true],[true,'L1',false],[false,'L2',false],[true,'L2',true]]) {
    const gate = approved === true
    assert.equal(gate && target === 'L2', allowed)
    console.log(JSON.stringify({lang, approved, target, gate, allowed, body}))
  }
}
