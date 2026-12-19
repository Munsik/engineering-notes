---
title: "Elasticsearch와 Kibana audit log로 조회 이력 추적하기"
description: "누가 어떤 데이터에 접근했는지 확인하려면 조회와 권한 변경을 각각 시험하고 두 audit log에 남은 이벤트를 대조합니다. 요청 본문을 남기기 전에 민감정보 노출 범위를 확인합니다."
related:
  - access/05-security-review
  - access/01-roles-and-spaces
  - operations/09-offline-diagnostics
sidebar:
  label: 03. audit log
  order: 3
---

감사 담당자가 특정 문서를 누가 읽었는지 묻습니다. 로그인 기록은 있고 검색 요청도 남아 있습니다. 그 문서가 실제 응답에 들어갔는지까지 답할 수 있을까요? 필요한 증거부터 정해야 감사 로그의 수집 범위와 보관 기간을 고를 수 있습니다.

:::note[정정 · 2026년 12월 19일]
인덱스 이름을 펼친 뒤의 행 수를 이벤트 수로 잘못 표시했습니다. 일치하는 행과 요청 ID가 없는 행을 따로 세도록 고쳤습니다.
:::

:::note[기준]
- Elasticsearch, Kibana 9.x 기준입니다. 공식 문서는 2026년 11월에 다시 확인했습니다. 9.5에서 활성화 방법이 바뀌어 버전별로 적었습니다.
- Elasticsearch audit은 Elastic Cloud Hosted 9.5.5 lab에서 켜고 실제 event로 확인했습니다. `PUT _cluster/settings`로 audit을 켜고, Logs and metrics 전송 대상을 같은 deployment로 지정했습니다. 기존 감사 쿼리 네 개는 이 이벤트로 실행했습니다. 아래에서 수정한 집계는 9.6.0의 합성 데이터로 따로 시험했습니다. 인증 실패는 Kibana 로그인 화면에서 비밀번호를 틀려 만들었습니다. Kibana audit은 켜지 않았습니다. 수정한 예제는 [`labs/access/03-audit-log.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/access/03-audit-log.console)에 있습니다.

자체 구축용 [구독표](https://www.elastic.co/subscriptions)에서 Elasticsearch와 Kibana의 audit logging은 Basic에 포함되지 않습니다. ECH에서는 [배포별 활성화 절차](https://www.elastic.co/docs/deploy-manage/security/logging-configuration/enabling-audit-logs)와 실제 구독을 확인하세요.
:::

[핵심 판단](#key-takeaway)

## Elasticsearch audit과 Kibana audit

두 audit은 따로 켜고 따로 남습니다.

| | Elasticsearch audit | Kibana audit |
| --- | --- | --- |
| 남기는 것 | 인증 성공과 실패, index와 API 접근 허용과 거부, 사용자, role, API key 변경 | Kibana에서의 로그인, saved object(dashboard, rule, case 등) 조회와 변경, space 접근 |
| 위치 | 노드마다 `<clustername>_audit.json` | Kibana 인스턴스마다 audit log 파일 |
| 켜는 설정 | `xpack.security.audit.enabled` | `xpack.security.audit.enabled`(kibana.yml) |
| event 목록 | [Elasticsearch audit events](https://www.elastic.co/docs/reference/elasticsearch/elasticsearch-audit-events) | [Kibana audit events](https://www.elastic.co/docs/reference/kibana/kibana-audit-events) |

Kibana 화면에서 Discover로 데이터를 조회하면, Kibana가 사용자를 대신해 Elasticsearch에 검색을 보냅니다. 데이터 조회 기록은 Elasticsearch audit의 `access_granted`에 그 사용자 이름으로 남습니다. Kibana audit에는 어떤 dashboard를 열었는지가 남습니다. "누가 무엇을 봤는가"에 답하려면 둘 다 켭니다.

## 켜는 방법

| 버전 | Elasticsearch | Kibana |
| --- | --- | --- |
| 9.4 이하 | `elasticsearch.yml`에 설정하고 노드 재시작 | `kibana.yml`에 설정하고 재시작 |
| 9.5 이상 | cluster update settings API로 재시작 없이 켜고 끔 | 9.4 이하와 같음 |

```json
PUT _cluster/settings
{
  "persistent": {
    "xpack.security.audit.enabled": true
  }
}
```

ECH에서는 Cloud 콘솔의 deployment 편집 화면에서 Elasticsearch와 Kibana의 user settings에 `xpack.security.audit.enabled: true`를 넣습니다. plan 변경이 돌고, audit log는 deployment의 logging 대상으로 지정한 monitoring deployment로 갑니다([Enable audit logging](https://www.elastic.co/docs/deploy-manage/monitor/stack-audit-logging/enabling-audit-logs)). 순서는 monitoring deployment 준비, logs and metrics 전송 설정, audit 켜기입니다.

ECH 9.5.5 lab에서 실제로 해 본 결과는 이렇습니다.

- Elasticsearch audit은 위 `PUT _cluster/settings`로도 켜졌습니다. 재시작은 없었습니다.
- logs and metrics 전송을 켜기 전에는 audit을 켜도 cluster 안에 아무것도 남지 않았습니다. 노드의 audit 파일은 사용자가 열어 볼 수 없습니다.
- 전송 대상을 같은 deployment로 지정하자 `elastic-cloud-logs-9` data stream이 생겼고, audit event는 `event.dataset: elasticsearch.audit`로 1분 안에 들어왔습니다. Filebeat의 Elasticsearch module(`fileset.name: audit`)이 수집하므로 필드 이름은 Elastic Agent integration과 같습니다.
- 운영에서는 별도 monitoring deployment로 보냅니다. 같은 deployment로 보내면 운영 cluster 관리자가 자기 기록을 지울 수 있습니다.

lab의 노드 설정을 보면 audit은 꺼져 있었지만 ignore filter는 미리 들어 있었습니다. Cloud 내부 관리 계정(`found-internal-*`, `cloud-internal-*`, `autoops-agent` 등)의 event를 남기지 않는 설정입니다. 켜자마자 내부 계정 event로 log가 넘치지 않게 미리 넣어 둔 설정으로 보입니다.

그래도 양은 많았습니다. 켠 뒤 몇 분 동안 쌓인 event 2만 2천여 건 가운데 약 70%가 Kibana의 service account `elastic/kibana`였습니다. 기본 ignore 목록에는 예전 Kibana 계정 이름(`found-internal-kibana4-server`)만 있고 이 계정은 없습니다. 이 계정을 ignore policy로 빼면 양은 크게 줄지만, Kibana가 자기 권한으로 하는 작업(task manager, saved object, field 목록 조회)이 기록에서 빠집니다. 사용자가 Kibana에서 조회한 데이터는 그 사용자 이름으로 따로 남습니다. lab에서도 ES|QL 조회는 SAML로 로그인한 사용자 이름으로 남았습니다. 저는 처음에는 빼지 않고 한 달 정도 양을 본 뒤 정합니다.

## 무엇을 남길지

기본으로 남는 event는 `access_denied`, `access_granted`, `anonymous_access_denied`, `authentication_failed`, `connection_denied`, `tampered_request`, `run_as_denied`, `run_as_granted`, `security_config_change`입니다([Auditing settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/auding-settings)).

`access_granted`가 양의 대부분을 차지합니다. 요청 하나가 여러 노드에서 여러 event를 만들기 때문입니다. 줄이는 방법은 두 가지입니다.

| 방법 | 설정 | 쓰는 경우 |
| --- | --- | --- |
| event 종류로 | `xpack.security.audit.logfile.events.exclude` | 특정 종류 전체가 필요 없을 때 |
| 주체와 대상으로 | `xpack.security.audit.logfile.events.ignore_filters.<정책>.users`, `.realms`, `.roles`, `.indices`, `.actions` | 수집 계정, 모니터링 계정처럼 양이 많고 감사 대상이 아닌 주체를 뺄 때 |

```json
PUT _cluster/settings
{
  "persistent": {
    "xpack.security.audit.logfile.events.ignore_filters.ingest.users": ["svc-fleet-output", "svc-logstash"],
    "xpack.security.audit.logfile.events.ignore_filters.ingest.indices": ["logs-*", "metrics-*"]
  }
}
```

ignore policy는 조건을 모두 만족하는 event만 뺍니다. 위 설정은 "수집 계정이 logs, metrics에 쓰는 event"만 빼고, 같은 계정이 다른 index에 접근하면 남깁니다. `security_config_change`(사용자, role, API key 변경)는 ignore policy로 뺄 수 없습니다. 다만 `events.exclude`로 종류 전체를 빼면 남지 않습니다([Logfile audit events ignore policies](https://www.elastic.co/docs/deploy-manage/monitor/stack-audit-logging/logfile-audit-events-ignore-policies)). 이 event가 exclude 목록에 들어가지 않았는지 점검 항목에 넣습니다.

### 요청 본문

`xpack.security.audit.logfile.events.emit_request_body: true`면 REST 요청 본문이 event에 들어갑니다. "무엇을 검색했는가"까지 남길 수 있지만 두 가지를 감안합니다.

- 검색어 자체가 개인정보일 수 있습니다. 공식 문서도 요청 본문에 민감한 데이터가 평문으로 남을 수 있다고 경고합니다(보안 API의 비밀번호는 걸러짐). audit log의 접근 권한을 데이터 자체만큼 좁혀야 합니다.
- 양이 크게 늘어납니다. bulk 색인 요청까지 본문이 남으므로, 수집 계정을 ignore policy로 먼저 뺍니다.

## 어디에 두고 얼마나 보관할지

| 항목 | 권하는 구성 |
| --- | --- |
| 저장 위치 | 운영 cluster가 아닌 별도 monitoring cluster나 SIEM. 운영 cluster 관리자가 자기 기록을 지울 수 없게 |
| 수집 | self-managed는 Elastic Agent의 Elasticsearch integration으로 audit log 파일을 수집. ECH는 logging 대상 deployment로 자동 전송 |
| 보관 | 내부 규정과 법적 요구(예: 접속 기록 보관 기간)에 맞춘 ILM. 오래된 기록은 frozen tier와 searchable snapshot으로 비용을 줄이면서도 검색 가능하게 유지 |
| 접근 권한 | 감사 담당 role만 read. 운영자 role에는 주지 않음 |
| 무결성 | snapshot을 별도 저장소에 두고, audit index에 대한 delete 권한을 감사 담당에게도 주지 않음 |

## 감사 질문을 query로

감사 담당자가 자주 묻는 질문을 미리 query로 만들어 둡니다. 아래는 Elastic Agent의 Elasticsearch integration으로 수집한 audit log를 가정한 query입니다. 필드 이름은 integration의 ingest pipeline과 field 정의(elastic/integrations의 `elasticsearch` 패키지 `data_stream/audit`, 2026년 12월 main 브랜치)로 확인했습니다.
ECH에서는 `FROM` 줄만 바꿉니다. 필드 이름은 같고, ECH 9.5.5 lab에서 이렇게 바꿔 돌렸습니다.

```sql
FROM elastic-cloud-logs-*
| WHERE event.dataset == "elasticsearch.audit"
```

integration을 거치면 원본 audit event의 필드가 이렇게 바뀝니다.

| 원본 audit event | integration으로 수집한 문서 | 메모 |
| --- | --- | --- |
| `event.type`(`transport`, `rest`, `security_config_change` 등) | `elasticsearch.audit.layer` | `event.type`에는 다른 값이 들어감 |
| `event.action`(`access_granted`, `put_role` 등) | `event.action` | |
| `action`(transport action 이름) | `elasticsearch.audit.action` | 예: `cluster:admin/xpack/security/role/put` |
| `request.id` | `elasticsearch.audit.request.id` | 같은 요청의 event끼리 묶는 키 |
| 변경 대상 사용자(`put.user.name`, `change.disable.user.name` 등) | `user.name` | 변경한 사람이 아님 |
| `put` 아래의 변경 내용 | 지워짐 | 원문은 `message`에 남음 |

```sql
// 특정 index에 접근한 사용자와 요청 수(지난 7일)
FROM logs-elasticsearch.audit-*
| WHERE @timestamp > NOW() - 7 days AND event.action == "access_granted"
| MV_EXPAND elasticsearch.audit.indices
| WHERE elasticsearch.audit.indices LIKE "logs-hr-*"
| STATS requests = COUNT_DISTINCT(elasticsearch.audit.request.id), matched_rows = COUNT(*), missing_rows = COUNT(*) WHERE elasticsearch.audit.request.id IS NULL BY user.name
| SORT requests DESC
```

`elasticsearch.audit.indices`는 요청 하나가 여러 index를 건드리면 값이 여러 개입니다. ES|QL은 따로 적지 않은 함수가 다중 값에 `null`을 돌려준다고 설명하므로([Multivalued fields](https://www.elastic.co/docs/reference/query-languages/esql/esql-multivalued-fields)), `MV_EXPAND`로 펼친 뒤 거릅니다.

한 이벤트가 조건에 맞는 인덱스 두 개를 가리키면 `matched_rows`에 두 번 들어갑니다. [9.6.0에서 합성 이벤트 4건으로 두 번 시험](https://github.com/Munsik/engineering-notes/tree/a20f199b7ceb5ad15bfe1b7b6d373e23b530c830/labs/editorial-103/counting)했더니 매번 5행이 남았습니다. 요청 ID가 없는 행은 1개였고 나머지 4행에서 구별되는 ID는 2개였습니다. ID가 없는 행이 어느 요청에 속하는지는 이 집계로 알 수 없습니다.

[COUNT_DISTINCT](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/count_distinct)의 기본 정밀도 기준은 3,000입니다. 그 아래에서도 정확한 개수가 보장되지는 않습니다. 전수 감사에서는 원본 요청 ID 목록과 대조하고, ID가 없는 이벤트는 별도로 추적하세요.

```sql
// 권한 변경 기록(사용자, role, role mapping, API key)
FROM logs-elasticsearch.audit-*
| WHERE @timestamp > NOW() - 30 days AND elasticsearch.audit.layer == "security_config_change"
| KEEP @timestamp, event.action, user.name, elasticsearch.audit.request.id, message
| SORT @timestamp DESC
```

이 query의 `user.name`은 변경된 사용자입니다. role, role mapping, API key를 바꾼 event에는 `user.name`이 비어 있습니다. 바뀐 role 이름은 integration이 `put` 아래 내용을 지우므로 `message`의 원문에서 봅니다. 9.5까지는 `security_config_change` event에 변경한 사람의 필드가 없습니다. 9.6부터 `xpack.security.audit.logfile.events.emit_security_config_change_actor`를 켜면 들어가고, 기본값은 `false`입니다([Elasticsearch audit events](https://www.elastic.co/docs/reference/elasticsearch/elasticsearch-audit-events)). 변경한 사람은 같은 `request.id`를 가진 `access_granted` event에서 찾습니다. 두 event를 `request.id`로 묶으면 한 줄에 무엇이 누구에 의해 바뀌었는지가 나옵니다.

```sql
// 권한 변경과 변경한 사람(request.id로 묶기)
FROM logs-elasticsearch.audit-*
| WHERE @timestamp > NOW() - 30 days
  AND (elasticsearch.audit.layer == "security_config_change"
       OR (event.action == "access_granted" AND elasticsearch.audit.action LIKE "cluster:admin/xpack/security/*"))
| EVAL change = CASE(elasticsearch.audit.layer == "security_config_change", event.action),
       target = CASE(elasticsearch.audit.layer == "security_config_change", user.name),
       actor = CASE(event.action == "access_granted", user.name)
| STATS changed_at = MIN(@timestamp), change = VALUES(change), target = VALUES(target), actor = VALUES(actor)
    BY elasticsearch.audit.request.id
| WHERE change IS NOT NULL
| SORT changed_at DESC
```

lab에서 role 생성, role mapping 생성, 사용자 비활성화와 재활성화, API key 생성을 한 뒤 돌린 결과입니다.

| `change` | `target` | `actor` |
| --- | --- | --- |
| `create_apikey` | (비어 있음) | `elastic` |
| `change_enable_user` | `audit_test_user` | `elastic` |
| `change_disable_user` | `audit_test_user` | `elastic` |
| `put_role_mapping` | (비어 있음) | `elastic` |
| `put_role` | (비어 있음) | `elastic` |

`cluster:admin/xpack/security/*`의 `access_granted`만 보면 안 됩니다. Kibana가 거의 모든 요청마다 `has_privileges`와 `authenticate`를 부르므로, 이 action으로만 거르면 결과가 그 두 가지로 가득 찹니다. `VALUES`는 Stack 9.4부터 GA입니다.

Kibana를 거친 요청의 `source.ip`는 사용자 단말이 아니라 Kibana 쪽 내부 주소였습니다. 사용자 단말 주소는 Kibana audit의 `client.ip`에 남습니다([Kibana audit events](https://www.elastic.co/docs/reference/kibana/kibana-audit-events)).

```sql
// 인증 실패가 많은 사용자
FROM logs-elasticsearch.audit-*
| WHERE @timestamp > NOW() - 1 day AND event.action == "authentication_failed"
| EVAL via_kibana_login = elasticsearch.audit.opaque_id LIKE "*kibana:application:security_login*"
| STATS failures = COUNT(*), sources = COUNT_DISTINCT(source.ip), kibana_login = COUNT(CASE(via_kibana_login, 1, null))
    BY user.name
| WHERE failures > 10
```

lab에서 Kibana 로그인 화면에 `elastic` 사용자로 비밀번호를 다섯 번 틀린 뒤 확인했습니다. 다섯 번 모두 `authentication_failed`로 남았고 `user.name`은 `elastic`이었습니다. `opaque_id`에는 `kibana:application:security_login`이 붙어 Kibana 로그인 화면에서 온 시도인지 구분할 수 있었습니다. `source.ip`는 다섯 번 동안 네 가지 내부 주소로 바뀌었습니다. Kibana가 Elasticsearch로 대신 인증하는 요청이라, `source.ip`는 사용자 단말이 아니라 Kibana 쪽 주소입니다. 그래서 처음에 쓴 `BY user.name, source.ip` 묶음은 실패가 주소별로 나뉘어 한 묶음이 2건을 넘지 않았습니다. 위 query는 사용자 이름으로만 묶고, 주소는 몇 가지였는지만 셉니다. 로그인한 단말의 주소는 Kibana audit의 `client.ip`에서 봅니다.

틀린 API key는 다르게 남습니다. 틀린 API key로 Kibana를 거쳐 요청을 12번 보냈더니 `authentication_failed`가 아니라 사용자 이름 없는 `anonymous_access_denied`가 12건 남았습니다. API key 추측 시도를 잡으려면 `anonymous_access_denied`도 따로 셉니다.

이 query는 rule로 만들어 알림을 받습니다. 알림 rule이 조용히 실패하지 않게 하는 방법은 [탐지와 알림 01](../../detection/01-trustworthy-alerting/)에서 다뤘습니다.

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**감사 질문에 답할 수 있는지부터 시험하세요.**

테스트 계정으로 조회와 권한 변경을 따로 실행하고 Kibana와 Elasticsearch 기록에서 행위자와 대상을 찾으세요. 검색 조건까지 필요하다면 요청 본문에 노출될 민감정보를 먼저 검토하세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| 켜는 범위 | Elasticsearch와 Kibana 둘 다 |
| 기본 event | 유지. `access_granted`는 수집, 모니터링 계정을 ignore policy로 빼서 양을 줄임 |
| 요청 본문 | 검색어까지 감사해야 할 때만. 켜면 audit log 접근 권한을 데이터만큼 좁힘 |
| 저장 위치 | 운영 cluster와 분리 |
| 보관 | 규정 기간만큼 ILM, 오래된 것은 frozen tier |
| 감사 질문 | 접근자, 권한 변경, 인증 실패를 query와 rule로 미리 |
