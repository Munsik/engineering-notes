---
title: "audit log 설계: 무엇을 남기고, 어디에 두고, 어떻게 찾을지"
description: 누가 언제 어떤 데이터를 조회하고 권한을 바꿨는지 답하기 위한 Elasticsearch와 Kibana audit log 설계를 정리합니다. 기본으로 남는 event와 늘리거나 줄일 event, 9.5에서 바뀐 활성화 방법, Elastic Cloud Hosted에서 audit log를 볼 수 있게 하는 구성, 보관과 검색, 요청 본문을 남길 때의 주의점을 다룹니다.
sidebar:
  label: 03. audit log
  order: 3
---

"누가 이 데이터를 봤는가"는 사고가 난 뒤에 묻는 질문입니다. 그때 audit log가 없으면 답할 방법이 없습니다. 그리고 audit log는 기본으로 꺼져 있습니다.
켜는 것만으로 끝나지도 않습니다. 남는 양이 많아 무엇을 남길지 골라야 하고, 남긴 것을 어디에 둘지, 얼마나 보관할지, 감사 담당자가 어떻게 찾을지를 함께 정해야 합니다.

:::note[기준]
- Elasticsearch, Kibana 9.x 기준입니다. 공식 문서는 2026년 11월에 다시 확인했습니다. 9.5에서 활성화 방법이 바뀌어 버전별로 적었습니다.
- 공식 문서 기준으로 썼습니다. lab(Elastic Cloud Hosted 9.5.5)은 audit log가 꺼져 있고 deployment 설정을 바꿀 권한이 없어 실제 event를 남겨 보지는 못했습니다. lab에서 확인한 것은 기본으로 들어 있는 ignore filter 설정뿐입니다.
:::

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

ECH에서는 Cloud 콘솔의 deployment 편집 화면에서 Elasticsearch와 Kibana의 user settings에 `xpack.security.audit.enabled: true`를 넣습니다. plan 변경이 돌고, audit log는 deployment의 logging 대상으로 지정한 monitoring deployment로 갑니다([Enable audit logging](https://www.elastic.co/docs/deploy-manage/monitor/stack-audit-logging/enabling-audit-logs)). logging을 켜지 않은 ECH deployment는 audit을 켜도 사용자가 볼 수 있는 곳에 남지 않습니다. 순서는 monitoring deployment 준비, logs and metrics 전송 설정, audit 켜기입니다.

lab의 노드 설정을 보면 audit은 꺼져 있었지만 ignore filter는 미리 들어 있었습니다. Cloud 내부 관리 계정(`found-internal-*`, `cloud-internal-*`, `autoops-agent` 등)의 event를 남기지 않는 설정입니다. 켜자마자 내부 계정 event로 log가 넘치지 않게 미리 넣어 둔 설정으로 보입니다.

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

감사 담당자가 자주 묻는 질문을 미리 query로 만들어 둡니다. 아래는 Elastic Agent의 Elasticsearch integration으로 수집한 audit log를 가정한 query입니다. lab에서 audit을 켜지 못해 실제 문서로 돌려 보지는 못했습니다. 필드 이름은 integration의 ingest pipeline과 field 정의(elastic/integrations의 `elasticsearch` 패키지 `data_stream/audit`, 2026년 12월 main 브랜치)로 확인했습니다.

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
// 특정 index에 접근한 사용자와 횟수(지난 7일)
FROM logs-elasticsearch.audit-*
| WHERE @timestamp > NOW() - 7 days AND event.action == "access_granted"
| MV_EXPAND elasticsearch.audit.indices
| WHERE elasticsearch.audit.indices LIKE "logs-hr-*"
| STATS requests = COUNT(*) BY user.name
| SORT requests DESC
```

`elasticsearch.audit.indices`는 요청 하나가 여러 index를 건드리면 값이 여러 개입니다. ES|QL은 따로 적지 않은 함수가 다중 값에 `null`을 돌려준다고 설명하므로([Multivalued fields](https://www.elastic.co/docs/reference/query-languages/esql/esql-multivalued-fields)), `MV_EXPAND`로 펼친 뒤 거릅니다. 펼치면 요청 하나가 index 수만큼 세어집니다.

```sql
// 권한 변경 기록(사용자, role, role mapping, API key)
FROM logs-elasticsearch.audit-*
| WHERE @timestamp > NOW() - 30 days AND elasticsearch.audit.layer == "security_config_change"
| KEEP @timestamp, event.action, user.name, elasticsearch.audit.request.id, message
| SORT @timestamp DESC
```

이 query의 `user.name`은 변경된 사용자입니다. 9.5까지는 `security_config_change` event에 변경한 사람의 필드가 없습니다. 9.6부터 `xpack.security.audit.logfile.events.emit_security_config_change_actor`를 켜면 들어가고, 기본값은 `false`입니다([Elasticsearch audit events](https://www.elastic.co/docs/reference/elasticsearch/elasticsearch-audit-events)). 변경한 사람은 같은 `request.id`를 가진 `access_granted` event에서 찾습니다.

```sql
// 권한 변경 요청을 보낸 사람(같은 request.id의 access_granted)
FROM logs-elasticsearch.audit-*
| WHERE @timestamp > NOW() - 30 days
  AND event.action == "access_granted"
  AND elasticsearch.audit.action LIKE "cluster:admin/xpack/security/*"
| KEEP @timestamp, user.name, elasticsearch.audit.action, elasticsearch.audit.request.id, source.ip
| SORT @timestamp DESC
```

```sql
// 인증 실패가 많은 사용자와 출발지
FROM logs-elasticsearch.audit-*
| WHERE @timestamp > NOW() - 1 day AND event.action == "authentication_failed"
| STATS failures = COUNT(*) BY user.name, source.ip
| WHERE failures > 10
```

마지막 query는 rule로 만들어 알림을 받습니다. 알림 rule이 조용히 실패하지 않게 하는 방법은 [탐지와 알림 01](../../detection/01-trustworthy-alerting/)에서 다뤘습니다.

## 판단 기준 요약

| 결정 | 기준 |
| --- | --- |
| 켜는 범위 | Elasticsearch와 Kibana 둘 다 |
| 기본 event | 유지. `access_granted`는 수집, 모니터링 계정을 ignore policy로 빼서 양을 줄임 |
| 요청 본문 | 검색어까지 감사해야 할 때만. 켜면 audit log 접근 권한을 데이터만큼 좁힘 |
| 저장 위치 | 운영 cluster와 분리 |
| 보관 | 규정 기간만큼 ILM, 오래된 것은 frozen tier |
| 감사 질문 | 접근자, 권한 변경, 인증 실패를 query와 rule로 미리 |
