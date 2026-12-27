#!/bin/bash
# Run the 9.6.0-side requests of change/11 on a fresh node. Usage: ES=localhost:PORT bash run.sh results/runN
# Uses the original scripts in .. unchanged; see PLAN.md for the four additions.
set -u
[ -e /tmp/big-pipeline.json ] && { echo "/tmp/big-pipeline.json exists; remove it first"; exit 1; }
mkdir -p "$1"; OUT=$(cd "$1" && pwd)
HERE=$(cd "$(dirname "$0")" && pwd); UP=$HERE/..
export ES=${ES:-localhost:9200}; E=$ES
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
c(){ m=$1; p=$2; shift 2; echo "### $m $p"; curl -s -X $m "$E$p" -H 'Content-Type: application/json' "$@"; echo; }
F='filter_path=data_streams.name,data_streams.indices.index_name,data_streams.indices.managed_by,data_streams.indices.prefer_ilm,data_streams.next_generation_managed_by'
stamp(){ echo "# $(date -u +%FT%TZ) $1"; }

{ stamp env
  c GET /
  c GET '/_license?filter_path=license.type,license.status'
  c GET '/_nodes/_local/settings?filter_path=nodes.*.settings.xpack'
  c GET '/_cluster/settings?include_defaults=true&flat_settings=true&filter_path=*.data_streams.lifecycle*,*.ingest.pipeline*,*.indices.lifecycle.poll_interval'
  c GET /_migration/deprecations
} > "$OUT/00-env.txt"

{ stamp "raise pipeline size limit"
  c PUT /_cluster/settings -d '{"persistent":{"ingest.pipeline.max_pipeline_size":"2mb"}}'
} > "$OUT/01-size-up.txt"
# fixtures.sh writes the 1.1MB body to /tmp/big-pipeline.json; later PUTs reuse that same body.
(stamp fixtures && bash "$UP/fixtures.sh") > "$OUT/02-fixtures.txt" 2>&1
cp /tmp/big-pipeline.json "$TMP/big.json"
python3 -c "import hashlib,sys;b=open(sys.argv[1],'rb').read();print('big body bytes',len(b),'sha256',hashlib.sha256(b).hexdigest())" "$TMP/big.json" >> "$OUT/02-fixtures.txt"
{ stamp "restore pipeline size limit"
  c PUT /_cluster/settings -d '{"persistent":{"ingest.pipeline.max_pipeline_size":null}}'
} > "$OUT/03-size-down.txt"
TTL0=$(date +%s)
(stamp ttl && bash "$UP/ttl-fixtures.sh") > "$OUT/04-ttl-fixtures.txt" 2>&1
(stamp preferfalse && bash "$UP/preferfalse.sh") > "$OUT/05-preferfalse.txt" 2>&1
(stamp state96 && bash "$UP/state96.sh") > "$OUT/06-state96.txt" 2>&1

{ stamp "metrics-lifecycle-96.console requests"
  c GET '/_cluster/settings?include_defaults=true&filter_path=*.data_streams.lifecycle.prefer_by_default'
  c GET '/_ilm/policy/metrics?filter_path=*.version,*.policy'
  c PUT /_index_template/notes-96-tsds -d '{"index_patterns":["notes-96-tsds-*"],"data_stream":{},"priority":500,"template":{"settings":{"index.mode":"time_series","index.routing_path":["host"],"index.lifecycle.name":"metrics"},"mappings":{"properties":{"@timestamp":{"type":"date"},"host":{"type":"keyword","time_series_dimension":true},"v":{"type":"long","time_series_metric":"gauge"}}}}}'
  c PUT /_index_template/notes-96-tsdsilm -d '{"index_patterns":["notes-96-tsdsilm-*"],"data_stream":{},"priority":500,"template":{"settings":{"index.mode":"time_series","index.routing_path":["host"],"index.lifecycle.name":"metrics","index.lifecycle.prefer_ilm":true},"mappings":{"properties":{"@timestamp":{"type":"date"},"host":{"type":"keyword","time_series_dimension":true},"v":{"type":"long","time_series_metric":"gauge"}}}}}'
  c PUT /_data_stream/notes-96-tsds-a
  c PUT /_data_stream/notes-96-tsdsilm-a
  c GET '/_data_stream/notes-96-tsds*?filter_path=data_streams.name,data_streams.next_generation_managed_by,data_streams.prefer_ilm,data_streams.indices.index_name,data_streams.indices.managed_by,data_streams.indices.prefer_ilm'
  c PUT /_data_stream/notes-96-tsds-a/_settings -d '{"index.lifecycle.prefer_ilm":true}'
  c GET '/_data_stream/notes-96-tsds-a?filter_path=data_streams.next_generation_managed_by,data_streams.prefer_ilm,data_streams.indices.index_name,data_streams.indices.managed_by,data_streams.indices.prefer_ilm'
  c POST /notes-96-tsds-a/_rollover
  c GET '/_data_stream/notes-96-tsds-a?filter_path=data_streams.next_generation_managed_by,data_streams.indices.index_name,data_streams.indices.managed_by'
  c GET '/notes-96-tsds-a/_ilm/explain?filter_path=indices.*.managed,indices.*.policy,indices.*.phase'
} > "$OUT/07-metrics-console.txt"

{ stamp "dsl-rollover (after-96.sh)"
  c GET /.ds-notes-tsds-unmanaged-*/_lifecycle/explain
  c GET /_data_stream/notes-tsds-unmanaged/_lifecycle
  c GET "/_data_stream/notes-tsds-metrics,notes-tsds-ilmpinned?$F"
  c POST /notes-tsds-metrics/_rollover
  c POST /notes-tsds-ilmpinned/_rollover
  c GET "/_data_stream/notes-tsds-metrics,notes-tsds-ilmpinned?$F"
  c GET '/.ds-notes-tsds-metrics-*/_settings/index.lifecycle.*?flat_settings'
  c GET /.ds-notes-tsds-metrics-*/_lifecycle/explain
} > "$OUT/08-dsl-rollover.txt"

{ stamp "pipeline-size (after-96.sh)"
  c PUT /_ingest/pipeline/notes-big2 --data-binary @"$TMP/big.json"
  c PUT /_ingest/pipeline/notes-big --data-binary @"$TMP/big.json"
  c POST '/_ingest/pipeline/notes-big/_simulate?filter_path=docs.doc._source.msg' -d '{"docs":[{"_source":{"msg":"ok"}}]}'
} > "$OUT/09-pipeline-size.txt"

{ stamp "pipeline-count (after-96.sh, limit = measured count)"
  N=$(curl -s "$E/_ingest/pipeline" | python3 -c 'import json,sys;print(len(json.load(sys.stdin)))')
  ND=$(curl -s "$E/_ingest/pipeline?filter_path=*.description" | python3 -c 'import json,sys;print(len(json.load(sys.stdin)))')
  echo "pipelines all: $N with description: $ND"
  c PUT /_ingest/pipeline/notes-big -d '{"processors":[{"set":{"field":"tagged","value":"big-replaced"}}]}'
  c PUT /_cluster/settings -d "{\"persistent\":{\"ingest.pipeline.max_pipelines\":$N}}"
  c PUT /_ingest/pipeline/notes-new -d '{"processors":[{"set":{"field":"tagged","value":"new"}}]}'
  c PUT /_ingest/pipeline/notes-small -d '{"processors":[{"set":{"field":"tagged","value":"small2"}}]}'
  c PUT /_cluster/settings -d '{"persistent":{"ingest.pipeline.max_pipelines":null}}'
} > "$OUT/10-pipeline-count.txt"

{ stamp "optout (after-96.sh, plus one GET after step 1)"
  c PUT /_cluster/settings -d '{"persistent":{"data_streams.lifecycle.prefer_by_default.metrics_enabled":false}}'
  c POST '/notes-tsds-metrics/_rollover?filter_path=new_index'
  c GET "/_data_stream/notes-tsds-metrics,notes-tsds-unmanaged?$F"
  c PUT /_cluster/settings -d '{"persistent":{"data_streams.lifecycle.minimum.enabled":false}}'
  c GET "/_data_stream/notes-tsds-metrics,notes-tsds-unmanaged?$F"
  c PUT /_cluster/settings -d '{"persistent":{"data_streams.lifecycle.prefer_by_default.metrics_enabled":null,"data_streams.lifecycle.minimum.enabled":null}}'
  c GET '/_data_stream/notes-tsds-unmanaged?filter_path=data_streams.indices.managed_by'
} > "$OUT/11-optout.txt"

{ stamp "dense_vector formats (after-96.sh)"
  c POST '/notes-vec/_search?filter_path=hits.hits._id,hits.hits.fields' -d '{"_source":false,"fields":["v"]}'
  c POST '/notes-vec/_search?filter_path=hits.hits._id,hits.hits.fields,hits.hits._source' -d '{"fields":[{"field":"v","format":"binary"}]}'
} > "$OUT/12-vector.txt"

W=$((TTL0 + 810 - $(date +%s))); [ $W -gt 0 ] && sleep $W
{ stamp "lookup (after-96.sh), 13m30s after ttl-fixtures"
  c GET /notes-lookup2/_ilm/explain
  c GET /notes-plain-ttl/_ilm/explain
  c POST /notes-lookup2/_ilm/retry
  c POST /_ilm/move/notes-lookup2 -d '{"current_step":{"phase":"hot","action":"complete","name":"complete"},"next_step":{"phase":"delete"}}'
  c GET '/_cat/indices/notes-lookup2,notes-plain-ttl?h=index&ignore_unavailable=true'
  c PUT /_cluster/settings -d '{"persistent":{"indices.lifecycle.poll_interval":null}}'
} > "$OUT/13-lookup.txt"
echo "done $(date -u +%FT%TZ)"
