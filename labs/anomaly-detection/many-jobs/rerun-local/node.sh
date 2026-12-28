#!/bin/sh
# Usage: sh node.sh up <name> <port> | sh node.sh down <name>
# Local image only (--pull never). Single node, trial (ML), security off, cluster.name notes-local-ad
# (the guard in labs/repeat-96/ml.py), heap 1 GB, 2 CPUs, 3 GB container, loopback port, no volume.
set -eu
IMAGE=docker.elastic.co/elasticsearch/elasticsearch:9.6.0
case "$1" in
up)
  docker run -d --pull never --name "$2" -p "127.0.0.1:$3:9200" --cpus 2 -m 3g \
    -e discovery.type=single-node -e cluster.name=notes-local-ad -e xpack.security.enabled=false \
    -e xpack.license.self_generated.type=trial -e ingest.geoip.downloader.enabled=false \
    -e ES_JAVA_OPTS="-Xms1g -Xmx1g" "$IMAGE" >/dev/null
  i=0
  until curl -sf "http://127.0.0.1:$3/_cluster/health?wait_for_status=green&timeout=5s" >/dev/null 2>&1; do
    i=$((i+1)); [ $i -lt 120 ] || { echo "startup timeout" >&2; exit 1; }; sleep 2; done
  i=0
  until curl -sf "http://127.0.0.1:$3/_license" | grep -q '"type" *: *"trial"'; do
    i=$((i+1)); [ $i -lt 60 ] || { echo "license timeout" >&2; exit 1; }; sleep 2; done
  echo "up $2" ;;
down) docker rm -fv "$2" >/dev/null; echo "down $2" ;;
esac
