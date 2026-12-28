# 로컬 9.6.0 반복 계획 (실행 전 작성, 2026-12-26)

[detection/03](../../../../src/content/docs/detection/03-silencing.md)의 실험 1~4는 2026-12-14 Elastic Cloud Hosted 9.6.0에서 한 번씩 실행했고 요약 JSON([ech-9.6.0.json](../results/ech-9.6.0.json))만 남았다. 같은 생성기(`gen.py`~`gen4.py`)와 요청(`02-setup.console`)으로, 서로 독립인 로컬 환경 두 개(매번 새 컨테이너와 빈 데이터, Elasticsearch·Kibana 9.6.0 이미지, trial 라이선스)에서 한 번씩 반복한다. ECH의 조작 시각(T0 기준 상대 시각)을 그대로 쓴다. 각 회차의 원 응답(`.rule-events`, `.alert-actions`, workflow 수신 index, Classic event log와 alert 문서, 정책·점검 구간 조회)을 그대로 보존한다.

## 조작 시각 (ECH 실측 기준)

| 실험 | 조작 | T0 기준 |
| --- | --- | --- |
| 1 | `alpha` ack / `beta` deactivate | +9:20 / +9:30 |
| 1 | gamma 점검 구간 생성(+12부터 4분) / Classic snooze 일정 생성(+18부터 4분) | +9:50 / +10:10 |
| 1 | `alpha` unack / `eps` alert snooze 6분 | +13:02 / +15:22 |
| 1 | `int3` 정책 생성 / `rep1` 정책 snooze(+22:00까지) | +17:50 / +18:16 |
| 2 | zeta·theta 점검 구간(T1+2부터 8분) | 생성기와 같음 |
| 3 | `notes96-snz` 1시간 snooze / `notes96-ctl` 무기한 snooze / `ctl` 해제 / `snz` 해제 | +3:23 / +26:15 / +30:03 / +32:33 |
| 4 | 점검 구간(T0+2부터 14분, mw2만 group_hash 추가) | 생성기와 같음 |

ECH의 eps와 snz snooze는 Alerts 화면에서 했다. 로컬은 화면이 부르는 내부 API(`POST /internal/alerting/v2/series/{series_id}/_snooze`)를 쓴다. 이 차이를 결과와 함께 적는다.

## 기대값 (ECH 관측을 기준으로 한 행동 수준)

1. ack한 `alpha`는 unack 전까지 `rep1`·`pst3` 수신이 없고 `.alert-actions`에 ack 사유 suppress가 남는다. unack 뒤 다음 실행에서 수신이 재개된다.
2. deactivate한 `beta`는 곧바로 inactive 이벤트가 남고 회복 통지는 없다. 조건이 계속 맞으므로 다음 평가에서 새 episode가 열린다.
3. 점검 구간 안의 `gamma`는 수신이 없고 `maintenance_window:<id>` 사유 suppress가 남는다. 구간이 끝난 뒤 첫 실행에서 수신이 재개된다. 같은 시각 `beta`는 매분 받는다.
4. snooze한 `eps`는 만료까지 수신이 없고 snooze 사유 suppress가 남는다. 자동 만료에는 unsnooze 기록이 없다.
5. 정책 snooze 동안 `rep1` 수신이 없고 policy snooze 사유 suppress는 없다. 만료 뒤에도 `snoozed_until`이 조회에 남는다. 과거 시각 snooze는 HTTP 400이다.
6. `crit`은 gamma에 한 번 보내고 회복 알림은 없다.
7. 실험 2: 구간 안에서 열리고 닫힌 zeta는 active 알림 없이 회복 알림이 나간다. 구간 안에서 열려 밖에서 닫힌 theta는 구간 종료 뒤 첫 실행에 active 알림이 나간다. Classic event log의 첫 new-instance와 active-instance에는 window id가 없다.
8. 실험 3: snz의 snooze가 같은 그룹의 새 episode와 회복 알림까지 막는다. ctl은 매 실행 받는다. 무기한 snooze는 expiry가 null이고, 처음 쓴 찾기 쿼리는 이를 놓치고 고친 쿼리는 찾는다.
9. 실험 4: 세 서비스가 구간 안에서 열리고 닫힌다. 서비스 이름만 건 mw1은 active를 건너뛰고 회복 통지가 나간다. group_hash를 더한 mw2는 회복 통지도 건너뛴다. out은 모두 나간다.

분 단위 수신 목록은 평가 시점이 ECH와 다르므로 ±1분 차이를 편차로 적고 불일치로 보지 않는다. 건수(suppress 등)도 평가 시점에 따라 달라질 수 있어 편차로 적는다.

## 철회 기준

위 1~9 중 어느 행동이 두 로컬 회차 중 하나라도 반대로 나오면(예: ack 중 수신, 점검 구간 중 수신, snooze가 새 episode를 막지 못함, group_hash 조건이 회복 통지를 막지 못함) 해당 본문 문장을 "ECH 9.6.0 한 번의 관측"으로 좁히고 로컬 결과를 함께 적는다. 두 로컬 회차끼리 엇갈리면 결론을 보류하고 그 항목의 C12를 P로 둔다.

## scope 생략 비교 (설정 하나만 바꾼 재설계)

본문 "scope를 생략했을 때의 알림 범위"의 기존 로컬 비교는 구간 길이(120초·90초)와 평가 시점이 함께 달랐다. 이번에는 두 조건 모두 120초, 규칙의 직전 평가 30초 뒤에 시작하게 맞추고 생략·V2 명시를 번갈아 두 번씩 연다. 그 외 규칙·정책·데이터는 같다.

- 기대값: scope 생략 구간은 suppress 0, V2 명시 구간은 구간 안 평가가 모두 suppress(fire 0).
- 철회 기준: 생략 구간에서 suppress가 나오거나 V2 명시 구간에서 fire가 나오면 본문의 범위 설명을 다시 심사한다.

## 실험 5 · group_hash 조건만 바꾼 회복 통지 비교 (2026-12-27 추가, 실행 전 작성)

실험 4는 `notes96-mw1`(서비스 이름 조건)과 `notes96-mw2`(이름 + `group_hash` 조건)가 서비스와 조건을 함께 바꿨다. 두 로컬 회차가 ECH와 같았지만 차이를 `group_hash` 조건만의 효과로 볼 수 없다. 같은 서비스에 조건 하나만 바꿔 다시 잰다(`exp5.py`).

- 같은 규칙(실험 4와 같은 ES|QL, 1분 주기, lookback 2분)과 매회 발송 정책. 서비스 `notes96-gh`(대상)와 `notes96-ref`(window 밖 대조). 데이터는 10초마다 실시간으로 넣는다.
- 15분 주기 네 번. 각 주기 C에서 window는 C+1분부터 10분, 두 서비스 모두 C+3분부터 3분 동안 5,000 ms(그 밖은 300~500 ms). 경보는 window 안에서 열리고 닫힌다.
- window의 `scope.alerting_v2.query.kql`만 번갈아 바꾼다. 이름: `data.service.name: "notes96-gh"`. 이름+해시: `data.service.name: "notes96-gh" or group_hash: "<notes96-gh의 group_hash>"`. 순서는 이름 → 이름+해시 → 이름 → 이름+해시. 독립 로컬 환경 두 곳에서 한 번씩.
- 측정(주기마다, `.alert-actions`): `notes96-gh`의 window 안 active 통지, 회복(inactive) 통지, window 종료부터 주기 끝까지의 통지, `maintenance_window` suppress. `notes96-ref`는 active와 회복 통지가 나가야 한다(대조).

기대값: 두 조건 모두 window 안 active 통지 없음. 이름 조건은 회복 통지가 나가고, 이름+해시 조건은 회복 통지가 없고 종료 뒤에도 통지가 없다. `.rule-events`에서 회복 이벤트의 `data.service.name` 유무를 함께 적는다.

철회 기준: 두 조건의 회복 통지가 같거나(둘 다 나감/둘 다 없음), 같은 조건의 주기·회차끼리 엇갈리면 본문의 "`group_hash`를 더하면 회복 통지도 건너뛴다"는 취지를 관측 범위로 좁히고 C12를 P로 둔다. `notes96-ref`의 통지가 빠지면 그 주기는 무효로 적는다.
