#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export NO_PROXY=127.0.0.1 no_proxy=127.0.0.1
unset ES_AUTH ES_INSECURE
tmp=$(mktemp -d)
cid= vol=
cleanup() {
  if [ -n "$cid" ]; then docker rm -f "$cid" >/dev/null; fi
  if [ -n "$vol" ]; then docker volume rm "$vol" >/dev/null; fi
  rm -f "$tmp/large.json"
  rmdir "$tmp"
}
trap cleanup EXIT
launch() {
  local image="docker.elastic.co/elasticsearch/elasticsearch:$1"
  cid=$(docker run --pull=never -d --cpus=1 -m 2500m -p 127.0.0.1::9200 \
    --mount "type=volume,src=$vol,dst=/usr/share/elasticsearch/data" \
    -e 'ES_JAVA_OPTS=-Xms1g -Xmx1g' -e discovery.type=single-node \
    -e xpack.security.enabled=false -e xpack.ml.enabled=false -e ingest.geoip.downloader.enabled=false "$image")
  export ES="http://$(docker port "$cid" 9200/tcp)"
  [[ "$ES" =~ ^http://127\.0\.0\.1:[0-9]+$ ]]
  export ES_URL="$ES"
  for i in $(seq 1 120); do
    if curl --max-time 5 -fs "$ES/_license?filter_path=license.type,license.status" | grep -q '"active"' &&
       curl --max-time 8 -fs "$ES/_cluster/health?wait_for_status=yellow&timeout=5s" | grep -q '"timed_out":false' &&
       curl --max-time 5 -fs "$ES/_ilm/policy/metrics" >/dev/null; then break; fi
    sleep 2
  done
  {
    docker inspect -f '{{.Image}}' "$cid"
    curl -fsS "$ES/"; echo
    curl -fsS "$ES/_license?filter_path=license.type,license.status"; echo
    curl -fsS "$ES/_nodes?filter_path=nodes.*.settings.xpack,nodes.*.jvm.mem.heap_max_in_bytes,nodes.*.os.allocated_processors"; echo
  } > "$dst/$1-env.txt"
  grep -q "\"$1\"" "$dst/$1-env.txt"
  grep -q '"basic"' "$dst/$1-env.txt"
  echo "$dst $1 ready"
}
stop() {
  docker stop -t 90 "$cid" >/dev/null
  docker rm "$cid" >/dev/null
  cid=
}
script() {
  sed "s|/tmp/big-pipeline.json|$tmp/large.json|g" "../$1.sh" | bash -eo pipefail > "$dst/$2.txt"
}
streams() {
  curl -fsS "$ES/_data_stream/notes-*?filter_path=data_streams.name,data_streams.indices.index_name,data_streams.indices.managed_by,data_streams.next_generation_managed_by" > "$dst/$1.json"
}
exists() { curl -sS -I -o /dev/null -w '%{http_code}' "$ES/$1"; }
for round in 1 2; do
  dst="run$round"
  mkdir "$dst"
  vol=$(docker volume create)
  launch 9.5.7
  script fixtures 957-fixtures
  script preferfalse 957-preferfalse
  streams before
  script ttl-fixtures 957-ttl
  born=$(date +%s)
  python3 -B ../precheck-96.py > "$dst/957-precheck.txt"
  script state 957-state
  for i in $(seq 1 15); do
    code=$(exists notes-lookup)
    echo "$i $code" >> "$dst/move.log"
    if [ "$code" = 404 ]; then break; fi
    sleep 3
  done
  test "$code" = 404
  stop
  launch 9.6.0
  streams upgraded
  script state96 960-state
  curl -fsS "$ES/_ingest/pipeline" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(len(d),sum("description" in v for v in d.values()))' > "$dst/counts.txt"
  script after-96 960-after
  streams restored
  curl -fsS -X PUT "$ES/_cluster/settings" -H 'Content-Type: application/json' -d '{"persistent":{"data_streams.lifecycle.minimum.enabled":false}}' > "$dst/disable.json"
  streams disabled
  curl -fsS -X PUT "$ES/_cluster/settings" -H 'Content-Type: application/json' -d '{"persistent":{"data_streams.lifecycle.minimum.enabled":null}}' > "$dst/reenable.json"
  streams reenabled
  until [ $(($(date +%s)-born)) -gt 900 ]; do
    t=$(($(date +%s)-born))
    normal=$(exists notes-plain-ttl)
    lookup=$(exists notes-lookup2)
    echo "$t $normal $lookup" >> "$dst/poll.log"
    if [ "$normal" = 404 ]; then break; fi
    sleep 10
  done
  curl -fsS -X PUT "$ES/_cluster/settings" -H 'Content-Type: application/json' -d '{"persistent":{"indices.lifecycle.poll_interval":null}}' > "$dst/reset.json"
  stop
  docker volume rm "$vol" >/dev/null
  vol=
  tail -1 "$dst/poll.log"
done
