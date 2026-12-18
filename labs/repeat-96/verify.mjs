// Offline only. Compare each serialized response with the hash taken in Dev Tools.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
const read = name => JSON.parse(readFileSync(new URL(name+'.json', import.meta.url)))
const sha = value => createHash('sha256').update(JSON.stringify(value)).digest('hex')
const hashes = {
  runtime: '3322110ad6f6d281130ba7bbfcd6e3c39a5637c15a5b46e02c21f7f38061af00',
  sequence: '8ed09a6ad08cfc68c1893762f812528e85de544ed61708b174b34d4642614699',
  aggregation: '8b2a32511cdd38d60a56c3e2e0225ccef50073f7d7b0bd186d518f81d31fd526',
  migration: 'f905c3ac9cf565869ca3320f9e33dc56f6b4a2c56d93ced787d3acb4bcc605e1',
  mapping: 'c88f3d38f1ca69a7a9199f2f31242f68b1003c882eb74277335eabdcf969832b',
  ml: '155bb747725844cc52dc4e64af4167dee49b51dd66a2ce45952265069854ff64'
}
for (const [key,hash] of Object.entries(hashes)) assert.equal(sha(read('ech-'+key)),hash,key)
const split = read('ech-split')
assert.deepEqual(split.map(sha),[
  '19a118b53bc943c4654a7f99f227024fe4e066d82cd2657ac0aaed0e1e697478',
  '0a851634f1c7d577e3b918acb6687dc09de4c7d3614c27866db6977f212c02e3'
])
const sum = a => a.reduce((n,x)=>n+x,0)
const rt = read('ech-runtime')
assert.equal(rt.length,29)
assert.equal(sum(rt[0].values.map(v=>v[0])),200000)
const order = ['0123456','6543210','2345601','1065432']
for (let i=0;i<7;i++){
  const runs = order.map((o,r)=>rt[1+r*7+o.indexOf(String(i))])
  for(const v of runs){
    assert.equal(v.is_partial,false)
    assert.equal(v.values[0][0],[25000,0,25000,25000,25000,50000,25000][i])
  }
  const ms = runs.map(v=>v.took).sort((a,b)=>a-b)
  const median = (ms[1]+ms[2])/2
  assert.equal(median,[9,496.5,397,735,531.5,1822,153][i])
  console.log('runtime',i+1,ms[0],median,ms[3])
}
for (let r=0;r<2;r++) {
  const seq = read('ech-sequence').slice(10*r,10*r+10)
  assert.equal(seq[1].errors,false)
  assert.deepEqual(seq[4].values[0],[8,1,2,9,8,0])
  for (const i of [5,7,9]) assert.deepEqual(seq[i].values[0],[8,10,1,2,2])
  const agg = read('ech-aggregation').slice(5*r,5*r+5).map(v=>v.aggregations.s)
  assert.equal(agg[0].sum_other_doc_count,125000)
  assert.equal(new Set(agg.slice(1).flatMap(v=>v.buckets.map(b=>b.key.svc))).size,8)
  const mig = read('ech-migration').slice(8*r,8*r+8)
  assert.equal(mig[4].version_conflicts,41)
  assert.deepEqual([2,5,7].map(i=>mig[i].values[0]),[[41,219],[41,317],[41,219]])
  const map = read('ech-mapping')
  assert.deepEqual([1,3].map(i=>map[4*r+i].aggregations.covered.doc_count),[0,41])
  const ml = read('ech-ml')[r]
  assert.deepEqual(ml.slice(1).map(o=>o.count),[12,4,1,3,5])
  assert.deepEqual([2,4].map(i=>ml[i].records.filter(x=>x.record_score>=75).length),[1,2])
  const remote = read('local-remote').runs[r].copies
  assert.deepEqual(remote.map(x=>[x.response.created,x.response.version_conflicts,x.check.aggregations.total.value]),
                   [[4500,0,10127250],[0,4500,10127250]])
  const local = read('local-ml').runs[r]
  assert.equal(Object.keys(local).length,55)
  for(const j of [...split[r],...ml[0].jobs,...Object.values(local)]){
    assert.equal(j.state,'closed')
    assert.equal(j.model_size_stats.memory_status,'ok')
    assert.equal(j.data_counts.processed_record_count,j.job_id?.endsWith('partition')||j===local.partition?201600:4032)
  }
  for(const [jobs,part] of [[split[r].slice(0,50),split[r][50]],
      [Object.keys(local).filter(k=>/^h\d+$/.test(k)).map(k=>local[k]),local.partition]]){
    assert.equal(jobs.length,50)
    const ratio = sum(jobs.map(j=>j.model_size_stats.model_bytes))/part.model_size_stats.model_bytes
    assert.equal(ratio.toFixed(2),part===local.partition?'1.09':['45.81','45.93'][r])
    console.log('split',r+1,ratio)
  }
}
const tokens = read('local-tokens')
assert.equal(tokens.runs.length,2)
assert.equal(tokens.runs[0].length,65)
assert.deepEqual(tokens.runs[0],tokens.runs[1])
assert.deepEqual(['bare','title'].map(k=>sum(tokens.runs[0].map(s=>s[k].tokens))),[4704,6057])
assert.equal(createHash('sha256').update(readFileSync(new URL('../search/retrieval-layer/corpus.json',import.meta.url))).digest('hex'),tokens.corpus_sha256)
console.log('OK: archived responses and published comparisons')
const restart = read('local-restart').rounds
assert.equal(restart.length,2)
for(const row of restart){
  assert.deepEqual(row.search.map(s=>s.probes.map(p=>p.status)),[[200,200],[200,400],[200,200]])
  for(const p of row.search.flatMap(s=>s.probes)){
    if(p.status===200) assert.equal(p.response.hits.total.value,100)
  }
  assert.deepEqual(['before','down','rejoined','restored'].map(k=>row[k].protected.health.active_shards),[2,1,1,2])
  assert.equal(row.down.protected.count.response.count,800)
  assert.equal(row.down.single.health.status,'red')
  assert.equal(row.down.single.count.status,503)
  assert.equal(row.restored.single.count.response.count,800)
  assert.deepEqual(row.settings,{})
}
console.log('OK: local node recovery and query restrictions')
