#!/bin/sh
# Usage: NORI_ZIP=/path/analysis-nori-9.6.0.zip sh node.sh up <name> <port> | sh node.sh down <name>
# Local image only (--pull never). Single node, Basic, security/ML off, 1 vCPU, heap 1 GB, loopback port, no volume.
set -eu
IMAGE=docker.elastic.co/elasticsearch/elasticsearch:9.6.0
case "$1" in
up)
  got=$(shasum -a 512 "$NORI_ZIP" | cut -d' ' -f1)
  case "$got" in 42da7d07*0608f76) ;; *) echo "nori sha512 mismatch" >&2; exit 1;; esac
  cid=$(docker create --pull never --name "$2" -p "127.0.0.1:$3:9200" --cpus 1 --memory 3400m \
    -e discovery.type=single-node -e xpack.security.enabled=false -e xpack.license.self_generated.type=basic \
    -e xpack.ml.enabled=false -e ingest.geoip.downloader.enabled=false -e ES_JAVA_OPTS="-Xms1g -Xmx1g" \
    "$IMAGE" bash -c 'bin/elasticsearch-plugin install --batch file:///tmp/nori.zip && exec /usr/local/bin/docker-entrypoint.sh eswrapper')
  docker cp "$NORI_ZIP" "$cid:/tmp/nori.zip"
  docker start "$cid" >/dev/null
  i=0
  until curl -sf "http://127.0.0.1:$3/_cluster/health?wait_for_status=green&timeout=5s" >/dev/null 2>&1; do
    i=$((i+1)); [ $i -lt 120 ] || { echo "startup timeout" >&2; exit 1; }; sleep 2; done
  i=0
  until curl -sf "http://127.0.0.1:$3/_license" | grep -q '"status" *: *"active"'; do
    i=$((i+1)); [ $i -lt 60 ] || { echo "license timeout" >&2; exit 1; }; sleep 2; done
  echo "up $2" ;;
down) docker rm -fv "$2" >/dev/null; echo "down $2" ;;
esac
