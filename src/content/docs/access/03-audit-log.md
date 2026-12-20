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
감사 제외 예제를 쓰기 전용으로 잘못 설명했습니다. 계정과 index 조건만으로는 같은 계정의 조회 기록도 사라집니다. 본문을 기록하려면 어떤 이벤트가 필요한지도 바로잡았습니다.
:::

:::note[정정 · 2026년 12월 19일]
index 이름을 펼친 뒤의 행 수를 이벤트 수로 잘못 표시했습니다. 일치하는 행과 요청 ID가 없는 행을 따로 세도록 고쳤습니다. 요청 ID가 없는 변경 기록을 다른 사람의 작업과 연결할 위험을 확인해 집계 조건을 수정했습니다. 원본이 없는 과거 계정별 비중과 실패 횟수도 삭제했습니다.
:::

:::note[기준]
- 2026년 12월 20일 확인. 자체 구축과 Elastic Cloud Hosted(ECH)의 Elasticsearch와 Kibana 9.6에서 감사 로깅은 정식 기능입니다. [Elasticsearch 감사 설정](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/auding-settings)과 [Kibana 감사 설정](https://www.elastic.co/docs/reference/kibana/configuration-reference/security-settings)은 모두 기본값이 `false`입니다. 두 제품에서 따로 켜야 합니다.
- 성능 분석에 쓰는 [쿼리 로깅](https://www.elastic.co/docs/deploy-manage/monitor/logging-configuration/query-logs)은 Stack 9.4부터 미리 보기 기능이며 Serverless에서는 사용할 수 없습니다. 이 글에서 시험한 감사 이벤트와 구분하세요.
- Elastic Cloud Hosted 9.5.5에서 Elasticsearch 감사 로그를 켰습니다. Kibana 감사 로그는 켜지 않았습니다. 당시 원시 이벤트는 남아 있지 않아 아래 기록 예시로 건수나 비율을 추정할 수 없습니다. 수정한 집계는 9.6.0에서 합성 이벤트로 확인했습니다. [현재 query](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/03-audit-log.console)는 ECH의 수집 경로를 기준으로 작성했습니다.

자체 구축용 [구독표](https://www.elastic.co/subscriptions)에서 Elasticsearch와 Kibana의 audit logging은 Basic에 포함되지 않습니다. [ECH 구독표](https://www.elastic.co/subscriptions/cloud)에는 두 기능의 최소 등급이 명시돼 있지 않습니다. [배포별 활성화 절차](https://www.elastic.co/docs/deploy-manage/security/logging-configuration/enabling-audit-logs)와 실제 구독을 확인하세요.
:::

[핵심 판단](#key-takeaway)

## Elasticsearch audit과 Kibana audit

수집할 작업을 아래 이벤트 목록에서 고르세요. 일부 이벤트는 명시적으로 추가해야 합니다.

| | Elasticsearch audit | Kibana audit |
| --- | --- | --- |
| 남기는 것 | 인증 성공과 실패, index와 API 접근 허용과 거부, 사용자, role, API key 변경 | Kibana에서의 로그인, saved object(dashboard, rule, case 등) 조회와 변경, space 접근 |
| 위치 | 노드마다 `<clustername>_audit.json` | Kibana 인스턴스마다 audit log 파일 |
| 켜는 설정 | `xpack.security.audit.enabled` | `xpack.security.audit.enabled`(kibana.yml) |
| event 목록 | [Elasticsearch audit events](https://www.elastic.co/docs/reference/elasticsearch/elasticsearch-audit-events) | [Kibana audit events](https://www.elastic.co/docs/reference/kibana/kibana-audit-events) |

Elasticsearch의 `access_granted`는 해당 작업을 수행할 권한이 있었다는 뜻입니다. Kibana에서 dashboard 같은 저장 객체를 읽은 기록과 대조해도 어떤 문서가 검색 응답에 포함됐는지는 알 수 없습니다. 특정 문서가 반환됐는지 확인하려면 같은 요청의 응답에서 문서 ID를 대조하세요. 응답에 포함됐더라도 사용자가 화면에서 읽었다는 증거는 별도로 필요합니다.

### 두 요청을 구분해야 하는 이유

[로컬 9.6.0 Trial](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/correlation)에서 단일 노드의 샤드 하나에 문서 7건을 넣었습니다. 서로 다른 두 요청을 보내고 다음 회차에서는 순서를 뒤집었습니다.

| 실험 요청 | 허용 이벤트 1회 / 2회 | 검색 응답 1회 / 2회 |
| --- | --- | --- |
| 있는 문서 검색 | 2 / 2 | ID 0 한 건 / 한 건 |
| 없는 문서 검색 | 2 / 2 | 0건 / 0건 |

두 검색의 허용 기록 수가 같습니다. 조사 중인 요청에 허용 이벤트가 두 건 남았다는 정보만 있다면 어느 행과 같은 결과였는지 알 수 없습니다. 실험의 문서 번호를 다른 요청에 대입하지 마세요. 조사할 요청의 ID로 해당 응답을 찾고, 응답이 없으면 문서 반환 여부를 미확인으로 남기세요.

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

ECH 9.5.5 실험에서는 같은 배포를 전송 대상으로 사용했습니다. 운영에서는 감사 증거의 삭제 권한을 분리할 수 있도록 별도 모니터링 배포를 검토하세요. 로그가 보이지 않으면 감사 설정과 로그 전송 설정을 각각 확인하고, 수신 측에서 `event.dataset: elasticsearch.audit`가 있는지 찾으세요.

Kibana 서비스 계정 `elastic/kibana`의 이벤트가 많아도 바로 제외하지 마세요. 먼저 같은 시간 구간의 계정별 건수를 비교하고, 제외할 경우 Kibana가 자체 권한으로 실행한 작업을 조사할 수 있는지 시험하세요.

## 무엇을 남길지

기본으로 기록되는 이벤트는 `access_denied`, `access_granted`, `anonymous_access_denied`, `authentication_failed`, `connection_denied`, `tampered_request`, `run_as_denied`, `run_as_granted`, `security_config_change`입니다([Auditing settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/auding-settings)).

요청 하나가 여러 `access_granted` 이벤트를 남길 수 있습니다. 제외할 항목을 고르기 전에 같은 시간 구간의 요청 수와 이벤트 수를 따로 세세요.

| 방법 | 설정 | 쓰는 경우 |
| --- | --- | --- |
| event 종류로 | `xpack.security.audit.logfile.events.exclude` | 특정 종류 전체가 필요 없을 때 |
| 주체와 대상으로 | `xpack.security.audit.logfile.events.ignore_filters.<정책>.users`, `.realms`, `.roles`, `.indices`, `.actions` | 수집 계정, 모니터링 계정처럼 양이 많고 감사 대상이 아닌 주체를 뺄 때 |

```json
PUT _cluster/settings
{
  "persistent": {
    "xpack.security.audit.logfile.events.ignore_filters.ingest.users": ["svc-fleet-output", "svc-logstash"],
    "xpack.security.audit.logfile.events.ignore_filters.ingest.indices": ["logs-*", "metrics-*"],
    "xpack.security.audit.logfile.events.ignore_filters.ingest.actions": ["indices:data/write/*"]
  }
}
```

한 정책 안에서는 조건을 모두 만족해야 이벤트가 빠집니다. 위 설정에서 `actions`를 빼면 수집 계정이 같은 index를 읽은 기록까지 놓칠 수 있습니다. `security_config_change`는 이 방식으로 제외할 수 없습니다.

[9.6.0 trial 단일 노드에서 두 번](https://github.com/Munsik/engineering-notes/tree/7a268fe8be8a352391ad1cf95bbfe08c18ed358a/labs/editorial-103/audit) 합성 계정으로 두 index에 문서를 쓰고 각각 다시 읽었습니다. 매번 조회 결과는 한 건이었습니다. 계정과 대상 index만 지정하자 대상 조회의 `access_granted`가 사라졌고 비교 index에는 남았습니다. 쓰기 조건을 추가하자 두 조회 기록이 모두 돌아왔습니다. 대상 쓰기에는 index 정보가 없는 `indices:data/write/bulk` 이벤트가 여전히 한 건씩 남았습니다. 운영에 적용하기 전에는 요청별로 기대한 기록이 남는지 확인하세요. 이 실험은 로컬 Elasticsearch의 Docker 출력만 확인했습니다.

### 요청 본문

Elasticsearch의 `xpack.security.audit.logfile.events.emit_request_body` 기본값은 `false`입니다.

인증에 성공한 REST 요청의 본문이 필요하다면 [HTTP 본문 감사 절차](https://www.elastic.co/docs/deploy-manage/monitor/stack-audit-logging/auditing-http-request-bodies)를 따르세요. `authentication_success`는 기본 목록에 없습니다. 기존 포함 목록에 이 이벤트를 추가하고 `xpack.security.audit.logfile.events.emit_request_body: true`를 설정해야 합니다. 이 기록에는 응답 문서가 들어 있지 않습니다.

- 검색어 자체가 개인정보일 수 있습니다. 공식 문서도 요청 본문에 민감한 데이터가 평문으로 남을 수 있다고 경고합니다. audit log의 접근 권한을 데이터 자체만큼 좁혀야 합니다.
- 합성 요청으로 본문 노출과 추가 저장량을 먼저 확인하세요. 인증 단계의 이벤트에 index와 동작 필드가 있다고 가정하면 제외 정책이 민감한 본문을 놓칠 수 있습니다.

## 어디에 두고 얼마나 보관할지

| 항목 | 권하는 구성 |
| --- | --- |
| 저장 위치 | 운영 cluster가 아닌 별도 monitoring cluster나 SIEM. 운영 cluster 관리자가 자기 기록을 지울 수 없게 |
| 수집 | 자체 구축은 Elastic Agent의 Elasticsearch 통합으로 수집. ECH는 로그 전송을 설정한 뒤 목적지에서 수신 확인 |
| 보관 | 감사 담당자와 보관 기간을 정하고 표본을 조회해 만료 전후의 동작을 확인 |
| 접근 권한 | 감사 담당 role만 read. 운영자 role에는 주지 않음 |
| 무결성 | snapshot을 별도 저장소에 두고, audit index에 대한 delete 권한을 감사 담당에게도 주지 않음 |

## 감사 질문을 query로

아래 예제는 Elastic Agent의 Elasticsearch 통합을 기준으로 작성했습니다. [감사 이벤트 처리 코드](https://github.com/elastic/integrations/blob/main/packages/elasticsearch/data_stream/audit/elasticsearch/ingest_pipeline/pipeline-json.yml)에 따라 필드 이름이 바뀝니다. 설치한 패키지에서 실제 문서 한 건을 열어 표와 대조하세요.
ECH에서 아래 수집 경로를 사용한다면 각 query의 첫 줄을 다음 두 줄로 바꾸세요.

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
| `put` 아래의 변경 내용 | 해당 객체 제거 | 원문이 필요하면 수집 후 `message`나 원본 보관 위치를 확인 |

```sql
// 지난 7일 해당 인덱스의 허용 이벤트에 나타난 요청 ID 추정 수. 쓰기 포함
FROM logs-elasticsearch.audit-*
| WHERE @timestamp > NOW() - 7 days AND event.action == "access_granted"
| MV_EXPAND elasticsearch.audit.indices
| WHERE elasticsearch.audit.indices LIKE "logs-hr-*"
| STATS requests = COUNT_DISTINCT(elasticsearch.audit.request.id), matched_rows = COUNT(*), missing_rows = COUNT(*) WHERE elasticsearch.audit.request.id IS NULL BY user.name
| SORT requests DESC
```

`elasticsearch.audit.indices`는 요청 하나가 여러 index를 건드리면 값이 여러 개입니다. ES|QL은 따로 적지 않은 함수가 다중 값에 `null`을 돌려준다고 설명하므로([Multivalued fields](https://www.elastic.co/docs/reference/query-languages/esql/esql-multivalued-fields)), `MV_EXPAND`로 펼친 뒤 거릅니다.

한 이벤트가 조건에 맞는 index 두 개를 가리키면 `matched_rows`에 두 번 들어갑니다. [9.6.0에서 합성 이벤트 4건으로 두 번 시험](https://github.com/Munsik/engineering-notes/tree/a20f199b7ceb5ad15bfe1b7b6d373e23b530c830/labs/editorial-103/counting)했더니 매번 5행이 남았습니다. 요청 ID가 없는 행은 1개였고 나머지 4행에서 구별되는 ID는 2개였습니다. ID가 없는 행이 어느 요청에 속하는지는 이 집계로 알 수 없습니다.

[COUNT_DISTINCT](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/count_distinct)의 기본 정밀도 기준은 3,000입니다. 그 아래에서도 정확한 개수가 보장되지는 않습니다. 전수 감사에서는 원본 요청 ID 목록과 대조하고, ID가 없는 이벤트는 별도로 추적하세요.

```sql
// 권한 변경 기록(사용자, role, role mapping, API key)
FROM logs-elasticsearch.audit-*
| WHERE @timestamp > NOW() - 30 days AND elasticsearch.audit.layer == "security_config_change"
| KEEP @timestamp, event.action, user.name, elasticsearch.audit.request.id, message
| SORT @timestamp DESC
```

[9.6부터](https://www.elastic.co/docs/reference/elasticsearch/elasticsearch-audit-events) `xpack.security.audit.logfile.events.emit_security_config_change_actor`로 변경 주체를 기록할 수 있습니다. [9.6.0 시험 두 번 모두](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/correlation) 기본 설정과 명시적인 `false`에서는 원본 `put_role`에 `user.name`이 없었습니다. `true`일 때만 변경한 계정이 들어갔습니다. 대상은 세 조건 모두 `put.role.name`으로 구분됐습니다.

아래 query는 이 옵션을 끄고 사용자 변경 대상이 수집 뒤 `user.name`에 남는 경우를 가정합니다. 원본과 수집한 한 건을 비교해 변경한 사람과 대상이 어느 필드에 남았는지 확인하세요. 같은 `request.id`의 `access_granted`에서 변경한 계정을 찾되, ID가 없거나 후보가 여럿이면 이 집계만으로 한 사람을 지목하지 마세요.

```sql
// 권한 변경과 변경한 사람(request.id로 묶기)
FROM logs-elasticsearch.audit-*
| WHERE @timestamp > NOW() - 30 days
  AND elasticsearch.audit.request.id IS NOT NULL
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

[9.6.0에서 두 번 시험](https://github.com/Munsik/engineering-notes/tree/43d1a953f5bdc0e423e124a169bb03e4b81204f9/labs/editorial-103/grouping)했습니다. 요청 ID가 없는 변경 기록과 무관한 접근 기록을 넣었더니 두 번 모두 같은 행에 묶여 다른 사용자가 행위자로 표시됐습니다. ID가 없는 행을 제외하자 ID가 일치한 쌍만 남았습니다. 아래 표는 변경 유형별로 결과를 읽는 예입니다.

| `change` | `target` | `actor` |
| --- | --- | --- |
| `create_apikey` | (비어 있음) | `elastic` |
| `change_enable_user` | `audit_test_user` | `elastic` |
| `change_disable_user` | `audit_test_user` | `elastic` |
| `put_role_mapping` | (비어 있음) | `elastic` |
| `put_role` | (비어 있음) | `elastic` |

`access_granted`는 권한을 허용한 기록입니다. 변경이 실제로 기록됐는지는 `security_config_change`에서 확인하세요.

Kibana를 거친 요청에서 Elasticsearch의 `source.ip`는 중간 시스템 주소일 수 있습니다. [Kibana 감사 이벤트](https://www.elastic.co/docs/reference/kibana/kibana-audit-events)의 `client.ip`와 프록시 기록을 대조하세요.

```sql
// 인증 실패가 많은 사용자
FROM logs-elasticsearch.audit-*
| WHERE @timestamp > NOW() - 1 day AND event.action == "authentication_failed"
| EVAL via_kibana_login = elasticsearch.audit.opaque_id LIKE "*kibana:application:security_login*"
| STATS failures = COUNT(*), sources = COUNT_DISTINCT(source.ip), kibana_login = COUNT(CASE(via_kibana_login, 1, null))
    BY user.name
| WHERE failures > 10
```

위의 10건은 예시 기준입니다. [합성 실패 이벤트 11건](https://github.com/Munsik/engineering-notes/tree/43d1a953f5bdc0e423e124a169bb03e4b81204f9/labs/editorial-103/grouping)을 사용자 한 명과 주소 두 개에 나눴습니다. 두 번 모두 주소까지 묶으면 6건과 5건이라 어느 쪽도 기준을 넘지 않았습니다. 사용자로만 묶으면 11건이 남았고 그중 8건에 로그인 화면을 뜻하도록 넣은 표시가 있었습니다. 실제 환경에서 같은 표시를 쓰는지는 원문에서 확인하세요.

이 query는 `authentication_failed`만 셉니다. `anonymous_access_denied`는 따로 확인하세요. 이 이벤트만으로 어떤 인증 수단을 썼는지 단정할 수 없습니다.

이 query는 rule로 만들어 알림을 받습니다. 알림 rule이 조용히 실패하지 않게 하는 방법은 [탐지와 알림 01](../../detection/01-trustworthy-alerting/)에서 다뤘습니다.

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**검색 허용 이벤트 두 건만으로 반환된 문서 수를 알 수 없습니다. 같은 요청의 검색 응답을 확인하세요.**

검색 결과가 0건일 때도 한 건일 때도 허용 이벤트가 두 건씩 남았습니다. 같은 요청의 응답에서 해당 문서 ID를 찾았다면 허용 로그에 더해 그 문서가 결과에 포함됐다는 근거가 생깁니다. 사용자가 내용을 읽었는지까지는 알 수 없습니다. 응답과 대조할 수 없다면 반환 여부는 미확인입니다. 권한 변경은 요청 ID로 연결하되, ID가 비어 있는 두 기록을 같은 작업으로 묶지 마세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| 켜는 범위 | Elasticsearch와 Kibana 둘 다 |
| 기본 이벤트 | 계정별 양을 먼저 확인하고 조사에 필요한 기록을 잃지 않는 범위에서만 제외 |
| 요청 본문 | 검색어까지 감사해야 할 때만. 켜면 audit log 접근 권한을 데이터만큼 좁힘 |
| 저장 위치 | 운영 cluster와 분리 |
| 보관 | 합의한 기간까지 원문을 복원할 수 있는지 확인 |
| 감사 질문 | 접근자, 권한 변경, 인증 실패를 query와 rule로 미리 |
