#!/bin/bash
# 9.6.0: TSDS with its own ILM policy and prefer_ilm false, but no data stream lifecycle.
E=${ES:-localhost:9200}
c(){ m=$1; p=$2; shift 2; echo "### $m $p"; curl -s -X $m "$E$p" -H 'Content-Type: application/json' "$@"; echo; }
NOW=$(date -u +%Y-%m-%dT%H:%M:%SZ)
c PUT /_ilm/policy/notes-keep-policy -d '{"policy":{"phases":{"hot":{"actions":{"rollover":{"max_age":"30d"}}},"delete":{"min_age":"3650d","actions":{"delete":{}}}}}}'
c PUT /_index_template/notes-tsds-preferfalse -d '{"index_patterns":["notes-tsds-preferfalse*"],"data_stream":{},"priority":500,
 "template":{"settings":{"index.mode":"time_series","index.routing_path":["host"],"index.lifecycle.name":"notes-keep-policy","index.lifecycle.prefer_ilm":false,"number_of_replicas":0},
 "mappings":{"properties":{"@timestamp":{"type":"date"},"host":{"type":"keyword","time_series_dimension":true},"cpu":{"type":"double","time_series_metric":"gauge"}}}}}'
c POST /notes-tsds-preferfalse/_doc?refresh=true -d "{\"@timestamp\":\"$NOW\",\"host\":\"h1\",\"cpu\":0.5}" -o /dev/null -w '%{http_code}'
F='filter_path=data_streams.name,data_streams.indices.managed_by,data_streams.next_generation_managed_by'
c GET "/_data_stream/notes-tsds-preferfalse?$F"
c GET '/.ds-notes-tsds-preferfalse-*/_ilm/explain?filter_path=indices.*.managed,indices.*.policy,indices.*.phase'
echo "-- minimum.enabled false (9.5 behavior)"
c PUT /_cluster/settings -d '{"persistent":{"data_streams.lifecycle.minimum.enabled":false}}'
c GET "/_data_stream/notes-tsds-preferfalse?$F"
c PUT /_cluster/settings -d '{"persistent":{"data_streams.lifecycle.minimum.enabled":null}}'
c GET "/_data_stream/notes-tsds-preferfalse?$F"
