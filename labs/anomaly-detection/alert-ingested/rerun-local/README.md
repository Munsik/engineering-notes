# 로컬 9.6.0 반복 (2026-12-26)

[ml/anomaly-detection/06](../../../../src/content/docs/ml/anomaly-detection/06-operations.md)의 규칙 실행 사례를 서로 독립인 로컬 환경 두 곳에서 한 번씩 반복한 기록입니다. 실행 전 기대값과 철회 기준은 [PLAN.md](PLAN.md)에 있습니다. 원래 기록([ECH 요약](../results/ech-9.6.0.json), [timing.json](../../../replay/results/timing.json))은 바꾸지 않았습니다.

## 환경

- 회차마다 새 컨테이너와 빈 데이터. Elasticsearch·Kibana 9.6.0 이미지(로컬에 있던 이미지, `--pull never`), trial 라이선스, 보안 켬, TLS 없음, 루프백 포트만 사용.
- 컨테이너는 [../../../detection/silencing/rerun-local/lab.sh](../../../detection/silencing/rerun-local/lab.sh)로 띄웠습니다. 비밀번호와 Kibana 암호화 키는 회차마다 새로 만들어 환경 변수로만 넘겼고 파일에 남기지 않았습니다.
- run1: 2026-12-26 20:36~22:17 UTC, run2: 22:17~23:58 UTC. 두 회차는 같은 seed의 입력과 같은 조작 시각(생성기 now 기준 오프셋)을 사용했습니다.

```sh
sh ../../../detection/silencing/rerun-local/lab.sh up <name> 19200 15601   # LAB_PW, LAB_KP, LAB_EK 필요
LAB_ES=http://localhost:19200 LAB_KB=http://localhost:15601 python3 -B run.py results/runN
sh ../../../detection/silencing/rerun-local/lab.sh down <name>
python3 -B analyze.py results/run1 results/run2 > results/summary.json
```

## ECH와 다른 점

- ECH의 Kibana ML saved object 초기화는 `GET kbn:/internal/ml/saved_objects/initialize`였고 여기서도 같은 호출을 썼습니다.
- ECH에서는 spike 입력 시각이 기록되지 않았습니다. 여기서는 +45:00에 넣었습니다(PLAN.md).
- 시각 기준이 달라 버킷 경계와 점수가 ECH와 같지 않습니다. 점수는 편차로만 적습니다.

## 결과 (A. ECH 실습 반복)

| 기대값 | run1 | run2 | ECH |
| --- | --- | --- | --- |
| 1. 초기화 전 `No known job with id` 실패, 초기화 뒤 다음 실행 성공 | 실패 9회 → +21.72m 성공 | 실패 9회 → +21.73m 성공 | 11:16~11:23:43 실패 → 11:24:44 성공 |
| 2. 첫 성공 실행이 lookback으로 과거 버킷 경보를 열고 다음 실행에서 `recovered`, 다시 열리지 않음 | rule1·rule2 모두 그대로 | 같음 | 같음 |
| 3. spike2 확정 결과 기록 뒤 첫 실행에서 경보, 다음 실행에서 `recovered` | rule1 13.8초, rule2 34.8초 뒤 | rule1 14.2초, rule2 40.4초 뒤 | rule1 13초, rule2 45초 뒤 |
| 4. 재정규화로 확정 결과의 점수가 바뀌어도 `event.ingested`는 그대로 | 점수가 바뀐 확정 버킷 8개 모두 그대로 | 9개 모두 그대로 | 08:00 버킷 그대로 |
| 5. rule3(1분, delay 2)과 rule4(5분, delay 2)의 반응 | rule3 경보 없음, rule4 +87.74m 경보 | 같음 | rule3 12:10:55 경보(spike3에는 없음), rule4 12:30:44 경보 |

관찰과 편차:

- **임시 결과.** spike2 버킷은 확정 전 약 4분 동안 임시 결과(`is_interim: true`)로 1분마다 다시 기록됐고, 그때마다 `event.ingested`가 바뀌었습니다. 임시 점수가 55.9로 기준 50을 넘었지만 `includeInterim: false`인 rule1과 rule2는 그동안 4번 실행하고 경보를 열지 않았습니다. 확정 결과(run1 56.2, run2 55.9)가 기록된 뒤 첫 실행에서 열었습니다. 처음 작성한 분석기는 임시 결과까지 포함해 기대값 4를 거짓으로 판정했습니다. 이 기대값은 확정 결과에 대한 것이므로 분석기가 확정 결과만으로 판정하고 임시 결과의 재기록은 따로 세도록 고쳤습니다(`4_interim_buckets_with_ingested_rewrites`: run1 10, run2 11).
- **rule3의 이른 경보.** ECH에서는 rule3을 만든 뒤 첫 두 실행 사이(12:10:30)에 12:05 버킷(35.7점)이 기록됐고 두 번째 실행에서 경보가 열렸습니다. 로컬 두 회차에서는 rule3을 만든 뒤 첫 두 실행 사이에 25점 이상의 확정 결과가 새로 기록되지 않았고 경보도 없었습니다. 입력 시각이 ECH와 달라 생긴 차이로 보고, 이 경보는 재현되지 않은 단일 관측으로 둡니다.
- **rule4의 회복.** 두 회차 모두 spike3의 두 결과가 기록된 뒤의 실행(+87.74m)에서 경보를 열었습니다. 다음 실행(+92.75m)에서 run1은 `recovered`, run2는 계속 `active`였습니다. run2에서는 그 사이 +89.50m에 35.7점 확정 결과가 하나 더 기록됐고, run1에서는 25점 이상 결과가 없었습니다.

## 결과 (B. replay 반복)

| 항목 | run1 | run2 | timing.json |
| --- | --- | --- | --- |
| 급증 구간 세 버킷이 25 이상 | 54.0, 33.8, 33.8 (두 job) | 같음 | 53.99 최고 |
| delay 1 규칙의 첫 새 경보(첫 `event.ingested` 기준) | `timed-1` 42초, `timed-2` 45초 | 41초, 45초 | 41.23초, 47.26초 |
| delay 2 규칙의 새 경보 | 없음 | 없음 | 없음 |

이벤트 로그 시각은 초 단위로 비교했습니다.

## 파일

- `run.py`: 드라이버. `results/runN/`에 `a-plan`, `a-event-log`(규칙 실행 기록), `a-bucket-snapshots`(1분마다 버킷 결과), `a-rule4`, `b-buckets`, `b-event-log`, `b-spike`, `requests`(요청 시각·메서드·경로·본문과 응답), `environment`를 남깁니다.
- `analyze.py`: PLAN.md 기대값별 판정. `results/summary.json`
