# 로컬 9.6.0 반복 (2026-12-27)

[detection/02](../../../../src/content/docs/detection/02-universal-alerting.md)의 첫 실험(ECH 9.6.0 한 번, [요약](../results/ech-9.6.0.json)만 남음)을 서로 독립인 로컬 환경 두 곳에서 한 번씩 반복하고, 설정을 하나씩 바꾼 비교와 정책 범위 실측을 더한 기록입니다. 실행 전 기대값과 철회 기준은 [PLAN.md](PLAN.md)에 있습니다. 원래 결과 파일은 바꾸지 않았습니다.

## 환경

- 회차마다 새 컨테이너와 빈 데이터. Elasticsearch·Kibana 9.6.0(로컬에 있던 이미지, `--pull never`), trial, 보안 켬, TLS 없음, 루프백만. [../../silencing/rerun-local/lab.sh](../../silencing/rerun-local/lab.sh)로 띄웠고 비밀번호와 암호화 키는 회차마다 새로 만들어 환경 변수로만 넘겼습니다.
- run1: 실험 A T0 2026-12-27T02:52Z, B T0 03:24Z. run2: A 04:02Z, B 04:34Z. 외부 발송은 없고 정책 목적지는 받은 payload를 index에 쓰는 Workflow입니다.

```sh
sh ../../silencing/rerun-local/lab.sh up <name> 19200 15601   # LAB_PW, LAB_KP, LAB_EK 필요
LAB_ES=http://localhost:19200 LAB_KB=http://localhost:15601 python3 -B run.py results/runN
sh ../../silencing/rerun-local/lab.sh down <name>
python3 -B analyze.py results/run1 results/run2 > results/summary.json
```

## 결과

PLAN.md의 기대값별 판정은 [summary.json](results/summary.json)의 `checks`에 있습니다. 두 회차에서 아래 두 항목을 빼고 모두 맞았습니다.

- B6(U-SIG)은 실행하지 못했습니다. 9.6.0은 `kind: signal`에 `state_transition`, `metadata.routing_tags`, `recovery`, `no_data`를 넣으면 400으로 거부합니다(응답 원문은 `results/runN/requests.json`). 드라이버의 재시도가 이 메시지 형식을 해석하지 못해 룰이 만들어지지 않았습니다. signal 룰의 동작은 실험 A의 `notes-96-ua-signal`(console 그대로)로만 확인했습니다.
- run2의 A8: `unmatched`가 ignore 룰 23건 외에 keep 룰에서 2건 나왔습니다. keep 룰의 첫 평가(+5:03)가 정책 생성(+5:07)보다 먼저였습니다. run1에서는 정책 생성 뒤에 첫 평가가 돌았습니다.

### A. ECH 첫 실험 반복

- 상태: keep `checkout` pending(+5) → active(+6) → recovering(+17) → inactive(+18), severity high → critical → high, episode 하나. ignore는 +5 active, +17 inactive. Classic(delay 2)은 두 번째 실행(+6)에서 시작해 `checkout` +17, `inventory` +14에 recovered.
- `inventory`: ignore +14 inactive(`status: recovered`), keep +14 `status: no_data` 한 건 뒤 +30 수집 때까지 이벤트 없이 active.
- 알림: Workflow를 +8에 만들기 전 keep의 통지는 `dispatch_failed`(`workflow_not_found`)였습니다. 같은 시도가 `.alert-actions`에는 `fire`와 `notified`로 남았습니다(run1 pending·active 4건, run2 active 2건). Workflow가 생긴 뒤 active 재발송은 없었고 수신 index에는 `checkout`의 recovering과 inactive 두 건만 들어왔습니다. severity 변화로 인한 수신은 없었습니다.
- signal 룰: `type: signal` 이벤트 `checkout` 12건, `inventory` 9건(두 회차 같음, ECH 요약과 같은 수). `.alert-actions` 기록 없음.
- event log(`alerting_v2`): `throttled` 10건(두 회차), `unmatched` 13건(run1)·14건(run2). 같은 기간 `.alert-actions`의 `unmatched`는 ignore 룰에서 23건(그룹 둘 × 평가)이었습니다. event log의 `unmatched`는 경보가 아니라 실행 단위로 보입니다.

### B. 한 변수씩 바꾼 비교 (U0: pending 0, recovering 0, `no_data: ignore`)

| 룰 | 결과(두 회차 같음) |
| --- | --- |
| U-P1 pending 1 | U0보다 한 평가 늦게 active, 그 사이 pending. 닫힌 평가는 U0와 같음 |
| U-R1 recovering 1 | U0가 inactive인 평가에서 recovering, 다음 평가 inactive |
| U-KL `keep_last` | `inventory` no_data 한 건 뒤 active 유지 |
| U-RS `resolve` | `inventory` no_data와 inactive가 같은 평가 |
| U-RS-R1 `resolve` + recovering 1 | `inventory`는 no_data 평가에서 바로 inactive. `checkout`은 recovering을 거쳐 닫힘 |
| U-NT routing tag 없음 | 평가마다 `unmatched`(23건), fire 없음. 다른 룰에는 `unmatched` 없음 |
| U-WF와 P-early / P-late | P-early는 active·inactive를 모두 받음. Workflow를 3분 늦게 만든 P-late는 첫 active가 `workflow_not_found`였고 이후 inactive만 받음 |
| C1 / C2 Classic delay 1 / 2 | C1 첫 위반 실행(+5:24), C2 두 번째 실행(+6:27)에서 시작 |

P-b는 U0의 그룹별 상태 변화마다 한 건(active 2, inactive 2)을 받았고 severity 변화로 더 받지 않았습니다.

### C. 정책 범위와 묶음 설정

R-route(routing tag `notes-96-route`)와 R-label(일반 태그에만 `notes-96-route`)의 경보를 `every_time` 정책 다섯 개로 받았습니다. 평가 다섯 번 동안 두 회차 모두 같았습니다.

| 정책 matcher | R-route | R-label |
| --- | --- | --- |
| tags [`notes-96-route`] | 5 | 0 |
| tags [`notes-96-route`, `ops`] | 5 | 0 |
| 위 + `data.severity: "critical"` | 0 | 0 |
| 위 + `data.severity: "high"` | 5 | 0 |
| matcher 생략 | 5 | 5 |

- 빈 matcher(`{}`): 400, "matcher must set at least one of `tags`, `expression`; omit `matcher` for a catch-all policy."
- `per_alert` + `time_interval 3m`: 400, "Strategy "time_interval" is not valid for grouping mode "per_alert"". `per_field`(`data.service.name`)만 바꾸면 201.

## 재분석과 계산 스크립트 (사전 등록 아님)

- [reanalyze_exp1.py](reanalyze_exp1.py): 본문 두 번째 실험과 같은 입력·설정으로 137회차에 돌린 [silencing rerun-local](../../silencing/rerun-local)의 `exp1-*`를 다시 집계합니다. 계획 초안을 쓸 때 일부 집계를 먼저 봤으므로 사전 등록으로 보지 않습니다. 결과 [exp1-reanalysis.json](results/exp1-reanalysis.json)(두 번 실행해 같은 출력).
  - `resolve`: `delta` 수집이 끊긴 뒤 2분 29초~2분 49초에 `no_data`와 inactive, `rep1`·`pst3` 모두 inactive 수신.
  - `pst3`(3분 반복): `beta` active 수신 간격 237~244초, 한 번 180초.
  - `rep1`: run1 87건이 서비스-분 60개, run2 90건이 90개. 같은 경보·상태·이벤트 시각의 이중 수신 0건. 정시 근처(:58, :01)의 두 호출이 같은 분에 들어간 경우입니다.
  - `int3`(Group, 3분): 회복은 payload 하나에 네 서비스의 inactive가 함께 들어왔습니다. `fire` 15 · `notified` 12의 차이 3과 맞습니다.
  - `crit`: `gamma`가 열릴 때 한 번, 회복은 없음. throttled `suppress` 20·21건.
  - 감시 룰 두 개는 라우팅 태그가 없어 `.alert-actions`에 `unmatched`로만 남았습니다.
- [copy_check.py](copy_check.py): 본문 "수신 기록이 12건이면…" 문단의 계산을 `labs/controlled/results/events.json`(sha256 484e87b3…)으로 재현합니다. 두 번 실행해 같은 출력([copy-check-1.json](results/copy-check-1.json), [copy-check-2.json](results/copy-check-2.json)).

## 파일

- `run.py`: 드라이버. `results/runN/`에 `a-*`, `b-*`(+22·+30분 수집: rule events, `.alert-actions`, 수신 index, event log v2·classic, Classic 경보, 룰·정책), `b-signal-create`, `c-*`, `requests`(요청·응답, bulk 본문 제외), `environment`.
- `analyze.py`: PLAN.md 기대값별 판정.
