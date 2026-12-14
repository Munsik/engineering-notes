#!/bin/bash
E=${ES:-localhost:9200}
c(){ m=$1; p=$2; shift 2; echo "### $m $p"; curl -s -X $m "$E$p" -H 'Content-Type: application/json' "$@"; echo; }
c GET / '-o' /dev/null; curl -s $E | python3 -c 'import json,sys;print("version",json.load(sys.stdin)["version"]["number"])'
c GET '/_data_stream/notes-*?filter_path=data_streams.name,data_streams.indices.index_name,data_streams.indices.managed_by,data_streams.indices.prefer_ilm,data_streams.indices.ilm_policy,data_streams.next_generation_managed_by,data_streams.prefer_ilm,data_streams.ilm_policy,data_streams.lifecycle'
c GET '/.ds-notes-*/_ilm/explain?filter_path=indices.*.managed,indices.*.policy,indices.*.phase,indices.*.action,indices.*.step'
c GET '/notes-*/_lifecycle/explain?filter_path=indices.*.managed_by_lifecycle,indices.*.lifecycle,indices.*.rollover_date,indices.*.generation_time'
c GET '/.ds-notes-*/_settings/index.lifecycle.prefer_ilm,index.lifecycle.name?flat_settings&include_defaults'
c GET '/notes-lookup/_ilm/explain?filter_path=indices.*.managed,indices.*.policy,indices.*.phase,indices.*.step,indices.*.skip'
c POST /notes-lookup/_ilm/retry
c POST /_ilm/move/notes-lookup -d '{"current_step":{"phase":"hot","action":"complete","name":"complete"},"next_step":{"phase":"delete"}}'
c POST '/notes-vec/_search?filter_path=hits.hits._id,hits.hits.fields' -d '{"_source":false,"fields":["v"]}'
c POST /_ingest/pipeline/notes-big/_simulate?filter_path=docs.doc._source.msg -d '{"docs":[{"_source":{"msg":"ok"}}]}'
c GET '/notes-columnar-*/_settings?flat_settings&filter_path=*.settings.index.mode,*.settings.index.version.created,*.settings.index.codec'
c GET '/_migration/deprecations?filter_path=cluster_settings,node_settings,index_settings,data_streams,ilm_policies,templates'
