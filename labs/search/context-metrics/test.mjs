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
console.log('Two runs, ranking metrics, context checks and edge cases passed.');
