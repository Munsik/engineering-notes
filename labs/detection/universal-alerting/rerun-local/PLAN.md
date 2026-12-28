# 로컬 9.6.0 반복 계획 (실행 전 작성, 2026-12-27)

[detection/02](../../../../src/content/docs/detection/02-universal-alerting.md)의 첫 실험은 Elastic Cloud Hosted 9.6.0 한 번이고 요약([ech-9.6.0.json](../results/ech-9.6.0.json))만 남았다. 서로 독립인 로컬 환경 두 곳(매번 새 컨테이너와 빈 데이터, 로컬에 있던 Elasticsearch·Kibana 9.6.0 이미지, trial, 보안 켬, 루프백, [lab.sh](../../silencing/rerun-local/lab.sh))에서 실험 A·B·C를 한 번씩 실행한다. 외부 발송은 없다. 정책 목적지는 받은 내용을 index에 기록하는 workflow(`03-workflow.console`의 YAML)다. 모든 요청과 응답(bulk 본문 제외), `.rule-events`, `.alert-actions`, 수신 index, `.kibana-event-log-*`의 `alerting_v2`·`alerting` 개별 문서, `.alerts-stack.alerts-default`, 룰·정책 조회를 보존한다. 원래 결과 파일은 바꾸지 않는다.

입력은 `gen.py` 그대로다(seed 53, 10초 간격, checkout T0+3~15분 초과·T0+7~11분 4,000 ms 이상, inventory T0+12분부터 없음). 룰 공통: 1분 주기, lookback 2분, `02-rules-policy.console`의 query·grouping·`recovery: no_breach`. 정책 공통: `per_alert`, `on_status_change`.

허용 편차: 분 단위 시각 ±1분, 건수 ±1~2건(평가 시점 차이). 편차로 적고 불일치로 보지 않는다.

## 실험 A · ECH 첫 실험 반복 (비교 아님)

ECH 조작 시각(T0 기준)을 따른다: −2분 데이터, +5분 `02-rules-policy.console` 전체(룰 넷과 정책), +8분 `03-workflow.console`, +14분 30초 본문 no_data 조회(`.rule-events`의 `type`·`status`), +22분 1차 수집, +30분 2차 수집과 정리.

기대값:
1. keep checkout: pending → 다음 평가 active → 해제 첫 평가 recovering → 다음 평가 inactive. ignore checkout: 첫 위반 평가에서 active, 해제 첫 평가에서 inactive.
2. Classic(delay 2): 두 번째 연속 위반 실행에서 alert 시작, 해제 첫 실행에서 recovered.
3. keep checkout은 episode 하나 안에서 severity가 high → critical → high로 바뀐다.
4. inventory: ignore는 입력이 끊긴 뒤 inactive, keep은 `status: no_data` 1건 뒤 +30분까지 rule event가 없고 경보가 열린 채 남는다. Classic은 recovered.
5. workflow가 없던 동안 keep 경보의 통지는 `workflow_not_found`로 실패하고, 이후 active 동안 재발송이 없다. 수신 index에는 checkout의 recovering·inactive만 들어오고 pending·active·inventory 수신은 없다.
6. severity 변화 시점에 추가 수신이 없다.
7. signal 룰은 `type: signal` 이벤트만 남기고 episode·severity가 없으며 `.alert-actions`에 기록이 없다.
8. `unmatched`는 라우팅 태그가 없는 ignore 룰에서만 나온다(`.alert-actions.rule_id`로 확인).

관찰 항목(기대값 없음): event log의 throttled 문서가 경보별인지 실행별인지, 요약의 Throttled 10·unmatched 13과 같은 집계가 어떤 단위인지.

## 실험 B · 한 변수씩 바꾼 비교

A 정리 뒤 같은 환경에서 `gen.py`를 다시 실행한다(새 T0, 같은 시간표). 기준 U0 = `kind: alert`, pending 0, recovering 0, `no_data: ignore`, routing tag `notes-96-b`, query는 keep/ignore와 같다.

| 룰 | U0 대비 바꾼 것 하나 |
| --- | --- |
| U-P1 | pending 1 |
| U-R1 | recovering 1 |
| U-KL | no_data keep_last |
| U-RS | no_data resolve |
| U-RS-R1 | U-RS에 recovering 1 |
| U-NT | routing tag 없음 |
| U-SIG | kind signal (API가 거부하는 필드는 응답과 함께 기록하고 뺀다) |
| U-WF | routing tag만 `notes-96-wf` |
| C1 / C2 | Classic ES|QL 룰, `alert_delay.active` 1 / 2 |

정책: P-b(`notes-96-b` → W-early), P-early(`notes-96-wf` → W-early), P-late(`notes-96-wf` → W-late). W-early는 +5분 룰보다 먼저, W-late는 +8분에 만든다. P-early와 P-late는 workflow 준비 시각만 다르다.

기대값:
1. U-P1은 U0보다 한 평가 늦게 active가 되고 그 사이 pending이 있다. 닫히는 평가는 같다.
2. U-R1은 U0가 inactive가 되는 평가에서 recovering, 다음 평가에서 inactive. 열리는 평가는 같다.
3. inventory: U0는 입력이 끊긴 뒤 inactive, U-KL은 no_data 1건 뒤 이벤트 없이 열린 채, U-RS는 no_data와 inactive가 같은 평가.
4. U-RS-R1은 U-RS처럼 no_data 평가에서 바로 inactive(문서 기준 기대값).
5. U-NT는 평가마다 `unmatched`, fire 없음. 다른 룰에는 `unmatched`가 없다.
6. U-SIG는 `type: signal`만 남기고 `.alert-actions`·수신이 없다.
7. P-early는 U-WF의 checkout·inventory active와 inactive를 모두 받는다. P-late는 첫 active가 `workflow_not_found`로 실패하고 workflow 준비 뒤 active를 다시 받지 않으며 inactive만 받는다.
8. C1은 첫 위반 실행에서, C2는 두 번째 연속 위반 실행에서 alert가 시작된다.
9. P-b는 룰·그룹의 상태 변화마다 한 건을 받고 severity 변화로 추가 수신이 없다.

## 실험 C · 정책 범위와 묶음 설정

B 정리 뒤 새 index에 서비스 `west`의 3,000 ms를 10초마다 실시간으로 넣는다(severity high). 룰 R-route(routing tag `notes-96-route`, 일반 태그 `notes-96`)와 R-label(routing tag 없음, 일반 태그 `notes-96`·`notes-96-route`), pending·recovering 0. 정책은 `every_time`으로 고정해 평가마다 수신을 센다.

| 정책 | matcher | 바꾼 것 하나 |
| --- | --- | --- |
| PC-base | tags [`notes-96-route`] | 기준 |
| PC-both | tags [`notes-96-route`, `ops`] | base 대비 정책 태그 하나 추가 |
| PC-false | tags both + expression `data.severity: "critical"` | both 대비 expression 추가 |
| PC-true | tags both + expression `data.severity: "high"` | false 대비 expression 값 |
| PC-all | matcher 생략 | base 대비 matcher 제거 |

기대값(평가 세 번 이상): R-route는 base·both·true·all에서 수신, false에서 없음. R-label은 all에서만 수신. 빈 matcher(`{}`)로 정책을 만들면 400(API 문서 기준). `per_alert` + `time_interval 3m`은 400, `per_field`(`data.service.name`) + `time_interval 3m`은 200(grouping.mode 하나만 다름). 응답 원문을 보존한다.

## 오프라인 재분석과 계산 스크립트

- 본문의 두 번째 실험(KO 148, 227~252, 256~299)은 137회차 [silencing rerun-local](../../silencing/rerun-local)의 run1·run2(`exp1-*`)와 같은 입력·설정이다. 계획 초안을 쓴 서브에이전트가 이 원본의 일부 집계를 계획 전에 열람했으므로 이 부분은 사전 등록으로 보지 않고 재분석으로만 적는다.
- KO 351 계산을 `labs/controlled/results/events.json`으로 재현하는 스크립트를 두 번 실행해 출력이 같은지 본다. 재현되지 않으면 그 문단을 지운다.

## 철회 기준

- A5가 반대(workflow 준비 뒤 active 재발송, pending·active 수신)거나 B7이 반대면 KO 13·181·182·362와 EN 대응 문장을 "ECH 9.6.0 한 번의 관측"으로 좁히고 로컬 결과를 함께 적는다.
- A4나 B3에서 keep_last 뒤 새 이벤트가 생기거나 경보가 닫히면 KO 143~150·184·370을 좁힌다.
- A2나 B8이 다르면 KO 126 첫 문장·368을 "이 ECH 시험에서"로 한정한다.
- A7이나 B6에서 signal 룰이 `.alert-actions`에 나타나면 KO 203을 다시 심사한다.
- B1·B2가 다르면 KO 126~128의 설정별 설명을 ECH 관측 범위로 좁힌다. B4가 반대(recovering을 거침)면 KO 148 끝 문장을 로컬 결과로 고친다. B5에서 다른 룰에 unmatched가 나오면 KO 197·301을 다시 심사한다.
- C가 모의 계산과 다르면 KO 97·110을 실측에 맞게 고친다. `per_alert` + `time_interval`이 200이면 KO 236을 다시 심사한다.
- 두 회차끼리 행동이 엇갈리면 해당 항목 결론을 보류하고 C12를 P로 둔다.
