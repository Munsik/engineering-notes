# 5-3 실험 데이터(01-data.console)를 지금 시각 기준으로 만듭니다. 실행: python3 gen.py 01-data.console
import json, random, sys, datetime as dt
random.seed(53)
now = dt.datetime.now(dt.timezone.utc).replace(second=0, microsecond=0)
T0 = now + dt.timedelta(minutes=2)
IDX = 'notes-96-ua-lat'
def ts(t): return t.strftime('%Y-%m-%dT%H:%M:%S.000Z')
docs = []
t = T0 - dt.timedelta(minutes=5)
end = T0 + dt.timedelta(minutes=40)
while t < end:
    m = (t - T0).total_seconds() / 60
    for svc in ('checkout', 'inventory', 'payment'):
        if svc == 'inventory' and m >= 12:
            continue  # inventory stops sending at T0+12m
        lat = random.uniform(250, 550)
        if svc == 'checkout' and 3 <= m < 15:
            lat = random.uniform(4200, 5200) if 7 <= m < 11 else random.uniform(2400, 3400)
        if svc == 'inventory' and 3 <= m < 12:
            lat = random.uniform(2400, 3400)
        docs.append({'@timestamp': ts(t), 'service.name': svc, 'latency_ms': round(lat)})
    t += dt.timedelta(seconds=10)
lines = []
lines.append(f'DELETE {IDX}\n')
lines.append(f'PUT {IDX}\n' + json.dumps({'mappings': {'properties': {'@timestamp': {'type': 'date'}, 'service.name': {'type': 'keyword'}, 'latency_ms': {'type': 'float'}}}}, indent=2) + '\n')
bulk = [f'POST {IDX}/_bulk?refresh=true']
for d in docs:
    bulk.append('{"index":{}}'); bulk.append(json.dumps(d))
lines.append('\n'.join(bulk) + '\n')
open(sys.argv[1], 'w').write('\n'.join(lines))
print('T0', ts(T0), 'docs', len(docs))
