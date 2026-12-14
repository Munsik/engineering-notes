# 02 두 번째 실험과 03 실험의 데이터와 시각이 정해진 요청을 지금 시각 기준으로 만듭니다.
# 실행: python3 gen.py  (01-data.console, 03-timed.console, plan.json을 만듭니다)
import json, random, datetime as dt
random.seed(54)
now = dt.datetime.now(dt.timezone.utc).replace(second=0, microsecond=0)
T0 = now + dt.timedelta(minutes=5)
IDX = 'notes-96-ua2-lat'
def ts(t): return t.strftime('%Y-%m-%dT%H:%M:%S.000Z')
def at(m): return T0 + dt.timedelta(minutes=m)
SVC = ['notes96-alpha', 'notes96-beta', 'notes96-gamma', 'notes96-delta', 'notes96-eps']
docs = []
t = T0 - dt.timedelta(minutes=5)
end = T0 + dt.timedelta(minutes=45)
while t < end:
    m = (t - T0).total_seconds() / 60
    for s in SVC:
        if s == 'notes96-delta' and m >= 9:
            continue  # delta stops sending at T0+9m
        lat = random.uniform(250, 550)
        if 2 <= m < 26:
            if s == 'notes96-gamma':
                lat = random.uniform(4300, 5200)   # critical
            else:
                lat = random.uniform(2400, 3400)   # high
        docs.append({'@timestamp': ts(t), 'service.name': s, 'latency_ms': round(lat)})
    t += dt.timedelta(seconds=10)
lines = [f'DELETE {IDX}\n',
         f'PUT {IDX}\n' + json.dumps({'mappings': {'properties': {'@timestamp': {'type': 'date'}, 'service.name': {'type': 'keyword'}, 'latency_ms': {'type': 'float'}}}}, indent=2) + '\n']
bulk = [f'POST {IDX}/_bulk?refresh=true']
for d in docs:
    bulk.append('{"index":{}}'); bulk.append(json.dumps(d))
lines.append('\n'.join(bulk) + '\n')
open('01-data.console', 'w').write('\n'.join(lines))

# gamma만 멈추는 maintenance window (T0+12m부터 4분)
mw = {
  "title": "notes-96 gamma maintenance",
  "enabled": True,
  "schedule": {"custom": {"start": ts(at(12)), "duration": "4m"}},
  "scope": {
    "alerting": {"enabled": True, "query": {"kql": "kibana.alert.rule.tags: \"notes-96\" and kibana.alert.instance.id: \"notes96-gamma\""}},
    "alerting_v2": {"enabled": True, "query": {"kql": "data.service.name: \"notes96-gamma\""}}
  }
}
timed = ['POST kbn:/api/maintenance_window\n' + json.dumps(mw, indent=2) + '\n']
# Classic rule snooze (T0+18m부터 4분). 실측은 일정을 미리 만들어 두었습니다.
csnz = {"schedule": {"custom": {"start": ts(at(18)), "duration": "4m"}}}
timed.append('POST kbn:/api/alerting/rule/notes-96-ua2-classic/snooze_schedule\n' + json.dumps(csnz, indent=2) + '\n')
# action policy snooze. T0+18m에 실행합니다. 보낸 순간부터 적용됩니다.
snz = {"snoozed_until": ts(at(22))}
timed.append('POST kbn:/api/alerting/v2/action_policies/notes-96-ua2-rep1/_snooze\n' + json.dumps(snz) + '\n')
open('03-timed.console', 'w').write('\n'.join(timed))

plan = {k: ts(at(v)) for k, v in [('T0', 0), ('breach_start', 2), ('ack_alpha', 5), ('deactivate_beta', 7),
        ('delta_stops', 9), ('unack_alpha', 10), ('mw_start', 12), ('ui_snooze_eps', 13), ('mw_end', 16),
        ('policy_snooze', 18), ('classic_snooze', 18), ('policy_snooze_until', 22), ('breach_end', 26), ('end', 34)]}
plan['docs'] = len(docs)
json.dump(plan, open('plan.json', 'w'), indent=1)
print(json.dumps(plan, indent=1))
