#!/usr/bin/env bash
# Supplementary check for PLAN expectation 1 on a fresh node (run.sh 00-env missed license and defaults).
# Usage: ES=localhost:PORT bash env-check.sh results/env-checkN.txt
set -u
ES=${ES:-localhost:9200}
out=$1
{
  echo "# $(date -u +%FT%TZ) env-check"
  echo "### GET /"; curl -s "$ES/?filter_path=version.number,version.build_hash"; echo
  for i in $(seq 1 30); do
    l=$(curl -s "$ES/_license")
    case "$l" in *'"type"'*) break;; esac
    sleep 2
  done
  echo "### GET /_license (attempt $i)"; echo "$l" | python3 -c 'import json,sys; d=json.load(sys.stdin)["license"]; print(json.dumps({k:d[k] for k in ("type","status")}))'
  echo "### GET /_cluster/settings?include_defaults=true (selected keys)"
  curl -s "$ES/_cluster/settings?include_defaults=true&flat_settings=true" | python3 -c '
import json,sys
d=json.load(sys.stdin)
keys=["data_streams.lifecycle.minimum.enabled","data_streams.lifecycle.prefer_by_default.metrics_enabled",
"data_streams.lifecycle.target.merge.policy.time_series_floor_segment","data_streams.lifecycle.target.merge.policy.time_series_merge_factor",
"ingest.pipeline.max_pipeline_size","ingest.pipeline.max_pipelines","ingest.pipeline.max_total_metadata_size"]
for k in keys:
    v=[(s,d[s][k]) for s in ("persistent","transient","defaults") if k in d.get(s,{})]
    print(k, v)'
} > "$out" 2>&1
