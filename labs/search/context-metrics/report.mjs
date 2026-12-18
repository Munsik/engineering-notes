// All averages are query-level macro averages. Section IDs, not document IDs.
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {score} from '../../../public/labs/context-metrics/score.mjs';
const read = p => JSON.parse(readFileSync(new URL(p,import.meta.url),'utf8'));
const corpus = read('../retrieval-layer/corpus.json');
const sections = new Map(corpus.sections.map(s => [s.doc_id+'#'+s.section,s]));
const queries = corpus.queries.map((q,i) => ({...q,id:'s'+String(i+1).padStart(2,'0')}));
const qa = read('../rag-eval/questions.json');
const answerable = qa.filter(q => q.kind === 'answerable');
const never = qa.filter(q => q.kind === 'unanswerable');
const methods = ['bm25','dense','rrf','rerank'];
const metrics = ['hit','precision','recall','rr','ap','ndcg'];
const mean = a => a.reduce((x,y) => x+y,0)/a.length;
const total = (arr,test) => arr.filter(test).length;
const graded = (q,order,k) => score(order,Object.fromEntries(q.relevant.map(id=>[id,1])),k,1);
const check = (q,order,k) => {
  // Test each expression against an intact body from a labeled section.
  const parts = order.slice(0,k).filter(id => q.relevant.includes(id)).map(id=>sections.get(id).text);
  return q.must.every(pattern => parts.some(text => new RegExp(pattern,'iu').test(text)));
};
assert.equal(queries.length,36);
assert.equal(answerable.length,30);
assert.equal(never.length,6);
for (const q of answerable) {
  assert.ok(q.must.length && check(q,q.relevant,q.relevant.length), q.qid);
}
const runs = [1,2].map(n => read('run'+n+'.json'));
const db = queries.find(q=>q.q==='운영 DB에서 데이터 좀 조회해야 합니다');
function report(run) {
  const {rankings,rank_eval} = run;
  assert.equal(Object.keys(rankings).length,72);
  for (const orders of Object.values(rankings)) {
    assert.equal(orders.length,4);
    for (const ids of orders) {
      assert.ok(ids.length<=10 && ids.every(id=>sections.has(id)));
      assert.equal(new Set(ids).size,ids.length);
    }
    assert.deepEqual([...orders[2]].sort(),[...orders[3]].sort());
  }
  const summary = {};
  for (const [m,name] of methods.entries()) {
    const search = {};
    for (const k of [1,3,5,10]) {
      const rows = queries.map(q => graded(q,rankings[q.id][m],k));
      search[k] = Object.fromEntries(metrics.map(key => [key,mean(rows.map(r=>r[key]))]));
      search[k].all = total(rows,r=>r.recall===1);
      search[k].short = total(rows,r=>r.contributions.length<k);
    }
    const context = {};
    for (const k of [1,3,5,10]) {
      const ids = q => rankings[q.qid][m];
      context[k] = {
        anyRelevant: total(answerable,q=>graded(q,ids(q),k).hit),
        allPatterns: total(answerable,q=>check(q,ids(q),k)),
        incomplete: answerable.filter(q=>!check(q,ids(q),k)).map(q=>q.qid),
        noAnswerWithHits: total(never,q=>ids(q).length>0)
      };
    }
    summary[name] = {search,context,db:rankings[db.id][m].slice(0,3)};
  }
  for (const [metric,key] of Object.entries({mean_reciprocal_rank:'rr',dcg:'ndcg',recall:'recall'})) {
    assert.ok(Math.abs(rank_eval[metric]-summary.bm25.search[3][key])<1e-7,metric);
  }
  const actualPrecision = mean(queries.map(q=>{
    const top = rankings[q.id][0].slice(0,3);
    return total(top,id=>q.relevant.includes(id))/Math.max(top.length,1);
  }));
  assert.ok(Math.abs(actualPrecision-rank_eval.precision)<1e-7);
  const delta = queries.map(q=>graded(q,rankings[q.id][3],3).ndcg-graded(q,rankings[q.id][2],3).ndcg);
  const dbCutoffs = [1,2,3,4].map(k=>{
    const order = rankings[db.id][2].slice(0,k);
    const {rr,precision,recall,ap,ndcg} = graded(db,order,k);
    const facts = ['DBGate','4시간'].filter(f=>order.some(id=>sections.get(id).text.includes(f)));
    return {k,order,rr,precision,recall,ap,ndcg,facts};
  });
  return {summary,rank_eval,dbCutoffs,rerankVsRrfAt3:{better:total(delta,x=>x>0),same:total(delta,x=>x===0),worse:total(delta,x=>x<0)}};
}
const changed = Object.keys(runs[0].rankings).filter(id=>JSON.stringify(runs[0].rankings[id])!==JSON.stringify(runs[1].rankings[id]));
const reports = runs.map(report);
assert.deepEqual(runs[0],runs[1], 'Recorded replicate differs. Review both runs before publishing.');
console.log(JSON.stringify({changed,first:reports[0],second:changed.length?reports[1]:'same rankings'},
  (key,v)=>typeof v==='number'?Number(v.toFixed(6)):v,2));
