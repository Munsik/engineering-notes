#!/bin/sh
# Disposable local lab: Elasticsearch and Kibana 9.6.0 on loopback only, trial license, empty data.
# Usage: LAB_PW=... LAB_KP=... LAB_EK=<64 hex> sh lab.sh up <name> <es_port> <kb_port>
#        sh lab.sh down <name>
# Uses images already present; nothing is pulled (--pull never).
set -eu
cmd=$1; n=$2
if [ "$cmd" = down ]; then
  docker rm -f "kb-$n" "es-$n" >/dev/null 2>&1 || true
  docker network rm "net-$n" >/dev/null 2>&1 || true
  exit 0
fi
ep=$3; kp=$4
docker network create "net-$n" >/dev/null
docker run -d --pull never --name "es-$n" --network "net-$n" -p "127.0.0.1:$ep:9200" \
  -e discovery.type=single-node -e ES_JAVA_OPTS="-Xms1g -Xmx1g" -e ELASTIC_PASSWORD="$LAB_PW" \
  -e xpack.security.enabled=true -e xpack.security.http.ssl.enabled=false \
  -e xpack.license.self_generated.type=trial -e ingest.geoip.downloader.enabled=false \
  docker.elastic.co/elasticsearch/elasticsearch:9.6.0 >/dev/null
until curl -s -u "elastic:$LAB_PW" "localhost:$ep" >/dev/null 2>&1; do sleep 3; done
# Retry until the security index accepts the change; an early call can fail silently.
until [ "$(curl -s -o /dev/null -w '%{http_code}' -u "elastic:$LAB_PW" -H 'content-type: application/json' \
  "localhost:$ep/_security/user/kibana_system/_password" -d "{\"password\":\"$LAB_KP\"}")" = 200 ]; do sleep 3; done
docker run -d --pull never --name "kb-$n" --network "net-$n" -p "127.0.0.1:$kp:5601" \
  -e ELASTICSEARCH_HOSTS="http://es-$n:9200" -e ELASTICSEARCH_USERNAME=kibana_system \
  -e ELASTICSEARCH_PASSWORD="$LAB_KP" -e XPACK_ENCRYPTEDSAVEDOBJECTS_ENCRYPTIONKEY="$LAB_EK" \
  -e XPACK_SECURITY_ENCRYPTIONKEY="$LAB_EK" -e XPACK_REPORTING_ENCRYPTIONKEY="$LAB_EK" \
  -e NODE_OPTIONS=--max-old-space-size=1536 docker.elastic.co/kibana/kibana:9.6.0 >/dev/null
until curl -s -u "elastic:$LAB_PW" "localhost:$kp/api/status" | grep -q '"level":"available"'; do sleep 5; done
echo "up $n"
