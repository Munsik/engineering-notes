import {readFileSync} from 'node:fs';
import {score, grades} from '../../../public/labs/context-metrics/score.mjs';

const read = path => JSON.parse(readFileSync(new URL(path,import.meta.url),'utf8'));
const mean = (rows, key) => rows.reduce((v,r) => v+r[key],0) / rows.length;
const round = x => Number(x.toFixed(6));

function evaluate(input) {
  const {k, threshold, queries} = input;
  if (!queries.length || new Set(queries.map(q => q.id)).size !== queries.length)
    throw Error('Give each query a unique ID');
  const rows = queries.map(q => ({id:q.id,...score(q.order,q.grades,k,threshold)}));
  const averages = Object.fromEntries(['hit','rr','precision','recall','ap','ndcg']
    .map(key => [key,round(mean(rows,key))]));
  return {k,averages,rows};
}

function replay() {
  const {queries,sections} = read('../retrieval-layer/corpus.json');
  const {rows} = read('../context-assembly/results/ech-9.5.5.json').unit_experiment;
  const db = rows.find(r => r.q === '운영 DB에서 데이터 좀 조회해야 합니다');
  const labels = queries.find(q => q.q === db.q).relevant;
  const top = db.top_hits;
  const relevant = top.filter(id => labels.includes(id));
  const answerable = rows.filter(r => r.top1[2] !== null);
  const archived = Object.fromEntries(['top1','top3','top10','whole_doc'].map(mode => {
    const hits = answerable.filter(r => r[mode][3]).length;
    const lengths = answerable.map(r => r[mode][0]).sort((a,b)=>a-b);
    return [mode,{matched: hits, n:answerable.length, median_chars:lengths[Math.floor(lengths.length/2)]}];
  }));
  const body = id => sections.find(s => s.doc_id+'#'+s.section === id).text;
  const facts = ['DBGate','4시간'];
  const found = facts.filter(fact => top.some(id => body(id).includes(fact)));
  const single = queries.filter(q => q.relevant.length === 1).length;
  const ceiling = mean(queries.map(q => ({recall:1/q.relevant.length})),'recall');
  const examples = ['3142','1342','1234','2134'].map(key => {
    const ids = key.slice(0,3).split('');
    const {hit,rr,precision,recall,ap,ndcg,dcg,ideal} = score(ids,grades,3);
    return {ids,hit,rr,precision,recall,ap,ndcg,dcg,ideal};
  });
  if (top.join() !== examples[0].ids.map(id => 'db-access#'+id).join())
    throw Error('Review the example against the archived order');
  return {archived,db:{top,labels,relevant,facts,found},labels06:{n:queries.length,single,ceiling},
    examples};
}

const file = process.argv[2];
const result = file ? evaluate(JSON.parse(readFileSync(file,'utf8'))) : replay();
console.log(JSON.stringify(result, (k,v) => typeof v === 'number' ? round(v) : v, 2));
