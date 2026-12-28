---
title: "Kibana Classic에서 Universal Alerting으로 옮길 때 알림 누락 점검"
description: "Classic과 Universal Alerting 룰의 경보 시각을 비교하고, 새 룰의 장애 발생 알림을 수신처 기록으로 확인할 때까지 전환을 보류합니다."
related:
  - detection/01-trustworthy-alerting
  - detection/03-silencing
  - change/02-change-process
sidebar:
  label: 02. Universal Alerting으로 옮길 때
  order: 2
tags: [alerts, automation]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-27'
---

`checkout` 장애로 Classic과 Universal의 `keep_last` 룰에서 모두 07:14에 경보가 활성화됐습니다. 그런데 Universal Alerting의 수신 기록은 07:25의 `recovering`부터 시작합니다. 이 ECH 시험에서는 Workflow를 룰보다 3분 늦게 만들었습니다. Classic 룰은 알림을 보내도록 설정하지 않아 경보 시각만 비교했습니다. 기존 룰을 꺼도 될지 판단하려면 새 룰의 알림 정책(action policy)과 수신 기록을 함께 봐야 합니다.

:::note[기준]
- Elastic Cloud Hosted(ECH) 9.6.0에서 2026년 12월 14일에 서로 다른 두 실험을 했습니다. 첫 실험은 Classic과 나란히 돌린 비교이고, [두 번째 실험](#두-번째-실험)은 08:29부터 frequency, severity 조건, `resolve`, 감시 rule을 본 것입니다. 두 실험은 각각 한 번씩 실행했고 요청·응답 원본 없이 요약 결과만 남아 있습니다. 본문과 캡처의 시각은 UTC입니다. 2026년 12월 24일에 설정 요건, 정책 적용 범위와 실행 이력, 데이터가 끊겼을 때의 동작을 공식 문서와 대조했습니다.
- [Kibana 9.6.0 릴리스 노트](https://www.elastic.co/docs/release-notes/kibana)에 따르면 Universal Alerting은 이 버전에서 정식 출시됐고 기본으로 켜집니다. 9.5 실험판을 썼다면 [9.6 이상으로 업그레이드](https://www.elastic.co/docs/explore-analyze/alerting/esql/system-overview)한 뒤 같은 입력으로 경보 상태와 알림 경로를 다시 시험하세요. 기존 설정이 그대로 작동하는지는 확인이 필요합니다.
- Elastic Stack에서 Universal Alerting으로 알림을 보내려면 Enterprise 구독이 필요합니다([Set up](https://www.elastic.co/docs/explore-analyze/alerting/esql/setup)). Serverless에서는 Observability 프로젝트에서만 Universal Alerting을 쓸 수 있습니다.
- Classic Alerting 쪽 설계는 [01. 조용한 실패 막기](../01-trustworthy-alerting/)에 있습니다. 첫 실험의 코드와 결과는 [`labs/detection/universal-alerting/`](https://github.com/Munsik/engineering-notes/tree/main/labs/detection/universal-alerting)에, 두 번째 실험은 [`labs/detection/silencing/`](https://github.com/Munsik/engineering-notes/tree/main/labs/detection/silencing)에 있습니다.
- 2026년 12월 27일에 서로 독립인 로컬 9.6.0 환경 두 곳에서 첫 실험을 [다시 실행](https://github.com/Munsik/engineering-notes/tree/bad136f1ac24ca598809cc163ead56033f76536f/labs/detection/universal-alerting/rerun-local)하고, 설정을 하나씩 바꾼 룰과 정책 범위를 함께 시험했습니다. 두 번째 실험은 같은 입력으로 로컬에서 두 번 돌린 기록을 다시 집계했습니다. 외부 발송, 입력 건수 643건, ECH에서 받은 400 응답 원문, 화면의 표시 횟수는 다시 확인하지 못했습니다.
- 로컬 Kibana 9.6.0에서는 같은 환경에서 서비스 두 개를 차례로 시험했습니다. Workflow가 로컬 index에 쓴 기록까지 확인했습니다. 외부 메시지 전달과 담당자의 확인 여부는 측정하지 않았습니다.
:::

[핵심 판단](#key-takeaway)

<span id="무엇이-달라지나"></span>

## Universal Alerting의 변경 사항

운영자는 룰과 알림 정책, Workflow를 설정합니다. Kibana는 룰 실행 결과를 이벤트로 기록하고 룰 종류에 따라 경보를 생성합니다([overview](https://www.elastic.co/docs/explore-analyze/alerting/esql/system-overview)).

```mermaid
flowchart LR
  R["rule<br/>ES|QL, 1분마다"] --> E[".rule-events<br/>일치한 행마다 이벤트 기록"]
  E -->|"kind: alert"| A["alert<br/>pending, active, recovering, inactive"]
  E -->|"kind: signal"| S["기록만 남김<br/>Alerts 화면에 없음"]
  A --> P["action policy<br/>eligibility, scope, frequency"]
  P --> W["workflow"]
  W --> C["메신저, 메일, 티켓"]
```

| 항목 | Classic Alerting | Universal Alerting |
| --- | --- | --- |
| rule 정의 | rule type을 고르고 parameter를 채움 | ES\|QL query. 문서 기준 Threshold Alert rule builder도 있음 |
| 결과 저장 | `.alerts-*` 문서를 갱신 | `.rule-events`에 일치한 행마다 새 문서 추가. [회복과 데이터 부재](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/rule-event-field-reference)도 별도 이벤트로 기록 가능 |
| 알림 | 룰별로 action 설정 | 라우팅 태그와 KQL로 대상 지정 가능. 두 조건을 함께 쓰면 모두 충족해야 하며 범위가 비어 있으면 공간 내 알림 대상 전체에 적용 |
| alert를 열기 전 지연 | alert delay(`alert_delay.active`) | pending 상태(`state_transition.pending.count`) |
| 닫기 전 지연 | 시험한 ES query 룰은 첫 회복 때 종료 | recovering 상태(`state_transition.recovering.count`) |
| 데이터가 끊긴 group | rule type마다 다름 | `no_data.strategy`: `keep_last`, `resolve`, `ignore`(기본값) |
| 알림 없이 기록 | action을 빼도 경보는 생성 | `kind: signal`은 경보 없이 일치 행만 기록 |
| severity | rule type마다 다름 | query 결과의 `severity` column |

Classic rule을 Universal Alerting rule로 바꿔 주는 기능은 9.6 문서에서 찾지 못했습니다. rule을 만드는 경로는 ES|QL 편집기, rule builder, Discover의 query, Agent Builder입니다([Create a rule](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/create-a-rule)). 옮길 rule마다 ES|QL로 다시 씁니다.

## 실험 구성

:::caution[Console 파일을 실행하기 전에]
아래 생성 코드는 첫 줄이 `DELETE notes-96-ua-lat`인 파일을 만듭니다. 파일을 실행하면 해당 [index와 그 안의 문서가 삭제](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-delete)됩니다. [Kibana 공간](https://www.elastic.co/docs/deploy-manage/manage-spaces)을 따로 만들어도 같은 클러스터에서는 삭제 대상이 같습니다. 시험용 클러스터에서 지워도 되는 index인지 확인하고 [알림 경로](#옮기는-순서)를 먼저 준비하세요.
:::

입력은 서비스 세 개의 합성 응답 시간입니다. 기준 시각(T0)은 07:08이고 샘플 간격은 10초입니다. [생성 코드](https://github.com/Munsik/engineering-notes/blob/7f1a678057224575c8d19ce1936b1246b50a519b/labs/detection/universal-alerting/gen.py)의 시간 범위로 계산하면 270 + 270 + 102 = 642건입니다. [당시 요약](https://github.com/Munsik/engineering-notes/blob/7f1a678057224575c8d19ce1936b1246b50a519b/labs/detection/universal-alerting/results/ech-9.6.0.json)에는 643건으로 적혀 있습니다. 당시 입력 원본이 없어 한 건 차이의 원인은 확인하지 못했습니다. 아래 표는 입력 구간이며 종료 시각은 제외합니다.

| 서비스 | 상황 | 시각 |
| --- | --- | --- |
| `checkout` | 응답 시간 2,000 ms 초과. 07:15부터 07:19 전까지는 4,000 ms 초과 | 07:11부터 07:23 |
| `inventory` | 응답 시간 2,000 ms 초과. 07:20부터 데이터 없음 | 07:11부터 07:20 |
| `payment` | 정상 | 계속 |

rule 네 개는 모두 1분마다 실행되고, 최근 2분의 `latency_ms` p95를 `service.name`별로 계산해 2,000 ms를 넘으면 조건을 만족한 것으로 봅니다. 07:13에 만들었습니다.

| rule | 종류 | 다른 설정 |
| --- | --- | --- |
| `notes-96-ua-keep` | Universal, `kind: alert` | pending 1, recovering 1, `no_data: keep_last`, routing tag `notes-96-route` |
| `notes-96-ua-ignore` | Universal, `kind: alert` | pending 0, recovering 0, `no_data: ignore`, routing tag 없음 |
| `notes-96-ua-signal` | Universal, `kind: signal` | 기록만 |
| `notes-96-classic-esql` | Classic ES query(ES\|QL) | `alert_delay.active: 2`, action 없음 |

Universal Alerting rule의 query는 아래와 같습니다. `severity` column을 query에서 만들면 alert의 severity가 됩니다([Severity](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/configure-a-rule)).

```json
PUT kbn:/api/alerting/v2/rules/notes-96-ua-keep
{
  "kind": "alert",
  "metadata": { "name": "notes-96 latency keep_last", "tags": ["notes-96"], "routing_tags": ["notes-96-route"] },
  "time_field": "@timestamp",
  "schedule": { "every": "1m", "lookback": "2m" },
  "query": {
    "base": "FROM notes-96-ua-lat | STATS p95_latency_ms = PERCENTILE(latency_ms, 95), docs = COUNT(*) BY service.name | EVAL severity = CASE(p95_latency_ms >= 4000, \"critical\", p95_latency_ms >= 2000, \"high\", \"low\")",
    "breach": { "segment": "WHERE p95_latency_ms > 2000" }
  },
  "grouping": { "fields": ["service.name"] },
  "state_transition": { "pending": { "count": 1 }, "recovering": { "count": 1 } },
  "recovery": { "strategy": "no_breach" },
  "no_data": { "strategy": "keep_last" }
}
```

알림 정책의 `matcher.tags`를 룰의 `metadata.routing_tags`와 대조하세요. 여기서는 둘 다 `notes-96-route`입니다. 룰을 분류하는 `metadata.tags`에 같은 값을 넣어도 라우팅 태그를 대신할 수 없습니다. 이 정책이 호출한 Workflow는 받은 내용을 `notes-96-ua-notify` index에 그대로 기록했습니다.

```json
PUT kbn:/api/alerting/v2/action_policies/notes-96-ua-policy
{
  "name": "notes-96 ua policy",
  "destinations": [{ "type": "workflow", "id": "workflow-notes96-ua-notify" }],
  "matcher": { "tags": ["notes-96-route"] },
  "grouping": { "mode": "per_alert" },
  "throttle": { "strategy": "on_status_change" }
}
```

**KQL 조건이 거짓이면 라우팅 태그가 일치해도 이 경보는 [정책의 적용 범위](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/about-action-policies)에서 빠집니다.** 예를 들어 다른 정책이 `notes-96-route`와 `ops` 중 하나를 요구하면 이 룰은 첫 번째 태그로 태그 검사를 통과합니다. 하지만 정책에 추가한 KQL 조건까지 통과해야 합니다. 룰의 일반 태그를 바꿔도 KQL 조건이 거짓인 한 결과는 같습니다. [여섯 가지 조건을 모의 계산했습니다](https://github.com/Munsik/engineering-notes/blob/5d2d67519cfddb1da47e4d76d30069eb37827629/labs/editorial-103/policies-and-tokens/policy-check.py). 로컬 9.6.0 [두 환경](https://github.com/Munsik/engineering-notes/tree/bad136f1ac24ca598809cc163ead56033f76536f/labs/detection/universal-alerting/rerun-local)에서 실제로 받아 보니 결과가 같았습니다. 라우팅 태그가 맞는 경보는 태그 하나, 태그 둘(`ops` 추가), 태그 둘과 참인 KQL, 범위 없는 정책에서 받았고 거짓 KQL을 더한 정책에서는 받지 못했습니다. 일반 태그에만 같은 값을 넣은 경보는 범위 없는 정책에서만 받았습니다. 빈 `matcher`(`{}`)로 정책을 만들면 400이 반환됐습니다. 범위를 비워 둔 정책은 같은 스페이스의 모든 알림 대상에 적용됩니다. 시험 전에 두 정책과 범위가 비어 있는 정책의 수신처를 확인하세요. 범위를 통과해도 실제 수신 여부는 목적지에서 확인해야 합니다.

룰과 정책은 07:13에 만들었지만 Workflow는 07:16에 준비됐습니다. [Kibana API](https://www.elastic.co/docs/api/kibana/group/endpoint-workflows)에서 `POST /api/workflows`는 여러 Workflow를 한 번에 만들 때, `POST /api/workflows/workflow`는 하나를 만들 때 씁니다. Workflow가 없었던 두 시점에 두 경보 모두 `workflow_not_found`를 기록했습니다. 로컬 반복 두 번에서도 같은 실패가 났고, `.alert-actions`에는 이 실패도 `fire`와 `notified`로 남았습니다. `notified`만으로는 수신 여부를 알 수 없습니다. Workflow 준비 시각만 다른 두 정책을 비교하니, 3분 늦게 준비된 쪽은 첫 active를 받지 못하고 inactive만 받았습니다.

## 상태 전이: pending과 recovering

ECH의 `checkout` 상태는 Universal Alerting의 `.rule-events`와 Classic의 경보 문서에서 대조했습니다. ECH 집계에 사용한 필드는 `episode.status`입니다. 뒤에서 다루는 로컬 원본에는 `alert.status`로 저장돼 있어 재집계 전에 필드명을 확인해야 합니다. Kibana v9.6.0 [mapping](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/alerting_v2/server/resources/datastreams/alert_events.ts#L37-L55)은 새 문서를 `alert.*`에 쓰고 `episode.*`를 조회 시 `alert.*`로 해석되는 별칭으로 둡니다.

| 시각 | `notes-96-ua-keep`(pending 1, recovering 1) | `notes-96-ua-ignore`(0, 0) | Classic(`alert_delay.active: 2`) |
| --- | --- | --- | --- |
| 07:13 | pending | active | alert 없음(요약에 07:13 기록 없음) |
| 07:14 | active | active | alert 시작(07:14:27) |
| 07:15에서 07:24 | active | active | active |
| 07:25 | recovering | inactive | recovered(07:25:27) |
| 07:26 | inactive | | |

- [Classic ES query 룰](https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-es-query)의 `alert_delay.active: 2`와 Universal의 `pending.count: 1`은 이 시험에서 두 번째 연속 위반 때 active가 됐습니다. [추가 시간 조건](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/configure-rule-alert-delay)을 함께 쓰거나 실행 시각이 다르면 같은 시각에 열리리라고 볼 수 없습니다. 로컬에서 설정 하나만 바꾼 비교에서는 pending 1이 0보다 한 평가 늦게 열렸고 닫힌 평가는 같았습니다. Classic delay 1은 첫 위반 실행, delay 2는 두 번째 실행에서 열렸습니다.
- `recovering.count: 1`은 조건이 처음 풀린 실행을 recovering으로 두고, 다음 실행에서 inactive로 닫습니다. 로컬 비교에서도 recovering 0인 룰이 닫힌 평가에서 recovering 1인 룰은 recovering이었고, 다음 평가에서 inactive가 됐습니다. 이번 Classic ES query 룰은 조건이 풀린 첫 실행에서 recovered가 됩니다.
- `pending.count: 0`, `recovering.count: 0`이면 pending과 recovering 없이 바로 active와 inactive로 갑니다.

[recovery 문서](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/configure-rule-recovery)는 recovering 지연이 flapping을 줄이지는 못한다고 적고 있습니다. recovering 중에 조건을 다시 만족하면 active로 돌아가기 때문입니다. 값이 기준선 근처에서 오가는 rule은 recovery 조건을 따로 두어 기준선보다 충분히 내려와야 닫히게 합니다(`recovery.strategy: condition`).

severity는 같은 alert 안에서 바뀝니다. ECH 한 번의 요약에서 `checkout` alert는 high 6번, critical 6번 기록됐고 episode는 하나였습니다. 로컬 반복 두 번에서도 episode 하나 안에서 high, critical, high 순으로 바뀌었습니다. alert 화면의 Alert series에서 Lifecycle과 Severity 막대로 그 변화를 볼 수 있습니다.

![Universal Alerting alert 상세의 Overview 탭. Trend에 checkout의 p95가 2,000 ms 기준선 위에서 07:24까지 이어지고, Alert series의 Lifecycle 막대가 pending, active, recovering 순으로, Severity 막대가 high에서 critical로 갔다가 다시 high로 바뀝니다.](../../../assets/detection/ua-alert-overview.jpg)

## 데이터가 끊긴 서비스

`inventory`는 조건을 만족하던 중에 데이터가 끊겼습니다. 같은 상황을 세 rule이 다르게 처리했습니다. 두 Universal 룰은 `no_data` 외에 pending, recovering, 라우팅 태그도 다릅니다.

| rule | 07:21까지 | 07:22 이후 |
| --- | --- | --- |
| `notes-96-ua-ignore`(`no_data: ignore`) | active | 07:22에 inactive, `status: recovered` |
| `notes-96-ua-keep`(`no_data: keep_last`) | active | 07:22에 `status: no_data` 1건, alert는 active 그대로. 이후 rule event 없음 |
| Classic | active | 07:22:27에 recovered |

- 기본값인 `ignore`는 데이터 유무를 따로 확인하지 않습니다. 이번처럼 기본 회복 조건을 쓰면 더 이상 일치하지 않는 그룹은 회복 처리됩니다. Classic ES query 룰에서도 `inventory` 경보가 닫혔습니다. 두 기록만으로 서비스 정상 여부를 판단할 수는 없습니다.
- `keep_last`는 group이 사라지면 presence query로 데이터가 있는지 다시 보고, 없으면 마지막 상태를 유지합니다([No-data handling](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/configure-no-data-handling)). 실측에서 `inventory` alert는 07:22의 `no_data` 기록 한 건 뒤로 새 rule event가 없었고, 요약을 남길 때까지 Alerts 화면에 Active로 남았습니다. 로컬 반복 두 번에서는 입력이 끊긴 뒤 마지막 수집까지 18분 동안 새 이벤트 없이 열려 있었고, `no_data`만 `keep_last`로 바꾼 룰도 같았습니다.
- [두 번째 실험](#두-번째-실험)의 `delta`는 08:38에 수집이 끊겼습니다. `resolve`를 설정한 룰은 08:40:32에 `status: no_data`를 남기고 경보를 즉시 inactive로 전환했습니다. `rep1`과 `pst3`의 수신 요약에 모두 08:40 inactive가 있습니다. 수집이 끊겨 경보가 닫혔습니다. 문서상 [회복 지연](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/configure-rule-recovery)을 설정해도 `resolve`는 데이터가 없음을 처음 확인할 때 바로 닫습니다. 이 실험의 지연 설정은 0이었습니다. 로컬에서 `resolve`에 recovering 1을 더한 룰도 `no_data`를 기록한 평가에서 바로 inactive가 됐습니다. 같은 입력을 로컬에서 두 번 돌린 기록에서도 `delta`는 예정된 입력 중단 시각부터 1회차에 약 170초, 2회차에 약 149초 뒤 `no_data`와 함께 닫혔습니다.

`keep_last`가 거짓 회복은 막지만, 수집이 끊겼다는 사실을 따로 알려 주지는 않습니다. alert 상태가 active에 머물러 있고 status 변화가 없으니, 아래 알림 절의 `on_status_change` policy는 이 alert에 대해 더 이상 아무것도 보내지 않았습니다. 이때는 `no_data` 기록을 따로 봅니다. [데이터 유무 확인](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/configure-no-data-handling)은 조건을 위반하던 그룹이 더 이상 일치하지 않을 때 이뤄집니다. 정상 상태에서 수집이 끊기는 경우도 잡으려면 서비스별 마지막 입력 시각을 별도로 감시하세요. 실측에서 조회한 필드(`type`, `status`)로 만든 query입니다.

```esql
FROM .rule-events
| WHERE type == "alert" AND status == "no_data"
| STATS last_no_data = MAX(@timestamp) BY rule.id, group_hash
```

위 조회는 룰과 그룹별로 마지막 단절 기록을 보여 줍니다. 두 번째 실험의 [감시 룰](#rule-event를-읽는-감시-rule)은 한 룰만 골라 최근 5분의 `no_data` 건수를 셉니다.

## 알림: action policy와 workflow

첫 실험의 수신 index에 남은 알림은 두 건뿐이었습니다.

| 시각 | alert | payload의 `alert_status` |
| --- | --- | --- |
| 07:25:29 | `notes-96-ua-keep`의 `checkout` | `recovering` |
| 07:26:30 | `notes-96-ua-keep`의 `checkout` | `inactive` |

`checkout`의 pending과 active 알림은 수신 index에 없었습니다. `recovering`과 `inactive`는 구분해야 합니다. 전자는 회복을 확인하는 단계이고 경보는 후자에서 닫혔습니다. `inventory`는 수신 기록이 한 건도 없습니다. 아래 표는 `checkout` 경보의 Policy history입니다.

![Universal Alerting alert 상세의 Policy history 탭. 07:13:31과 07:14:26에 Failed와 workflow_not_found가, 07:15:26과 07:16:28에 Throttled가 보입니다.](../../../assets/detection/ua-policy-history.jpg)

| 시각 | outcome | 그때 alert 상태 |
| --- | --- | --- |
| 07:13:31 | Failed, `workflow_not_found` | pending |
| 07:14:26 | Failed, `workflow_not_found` | active |
| 07:15:26에서 07:24:27, 10번 | Throttled | active |
| 07:25:27 | Dispatched | recovering |
| 07:26:27 | Dispatched | inactive |

- Workflow가 준비된 07:16 이후에도 정책 이력에서 active 재발송은 확인되지 않았습니다. 로컬 반복 두 번의 수신 index에도 recovering과 inactive만 들어왔습니다. 다른 오류에서도 재시도하지 않는다고 일반화할 수는 없습니다.
- `on_status_change`는 status가 바뀔 때만 workflow를 호출합니다. 07:15부터는 status가 그대로라 Throttled였고, 다음 호출은 07:25에 recovering으로 바뀐 뒤였습니다. ECH 한 번의 Policy history에서는 pending, active, recovering, inactive로 바뀔 때마다 한 번씩 호출을 시도했습니다. 로컬 반복에서도 같았습니다.
- severity가 high에서 critical로 바뀐 것은 새 알림을 만들지 않았습니다. 문서도 이미 적용된 policy는 severity 변화로 다시 호출되지 않는다고 적고 있습니다. 다른 정책의 범위에 처음 들어가고 발송 조건도 충족하면 그 정책이 Workflow를 호출할 수 있습니다([About action policies](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/about-action-policies)).
- `inventory`도 07:13:31과 07:14:26에 같은 이유로 Failed였고, 07:22:30까지 Throttled가 이어진 뒤로는 기록이 없습니다. `keep_last`로 active에 머문 alert는 status가 바뀌지 않으니 policy가 다시 호출될 일이 없습니다.
- 회복 알림에 p95를 포함하려면 수신 본문의 `alerts[].data`에 그 값이 남는지 확인하세요. ECH 요약에는 이 필드가 없습니다. 값이 없으면 Workflow에서 해당 시간대의 원본을 조회하세요.

Failed의 이유는 `workflow_not_found` 말고도 `missing_api_key`, `workflow_disabled`, `schedule_error`, `license_not_supported`가 있습니다([Review action policy execution history](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/review-action-policy-execution-history)). Execution history 화면은 최근 24시간만 보여 줍니다. 더 길게 보거나 감시 rule을 만들려면 event log를 봅니다. 이번 실측에서는 아래 형태의 query로 `dispatch_failed`, `throttled`, `dispatched`, `unmatched` 기록을 확인했습니다.

```esql
FROM .kibana-event-log-*
| WHERE event.provider == "alerting_v2" AND @timestamp > NOW() - 1 hour
| STATS n = COUNT(*), first_seen = MIN(@timestamp), last_seen = MAX(@timestamp) BY event.action
```

ECH 한 번의 경보별 Policy history에서 Throttled는 `checkout`에 10번, `inventory`에 8번 표시됐습니다. 위 query로 센 `throttled`는 10건입니다. 로컬 반복 두 번에서도 10건이었고, 같은 기간 `.alert-actions`의 throttled `suppress`는 18건이었습니다. 두 경보에 같은 시각의 이력이 보여서 표시 횟수를 더한 18건과 로그 10건의 차이를 알림 누락으로 볼 수 없습니다. 알림을 받았는지는 수신처에서 확인하세요.

07:13:31부터 07:25:32까지 `unmatched`가 13건이었습니다. 라우팅 태그가 없는 `notes-96-ua-ignore`의 경보 시간대와 겹치지만, 이 집계에는 룰 ID가 없어 13건을 모두 그 룰에 귀속할 수 없습니다. 로컬 반복에서는 이벤트 로그의 `unmatched`가 13건과 14건이었고, 같은 기간 `.alert-actions`에는 ignore 룰의 `unmatched`가 그룹 둘을 합쳐 23건 남았습니다. 두 번째 환경의 2건은 keep 룰이 정책이 생기기 4초 전에 처음 평가돼 나온 것입니다. 이벤트 로그의 건수는 경보 수가 아니라 실행 단위로 보입니다. 해당 룰의 이벤트 로그 원본에서 `unmatched`를 찾았다면 라우팅 태그와 정책의 KQL 조건을 확인하세요.

[Execution history](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/review-action-policy-execution-history)가 비었다고 태그부터 바꾸지 마세요. 정책과 일치하지 않은 경보도, 정책을 평가하기 전에 제외된 경보도 여기에 나오지 않습니다. 해당 시각에 정책이 켜져 있었는지, 정책 자체가 일시 중지됐는지 확인하세요. 경보별로는 `.alert-actions`의 `suppress` 기록에서 `reason`을 읽고 [확인 처리, 경보 일시 중지, 수동 종료와 점검 범위](../03-silencing/)를 대조하세요. Dispatched가 있다면 Workflow 호출까지 확인한 셈입니다. 각 단계의 실행 결과와 수신처 기록을 이어서 확인하세요.

## 알리지 않고 남기는 rule

`kind: signal` rule은 조건을 만족한 행을 `.rule-events`에 `type: signal`로 남기기만 합니다. 실측에서 `checkout` 12건, `inventory` 9건이 남았고, episode와 severity는 없었습니다. 로컬 반복 두 번에서도 건수가 같았고 `.alert-actions` 기록은 없었습니다. 9.6.0은 `kind: signal`에 `state_transition`, 라우팅 태그, `recovery`, `no_data`를 넣으면 400으로 거부했습니다. Alerts 화면에 나오지 않고 action policy의 대상도 아닙니다.

Classic 룰의 알림 설정이 비어 있어도 당직자가 Alerts 화면에서 경보를 확인하고 종료한다면 `kind: alert`를 유지하세요. [일치 행만 기록](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/rule-event-field-reference)해도 되는 조건에만 `kind: signal`을 쓰고 Discover에서 조회하세요.

## 두 번째 실험

첫 실험에서 다루지 못한 네 가지를 같은 날 08:29부터 다시 돌렸습니다. `resolve`, 열린 alert를 다시 알리는 frequency, severity로 고른 policy, `.rule-events`를 읽는 rule입니다. 같은 실험에서 한 ack, snooze, maintenance window는 [03. 알림을 잠시 멈출 때](../03-silencing/)에 따로 정리했습니다.

| 항목 | 설정 |
| --- | --- |
| 서비스 | 5개 서비스에 08:31부터 08:55 직전까지 2,000 ms 초과 응답 시간을 설정했습니다. `gamma`는 4,000 ms를 넘었고 `delta`는 08:38부터 입력을 중단했습니다. |
| rule | `notes-96-ua2-main`. 첫 실험과 같은 조건(p95 > 2,000 ms), pending 0, recovering 0, `no_data: resolve`, routing tag `notes-96-ua2` |
| action policy | 같은 routing tag에 policy 네 개. 모두 같은 workflow를 호출하고, workflow는 받은 payload를 index에 씀 |
| 감시 rule | `.rule-events`를 읽는 rule 두 개. routing tag 없음 |

| policy | UI의 Notify per, Frequency | API의 `grouping.mode`, `throttle.strategy` |
| --- | --- | --- |
| `rep1` | Alert, Every evaluation | `per_alert`, `every_time` |
| `pst3` | Alert, On status change + repeat at interval 3분 | `per_alert`, `per_status_interval` |
| `int3` | Group(`data.service.name`), At most once every 3분. 08:46:50에 만듦 | `per_field`, `time_interval` |
| `crit` | Alert, On status change. match 조건 `severity: "critical"` | `per_alert`, `on_status_change` |

### 다시 알리기

workflow가 받은 알림의 시각(분)입니다. `i`가 붙은 것은 inactive 알림이고 나머지는 active 알림입니다. `beta` 경보는 08:38에 수동으로 닫혔고 08:39에 새 경보가 열렸습니다. 08:47:16에 `rep1` 정책만 일시 중지했습니다. 08:47부터 08:50까지 Workflow가 받은 `beta` 알림 중 `rep1`에서 온 것은 없습니다. `pst3`에서 보낸 `active` 알림은 08:50에 도착했습니다.

| policy | `delta`(08:38에 수집 끊김) | `beta` |
| --- | --- | --- |
| `rep1` Every evaluation | 31부터 39까지 매분, 40i | 31부터 37까지, 39부터 46까지, 51부터 56까지 매분, 57i |
| `pst3` repeat 3분 | 31, 35, 39, 40i | 31, 35, 39, 43, 46, 50, 54, 57i |

- `pst3`의 반복 간격은 3분으로 설정했습니다. `beta`의 active 알림은 08:43과 08:46에 이어 08:50과 08:54에 기록됐습니다. 분 단위로 보면 간격이 3분, 4분, 4분입니다. 초 단위 실행 시각이 없어 간격이 달라진 원인을 이 표에서 읽을 수는 없습니다. 같은 설정을 로컬에서 두 번 돌린 [기록](https://github.com/Munsik/engineering-notes/blob/bad136f1ac24ca598809cc163ead56033f76536f/labs/detection/universal-alerting/rerun-local/results/exp1-reanalysis.json)에서는 `beta`의 반복 간격이 한 번 180초였고 나머지는 237~244초였습니다. 3분 반복도 1분 주기의 평가 시점에 맞춰 보내므로 실제 간격은 4분이 될 수 있습니다.
- `delta`는 `pst3`에서 08:39에 active, 08:40에 inactive로 기록됐습니다. 상태가 바뀌자 3분이 지나기 전에 알림이 왔습니다. `rep1`에서는 active가 기록된 분이 9개, inactive가 기록된 분이 1개였습니다.
- [공식 문서](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/action-policy-reference)는 Alert에도 `At most once every…`를 제시합니다. ECH 9.6.0 실험 요약에는 `int3`를 `per_alert`로 만들 때 HTTP 400이 기록됐습니다. Kibana v9.6.0 [정책 스키마](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/packages/shared/response-ops/alerting-v2-schemas/src/action_policy_data_schema.ts#L169-L246)는 `per_alert`에 `on_status_change`, `per_status_interval`, `every_time`만 허용하고 `time_interval`은 거부합니다. 요청과 응답 원본이 없어 이 검증이 400의 원인이었는지는 확인이 필요합니다. 로컬 9.6.0 두 환경에서 같은 조합은 `Strategy "time_interval" is not valid for grouping mode "per_alert"`와 함께 400이었고, `per_field`로만 바꾸면 만들어졌습니다. 서비스별 제한은 Group으로 설정했습니다. 개별 alert를 주기적으로 다시 알릴 때는 `On status change + repeat at interval`로 시험하세요.

**같은 분에 같은 알림이 두 번 왔을까요?** [수신 요약](https://github.com/Munsik/engineering-notes/blob/main/labs/detection/silencing/results/ech-9.6.0.json)에서 `rep1`의 서비스별 수신 분을 세면 19 + 22 + 19 + 10 + 20 = 90입니다. `notified`는 97건입니다. [수집 query](https://github.com/Munsik/engineering-notes/blob/main/labs/detection/silencing/08-results.console)는 수신 시각을 [`VALUES`](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/values)로 모아 같은 값을 하나로 합칩니다. 저장한 표에는 분까지만 남았고 발송 집계에는 종료 시각이 없습니다. 차이 7건을 중복으로 셀 수 없습니다. 같은 입력의 로컬 기록 하나에서는 87건이 서비스-분 60개에 들어갔지만 같은 경보·상태·이벤트를 두 번 받은 경우는 없었습니다. 1분 주기의 호출 두 번이 정각 전후에 같은 분으로 들어간 것입니다.

[가상 수신 기록 두 개](https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/notifications.py)를 만들어 보니 같은 구간에 호출마다 한 번씩 받았다고 가정해도 08:54에 4건을 받은 경우와 8건을 받은 경우 모두 위 숫자가 나왔습니다. 중복을 판정하려면 시작과 종료 시각을 맞추고 정책, 실행 ID, alert ID와 상태를 수신처의 개별 기록에 연결하세요. 같은 alert의 회복 알림은 새 상태 전환입니다. [두 차례의 추가 집계](https://github.com/Munsik/engineering-notes/blob/0746ab75ba92f75aa474564830df88f046c0ea04/labs/editorial-103/observations/README.md)에서도 가상의 수신 기록 7건을 1분씩 옮기자 두 합계는 그대로였습니다. 메시지를 실제로 보내지는 않았습니다.

### Group으로 묶은 회복 알림

`int3`는 `data.service.name`별로 묶어 3분에 한 번까지 보내도록 설정했습니다. `alpha`, `beta`, `gamma`는 46, 50, 54분에 active 알림이 기록됐습니다. 08:50까지 알림을 잠시 멈춘 `eps`는 50, 54분에 기록됐습니다.

08:57에 네 서비스의 룰이 회복됐습니다. `int3`의 분 단위 표에는 inactive 표시가 하나 있습니다. [그룹 정책](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/action-policy-reference)은 같은 필드 값을 가진 alert를 묶어 워크플로를 호출할 수 있습니다. 개별 수신 본문이 없어 여기서 어떤 alert가 한 묶음이었는지는 확인할 수 없습니다. 로컬 기록 두 개에서는 회복 알림이 수신 본문 하나에 네 서비스의 inactive를 함께 담아 왔습니다. 두 기록 모두 회복 이벤트의 `data`가 비어 있었습니다.

서비스마다 복구 티켓을 닫아야 한다면 수신 본문에서 alert별로 원래 사건과 연결할 키가 남는지 시험하세요. 연결되지 않는 티켓은 자동으로 닫지 말고 개별 alert 단위로 회복 알림을 받아 다시 대조하세요.

### severity로 고른 policy

`crit`는 `gamma`가 08:31에 열릴 때 한 번 보냈고, 08:57에 회복될 때는 보내지 않았습니다. 그 사이 `.alert-actions`에는 이 policy로 throttled `suppress`가 23건 남았습니다. 로컬 기록 두 개에서도 열릴 때 한 번만 받고 회복은 받지 않았습니다(throttled 20건, 21건). 회복 event에는 severity가 없어 `severity: "critical"` 조건에 걸리지 않습니다. [Action policy reference](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/action-policy-reference)도 회복 중에는 severity가 없어서 severity로 고른 policy는 열린 alert에만 적용된다고 적고 있습니다. critical만 다른 곳으로 보내는 policy를 두면 닫힘은 그 경로로 오지 않으니, 회복을 받는 policy를 하나 더 둡니다.

### rule event를 읽는 감시 rule

`.rule-events`를 query하는 `kind: alert` rule 두 개를 1분마다 돌렸습니다. 하나는 앞 절의 `no_data` 기록을, 하나는 오래 열린 alert를 봅니다.

```json
PUT kbn:/api/alerting/v2/rules/notes-96-ua2-meta-nodata
{
  "kind": "alert",
  "metadata": { "name": "notes-96 ua2 no_data watch", "tags": ["notes-96"] },
  "time_field": "@timestamp",
  "schedule": { "every": "1m", "lookback": "5m" },
  "query": {
    "base": "FROM .rule-events | WHERE rule.id == \"notes-96-ua2-main\" AND status == \"no_data\" | STATS no_data_events = COUNT(*) BY group_hash",
    "breach": { "segment": "WHERE no_data_events > 0" }
  },
  "grouping": { "fields": ["group_hash"] },
  "recovery": { "strategy": "no_breach" },
  "no_data": { "strategy": "ignore" }
}
```

오래 열린 alert 감시 rule은 lookback 10분에 `type == "alert" AND episode.status == "active"`인 기록을 `group_hash`별로 세고, 8건 이상이면 조건을 만족하게 했습니다.

| 감시 룰 | 원래 경보의 기록 | 감시 결과를 해석할 때 확인할 점 |
| --- | --- | --- |
| `no_data` 감시 | `delta`에 08:40:32 `no_data` 한 건 | 5분 범위에서 이벤트가 빠져도 수집 재개 여부는 별도로 확인 |
| 오래 열린 경보 감시 | `beta`는 08:38에 닫혔다가 08:39에 새 경보가 열림 | 같은 그룹의 새 경보가 10분 범위에 섞이는지 확인 |

- [저장된 조회문](https://github.com/Munsik/engineering-notes/blob/7f1a678057224575c8d19ce1936b1246b50a519b/labs/detection/silencing/08-results.console)은 감시 룰의 상태를 조회하지만, 결과 요약에는 감시 룰별 실행 내역이 없습니다. 로컬 기록 두 개에서 두 감시 룰은 경보를 열었지만 라우팅 태그가 없어 `.alert-actions`에 `unmatched`로만 남았습니다. 감시 경보를 받으려면 정책을 연결하세요.
- [Kibana API](https://www.elastic.co/docs/api/kibana/operation/operation-post-alerting-v2-rules)에서 `kind: alert`를 쓸 때는 `recovery`와 `no_data`를 지정합니다.
- 최근 5분의 `no_data` 이벤트가 0건이 되어도 입력이 돌아왔다고 단정하지 마세요. 수집 담당자는 마지막 정상 입력 이후의 원본 기록을 확인하고, 새 입력이 없다면 조사 건을 열어 두세요.
- 감시 룰에서 `group_hash`를 찾았다면 원래 룰의 ID와 함께 조회하세요. 다른 룰에서도 같은 그룹 값이 나타날 수 있습니다.
- `beta`처럼 경보가 다시 열릴 때는 `episode.id`로 나눠 각각의 지속 시간을 확인하세요. 그룹 합계만으로 한 경보가 계속 열려 있었다고 볼 수 없습니다.
- 감시 룰도 어느 정책이 받을지 정하고 라우팅 태그를 확인합니다. 매칭되지 않은 기록이 있다면 먼저 룰 ID로 나눠 봅니다. 같은 시간대의 다른 룰도 함께 집계될 수 있습니다.

### event log와 `.alert-actions`의 건수

08:29 UTC부터 집계한 [두 번째 실험의 저장 결과](https://github.com/Munsik/engineering-notes/blob/main/labs/detection/silencing/results/ech-9.6.0.json)에서 `alert_actions_counts_since_0829`를 정책별로 더했습니다.

| 기록 | 정책별 건수 | 합계와 해석 |
| --- | --- | --- |
| `fire` | 1 + 19 + 36 + 97 | 153건, alert 단위 |
| `notified` | 1 + 16 + 36 + 97 | 150건, workflow 호출 단위 |
| `suppress` 중 throttled | 23 + 32 + 74 | 129건, ack 등 다른 억제 사유 제외 |

차이는 모두 `int3`에서 나왔습니다. `fire` 19건과 `notified` 16건입니다. 네 alert를 한 번에 보냈다면 차이가 3건이 되지만, 두 개씩 세 번 묶어도 차이는 같습니다. 3건이 누락됐다고 판단하거나 특정 회복 알림에 차이를 귀속하려면 개별 수신 기록이 필요합니다. 로컬 기록 두 개에서는 `int3`의 `fire` 15건과 `notified` 12건의 차이 3건이 네 서비스의 회복을 묶은 수신 하나와 맞았습니다.

[실행 이력](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/review-action-policy-execution-history)은 정책별 dispatcher 실행 단위입니다. 같은 구간의 실행별 원본과 `unmatched` 합계는 요약에 없어 두 기록의 비율을 계산하지 않았습니다. [별도 로컬 시험](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/events.json)에서는 `unmatched` 10건이 모두 `notes-96-ua-ignore`에서 나왔습니다. 2026-12-27 반복에서도 라우팅 태그만 뺀 룰에서만 `unmatched`가 나왔습니다. [억제 사유 확인](../03-silencing/)으로 이어집니다.

## 옮기는 순서

1. Classic 룰마다 당직자가 쓰는 기능을 적으세요. 일치 행만 필요하면 signal을 검토하세요. Anomaly Detection 등 전용 기능을 대체할 수 있는지는 확인이 필요합니다. 그동안 해당 룰은 Classic에 남겨 두세요.
2. 새 룰을 켜기 전에 같은 공간에서 켜진 [알림 정책](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/about-action-policies)의 범위와 목적지를 모두 확인하세요. Kibana는 각 정책을 독립적으로 평가합니다. 시험용 라우팅 태그를 붙여도 범위가 비어 있는 운영 정책은 알림 대상인 시험 경보에도 적용됩니다. 운영 호출을 배제할 수 없으면 [별도 공간](https://www.elastic.co/docs/explore-analyze/alerting/esql/setup)에서 시험용 수신처만 연결하세요.
3. 기존 호출 경로를 유지하세요. 시험용 connector와 Workflow를 먼저 만들고 수동 실행으로 수신을 확인하세요. 그다음 정책을 만들고 마지막에 룰을 켜세요.
4. 두 룰에 같은 합성 입력을 주고 같은 시간대의 Universal `.rule-events`와 Classic `.alerts-*`를 대조하세요. 그룹별로 연속 위반 횟수와 활성·종료 시각을 적으세요. 시험 경보의 Policy history와 수신처 기록을 연결하고, 예상 밖의 정책도 실행됐는지 확인하세요. 경보 상태가 같은데 알림 수가 두 배라면 전환을 보류하세요. 같은 경보를 여러 정책이 보냈는지, 예정된 반복 알림인지 수신 시각과 정책별 이력으로 구분하세요.
5. 장기 장애의 [반복 알림](#다시-알리기)이 필요하면 Notify per Alert에서 `On status change + repeat at interval`을 시험하고 실제 수신 간격을 확인하세요. [심각도 조건](#severity로-고른-policy)으로 critical만 보내면 회복을 받는 정책도 필요합니다.
6. 당직자와 시험 시각을 정하고 운영 경로에서 시험 입력으로 새 경보를 활성화한 뒤 정상값을 보내 자동 회복을 확인하세요. [수동 종료](../03-silencing/)는 알림을 막을 수 있어 이 시험을 대신할 수 없습니다. 아래 예시처럼 룰·그룹·경보 ID별로 필요한 상태와 목적지, 정책 실행 결과와 수신 시각을 기록하세요. 하나라도 확인하지 못하면 기존 경로를 유지하고 해당 구간을 다시 시험하세요.

첫 실험에서 `notes-96-ua-keep`의 `checkout`을 대조한 예입니다. 수신처는 Workflow가 기록한 시험용 index입니다.

| 상태 | 정책 이력(UTC) | 시험 수신처(UTC) |
| --- | --- | --- |
| 장애 발생 `active` | 07:14:26 Failed | 기록 없음 |
| 회복 확인 중 `recovering` | 07:25:27 Dispatched | 07:25:29 |
| 경보 종료 `inactive` | 07:26:27 Dispatched | 07:26:30 |

수집 재개는 별도로 시험하세요. 한 서비스에서만 입력을 끊었다가 기준치를 넘는 값으로 재개한 뒤 정상값을 보내세요. 재개 후 첫 원본, 그 입력을 포함한 평가의 p95와 경보 상태, 정상값이 반영된 뒤의 회복 통지를 대조하세요. `delta`처럼 `no_data`로 닫힌 기록은 정상값으로 회복한 사례에서 제외하세요. 이 재개 절차는 제안이며 실측 결과는 확인이 필요합니다.

Elastic Stack에서 룰의 Elasticsearch API key에는 발급 시점의 권한이 남습니다. 소유자의 역할을 변경해도 기존 키에 반영되지 않습니다. 룰 조회가 실패하면 룰 실행 이력을 확인하세요. 정책에 저장된 키가 없으면 `missing_api_key`, 저장한 키가 삭제되거나 바뀌면 `schedule_error`가 발생할 수 있습니다. Workflow도 정책의 키로 실행되므로 발송 이력이 있어도 각 단계의 성공 여부를 확인하세요. [Universal Alerting의 실행 권한](https://www.elastic.co/docs/explore-analyze/alerting/esql/manage/authorization)과 [Classic의 API key 관리](../../change/05-kibana-objects/#rule과-api-key)를 구분하세요.

Universal Alerting을 켜면 Observability의 Alerts 화면이 두 시스템의 alert를 함께 보여 주는 새 화면으로 바뀝니다. Classic만 보던 예전 화면이 필요하면 space 설정 `alerting:v1:showV1ObservabilityAlertsTable`을 켭니다([Set up](https://www.elastic.co/docs/explore-analyze/alerting/esql/setup)).

## 상태 변화와 수신 건수가 달랐습니다

로컬 9.6.0의 한 환경에서 한 번, 두 서비스를 차례로 시험했습니다. 첫 서비스의 입력은 5,000 ms 16건과 100 ms 16건, 두 번째는 각각 14건과 16건입니다. 룰은 1분마다 최근 2분을 조회했습니다. 그룹별 `breached / recovered` 이벤트는 두 그룹 모두 keep_last 4/2, ignore 4/1, signal 4/0이었습니다. keep_last와 ignore 룰은 회복 지연, 데이터 부재 처리, 라우팅 태그가 함께 다릅니다. keep_last에만 라우팅 태그를 붙였습니다.

해당 정책의 그룹별 집계에서 `fire` 4건과 `notified` 4건, 억제 2건을 확인했습니다. `fire`는 경보별 발송, `notified`는 Workflow 호출을 셉니다. 수신 기록 8건에는 시각과 정책 ID만 남아 있어 개별 발송과 연결할 수 없습니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [signal-input.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/signal-input.json) · [notifications.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/notifications.json)

## 같은 그룹에 네 번 통지된 이유

로컬 9.6.0에서 두 룰에 `keep_last`, `per_alert`, `on_status_change`를 적용했습니다. 두 서비스에 각각 10초 간격으로 5,000 ms 14건과 100 ms 20건을 입력했습니다. 두 룰은 같은 입력을 평가했고 pending과 recovering 횟수를 함께 바꿨습니다. 한 환경에서 서비스별로 관측한 상태를 원인 이벤트 시각 순으로 정렬했습니다.

| pending / recovering | 서비스 1 | 서비스 2 |
| --- | --- | --- |
| 1 / 1 | pending → active → recovering → inactive | pending → active → recovering → inactive |
| 0 / 0 | active → inactive | active → inactive |

수신 문서 12건에는 `group_hash` 2개와 `payload.id` 4개가 있었습니다. 그룹과 상태만 묶으면 조합은 8개입니다. 룰 ID까지 구분하면 12개입니다. 두 룰이 같은 그룹의 active와 inactive를 각각 보냈기 때문입니다. 룰 ID, 그룹, 이벤트 시각, 경보 ID와 상태를 대조하니 전환마다 수신 기록이 한 건씩 있었습니다. 같은 상태가 반복될 수도 있으므로 이 조합의 개수를 일반적인 중복 판정 기준으로 쓰지 마세요.

수신량이 많으면 [상태 전환](https://www.elastic.co/docs/explore-analyze/alerting/esql/system-overview)과 전송 재시도를 분리해 보세요. 담당자 호출이 목적이라면 Workflow에서 active만 전달하고 복구는 별도 처리하세요. 발송 건수가 줄어도 장애 탐지가 더 정확하다는 뜻은 아닙니다.

[실험 조건과 검산](https://github.com/Munsik/engineering-notes/tree/main/labs/controlled) · [inputs.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/inputs.json) · [events.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/events.json)

[수신 내역을 한 건씩 가려 봤습니다](https://github.com/Munsik/engineering-notes/tree/f9c62329b732990173fb51b71840e2089eb98558/labs/editorial-103/labels-and-events). 발송 동작과 룰 이벤트를 먼저 연결하면 매번 수신을 확인할 수 없는 전환이 한 건 남습니다. 실제로 전송이 실패했는지, 수신 기록만 빠졌는지는 구분할 수 없습니다. 기존 기록을 대조한 이 시험과 별도로, 시각을 고정해 합성 입력을 두 번 생성했습니다. 두 번 모두 642건이었습니다.

수신 기록이 12건이면 전환 12건을 모두 확인한 걸까요? [계산 스크립트](https://github.com/Munsik/engineering-notes/blob/bad136f1ac24ca598809cc163ead56033f76536f/labs/detection/universal-alerting/rerun-local/copy_check.py)로 두 번 다시 계산했습니다. [수신 원본](https://github.com/Munsik/engineering-notes/blob/cdaecbfdaf6ba485a8e9818e210b2f49bc356507/labs/controlled/results/events.json)의 복사본에서 같은 그룹의 서로 다른 두 룰이 보낸 `active` 기록을 골랐습니다. 다섯 번째 수신을 두 번째 수신의 복사본으로 바꿔도 그룹별·상태별 건수는 그대로였습니다. 전환별로 맞추면 한 건은 수신을 확인할 수 없고 다른 한 건은 두 번 나옵니다. 실제 재전송이 있었다는 뜻은 아닙니다.

[기존 룰을 중지할 조건](#key-takeaway)

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**장애 발생 알림이 빠졌다면 Classic 룰을 계속 켜 두세요.**

Classic과 `keep_last` 룰은 모두 07:14에 `checkout` 경보를 활성화했지만 새 경로의 첫 수신은 07:25:29의 `recovering`이었습니다. 당직자는 [시험 전에 운영 호출 가능성을 확인](#옮기는-순서)하세요. 운영 경로를 시험할 때는 같은 경보의 발생·회복 알림을 정책 이력과 수신처 기록에서 대조하세요. 수집 단절과 재개도 시험하고, 필요한 알림을 모두 확인한 뒤에만 기존 룰을 끄세요.

</aside>

| 질문 | 기준 |
| --- | --- |
| alert delay를 어떻게 옮기나 | 이 시험에서는 Classic `alert_delay.active: 2`와 Universal `pending.count: 1` 모두 두 번째 연속 위반에서 활성화됐습니다. 시간 조건과 실행 주기를 따로 확인하세요 |
| 닫힐 때 흔들리면 | recovering count보다 recovery 조건(`recovery.strategy: condition`)으로 여유를 둡니다 |
| 수집이 끊길 수 있는 데이터면 | `keep_last`로 거짓 회복을 막고, `no_data` 기록을 따로 봅니다 |
| 끊기면 닫혀도 되는 데이터면 | `resolve`. 빈 큐에서 기록이 사라지고 수집 상태를 따로 확인하는 경우. 닫힐 때 `no_data`가 남아 회복과 구분됩니다 |
| 통지가 필요 없으면 | 일치 행만 필요하면 `kind: signal`, Alerts 화면에서 경보를 관리하면 `kind: alert` |
| 알림이 왜 안 왔나 | Policy history에서 Failed와 Throttled를 확인하세요. 실행 이력이 비면 점검 등 제외 사유와 이벤트 로그의 `unmatched`를 확인하세요 |
| 오래 열린 alert를 다시 알리려면 | Alert 단위로 `On status change + repeat at interval`을 설정하고 반복 알림과 회복 알림을 각각 대조합니다 |
| critical만 따로 보내면 | 회복 event에는 severity가 없어 그 policy로는 닫힘이 오지 않습니다. 회복을 받는 policy를 함께 둡니다 |
| 수집 단절을 알리려면 | `no_data` 감시 룰의 수신 경로를 시험하세요. 감시 경보가 닫혀도 새 입력을 확인하기 전까지 복구 판단은 보류하세요 |
| 옮긴 뒤 무엇을 확인하나 | open 알림까지 실제로 받는지. 회복 알림만으로는 부족합니다 |
