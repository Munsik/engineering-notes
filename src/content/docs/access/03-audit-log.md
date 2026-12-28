---
title: "Elasticsearch와 Kibana audit log로 조회 이력 추적하기"
description: "감사 로그에서 요청을 허용한 기록과 문서가 반환된 근거를 구분합니다. 권한 변경의 대상과 실행 주체를 대조하고 민감한 요청 본문을 남길지 판단합니다."
related:
  - access/05-security-review
  - access/01-roles-and-spaces
  - operations/09-offline-diagnostics
sidebar:
  label: 03. audit log
  order: 3
tags: [audit, access]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-28'
---

감사 담당자가 특정 문서를 누가 읽었는지 묻습니다. 로그인 기록은 있고 검색 요청도 남아 있습니다. 그 문서가 실제 응답에 들어갔는지까지 답할 수 있을까요? 필요한 증거부터 정해야 감사 로그의 수집 범위와 보관 기간을 고를 수 있습니다.

:::note[정정 · 2026년 12월 19일]
감사 제외 예제를 쓰기 전용으로 잘못 설명했습니다. 계정과 index 조건만으로는 같은 계정의 조회 기록도 사라집니다. 본문을 기록하려면 어떤 이벤트가 필요한지도 바로잡았습니다.
:::

:::note[정정 · 2026년 12월 19일]
index 이름을 펼친 뒤의 행 수를 이벤트 수로 잘못 표시했습니다. 일치하는 행과 요청 ID가 없는 행을 따로 세도록 고쳤습니다. 요청 ID가 없는 변경 기록을 다른 사람의 작업과 연결할 위험을 확인해 집계 조건을 수정했습니다. 원본이 없는 과거 계정별 비중과 실패 횟수도 삭제했습니다.
:::

:::note[기준]
- 2026년 12월 28일에 공식 문서와 기존 시험 기록을 대조했습니다. 자체 관리형과 Elastic Cloud Hosted(ECH)의 Elasticsearch와 Kibana 9.6에서 감사 로깅은 정식 기능입니다. [Elasticsearch 감사 설정](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/auding-settings)과 [Kibana 감사 설정](https://www.elastic.co/docs/reference/kibana/configuration-reference/security-settings)은 모두 기본값이 `false`입니다. 두 제품에서 따로 켜야 합니다.
- 성능 분석에 쓰는 [query 로깅](https://www.elastic.co/docs/deploy-manage/monitor/logging-configuration/query-logs)은 Stack 9.4부터 미리 보기 기능이며 Serverless에서는 사용할 수 없습니다. 이 글에서 시험한 감사 이벤트와 구분하세요.
- Elastic Cloud Hosted 9.5.5에서는 Elasticsearch 감사만 켰습니다. 당시 원시 이벤트는 남아 있지 않아 건수나 비율을 복원할 수 없습니다. 아래 9.6.0의 실제 감사 기록과 합성 이벤트 집계는 별도 시험입니다. [기존 query 모음](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/03-audit-log.console)은 ECH 수집 경로를 사용합니다.

자체 관리형 [구독표](https://www.elastic.co/subscriptions)에서 Elasticsearch와 Kibana의 감사 로깅은 Basic에 포함되지 않습니다. [ECH 구독표](https://www.elastic.co/subscriptions/cloud)에는 두 기능의 최소 등급이 명시돼 있지 않습니다. [배포별 활성화 절차](https://www.elastic.co/docs/deploy-manage/security/logging-configuration/enabling-audit-logs)와 실제 구독을 확인하세요.
:::

[핵심 판단](#key-takeaway)

## Elasticsearch audit과 Kibana audit

수집할 작업을 아래 이벤트 목록에서 고르세요. 일부 이벤트는 명시적으로 추가해야 합니다.

| 구분 | Elasticsearch 감사 로그 | Kibana 감사 로그 |
| --- | --- | --- |
| 기록할 수 있는 작업 | 인증 성공과 실패, index와 API 접근 허용·거부, 사용자·역할·API 키 변경 | 로그인, dashboard·규칙·케이스 등 저장된 객체의 조회·변경, 공간 접근 |
| 자체 관리형 기본 출력 | 노드마다 `<clustername>_audit.json` 파일 | 인스턴스별 파일. 실제 대상은 감사 appender와 전송 설정에서 확인 |
| 켜는 설정 | `xpack.security.audit.enabled` | `xpack.security.audit.enabled`(kibana.yml) |
| 이벤트 목록 | [Elasticsearch 감사 이벤트](https://www.elastic.co/docs/reference/elasticsearch/elasticsearch-audit-events) | [Kibana 감사 이벤트](https://www.elastic.co/docs/reference/kibana/kibana-audit-events) |

Elasticsearch의 `access_granted`는 그 작업이 허용됐다는 뜻입니다. Kibana에 dashboard 조회가 기록돼도 두 기록만으로는 어떤 문서가 반환됐는지 알 수 없습니다. 같은 검색의 응답에서 각 결과의 `_index`와 `_id`를 함께 확인하세요. 서로 다른 index에 같은 ID가 있을 수 있습니다.

조사할 내용이 급여 같은 특정 필드라면 그 필드가 응답에 실제로 포함됐는지도 확인하세요. 검색 결과에 문서가 포함됐는지, 클라이언트가 내용을 받았는지, 사람이 읽었는지는 각각 따로 확인해야 합니다.

### 두 요청을 구분해야 하는 이유

[로컬 9.6.0 Trial](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/correlation)의 두 회차에서 각각 새 노드의 primary shard 하나에 합성 문서 7건을 넣었습니다. replica는 없었습니다. `_source: false`로 존재하는 ID와 없는 ID를 한 번씩 검색하고 둘째 회차에서는 순서를 바꿨습니다. 회차마다 요청과 응답 23쌍을 보관했습니다. 그중 표식을 붙인 요청 5건과 연결된 감사 이벤트는 10건이었습니다. 아래 표는 그중 검색 2건만 비교합니다.

| 시험 요청 | 허용 이벤트, 1회차 / 2회차 | 검색 결과, 1회차 / 2회차 |
| --- | --- | --- |
| 존재하는 ID 검색 | 2건 / 2건 | ID 0 한 건 / ID 0 한 건 |
| 없는 ID 검색 | 2건 / 2건 | 0건 / 0건 |

검색 요청 하나에 허용 이벤트가 두 건 남았습니다. 검색 작업과 query 단계에서 한 건씩입니다. 결과가 한 건인 응답에는 `notes-correlation` index의 ID 0이 있었고 문서 본문은 없었습니다. 각 검색의 허용 이벤트 수와 일치 건수는 두 회차에서 같았습니다. 이 사례의 ID나 이벤트 수를 다른 검색에 적용할 수는 없습니다.

시험에서는 요청별 표식으로 감사 이벤트를 찾아 같은 요청과 함께 저장한 응답을 대조했습니다. 감사 로그의 `request.id`가 검색 응답에도 자동으로 실린다고 가정하지 마세요. 재시도나 백그라운드 검색을 구별할 수 없거나 해당 응답이 없다면 어떤 문서가 반환됐는지는 미확인으로 남기세요.

[핵심 판단](#key-takeaway)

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

위 설정은 Elasticsearch 9.5 이상에서 사용하는 예입니다. 시험 전에는 현재 설정과 전송 대상을 기록하세요. 기존 감사 정책에 필요한 이벤트를 유지하고 시험 후에는 변경한 설정만 이전 값으로 복원한 뒤 수신을 다시 확인하세요.

ECH에서는 먼저 모니터링 배포를 준비하고 로그와 지표 전송을 설정하세요. [감사 활성화 절차](https://www.elastic.co/docs/deploy-manage/monitor/stack-audit-logging/enabling-audit-logs)에 따라 Cloud 콘솔에서 대상 배포를 편집해 Elasticsearch와 Kibana 각각의 사용자 설정에 `xpack.security.audit.enabled: true`를 넣습니다. 배포 계획 변경이 끝나면 모니터링 배포에서 두 제품의 감사 로그가 모두 수신되는지 확인하세요.

ECH 9.5.5 실험에서는 같은 배포를 전송 대상으로 사용했습니다. 운영에서는 감사 증거의 삭제 권한을 분리할 수 있도록 별도 모니터링 배포를 검토하세요. 로그가 보이지 않으면 감사 설정과 로그 전송 설정을 각각 확인하고, 수신 측에서 `event.dataset: elasticsearch.audit`가 있는지 찾으세요.

Kibana 서비스 계정 `elastic/kibana`의 이벤트가 많아도 바로 제외하지 마세요. 먼저 같은 시간 구간의 계정별 건수를 비교하고, 제외할 경우 Kibana가 자체 권한으로 실행한 작업을 조사할 수 있는지 시험하세요.

## 무엇을 남길지

Elasticsearch가 기본으로 기록하는 이벤트 종류는 `access_denied`, `access_granted`, `anonymous_access_denied`, `authentication_failed`, `connection_denied`, `tampered_request`, `run_as_denied`, `run_as_granted`, `security_config_change`입니다. [감사 설정](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/auding-settings)에서 현재 포함·제외 목록을 확인하세요.

요청 하나가 여러 `access_granted` 이벤트를 남길 수 있습니다. 제외할 항목을 고르기 전에 같은 시간 구간의 요청 수와 이벤트 수를 따로 세세요.

| 방법 | 설정 | 쓰는 경우 |
| --- | --- | --- |
| 이벤트 종류로 | `xpack.security.audit.logfile.events.exclude` | 특정 종류 전체가 필요 없을 때 |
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

한 정책 안에서는 모든 조건을 만족한 이벤트가 제외됩니다. 위 예시에서 `actions`를 빼면 같은 계정이 대상 index를 조회한 기록까지 사라질 수 있습니다. `security_config_change`에는 이 제외 정책이 적용되지 않습니다.

[별도의 9.6.0 Trial 단일 노드 시험](https://github.com/Munsik/engineering-notes/tree/7a268fe8be8a352391ad1cf95bbfe08c18ed358a/labs/editorial-103/audit)에서는 합성 계정으로 index 두 곳에 각각 문서를 쓰고 다시 읽었습니다. 두 회차에서 각각 응답 22건과 허용 이벤트 34건을 확인했습니다. 각 검색은 한 건을 반환했습니다. 계정과 index만 지정해 제외하자 대상 조회의 허용 기록은 사라지고 비교 index의 기록은 남았습니다. 쓰기 작업 조건까지 넣자 두 조회의 허용 기록이 모두 돌아왔습니다.

이때도 대상 쓰기에 index 정보가 없는 `indices:data/write/bulk` 허용 기록이 회차마다 한 건씩 남았습니다. 시험에서 확인한 범위는 로컬 Elasticsearch 컨테이너 출력입니다. 제외 정책을 적용하기 전후에 필요한 조회 기록이 남는지, 수집 대상에도 도착하는지 별도로 확인하세요.

### 요청 본문

Elasticsearch의 `xpack.security.audit.logfile.events.emit_request_body` 기본값은 `false`입니다.

인증에 성공한 REST 요청의 본문이 필요하면 [HTTP 본문 감사 절차](https://www.elastic.co/docs/deploy-manage/monitor/stack-audit-logging/auditing-http-request-bodies)를 따르세요. 조정 노드의 REST 계층에서 남기는 `authentication_success`는 기본 목록에 없습니다. 기존 포함 목록에 이 이벤트를 추가하고 `xpack.security.audit.logfile.events.emit_request_body: true`를 설정해야 합니다. 여기에는 요청자가 보낸 내용이 남습니다. 어떤 문서가 반환됐는지는 알 수 없습니다.

- 검색어 자체가 개인정보일 수 있습니다. 공식 문서도 요청 본문에 민감한 데이터가 평문으로 남을 수 있다고 경고합니다. 감사 로그의 접근 권한을 데이터 자체만큼 좁혀야 합니다.
- 합성 요청으로 본문 노출과 추가 저장량을 먼저 확인하세요. 인증 단계의 이벤트에 index와 동작 필드가 있다고 가정하면 제외 정책이 민감한 본문을 놓칠 수 있습니다.

## 어디에 두고 얼마나 보관할지

| 항목 | 권하는 구성 |
| --- | --- |
| 저장 위치 | 운영 관리자와 감사 기록 삭제 권한을 분리할 수 있는 별도 모니터링 클러스터나 SIEM을 검토합니다. |
| 수집 | 자체 관리형은 Elastic Agent의 Elasticsearch 통합을, ECH는 로그 전송 설정과 목적지 수신을 확인합니다. |
| 보관 | 감사 담당자와 기간을 정하고 표본으로 만료 전 조회와 만료 후 처리를 확인합니다. |
| 접근 권한 | 감사 업무에 필요한 역할에만 읽기를 허용합니다. 일반 운영 권한과 분리합니다. |
| 무결성 | 스냅샷을 별도 저장소에 두고 감사 담당자에게도 감사 index 삭제 권한을 주지 않습니다. |

## 감사 질문을 query로

아래 예제는 Elastic Agent의 Elasticsearch 통합을 기준으로 작성했습니다. [감사 이벤트 처리 코드](https://github.com/elastic/integrations/blob/main/packages/elasticsearch/data_stream/audit/elasticsearch/ingest_pipeline/pipeline-json.yml)는 버전에 따라 달라질 수 있습니다. 먼저 같은 이벤트의 원본과 설치한 통합의 수집본을 대조하세요. 입력 필드가 없거나 변환 오류가 있으면 그 필드를 쓰는 집계도 확인할 수 없습니다.
ECH에서 아래 수집 경로와 필드 구성이 확인되면 각 query의 첫 줄을 다음 두 줄로 바꾸세요.

```sql
FROM elastic-cloud-logs-*
| WHERE event.dataset == "elasticsearch.audit"
```

다음 표는 변경 주체를 별도로 기록하는 옵션을 끈 경우에 확인할 필드입니다.

| 원본 audit event | integration으로 수집한 문서 | 메모 |
| --- | --- | --- |
| `event.type`(`transport`, `rest`, `security_config_change` 등) | `elasticsearch.audit.layer` | `event.type`에는 다른 값이 들어감 |
| `event.action`(`access_granted`, `put_role` 등) | `event.action` | |
| `action`(transport action 이름) | `elasticsearch.audit.action` | 예: `cluster:admin/xpack/security/role/put` |
| `request.id` | `elasticsearch.audit.request.id` | 같은 출처에서 한 요청의 이벤트를 대조하는 키 |
| 변경 대상 사용자(`put.user.name`, `change.disable.user.name` 등) | `user.name` | 이 경로에서는 변경 대상입니다. 변경한 계정과 구별하세요. |
| `put` 아래의 변경 내용 | 해당 객체 제거 | 원문이 필요하면 `message`에 남아 있는지 확인하거나 별도로 보존한 원본을 확인합니다. |

```sql
// 지난 7일 해당 index의 허용 이벤트에 나타난 요청 ID 추정 수. 쓰기 포함
FROM logs-elasticsearch.audit-*
| WHERE @timestamp > NOW() - 7 days AND event.action == "access_granted"
| MV_EXPAND elasticsearch.audit.indices
| WHERE elasticsearch.audit.indices LIKE "logs-hr-*"
| STATS requests = COUNT_DISTINCT(elasticsearch.audit.request.id), matched_rows = COUNT(*), missing_rows = COUNT(*) WHERE elasticsearch.audit.request.id IS NULL BY user.name
| SORT requests DESC
```

`elasticsearch.audit.indices`는 요청 하나가 여러 index를 건드리면 값이 여러 개입니다. ES|QL은 따로 적지 않은 함수가 다중 값에 `null`을 돌려준다고 설명하므로([Multivalued fields](https://www.elastic.co/docs/reference/query-languages/esql/esql-multivalued-fields)), `MV_EXPAND`로 펼친 뒤 거릅니다.

한 이벤트가 조건에 맞는 index 두 개를 가리키면 `matched_rows`에 두 번 들어갑니다. [9.6.0에서 합성 이벤트 4건으로 두 번 시험](https://github.com/Munsik/engineering-notes/tree/a20f199b7ceb5ad15bfe1b7b6d373e23b530c830/labs/editorial-103/counting)했더니 두 회차 모두 펼친 뒤 조건에 맞는 행이 5개였습니다. 요청 ID가 없는 행은 1개, 나머지 4행에서 서로 다른 ID는 2개였습니다. 원래 이벤트 수나 검색 결과의 문서 수와 구분하세요. 쓰기 허용도 이 조건에 포함됩니다.

[COUNT_DISTINCT](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/count_distinct)의 기본 정밀도 기준은 3,000입니다. 그 아래에서도 정확한 수가 보장되지는 않습니다. 전수 감사에서는 원본 요청 ID 목록과 대조하세요. `missing_rows`는 펼친 뒤 ID가 `null`인 행만 셉니다. 빈 문자열이나 공백도 있는지 따로 확인하고 출처를 알 수 없는 행은 특정 요청에 배정하지 마세요.

```sql
// 권한 변경 기록(사용자, role, role mapping, API key)
FROM logs-elasticsearch.audit-*
| WHERE @timestamp > NOW() - 30 days AND elasticsearch.audit.layer == "security_config_change"
| KEEP @timestamp, event.action, user.name, elasticsearch.audit.request.id, message
| SORT @timestamp DESC
```

[9.6부터](https://www.elastic.co/docs/reference/elasticsearch/elasticsearch-audit-events) `xpack.security.audit.logfile.events.emit_security_config_change_actor`로 변경 주체를 기록할 수 있습니다. [9.6.0 두 회차](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/correlation) 모두 원본 `put_role`에서 기본 설정과 명시적인 `false`에는 `user.name`이 없었고 `true`에서만 행위자가 기록됐습니다. 세 조건 모두 대상 역할은 `put.role.name`에 있었습니다. 통합이 가공한 뒤에도 이 구분이 유지됐는지는 시험하지 않았습니다.

아래 예제는 변경 주체 기록이 꺼져 있고 사용자 변경 대상이 수집 뒤 `user.name`에 남는 경우입니다. 옵션을 켜면 원본의 행위자와 변경 대상이 수집 과정에서 같은 필드로 옮겨질 수 있습니다. 실제 원본과 수집본에서 두 값과 처리 오류를 대조하기 전에는 이 query로 변경자를 판단하지 마세요.

한 클러스터의 같은 수집 경로로 범위를 좁힌 뒤 요청 ID가 단일값인지 확인하세요. `IS NOT NULL`은 빈 문자열이나 공백을 걸러 내지 못합니다. 그런 값이나 재사용한 ID가 섞이면 해당 행을 분리해 원본으로 확인하세요. 같은 ID로 묶인 `access_granted`의 사용자도 변경자 후보일 뿐입니다.

**아래 query의 `changed_at`은 선택한 이벤트 중 가장 이른 시각입니다.** 권한 허용 기록이 변경 기록보다 앞서면 허용 시각이 표시됩니다.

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

변경 이벤트가 기록된 시각은 앞의 상세 조회에서 `security_config_change`의 `@timestamp`로 확인하세요. `VALUES`가 반환한 대상과 행위자가 여럿이면 나열된 순서대로 짝지을 수 없습니다.

[9.6.0 합성 시험 두 회차](https://github.com/Munsik/engineering-notes/tree/43d1a953f5bdc0e423e124a169bb03e4b81204f9/labs/editorial-103/grouping)에서 요청 ID가 없는 변경과 무관한 허용 이벤트를 함께 집계하자 다른 사용자가 행위자로 표시됐습니다. ID가 `null`인 행을 빼자 ID가 일치한 한 쌍만 남았습니다. 이 시험에는 시각 필드가 없었습니다. 아래 표는 필드 해석 예시입니다.

| `change` | `target` | `actor` |
| --- | --- | --- |
| `create_apikey` | (비어 있음) | `elastic` |
| `change_enable_user` | `audit_test_user` | `elastic` |
| `change_disable_user` | `audit_test_user` | `elastic` |
| `put_role_mapping` | (비어 있음) | `elastic` |
| `put_role` | (비어 있음) | `elastic` |

`access_granted`에서 확인할 수 있는 것은 권한 허용입니다. 변경 요청은 `security_config_change` 원본에서 확인하고, 실제 반영은 응답과 변경 후 설정을 대조하세요. 대리 실행이라면 원래 요청자와 실행 계정도 구분하세요. 두 기록이 확실히 연결되지 않거나 변경자 후보가 여럿이면 귀속을 보류하세요.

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

알림 규칙으로 쓰기 전에 실제 수집 경로와 평소 실패 분포에 맞춰 기준을 점검하세요. [탐지와 알림 01](../../detection/01-trustworthy-alerting/)에서 규칙의 실행 실패를 확인하는 방법을 다룹니다.

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**검색 허용 기록 두 건으로 문서 두 건이 반환됐다고 판단할 수 없습니다.**

시험에서 두 검색 모두 허용 기록이 두 건씩 남았습니다. 한 검색은 일치한 문서가 없었고 다른 검색은 문서 한 건의 ID를 반환했습니다. 같은 요청의 응답에서 `_index`와 `_id`를 함께 대조하세요. 응답이 없으면 어떤 문서가 반환됐는지는 미확인입니다.

문서 ID가 결과에 있어도 본문이 전송됐는지, 사람이 읽었는지는 따로 확인하세요. 권한 변경을 조사할 때도 요청 ID가 없는 이벤트끼리 연결해 변경자를 지목하지 마세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| 켜는 범위 | Elasticsearch와 Kibana 둘 다 |
| 기본 이벤트 | 계정별 양을 먼저 확인하고 조사에 필요한 기록을 잃지 않는 범위에서만 제외 |
| 요청 본문 | 검색어까지 감사해야 할 때만 수집합니다. 원본 데이터만큼 엄격하게 접근을 제한합니다. |
| 저장 위치 | 운영 환경과 분리하고 실제 수신 여부를 확인합니다. |
| 보관 | 합의한 기간까지 원문을 복원할 수 있는지 확인합니다. |
| 감사 질문 | 접근 허용, 권한 변경과 인증 실패를 구분해 query와 알림 규칙을 검토합니다. |
