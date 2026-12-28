# 2026-12-26~27 · 로컬 Elasticsearch·Kibana 9.6.0 반복

[detection/03](../../../../src/content/docs/detection/03-silencing.md)의 ECH 9.6.0 실험 1~4(2026-12-14, 한 번씩, [요약](../results/ech-9.6.0.json)만 보존)를 서로 독립인 로컬 환경 두 곳에서 한 번씩 반복했습니다. 실행 전에 [PLAN.md](PLAN.md)에 기대값 1~9와 철회 기준을 적었습니다. 본문 "scope를 생략했을 때의 알림 범위"의 비교는 설정 하나만 바꾸도록 다시 설계해 같은 실행 끝에 붙였습니다.

## 환경

| 항목 | 값 |
| --- | --- |
| 이미지 | `elasticsearch:9.6.0`, `kibana:9.6.0` (이미 내려받은 이미지, `--pull never`) |
| 구성 | 단일 노드, 보안 켬, HTTP TLS 끔, trial 라이선스, heap 1g, loopback(127.0.0.1)만 노출 |
| 회차 | run1 2026-12-26 15:46~18:09 UTC, run2 18:10~20:34 UTC. 회차마다 새 컨테이너·빈 데이터·새 비밀번호와 암호화 키 |
| 실행 | `run.py`(Python 3, requests). 비밀번호는 환경 변수로만 넘기고 파일에 쓰지 않았습니다 |
| 외부 발송 | 없음. 정책 대상은 workflow가 쓰는 index입니다 |

```bash
LAB_PW=... LAB_KP=... LAB_EK=<64 hex> sh lab.sh up r1 19200 15601
LAB_ES=http://localhost:19200 LAB_KB=http://localhost:15601 LAB_PW=... python3 -B run.py results/run1
sh lab.sh down r1
python3 -B analyze.py results/run1 results/run2 > results/summary.json
```

`run.py`는 `../gen.py`~`gen4.py`와 `../02-setup.console`을 그대로 쓰고, ECH의 조작 시각(T0 기준 상대 시각, PLAN.md 표)에 맞춰 기다립니다. 생성기 사본은 회차 폴더의 `_gen`에 만들고 끝나면 지웁니다.

## ECH와 다른 점

- ECH에서 `eps`와 `notes96-snz`의 경보 snooze는 Alerts 화면에서 했습니다. 로컬은 화면이 부르는 내부 API `POST kbn:/internal/alerting/v2/series/{series_id}/_snooze`(`x-elastic-internal-origin: kibana`)를 썼습니다. `series_id`는 Kibana 9.6.0 소스의 구성 규칙(`1::rule::default::<rule_id>::<group_hash>`의 base64url)으로 만들었습니다. 내부 API는 공개 계약이 아닙니다.
- 평가 시점이 ECH와 달라 분 단위 수신 목록이 ±1분, suppress 건수가 1~2건 달랐습니다. PLAN.md에 정한 대로 편차로 적었습니다.
- 회차 폴더에 들어가지 않은 시도가 두 번 있습니다. 첫 시도는 실험 1 수집 단계에서 요청 기록 코드가 응답을 덮어써 중단했고, 두 번째 시도는 workflow 수신 index의 `executed_at`이 text 필드라 정렬 조회가 실패해 중단했습니다. 두 번 모두 드라이버만 고치고(기대값은 그대로) 새 환경에서 처음부터 다시 실행했습니다. 중단한 시도의 데이터는 결과로 쓰지 않았습니다.
- 실험 5의 첫 시도(2026-12-27 00:00 UTC)는 `lab.sh`가 Elasticsearch 보안 준비 전에 `kibana_system` 비밀번호를 바꾸려다 조용히 실패해 Kibana가 인증 오류로 뜨지 않았습니다. 결과 폴더를 만들기 전이었습니다. `lab.sh`가 200 응답을 받을 때까지 다시 시도하도록 고치고 새 환경에서 시작했습니다.

## 결과

[summary.json](results/summary.json)의 `checks`가 기대값 번호에 대응합니다. 동작 수준의 판정은 두 회차가 모두 같았고 ECH 요약과도 같았습니다. 철회 기준에 해당하는 반대 결과는 없었습니다.

| 기대값 | run1 | run2 | ECH 요약 |
| --- | --- | --- | --- |
| 1 ack 중 `alpha` 수신 없음, ack suppress / unack 뒤 첫 수신 | 예, 4건 / 59.3초 | 예, 4건 / 39.2초 | 예, 4건 |
| 2 deactivate 시각에 `beta` recovered, inactive 통지 없음, 새 alert id | 0초, 없음, 2개 | 0초, 없음, 2개 | 같음 |
| 3 점검 구간 중 `gamma` 수신 없음, suppress / 종료 뒤 첫 수신 / 같은 구간 `beta` rep1 | 4건 / 59.5초 / 12~15분 매분 | 4건 / 41.2초 / 12~15분 매분 | 4건 |
| 4 snooze 중 `eps` 수신 없음, suppress, 만료 시 unsnooze 기록 | 6건, 0건 | 6건, 0건 | 7건, 0건 |
| 5 정책 snooze 중 `rep1` 수신 없음, policy snooze suppress / 만료 뒤 `snoozed_until` / 과거 시각 | 0건 / 남음 / 400 | 0건 / 남음 / 400 | 같음 |
| 6 `crit` | gamma active 1회 | gamma active 1회 | gamma 1회 |
| 7 zeta 구간 중 active 통지 / theta 종료 뒤 첫 active / suppress zeta·theta | 없음 / 60.7초 / 3·6 | 없음 / 44.2초 / 4·6 | 없음 / 다음 실행 / 4·6 |
| 8 snz의 새 episode·회복 통지 / 무기한 snooze expiry / 옛 쿼리·고친 쿼리 | 0건 / null / ctl 놓침·찾음 | 같음 | 같음 |
| 9 mw1 suppress·회복 통지 / mw2 suppress·통지 / out | 4·나감 / 5·없음 / active 4, 회복 1 | 같음 | 5·나감 / 6·없음 / 모두 나감 |

정책 목록 응답(`exp1-action-policies.json`)에서 중지하지 않은 정책에는 `snoozed_until` 필드가 없었고, `rep1`에는 만료 11분 뒤 조회에도 만료 시각이 남았습니다. Classic 규칙의 공개 조회(`exp1-classic-public.json`)에는 snooze 관련 필드가 없었고, Kibana 내부 조회(`exp1-classic-internal.json`)에는 `snooze_schedule`이 있었습니다. 두 조회 모두 일정이 끝난 뒤였습니다. 일회성 점검 구간은 종료 뒤 `status: archived`였습니다. Classic alert 문서의 `kibana.alert.maintenance_window_ids`는 zeta에만 있었습니다.

### scope 생략 비교

같은 규칙(`west`·`east`에 5,000 ms, 1분 주기)과 매회 발송 정책에 120초 window를 생략 → V2 명시 → 생략 → V2 명시 순서로 열었습니다. 각 window는 직전 평가 29~30초 뒤에 시작했고 안에서 평가가 두 번 있었습니다.

| 조건 | 회차마다 구간 | 구간 안 fire / suppress (구간마다) | 생성 응답의 `scope` |
| --- | --- | --- | --- |
| scope 생략 | 2 | 4 / 0 | null |
| `scope.alerting_v2.enabled: true` | 2 | 0 / 4 (`maintenance_window`) | `alerting.enabled: false`, `alerting_v2.enabled: true` |

두 회차, 여덟 구간 모두 같았습니다. 2026-12-18 비교([ops-checks](../../../ops-checks))의 V2 명시 2/4는 구간 길이(90초)와 평가 시점이 생략 조건과 달랐던 결과입니다.

### 실험 5 · group_hash 조건만 바꾼 비교

실험 4는 서비스와 조건을 함께 바꿨으므로, 같은 서비스 `notes96-gh`에 window의 `scope.alerting_v2.query.kql`만 번갈아 바꿔 다시 쟀습니다([PLAN.md](PLAN.md) 실험 5, `exp5.py`). 15분 주기 네 번(이름 → 이름+해시 → 이름 → 이름+해시), 10분 window 안에서 경보가 열리고 닫혔습니다. `notes96-ref`는 window 밖 대조입니다. run1 2026-12-27 00:04~01:08 UTC, run2 01:08~02:12 UTC.

| 조건 | 주기 | window 안 active 통지 | 회복 통지 | window 뒤 통지 | `maintenance_window` suppress | `notes96-ref` active·회복 통지 |
| --- | --- | --- | --- | --- | --- | --- |
| 이름 `data.service.name: "notes96-gh"` | 회차마다 2 | 0 | 1 | 0 | 5 | 5·1 |
| 이름+해시 `... or group_hash: "<해시>"` | 회차마다 2 | 0 | 0 | 0 | 6 (여섯째는 회복 이벤트 7~10초 뒤) | 5·1 |

두 회차, 여덟 주기 모두 같았고 기대값과 같았습니다. 회복 이벤트(`alert.status: inactive`)의 `data`는 모든 주기에서 비어 있었습니다. 이 시험에서 회복 통지가 window에 걸리는지는 `group_hash` 조건 하나로 갈렸습니다. 회복 이벤트에 서비스 이름이 없어 이름 조건과 맞지 않은 것과 일치합니다. 요약: [exp5-summary.json](results/exp5-summary.json), 원본: `results/run1-exp5`, `results/run2-exp5`.

## 파일

회차 폴더마다 실험별 `.rule-events`, `.alert-actions`, workflow 수신 문서(`*-notify.json`), Classic event log와 alert 문서, 정책·점검 구간 조회, 실험 3의 찾기 쿼리 결과, `requests.json`(모든 요청과 응답, bulk 본문 제외)을 보존했습니다. 인증 정보와 API key 값은 없습니다.
