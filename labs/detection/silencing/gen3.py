# 03의 세 번째 실험: alert snooze가 같은 group에 새로 열린 alert(새 episode)도 멈추는지, Indefinitely와 Unsnooze가 남기는 기록.
# python3 gen3.py [T0까지 분, 기본 4] -> 10-snooze-new-episode.console, plan3.json
import json, random, datetime as dt, sys
random.seed(56)
now = dt.datetime.now(dt.timezone.utc).replace(second=0, microsecond=0)
T0 = now + dt.timedelta(minutes=int(sys.argv[1]) if len(sys.argv) > 1 else 4)
IDX = 'notes-96-ua3-lat'
def ts(t): return t.strftime('%Y-%m-%dT%H:%M:%S.000Z')
def at(m): return T0 + dt.timedelta(minutes=m)
docs = []
t = T0 - dt.timedelta(minutes=3)
while t < T0 + dt.timedelta(minutes=30):
    m = (t - T0).total_seconds() / 60
    for s in ['notes96-snz', 'notes96-ctl']:
        lat = random.uniform(250, 550)
        if 2 <= m < 7 or 12 <= m < 17: lat = random.uniform(2400, 3400)
        docs.append({'@timestamp': ts(t), 'service.name': s, 'latency_ms': round(lat)})
    t += dt.timedelta(seconds=10)
b = [f'POST {IDX}/_bulk?refresh=true']
for d in docs: b.append('{"index":{}}'); b.append(json.dumps(d))
data = f'PUT {IDX}\n' + json.dumps({'mappings': {'properties': {'@timestamp': {'type': 'date'}, 'service.name': {'type': 'keyword'}, 'latency_ms': {'type': 'float'}}}}) + '\n\n' + '\n'.join(b) + '\n'
wf = {"id": "workflow-notes96-ua3-notify", "yaml": "name: notes-96 ua3 notify\ndescription: notes-96 lab. Records each action policy invocation.\nenabled: true\ntags: [notes-96]\ntriggers:\n  - type: manual\nsteps:\n  - name: record\n    type: elasticsearch.index\n    with:\n      index: notes-96-ua3-notify\n      document:\n        executed_at: '{{ execution.startedAt }}'\n        policy_id: '{{ inputs.payload.policyId }}'\n        group_key: '{{ inputs.payload.groupKey }}'\n        payload_json: '{{ inputs.payload | json }}'\n"}
rule = {"kind": "alert", "metadata": {"name": "notes-96 ua3 latency", "tags": ["notes-96"], "routing_tags": ["notes-96-ua3"]},
        "time_field": "@timestamp", "schedule": {"every": "1m", "lookback": "2m"},
        "query": {"base": "FROM notes-96-ua3-lat | STATS p95_latency_ms = PERCENTILE(latency_ms, 95) BY service.name", "breach": {"segment": "WHERE p95_latency_ms > 2000"}},
        "grouping": {"fields": ["service.name"]}, "state_transition": {"pending": {"count": 0}, "recovering": {"count": 0}},
        "recovery": {"strategy": "no_breach"}, "no_data": {"strategy": "resolve"}}
pol = {"name": "notes-96 ua3 every time", "description": "notes-96 lab. Sends on every dispatcher cycle.",
       "destinations": [{"type": "workflow", "id": "workflow-notes96-ua3-notify"}], "matcher": {"tags": ["notes-96-ua3"]},
       "grouping": {"mode": "per_alert"}, "throttle": {"strategy": "every_time"}}
setup = (data + '\nPOST kbn:/api/workflows/workflow\n' + json.dumps(wf, indent=2) + '\n\n'
         'PUT kbn:/api/alerting/v2/rules/notes-96-ua3-main\n' + json.dumps(rule, indent=2) + '\n\n'
         'PUT kbn:/api/alerting/v2/action_policies/notes-96-ua3-rep1\n' + json.dumps(pol, indent=2) + '\n')
open('10-snooze-new-episode.console', 'w').write(setup)
plan = {k: ts(at(v)) for k, v in [('T0', 0), ('breach1', 2), ('breach1_end', 7), ('snooze_ui', 4), ('breach2', 12), ('breach2_end', 17), ('collect', 22)]}
plan['docs'] = len(docs)
json.dump(plan, open('plan3.json', 'w'), indent=1); print(plan)
