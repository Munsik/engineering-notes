import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import './charts.mjs';
import {score,grades,presets} from '../../../public/labs/context-metrics/score.mjs';

const run = (...args) => execFileSync(process.execPath,['replay.mjs',...args],
  {cwd:fileURLToPath(new URL('.',import.meta.url)),encoding:'utf8'});
const snapshot = readFileSync(new URL('results.json',import.meta.url),'utf8');
assert.equal(run(),snapshot);
assert.equal(run(),snapshot);
const sample = JSON.parse(run('sample.json'));
assert.equal(sample.averages.rr,0.5);
assert.equal(sample.averages.ap,0.416667);
const [a,b,c,d] = ['3142','1342','1234','2134'].map(x => score([...x],grades,3));
assert.deepEqual([a.rr,b.rr,c.rr,d.rr],[0.5,1,1,1]);
assert.deepEqual([a.recall,b.recall,c.recall,d.recall],[0.5,0.5,1,1]);
assert.deepEqual([a.ap,b.ap,c.ap,d.ap],[0.25,0.5,1,1]);
assert.equal(d.ndcg,1);
assert.equal(a.ndcg.toFixed(3),'0.213');
assert.equal(c.ndcg.toFixed(3),'0.834');
assert.equal(score([],grades,3).ndcg,0);
assert.equal(score(['1','2'],grades,5).precision,0.4);
const miss = score(['x','1'],grades,3);
assert.deepEqual(miss.unjudged,['x']);
assert.equal(miss.rr,0.5);
assert.throws(() => score(['1','1'],grades,2));
assert.throws(() => score(['1'],{'1':0},1));
const products = {'1544':3,'2210':2,'0950':2,'0733':1,'0871':0,'3302':0};
for (const [order,expected] of [
  [['0871','1544','2049','0950'],0.5274223658849916],
  [['1544','2210','0871','3410','3302'],0.8216212264723879]
]) assert.ok(Math.abs(score(order,products,5).ndcg - expected)<1e-12);
const measured = readFileSync(new URL('measured.json',import.meta.url),'utf8');
const report = execFileSync(process.execPath,['report.mjs'],{cwd:fileURLToPath(new URL('.',import.meta.url)),encoding:'utf8'});
assert.equal(report,measured);
const observation = JSON.parse(report).first;
assert.equal(observation.summary.rerank.context[1].allPatterns,28);
assert.equal(observation.summary.rrf.search[3].all,32);
assert.deepEqual(observation.dbCutoffs[3].order.map(id=>id.split('#')[1]),[...presets[0]]);

// Check both articles against the source data, including the denominators shown to readers.
const read = path => readFileSync(new URL(path,import.meta.url),'utf8');
const {rankings} = JSON.parse(read('run1.json'));
const {queries} = JSON.parse(read('../retrieval-layer/corpus.json'));
const methods = ['bm25','dense','rrf','rerank'];
const relevantRanks = (id, method) => {
  const {relevant} = queries[Number(id.slice(1))-1];
  return rankings[id][method].flatMap((key,i) => relevant.includes(key) ? [i+1] : []);
};
assert.deepEqual(['s01','s13','s17'].map(id=>relevantRanks(id,0)[0]),[1,2,5]);
assert.deepEqual(relevantRanks('s12',3),[1,10]);
assert.deepEqual(relevantRanks('s26',2),[2,8]);
assert.equal(rankings.s05[0].length,1);
assert.equal(observation.summary.bm25.search[3].short,6);
assert.deepEqual(observation.summary.rerank.context[1].incomplete,['q20','q22']);
assert.deepEqual(observation.rerankVsRrfAt3,{better:1,same:33,worse:2});
for (const [i, preset] of presets.slice(0,2).entries()) {
  assert.deepEqual(rankings.s23[i+2].slice(0,4),[...preset].map(id=>'db-access#'+id));
}
const changed = queries.flatMap((q,i)=>{
  const id='s'+String(i+1).padStart(2,'0');
  return relevantRanks(id,2).some(rank=>rank>5 && rank<=10) ? [id] : [];
});
assert.deepEqual(changed,['s26']);
const fixed = n=>n.toFixed(3);
for (const lang of ['','en/']) {
  const doc = read('../../../src/content/docs/'+lang+'search/12-context-metrics.md');
  for (const method of methods) {
    const {search,context} = observation.summary[method];
    const label = {
      bm25:'BM25',dense:lang?'Dense':'벡터 검색',rrf:'RRF',
      rerank:lang?'RRF + reranker':'RRF 후 reranking'
    }[method];
    const metrics = ['hit','precision','recall','rr','ap','ndcg'].map(key=>fixed(search[3][key]));
    const counts = [context[1].anyRelevant,context[1].allPatterns,context[3].allPatterns].map(n=>n+'/30');
    for (const cells of [metrics,counts]) {
      const row = '| '+[label,...cells].join(' | ')+' |';
      assert.ok(doc.split('\n').includes(row),lang+' missing '+row);
    }
  }
  for (const k of [5,10]) assert.ok(doc.includes('**'+fixed(observation.summary.rrf.search[k].ndcg)+'**'));
  for (const {matched,n,median_chars} of Object.values(JSON.parse(snapshot).archived)) {
    assert.ok(doc.includes('| '+matched+'/'+n+' | '+median_chars.toLocaleString('en-US')+' |'));
  }
}
console.log('Both runs, article tables, charts, practice rankings and edge cases passed.');
