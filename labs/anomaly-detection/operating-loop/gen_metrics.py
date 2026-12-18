"""10편(운영 루프)과 11편(job이 많을 때)이 같이 쓰는 synthetic metric 데이터.

host 50대(h01~h50)가 5분마다 지연, 요청 수, 에러 수를 남긴다. 14일치이고 마지막 시각은 실행 시점이다.
- h07: 마지막 3일 동안 매일 02:00~02:30(KST)에 지연이 4배가 된다. 계획된 야간 배치라고 가정한다.
- h12: 실행 시점 기준 6시간 전부터 1시간 동안 지연이 3.5배, 에러가 +20 된다. 진짜 장애라고 가정한다.
- 나머지는 하루 주기와 정규분포 잡음만 있다.

난수는 고정 seed라서 같은 시각에 돌리면 같은 값이 나온다. 본문 수치는 ECH 9.5.5에서
같은 로직을 Kibana console proxy로 실행해 얻었다.

사용법:
    ES=https://... ES_API_KEY=... python3 gen_metrics.py
"""
import json, math, os, time
import requests

ES = os.environ.get("ES", "http://localhost:9200")
H = {"Content-Type": "application/x-ndjson"}
if os.environ.get("ES_API_KEY"):
    H["Authorization"] = "ApiKey " + os.environ["ES_API_KEY"]
INDEX = "lab-loop-metrics"
STEP = 5 * 60 * 1000

seed = 42


def rnd():
    global seed
    seed = (seed * 1664525 + 1013904223) % 4294967296
    return seed / 4294967296


def gauss():
    u = v = 0.0
    while u == 0:
        u = rnd()
    while v == 0:
        v = rnd()
    return math.sqrt(-2 * math.log(u)) * math.cos(2 * math.pi * v)


def samples(start, now):
    global seed
    seed = 42
    hosts = [f"h{i + 1:02d}" for i in range(50)]
    t = start
    while t < now:
        utc_hour = (t // 3600000) % 24
        minute = (t // 60000) % 60
        hour_kst = (utc_hour + 9) % 24
        daily = 1 + 0.5 * math.sin((hour_kst - 8) / 24 * 2 * math.pi)
        for i, h in enumerate(hosts):
            lat = (40 + i) * (0.8 + 0.3 * daily) + gauss() * 3
            req = max(0, round(200 * daily + gauss() * 15))
            err = max(0, round(gauss() * 1 + 1))
            if h == "h07" and t > now - 3 * 86400000 and hour_kst == 2 and minute < 30:
                lat *= 4
            if h == "h12" and now - 6 * 3600000 < t < now - 5 * 3600000:
                lat *= 3.5
                err += 20
            yield {"@timestamp": t, "host.name": h, "service.name": f"svc-{i % 5}",
                   "latency_ms": round(lat * 10) / 10, "requests": req, "errors": err}
        t += STEP


def main():
    now = int(time.time() * 1000) // STEP * STEP
    start = now - 14 * 24 * 3600 * 1000
    requests.delete(f"{ES}/{INDEX}", headers=H)
    requests.put(f"{ES}/{INDEX}", headers={**H, "Content-Type": "application/json"}, data=json.dumps({
        "settings": {"number_of_shards": 1, "number_of_replicas": 0},
        "mappings": {"properties": {
            "@timestamp": {"type": "date"}, "host.name": {"type": "keyword"}, "service.name": {"type": "keyword"},
            "latency_ms": {"type": "double"}, "requests": {"type": "long"}, "errors": {"type": "long"}}}})).raise_for_status()
    lines, total = [], 0
    for sample in samples(start, now):
        lines.append('{"index":{}}')
        lines.append(json.dumps(sample))
        total += 1
        if len(lines) >= 10000:
            r = requests.post(f"{ES}/{INDEX}/_bulk", headers=H, data="\n".join(lines) + "\n")
            r.raise_for_status()
            lines = []
    if lines:
        requests.post(f"{ES}/{INDEX}/_bulk", headers=H, data="\n".join(lines) + "\n").raise_for_status()
    requests.post(f"{ES}/{INDEX}/_refresh", headers=H)
    print(json.dumps({"docs": total, "start": start, "end": now}))


if __name__ == "__main__":
    main()
