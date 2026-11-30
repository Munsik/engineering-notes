# 순번 syslog 송신기

[수집 03, 04, 05](https://munsik.github.io/engineering-notes/ingest/)에 쓴 실험입니다. 유실과 중복을 셀 수 있도록 순번(`labels.seq`)과 시험 이름(`labels.run`)을 붙인 syslog를 TCP나 UDP로 보내고, 수신 쪽에서 순번을 뽑는 ingest pipeline을 둡니다.

## 파일

- `send.py`: 송신기. 보낸 건수와 순번 범위를 결과 파일로 남김
- `labsend-pipeline.console`: `labels.run`, `labels.seq`를 뽑는 ingest pipeline(`grok`)

## 환경

송신기는 Linux에서 UDP 송신을 확인했습니다. pipeline은 Elastic Cloud Hosted 9.5.5에서 simulate와 bulk로 확인했습니다.

## 실행

```bash
python3 send.py --proto udp --host 10.0.0.100 --port 514 --rate 5000 --seconds 600 --run run-01
```

pipeline은 Custom UDP/TCP Logs integration의 pipeline으로 지정하거나 `@custom` pipeline에서 호출합니다.
