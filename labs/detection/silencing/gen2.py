# 03의 두 번째 실험: maintenance window 안에서 열리고 닫히는 alert(zeta), 안에서 열려 밖에서 닫히는 alert(theta)
# 실행: python3 gen2.py  (05-data2.console, 06-mw2.console, plan2.json을 만듭니다)
# notes-96-ua2-lat index와 02-setup.console의 rule, policy가 있어야 합니다.
import json, random, datetime as dt
random.seed(542)
now = dt.datetime.now(dt.timezone.utc).replace(second=0, microsecond=0)
T1 = now + dt.timedelta(minutes=4)
IDX = 'notes-96-ua2-lat'
def ts(t): return t.strftime('%Y-%m-%dT%H:%M:%S.000Z')
def at(m): return T1 + dt.timedelta(minutes=m)
docs = []
t = T1 - dt.timedelta(minutes=4)
end = T1 + dt.timedelta(minutes=22)
while t < end:
    m = (t - T1).total_seconds() / 60
    for s in ['notes96-zeta', 'notes96-theta']:
        lat = random.uniform(250, 550)
        if s == 'notes96-zeta' and 3 <= m < 5:
            lat = random.uniform(2400, 3400)
        if s == 'notes96-theta' and 4 <= m < 11:
            lat = random.uniform(2400, 3400)
        docs.append({'@timestamp': ts(t), 'service.name': s, 'latency_ms': round(lat)})
    t += dt.timedelta(seconds=10)
bulk = [f'POST {IDX}/_bulk?refresh=true']
for d in docs:
    bulk.append('{"index":{}}'); bulk.append(json.dumps(d))
open('05-data2.console', 'w').write('\n'.join(bulk) + '\n')
mw = {
  "title": "notes-96 zeta theta maintenance",
  "enabled": True,
  "schedule": {"custom": {"start": ts(at(2)), "duration": "8m"}},
  "scope": {
    "alerting": {"enabled": True, "query": {"kql": "kibana.alert.rule.tags: \"notes-96\" and kibana.alert.instance.id: (\"notes96-zeta\" or \"notes96-theta\")"}},
    "alerting_v2": {"enabled": True, "query": {"kql": "data.service.name: (\"notes96-zeta\" or \"notes96-theta\")"}}
  }
}
open('06-mw2.console', 'w').write('POST kbn:/api/maintenance_window\n' + json.dumps(mw, indent=2) + '\n')
plan = {k: ts(at(v)) for k, v in [('T1', 0), ('mw_start', 2), ('zeta_breach', 3), ('zeta_breach_end', 5),
        ('theta_breach', 4), ('mw_end', 10), ('theta_breach_end', 11), ('data_end', 22)]}
plan['docs'] = len(docs)
json.dump(plan, open('plan2.json', 'w'), indent=1)
print(json.dumps(plan, indent=1))
