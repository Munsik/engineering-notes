#!/bin/sh
# Start or remove one throwaway Elasticsearch 9.6.0 node (security and ML off, loopback only, no volume).
# sh node.sh up <name> <port> | sh node.sh down <name>
set -eu
case "$1" in
up)
  docker run -d --pull never --name "$2" -p "127.0.0.1:$3:9200" -m 2g \
    -e discovery.type=single-node -e xpack.security.enabled=false -e xpack.ml.enabled=false \
    -e ES_JAVA_OPTS="-Xms1g -Xmx1g" docker.elastic.co/elasticsearch/elasticsearch:9.6.0 >/dev/null
  i=0; until curl -s "localhost:$3/_cluster/health?wait_for_status=yellow&timeout=5s" | grep -q '"status"'; do i=$((i+1)); [ $i -lt 60 ] || exit 1; sleep 3; done
  echo "up $2" ;;
down) docker rm -f "$2" >/dev/null; echo "down $2" ;;
esac
