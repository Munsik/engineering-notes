# 06의 실측: anomaly detection alert rule이 event.ingested로 새 결과만 평가하는지.
# python3 gen_ad.py -> 01-data.console, 02-job.console, 04-spikes.console, plan.json (지금 시각 기준)
import json, random, datetime as dt
random.seed(55)
now = dt.datetime.now(dt.timezone.utc).replace(second=0, microsecond=0)
IDX = 'notes-96-ad-src'
def ts(t): return t.strftime('%Y-%m-%dT%H:%M:%S.000Z')
start = now - dt.timedelta(hours=24)
end = now + dt.timedelta(minutes=120)
old_spike = (now - dt.timedelta(hours=3)).replace(minute=0)            # 과거 이상치 15분
new_spike = now + dt.timedelta(minutes=40)
new_spike = new_spike.replace(minute=(new_spike.minute // 5) * 5)       # 미래 이상치 10분(5분 bucket 2개)
docs = []
t = start
while t < end:
    lat = random.gauss(300, 30)
    if old_spike <= t < old_spike + dt.timedelta(minutes=15): lat = random.gauss(3000, 100)
    if new_spike <= t < new_spike + dt.timedelta(minutes=10): lat = random.gauss(3000, 100)
    for s in ['notes96-api']:
        docs.append({'@timestamp': ts(t), 'service.name': s, 'latency_ms': round(lat)})
    t += dt.timedelta(minutes=2)
out = [f'PUT {IDX}\n' + json.dumps({'mappings': {'properties': {'@timestamp': {'type': 'date'}, 'service.name': {'type': 'keyword'}, 'latency_ms': {'type': 'float'}}}}) + '\n']
for i in range(0, len(docs), 1000):
    b = [f'POST {IDX}/_bulk?refresh=true']
    for d in docs[i:i+1000]:
        b.append('{"index":{}}'); b.append(json.dumps(d))
    out.append('\n'.join(b) + '\n')
open('01-data.console', 'w').write('\n'.join(out))
job = {"description": "notes-96 lab. event.ingested evaluation test.", "groups": ["notes-96"],
       "analysis_config": {"bucket_span": "5m", "detectors": [{"function": "high_mean", "field_name": "latency_ms"}]},
       "data_description": {"time_field": "@timestamp"}, "analysis_limits": {"model_memory_limit": "16mb"},
       "datafeed_config": {"datafeed_id": "datafeed-notes-96-ad-ingested", "indices": [IDX], "query_delay": "30s", "frequency": "1m",
                           "query": {"match_all": {}}}}
a2 = ('PUT _ml/anomaly_detectors/notes-96-ad-ingested\n' + json.dumps(job, indent=2) + '\n\n'
      'POST _ml/anomaly_detectors/notes-96-ad-ingested/_open\n\n'
      'POST _ml/datafeeds/datafeed-notes-96-ad-ingested/_start\n{"start": "' + ts(start) + '"}\n')
open('02-job.console', 'w').write(a2)

# 40분 뒤 이상치(3000 ms)는 실측에서 score 19.8로 severity 50에 못 미쳤습니다. 그래서 두 번 더 넣었습니다.
# spike2: 57분 뒤부터 10분 60000 ms(bucket 2개). spike3: 77분 뒤부터 20분 600000 ms(bucket 4개, alert delay 비교용).
spike2 = (now + dt.timedelta(minutes=57)); spike2 = spike2.replace(minute=(spike2.minute // 5) * 5)
spike3 = (now + dt.timedelta(minutes=77)); spike3 = spike3.replace(minute=(spike3.minute // 5) * 5)
sp = [f'POST {IDX}/_bulk?refresh=true']
for base, n, v in [(spike2, 5, 60000), (spike3, 10, 600000)]:
    for i in range(n):
        sp.append('{"index":{}}'); sp.append(json.dumps({'@timestamp': ts(base + dt.timedelta(minutes=2 * i)), 'service.name': 'notes96-api', 'latency_ms': v}))
open('04-spikes.console', 'w').write('\n'.join(sp) + '\n')
plan = {'now': ts(now), 'old_spike': ts(old_spike), 'new_spike': ts(new_spike), 'end': ts(end), 'spike2': ts(spike2), 'spike3': ts(spike3), 'docs': len(docs)}
json.dump(plan, open('plan.json', 'w'), indent=1); print(plan)
