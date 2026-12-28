# 로컬 9.6.0 반복 (2026-12-27)

[ml/anomaly-detection/10](../../../../src/content/docs/ml/anomaly-detection/10-operating-loop.md)의 운영 루프 실습과 판정 집계를 서로 독립인 로컬 환경 두 곳에서 한 번씩 반복한 기록입니다. 실행 전 기대값과 철회 기준은 [PLAN.md](PLAN.md)에 있습니다. 원래 실습은 Elastic Cloud Hosted 9.5.5였고 9.5.5 Elasticsearch 이미지가 없어 **다른 버전(9.6.0)의 반복**입니다. 원래 기록([ech-9.5.5.json](../results/ech-9.5.5.json), [verdict1.json](../../../replay/results/verdict1.json)·[verdict2.json](../../../replay/results/verdict2.json))은 바꾸지 않았습니다.

## 환경

- 회차마다 새 컨테이너와 빈 데이터. Elasticsearch·Kibana 9.6.0(로컬에 있던 이미지, `--pull never`), trial, 보안 켬, TLS 없음, 루프백만. [../../../detection/silencing/rerun-local/lab.sh](../../../detection/silencing/rerun-local/lab.sh)로 띄웠고 비밀번호와 암호화 키는 회차마다 새로 만들어 환경 변수로만 넘겼습니다.
- run1 2026-12-27 02:38~02:44 UTC, run2 02:44~02:50 UTC(컨테이너 기동 제외).
- 입력: `../gen_metrics.py`의 `samples()`를 `now = 2026-12-27T01:10:00Z`로 고정해 두 회차가 같습니다(201,600건). ECH는 `now = 2026-11-30T06:10:00Z`였습니다. 15분 위상은 같고 하루 중 시각이 달라(KST 10:10 대 15:10) 점수와 h12 장애 시각이 ECH와 다릅니다.

```sh
sh ../../../detection/silencing/rerun-local/lab.sh up <name> 19200 15601   # LAB_PW, LAB_KP, LAB_EK 필요
LAB_ES=http://localhost:19200 LAB_KB=http://localhost:15601 python3 -B run.py results/runN
sh ../../../detection/silencing/rerun-local/lab.sh down <name>
python3 -B analyze.py results/run1 results/run2 > results/summary.json
```

## 결과

두 회차의 결과가 모든 항목에서 같았습니다([summary.json](results/summary.json)).

### A. 변경 반영 시점 (job 네 개)

| h07 (KST) | J0 대조(예외 없음) | J1 처음부터 rule | J2 나중에 scope + `actual > 0` | J3 나중에 scope만 |
| --- | --- | --- | --- | --- |
| 12-25 02:00, 02:15 (변경 전) | 99.9, 99.0 | 같음 | 같음 | 같음 |
| 12-26 02:00, 02:15 (변경 전) | 51.2, 41.8 | 같음 | 같음 | 같음 |
| 12-27 02:00, 02:15 (변경 후) | 30.7, 26.0 | 없음 | 없음 | 없음 |

- 기대값 1~5가 두 회차 모두 맞았습니다. 예외가 없는 J0에는 셋째 밤 record가 남았으므로 J1~J3에서 record가 사라진 것은 학습만으로는 설명되지 않습니다. J0의 점수는 밤마다 낮아졌습니다.
- J2와 J3(`actual > 0` 조건만 다름), J1과 J3(rule을 넣은 시점만 다름)은 결과가 같았습니다.
- 변경 메시지: filter를 이미 쓰던 J1에 `Filter [lab-loop-planned-hosts] has been modified; added items: ['h07'], removed items: ['h99']`, `_update`한 J2·J3에 `Job updated: [detectors]`. 변경 직후 시각 범위로 조회한 `a-notifications-after-change.json`은 비었습니다(조회 조건 문제로 보고 전체 덤프 `a-notifications.json`으로 판정했습니다).
- h12 장애 구간 record(50 이상 네 개: 99.3, 95.7, 89.0, 76.4)는 네 job에서 같았습니다. ECH의 2일차 점수(71, 51)와 h12 구간 수(여섯)는 재현되지 않았고 편차로 적습니다.

### B. triage

첫 행은 h12, criticality high, 최고 점수 99.27이었고 다른 행은 없었습니다. 기대값의 "buckets 5 이상"은 맞지 않았습니다(4). 이 입력에서는 24시간 안에 50 이상인 h12 record가 넷이었습니다.

### C. 경보 규칙과 ILM

- 재구성한 규칙(severity 75, record, lookback 12h, topNBuckets 48)은 h12 경보를 열고 다음 실행에서 recovered가 됐습니다. 경보 문서의 `kibana.alert.anomaly_score`는 값이 하나(99.27)였고 75 이상인 h12 record는 넷이었습니다. `kibana.alert.top_records`에는 그 한 건의 구간 시각이 있었습니다.
- topNBuckets만 비운 규칙은 네 번 모두 성공했고 경보가 없었습니다(사전 기대값 없음, 관찰).
- `.alerts-ilm-policy`: hot 단계 롤오버 30일 또는 primary 50gb, delete 단계 없음.

### D. 판정 집계

| 비교 | `mix` (alerts, decided, tp, 중앙값, 완료율, 정탐 비율, 미완료율) | `pending` |
| --- | --- | --- |
| V0 원 입력 | 5, 3, 2, 2.0, 60.0, 66.7, 40.0 | 2, 0, 0, null, 0.0, null, 100.0 |
| V1 unknown 판정 삭제 | V0과 같음 | V0과 같음 |
| V2 누락에 unknown 추가 | V0과 같음 | V0과 같음 |
| V3 정탐 하나를 planned로 | 5, 3, 1, 2.0, 60.0, 33.3, 40.0 | V0과 같음 |
| V4 `pending`에 정탐 하나 추가 | V0과 같음 | 3, 1, 1, 1.0, 33.3, 100.0, 66.7 |

조인 전후 행 수는 모든 비교에서 같았습니다.

## 파일

- `run.py`: 드라이버. `results/runN/`에 `a-*`(입력 범위, job 정의, data counts, h07·h12 record, notifications), `b-triage`, `c-*`(규칙, 경보 문서, event log, ILM), `d-verdicts`, `requests`(요청과 응답, bulk 본문 제외), `environment`를 남깁니다.
- `analyze.py`: PLAN.md 기대값별 판정. `results/summary.json`
