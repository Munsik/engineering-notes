#!/bin/sh
# Usage: sh node.sh up|down <name> <port>   (fresh ES 9.6.0 trial node, ML on, security off, loopback only, no volume)
set -eu
case "$1" in
up) docker run -d --pull never --name "$2" -p "127.0.0.1:$3:9200" -m 2g \
      -e discovery.type=single-node -e xpack.security.enabled=false -e xpack.license.self_generated.type=trial \
      -e ES_JAVA_OPTS="-Xms1g -Xmx1g" docker.elastic.co/elasticsearch/elasticsearch:9.6.0 >/dev/null
    until curl -s "localhost:$3/_cluster/health?wait_for_status=yellow&timeout=5s" | grep -q '"status"'; do sleep 3; done
    until curl -s "localhost:$3/_license" | grep -q '"type" : "trial"'; do sleep 2; done
    echo "up $2";;
down) docker rm -f -v "$2" >/dev/null; echo "down $2";;
esac
