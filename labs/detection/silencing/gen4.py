# 03의 네 번째 실험: maintenance window 안에서 열리고 닫힌 alert의 회복 알림을 group_hash scope로 멈출 수 있는지.
# python3 gen4.py [T0까지 분, 기본 4] -> 12-recovery-scope.console, plan4.json
import json, random, hashlib, datetime as dt, sys
random.seed(57)
now = dt.datetime.now(dt.timezone.utc).replace(second=0, microsecond=0)
T0 = now + dt.timedelta(minutes=int(sys.argv[1]) if len(sys.argv) > 1 else 4)
IDX = 'notes-96-ua4-lat'
SVC = ['notes96-mw1', 'notes96-mw2', 'notes96-out']
def ts(t): return t.strftime('%Y-%m-%dT%H:%M:%S.000Z')
def at(m): return T0 + dt.timedelta(minutes=m)
# group_hash는 sha256("<grouping 필드>|<값>")입니다(Kibana alerting_v2 build_alert_events.ts). rule id는 들어가지 않습니다.
def group_hash(v): return hashlib.sha256(f'service.name|{v}'.encode()).hexdigest()
docs = []
t = T0 - dt.timedelta(minutes=3)
while t < T0 + dt.timedelta(minutes=24):
    m = (t - T0).total_seconds() / 60
    for s in SVC:
        lat = random.uniform(250, 550)
        if 4 <= m < 7: lat = random.uniform(2400, 3400)
        docs.append({'@timestamp': ts(t), 'service.name': s, 'latency_ms': round(lat)})
    t += dt.timedelta(seconds=10)
b = [f'POST {IDX}/_bulk?refresh=true']
for d in docs: b.append('{"index":{}}'); b.append(json.dumps(d))
data = f'PUT {IDX}\n' + json.dumps({'mappings': {'properties': {'@timestamp': {'type': 'date'}, 'service.name': {'type': 'keyword'}, 'latency_ms': {'type': 'float'}}}}) + '\n\n' + '\n'.join(b) + '\n'
wf = {"id": "workflow-notes96-ua4-notify", "yaml": "name: notes-96 ua4 notify\ndescription: notes-96 lab. Records each action policy invocation.\nenabled: true\ntags: [notes-96]\ntriggers:\n  - type: manual\nsteps:\n  - name: record\n    type: elasticsearch.index\n    with:\n      index: notes-96-ua4-notify\n      document:\n        executed_at: '{{ execution.startedAt }}'\n        policy_id: '{{ inputs.payload.policyId }}'\n        group_key: '{{ inputs.payload.groupKey }}'\n        payload_json: '{{ inputs.payload | json }}'\n"}
rule = {"kind": "alert", "metadata": {"name": "notes-96 ua4 latency", "tags": ["notes-96"], "routing_tags": ["notes-96-ua4"]},
        "time_field": "@timestamp", "schedule": {"every": "1m", "lookback": "2m"},
        "query": {"base": f"FROM {IDX} | STATS p95_latency_ms = PERCENTILE(latency_ms, 95) BY service.name", "breach": {"segment": "WHERE p95_latency_ms > 2000"}},
        "grouping": {"fields": ["service.name"]}, "state_transition": {"pending": {"count": 0}, "recovering": {"count": 0}},
        "recovery": {"strategy": "no_breach"}, "no_data": {"strategy": "resolve"}}
pol = {"name": "notes-96 ua4 every time", "description": "notes-96 lab. Sends on every dispatcher cycle.",
       "destinations": [{"type": "workflow", "id": "workflow-notes96-ua4-notify"}], "matcher": {"tags": ["notes-96-ua4"]},
       "grouping": {"mode": "per_alert"}, "throttle": {"strategy": "every_time"}}
h1, h2 = group_hash('notes96-mw1'), group_hash('notes96-mw2')
mw = {"title": "notes-96 ua4 recovery scope", "enabled": True,
      "schedule": {"custom": {"start": ts(at(2)), "duration": "14m"}},
      "scope": {
        "alerting": {"enabled": True, "query": {"kql": "kibana.alert.rule.tags: \"notes-96\" and (kibana.alert.instance.id: \"notes96-mw1\" or kibana.alert.instance.id: \"notes96-mw2\")"}},
        "alerting_v2": {"enabled": True, "query": {"kql": f"data.service.name: \"notes96-mw1\" or data.service.name: \"notes96-mw2\" or group_hash: \"{h2}\""}}}}
setup = (data + '\nPOST kbn:/api/workflows/workflow\n' + json.dumps(wf, indent=2) + '\n\n'
         'PUT kbn:/api/alerting/v2/rules/notes-96-ua4-main\n' + json.dumps(rule, indent=2) + '\n\n'
         'PUT kbn:/api/alerting/v2/action_policies/notes-96-ua4-rep1\n' + json.dumps(pol, indent=2) + '\n\n'
         'POST kbn:/api/maintenance_window\n' + json.dumps(mw, indent=2) + '\n')
open('12-recovery-scope.console', 'w').write(setup)
plan = {k: ts(at(v)) for k, v in [('T0', 0), ('mw_start', 2), ('breach', 4), ('breach_end', 7), ('mw_end', 16), ('collect', 20)]}
plan.update(docs=len(docs), group_hash_mw1=h1, group_hash_mw2=h2)
json.dump(plan, open('plan4.json', 'w'), indent=1); print(plan)
