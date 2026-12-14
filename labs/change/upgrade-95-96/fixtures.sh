#!/bin/bash
# Fixtures created on 9.5.7 before the upgrade. Output goes to out957/.
E=${ES:-localhost:9200}
c(){ m=$1; p=$2; shift 2; echo "### $m $p"; curl -s -X $m "$E$p" -H 'Content-Type: application/json' "$@"; echo; }
NOW=$(date -u +%Y-%m-%dT%H:%M:%SZ)

# A. TSDS on the pre-installed metrics ILM policy, no DSL
c PUT /_index_template/notes-tsds-metrics -d '{"index_patterns":["notes-tsds-metrics*"],"data_stream":{},"priority":500,
 "template":{"settings":{"index.mode":"time_series","index.routing_path":["host"],"index.lifecycle.name":"metrics","number_of_replicas":0},
 "mappings":{"properties":{"@timestamp":{"type":"date"},"host":{"type":"keyword","time_series_dimension":true},"cpu":{"type":"double","time_series_metric":"gauge"}}}}}'
# B. same, but prefer_ilm explicitly true
c PUT /_index_template/notes-tsds-ilmpinned -d '{"index_patterns":["notes-tsds-ilmpinned*"],"data_stream":{},"priority":500,
 "template":{"settings":{"index.mode":"time_series","index.routing_path":["host"],"index.lifecycle.name":"metrics","index.lifecycle.prefer_ilm":true,"number_of_replicas":0},
 "mappings":{"properties":{"@timestamp":{"type":"date"},"host":{"type":"keyword","time_series_dimension":true},"cpu":{"type":"double","time_series_metric":"gauge"}}}}}'
# C. TSDS with no ILM and no DSL (unmanaged)
c PUT /_index_template/notes-tsds-unmanaged -d '{"index_patterns":["notes-tsds-unmanaged*"],"data_stream":{},"priority":500,
 "template":{"settings":{"index.mode":"time_series","index.routing_path":["host"],"number_of_replicas":0},
 "mappings":{"properties":{"@timestamp":{"type":"date"},"host":{"type":"keyword","time_series_dimension":true},"cpu":{"type":"double","time_series_metric":"gauge"}}}}}'
# D. standard data stream, no lifecycle (control)
c PUT /_index_template/notes-ds-standard -d '{"index_patterns":["notes-ds-standard*"],"data_stream":{},"priority":500,
 "template":{"settings":{"number_of_replicas":0},"mappings":{"properties":{"@timestamp":{"type":"date"},"msg":{"type":"keyword"}}}}}'
for ds in notes-tsds-metrics notes-tsds-ilmpinned notes-tsds-unmanaged; do
  c POST /$ds/_doc?refresh=true -d "{\"@timestamp\":\"$NOW\",\"host\":\"h1\",\"cpu\":0.5}"
done
c POST /notes-ds-standard/_doc?refresh=true -d "{\"@timestamp\":\"$NOW\",\"msg\":\"hello\"}"

# E. ingest pipelines: one ordinary, one just over 1mb
c PUT /_ingest/pipeline/notes-small -d '{"processors":[{"set":{"field":"tagged","value":"small"}}]}'
python3 - <<'PY' > /tmp/big-pipeline.json
import json
print(json.dumps({"description":"notes big pipeline","processors":[{"set":{"field":"tagged","value":"x"*1100000}}]}))
PY
c PUT /_ingest/pipeline/notes-big --data-binary @/tmp/big-pipeline.json -o /dev/null -w '%{http_code}'
c POST /_ingest/pipeline/notes-big/_simulate?filter_path=docs.doc._source.msg -d '{"docs":[{"_source":{"msg":"ok"}}]}'

# F. lookup index under an ILM policy
c PUT /_ilm/policy/notes-lookup-policy -d '{"policy":{"phases":{"hot":{"actions":{"set_priority":{"priority":50}}},"delete":{"min_age":"3650d","actions":{"delete":{}}}}}}'
c PUT /notes-lookup -d '{"settings":{"index.mode":"lookup","index.lifecycle.name":"notes-lookup-policy","number_of_replicas":0},"mappings":{"properties":{"code":{"type":"keyword"},"name":{"type":"keyword"}}}}'
c POST /notes-lookup/_doc?refresh=true -d '{"code":"A","name":"alpha"}'

# G. dense_vector with source vectors kept and a base64 string value
c PUT /notes-vec -d '{"settings":{"index.mapping.exclude_source_vectors":false,"number_of_replicas":0},"mappings":{"properties":{"v":{"type":"dense_vector","dims":3,"similarity":"cosine"}}}}'
B64=$(python3 -c 'import struct,base64;print(base64.b64encode(struct.pack(">3f",1.0,2.0,3.0)).decode())')
c PUT /notes-vec/_doc/1?refresh=true -d "{\"v\":\"$B64\"}"
c PUT /notes-vec/_doc/2?refresh=true -d '{"v":[1.0,2.0,3.0]}'
c POST /notes-vec/_search?filter_path=hits.hits._id,hits.hits.fields -d '{"_source":false,"fields":["v"]}'

# H. logsdb_columnar index created on 9.5
c PUT /notes-columnar-957 -d '{"settings":{"index.mode":"logsdb_columnar","number_of_replicas":0},"mappings":{"properties":{"@timestamp":{"type":"date"},"host.name":{"type":"keyword"},"message":{"type":"text"}}}}'
c POST /notes-columnar-957/_doc?refresh=true -d "{\"@timestamp\":\"$NOW\",\"host.name\":\"h1\",\"message\":\"m1\"}"
