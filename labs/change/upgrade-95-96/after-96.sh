#!/bin/bash
# Run on 9.6.0 after the upgrade. Each block matches a file in results/.
E=${ES:-localhost:9200}
c(){ m=$1; p=$2; shift 2; echo "### $m $p"; curl -s -X $m "$E$p" -H 'Content-Type: application/json' "$@"; echo; }
F='filter_path=data_streams.name,data_streams.indices.index_name,data_streams.indices.managed_by,data_streams.indices.prefer_ilm,data_streams.next_generation_managed_by'

echo "## results/960-dsl-rollover.txt"
c GET /.ds-notes-tsds-unmanaged-*/_lifecycle/explain
c GET /_data_stream/notes-tsds-unmanaged/_lifecycle
c POST /notes-tsds-metrics/_rollover
c POST /notes-tsds-ilmpinned/_rollover
c GET "/_data_stream/notes-tsds-metrics,notes-tsds-ilmpinned?$F"
c GET '/.ds-notes-tsds-metrics-*/_settings/index.lifecycle.*?flat_settings'
c GET /.ds-notes-tsds-metrics-*/_lifecycle/explain

echo "## results/960-lookup.txt"
c GET /notes-lookup2/_ilm/explain
c POST /notes-lookup2/_ilm/retry
c POST /_ilm/move/notes-lookup2 -d '{"current_step":{"phase":"hot","action":"complete","name":"complete"},"next_step":{"phase":"delete"}}'
c GET '/_cat/indices/notes-lookup2,notes-plain-ttl?h=index&ignore_unavailable=true'

echo "## results/960-pipeline-size.txt"
# /tmp/big-pipeline.json is the same body fixtures.sh used for notes-big on 9.5.7
c PUT /_ingest/pipeline/notes-big2 --data-binary @/tmp/big-pipeline.json
c PUT /_ingest/pipeline/notes-big --data-binary @/tmp/big-pipeline.json
c POST '/_ingest/pipeline/notes-big/_simulate?filter_path=docs.doc._source.msg' -d '{"docs":[{"_source":{"msg":"ok"}}]}'

echo "## results/960-pipeline-count.txt"
echo "pipelines now: $(curl -s "$E/_ingest/pipeline?filter_path=*.description" | python3 -c 'import json,sys;print(len(json.load(sys.stdin)))')"
c PUT /_ingest/pipeline/notes-big -d '{"processors":[{"set":{"field":"tagged","value":"big-replaced"}}]}'
c PUT /_cluster/settings -d '{"persistent":{"ingest.pipeline.max_pipelines":23}}'
c PUT /_ingest/pipeline/notes-new -d '{"processors":[{"set":{"field":"tagged","value":"new"}}]}'
c PUT /_ingest/pipeline/notes-small -d '{"processors":[{"set":{"field":"tagged","value":"small2"}}]}'
c PUT /_cluster/settings -d '{"persistent":{"ingest.pipeline.max_pipelines":null}}'

echo "## results/960-optout.txt"
c PUT /_cluster/settings -d '{"persistent":{"data_streams.lifecycle.prefer_by_default.metrics_enabled":false}}'
c POST '/notes-tsds-metrics/_rollover?filter_path=new_index'
c PUT /_cluster/settings -d '{"persistent":{"data_streams.lifecycle.minimum.enabled":false}}'
c GET "/_data_stream/notes-tsds-metrics,notes-tsds-unmanaged?$F"
c PUT /_cluster/settings -d '{"persistent":{"data_streams.lifecycle.prefer_by_default.metrics_enabled":null,"data_streams.lifecycle.minimum.enabled":null}}'
c GET '/_data_stream/notes-tsds-unmanaged?filter_path=data_streams.indices.managed_by'

echo "## dense_vector formats"
c POST '/notes-vec/_search?filter_path=hits.hits._id,hits.hits.fields,hits.hits._source' -d '{"fields":[{"field":"v","format":"binary"}]}'
