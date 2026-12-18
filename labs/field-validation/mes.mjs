import fs from 'node:fs'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
const read = file => fs.readFileSync(file,'utf8').trim()
const yaml=read('mes.yaml'), results=JSON.parse(read('mes.json')), steps=JSON.parse(read('steps.json'))
const req=(m,b)=>m+(b?'\n'+JSON.stringify(b):'')
const idx='enfv-mes-b21c', J='_ml/anomaly_detectors/', F='_ml/datafeeds/', W='kbn:/api/workflows/workflow'
const T=Date.UTC(2026,10,1), at=i=>T+i*900000
const docs=Array.from({length:1352},(_,i)=>{
  const bad=i===1344
  return {'@timestamp':at(i),'service.name':'mes','transaction.name':'TrackIn',
    doc_count:bad?150:1500+15*(i%7),transaction_latency:bad?600000:50000+100*(i%13),
    transaction_throughput:bad?10:100+i%7,failed_transaction_rate:bad?35:1+i%5/10}
})
const map={settings:{number_of_shards:1,number_of_replicas:1},mappings:{properties:
  Object.fromEntries(Object.keys(docs[0]).map((k,i)=>[k,{type:['date','keyword','keyword','long','double','double','double'][i]}]))}}
const names=[idx+'-1',idx+'-2']
const job={analysis_config:{bucket_span:'15m',summary_count_field_name:'doc_count',
  detectors:['high_mean','mean','high_mean','low_count'].map((f,i)=>({function:f,
    field_name:Object.keys(docs[0])[4+i],by_field_name:'transaction.name',partition_field_name:'service.name'})),
  influencers:['service.name','transaction.name']},analysis_limits:{model_memory_limit:'64mb'},data_description:{time_field:'@timestamp'}}
const start=names.flatMap(n=>[req('PUT '+J+n+'?filter_path=job_id',job),
  req('PUT '+F+n+'?filter_path=datafeed_id',{job_id:n,indices:[idx]}),
  'POST '+J+n+'/_open?filter_path=opened',req('POST '+F+n+'/_start',{start:String(T),end:String(at(1352))})])
const filt='?filter_path=count,records.timestamp,records.detector_index,records.actual,records.typical,records.record_score'
const query=i=>({start:String(at(i)),end:String(at(i+1)),exclude_interim:true})
const reads=['GET '+J+idx+'*/_stats?filter_path=jobs.job_id,jobs.state,jobs.data_counts.processed_record_count,jobs.model_size_stats.memory_status',
  ...names.flatMap(n=>[1248,1344].map(i=>req('GET '+J+n+'/results/records'+filt,query(i))))]
// Hash the same JSON projections copied from Console, before adding indentation.
for(const [obj,hash] of [
  [docs,'4c8eab1cc3c9fab9f513017c3536396b8bbb260299f1de6c3f1ac5ef645e693d'],
  [map,'0c4ffd0a806c38503e5580f8000f213579329d9bf16266867130f39edf818f44'],
  [start,'3b29becd74f8bd81c342e083ac82f7a5dc857034c80c5351f12ba55d7442fdd1'],
  [reads,'187ab1c142c870c406e343181714b5ba6468284b88df353989309111dc11b49f'],
  [results,'3e6b66f71e7b2b1d62d6a163ba09305af4c41a704d82dafc00afbd58bda1730c'],
  [yaml,'a7a50a612e8b4b713ec15e509aa986584f75195cef73505873ecd7e74310ddc1'],
  [steps,'8f3a8ae2f3d8022cddc8edd2bc3e3a5faf31ec9f7e7908eeab9079ddd8f1f443']
]) assert.equal(createHash('sha256').update(JSON.stringify(obj)).digest('hex'),hash)
const groups={
  load:[req('PUT '+idx,map),'POST '+idx+'/_bulk?refresh=true&filter_path=errors,items.*.error\n'+
    docs.map((d,i)=>JSON.stringify({create:{_id:String(i)}})+'\n'+JSON.stringify(d)).join('\n')],
  start,reads,create:[req('POST '+W,{id:idx,yaml})],
  runs:[2,4,2,4,1,3].map(i=>req('POST '+W+'/'+idx+'/run',{inputs:{evidence:JSON.stringify(results[i])}})),
  check:[req('GET .workflows-step-executions*/_search?filter_path=hits.hits._source',
    {size:60,_source:['workflowRunId','stepId','stepType','status','output.content.category','output.response.approved',
    'output.simulated','output.metadata.usage.connectorId','error.message','executionTimeMs'],query:{term:{workflowId:idx}}}),
    req('GET .workflows-executions*/_search?filter_path=hits.hits._source.status,hits.hits._source.id',
      {size:10,query:{term:{workflowId:idx}}})],
  resume:[1,2,3,4].map(i=>req('POST kbn:/api/workflows/executions/<RUN_'+i+'>/resume',{input:{approved:i<=2}})),
  clean:['DELETE '+W+'/'+idx,...names.flatMap(n=>['DELETE '+F+n,'DELETE '+J+n]),'DELETE '+idx,'GET _cluster/health?filter_path=status,number_of_data_nodes']
}
console.log(groups[process.argv[2]]?.join('\n\n') ?? '7 hashes verified. Select '+Object.keys(groups).join(', '))
