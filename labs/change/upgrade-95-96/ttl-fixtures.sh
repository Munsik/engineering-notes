#!/bin/bash
# Created on 9.5.7 right before the upgrade, to compare a lookup index and a plain index
# under the same 12 minute delete policy. Output: results/957-ttl-fixtures.txt, results/960-lookup.txt
E=${ES:-localhost:9200}
c(){ m=$1; p=$2; shift 2; echo "### $m $p"; curl -s -X $m "$E$p" -H 'Content-Type: application/json' "$@"; echo; }
c PUT /_ilm/policy/notes-ttl-policy -d '{"policy":{"phases":{"hot":{"actions":{}},"delete":{"min_age":"12m","actions":{"delete":{}}}}}}'
c PUT /notes-lookup2 -d '{"settings":{"index.mode":"lookup","index.lifecycle.name":"notes-ttl-policy","number_of_replicas":0},"mappings":{"properties":{"code":{"type":"keyword"},"name":{"type":"keyword"}}}}'
c POST /notes-lookup2/_doc?refresh=true -d '{"code":"A","name":"alpha"}'
c PUT /notes-plain-ttl -d '{"settings":{"index.lifecycle.name":"notes-ttl-policy","number_of_replicas":0}}'
c GET '/notes-lookup2,notes-plain-ttl/_ilm/explain?filter_path=indices.*.managed,indices.*.phase,indices.*.step,indices.*.lifecycle_date_millis'
# Shorten the ILM poll interval for the test only. Reset with null afterwards.
c PUT /_cluster/settings -d '{"persistent":{"indices.lifecycle.poll_interval":"10s"}}'
