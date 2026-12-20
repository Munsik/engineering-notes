---
title: "Elasticsearch API key 만료와 담당자 변경 시 교체 절차"
description: "API key마다 소유자와 만료일, 사용하는 서비스와 rule을 기록합니다. 담당자가 바뀌면 새 key로 실제 실행을 확인한 뒤 기존 key를 무효화합니다."
related:
  - access/01-roles-and-spaces
  - change/05-kibana-objects
  - search/09-agents-in-production
sidebar:
  label: 04. API key 수명 관리
  order: 4
---

담당자가 팀을 옮깁니다. 오늘 그 사람의 API 키를 폐기하면 어떤 수집 작업과 예약 룰이 멈출까요? 키마다 실행 주체와 마지막 사용처를 확인하고, 대체 키로 같은 일을 수행할 수 있는지 시험해야 합니다.

:::note[정정 · 2026년 12월 19일]
앞서 만료와 무효화가 즉시 반영된다고 썼습니다. 실험에서 확인한 것은 만료 후 요청과 무효화 27ms 뒤 첫 요청이 거절됐다는 점입니다. 만료 후 요청 시각은 초 단위까지만 남았습니다. 기본 보존 기간인 7일이 지나면 삭제 대상이 되지만 정확한 삭제 시각은 다릅니다.
:::

:::note[기준]
- Elasticsearch, Kibana 9.x 기준입니다. 공식 문서는 2026년 11월에 다시 확인했습니다.
- 실측은 Elastic Cloud Hosted 9.5.5에서 했습니다. 이 lab은 여러 사람이 데모용으로 쓰는 공용 환경이라, key 목록 통계는 오래 쓴 환경의 예로 봐 주세요.
- 실험 코드와 결과는 [`labs/access/`](https://github.com/Munsik/engineering-notes/tree/main/labs/access)에 있습니다.
- 로컬 Elasticsearch 9.6.0 환경에서 계정 삭제와 소유 키 무효화의 차이도 두 차례 확인했습니다.
:::

[핵심 판단](#key-takeaway)

## key의 세 종류

| 종류 | 만드는 주체 | 예 | 관리 방법 |
| --- | --- | --- | --- |
| 사람용(personal) | 사용자가 Kibana나 API로 | 스크립트, 노트북, 외부 도구 연결 | 짧은 만료, 이름에 용도와 담당자 |
| 서비스용 | 운영자가 서비스 전용 사용자로 | 수집 pipeline, 배치, 외부 애플리케이션 | 서비스 전용 사용자 소유, 정기 교체 |
| Kibana 관리(managed) | Kibana가 자동으로 | alerting rule, workflow, agent 실행 | rule과 workflow를 저장한 사람의 권한. 저장하면 바뀜. 9.6+ workflow에 `run_as`가 있으면 그 service account 권한 |

ECH의 Kibana 도움말 메뉴(Connection details)에서 만드는 사람용 key는 기본 만료가 90일입니다. API나 API keys 화면에서 만들면 기본은 만료 없음입니다([Elasticsearch API keys](https://www.elastic.co/docs/deploy-manage/api-keys/elasticsearch-api-keys)).

여기서 서비스 전용 사용자는 서비스가 쓰도록 만든 일반 사용자입니다. Elasticsearch의 service account와는 다릅니다. Stack 9.6부터 Kibana **Service accounts** 화면에서 user-managed service account(`kibana/<이름>`)를 만들 수 있고(GA), workflow의 `settings.run_as`로 지정하면 Kibana가 credential을 직접 관리해 key를 복사할 일이 없습니다. 만든 뒤 role 변경과 비활성화는 Kibana 화면이 아니라 Elasticsearch API로 하고, account를 지워도 그 account가 소유한 API key는 무효화되지 않습니다([Create and manage service accounts in Kibana](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/manage-service-accounts-in-kibana)). 아래 실험에서 Elasticsearch API로 계정 삭제와 키 무효화를 따로 확인했습니다.

### 공용 lab의 key 목록

lab의 전체 key를 세어 봤습니다.

| 구분 | 전체 | 활성 | 그중 만료 없음 |
| --- | --- | --- | --- |
| 전체 | 2,247 | 2,227 | 2,224 |
| `Alerting: <rule type>/<rule name>` | 2,167 | 2,164 | 2,164 |
| `TaskManager: workflow:...` | 9 | 2 | 2 |
| `TaskManager: agent-builder:...` | 6 | 0 | |

key의 96%가 alerting rule의 key였습니다. Kibana는 rule을 저장할 때마다 저장한 사람의 권한으로 key를 하나 만들고, 그 key로 rule을 실행합니다. 데모용 Security rule을 일괄로 켠 결과 rule 수만큼 key가 생겼습니다.
workflow의 수동 실행과 wait step 재개용 key(`workflow:run`, `workflow:resume`)는 실행이 끝나고 몇 시간 안에 무효화돼 있었습니다. scheduled workflow의 key(`workflow:scheduled`)는 workflow가 켜져 있는 동안 남습니다.

<span id="만료와-무효화는-언제-반영되나"></span>

## 만료와 무효화 반영 시점

만료 1분짜리 key와 바로 무효화한 key로 확인했습니다.

| 경우 | 결과 |
| --- | --- |
| [만료 기록](https://github.com/Munsik/engineering-notes/blob/main/labs/access/results/ech-9.5.5.json) 11:38:00.634 UTC, 요청 기록 11:38:03 UTC | 401 `unable to authenticate with provided credentials` |
| 무효화 직후 첫 요청(27ms 뒤) | 401, 같은 메시지 |
| 만료된 key의 조회 결과 | `invalidated: false`, 만료 시각만 지남 |

두 요청 모두 같은 오류를 받았습니다. 중간에 요청을 보내지 않아 언제부터 거절됐는지는 알 수 없습니다. 클라이언트 쪽 로그만으로는 key가 만료된 것인지 누가 무효화한 것인지 구분할 수 없습니다. key를 쓰는 서비스는 401을 받으면 알림을 보내게 하고, 원인은 key 조회 API로 확인합니다.

```json
GET _security/api_key?name=svc-report-batch*&active_only=false
```

만료되거나 무효화된 key는 [기본 보존 기간](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/security-settings#api-key-service-settings-delete-retention-period) 7일을 넘기면 삭제 대상이 됩니다. 노드별 삭제 작업 사이의 최소 간격은 기본 24시간입니다. 원인을 조사할 때는 목록에서 사라진 시각과 인증이 거부된 시각을 구분하세요.

## API key로 API key를 만들 때

자동화 도구에 `manage_own_api_key`를 준 key를 주고, 그 도구가 필요한 key를 직접 만들게 하는 구성을 생각할 수 있습니다. lab에서 시도하자 거부됐습니다.

```text
creating derived api keys requires an explicit role descriptor that is empty (has no privileges)
```

API key로 만드는 key(derived key)는 권한이 비어 있어야 합니다. key가 자기보다 넓거나 다른 권한의 key를 만들어 권한이 번지는 것을 막는 동작입니다. 서비스가 key를 발급해야 한다면 서비스 전용 사용자로 인증해 만들거나, 운영자가 `grant` API로 대신 만들어 줍니다.

key의 실제 권한은 key에 준 role descriptor와 만든 사람의 권한의 교집합입니다. 만든 사람보다 넓은 권한을 적어도 넓어지지 않습니다. 반대로 만든 사람의 권한이 나중에 넓어져도 key는 만들 때의 권한을 기준으로 합니다.

## 담당자가 바뀔 때

퇴사나 부서 이동 때 확인할 것은 그 사람이 만든 key만이 아닙니다. 그 사람이 마지막으로 저장한 rule과 workflow의 key도 그 사람의 권한으로 돕니다.

| 대상 | 확인 방법 | 조치 |
| --- | --- | --- |
| 사람용 key | `GET _security/api_key?username=<user>&active_only=true` | 용도를 확인하고 무효화. 필요하면 서비스 전용 사용자로 다시 발급 |
| alerting rule | Rules 화면에서 작성자, 또는 rule API의 `updated_by` | 담당 계정으로 rule을 다시 저장하면 key가 바뀜 |
| workflow | Workflows 화면의 Created By(마지막 저장자) | 담당 계정으로 다시 저장하거나 Enabled를 껐다 켬 |
| agent | Agent Builder는 대화하는 사용자의 권한으로 실행 | 조치 불필요 |

공식 문서는 사용자를 비활성화하거나 role을 바꿔도 workflow에 저장된 key가 자동으로 바뀌지 않는다고 적고 있습니다([Workflow authorization](https://www.elastic.co/docs/explore-analyze/workflows/authorization)). 반대로 key를 먼저 무효화하면 그 rule과 workflow가 실패하기 시작합니다. [Search 09](../../search/09-agents-in-production/#scheduled-workflow가-조용히-멈추는-경우)에서 scheduled workflow의 key를 무효화하자 다음 실행부터 `security_exception`으로 실패했고, workflow 목록에는 계속 활성 상태로 나왔습니다. 그래서 순서가 중요합니다.

1. 그 사람이 저장한 rule과 workflow 목록을 뽑습니다.
2. 담당 계정(개인이 아닌 운영 계정)으로 다시 저장합니다.
3. 그다음 그 사람의 계정을 비활성화하고 사람용 key를 무효화합니다.
4. 하루 뒤 rule 실행 실패와 workflow 실패를 확인합니다. rule 실행 실패를 알리는 감시 rule은 [탐지와 알림 01](../../detection/01-trustworthy-alerting/#rule-실행-실패)에 있습니다.

## 이름과 metadata 규칙

key 목록이 그 자체로 대장 역할을 하도록 만들 때 규칙을 정합니다.

```json
POST _security/api_key
{
  "name": "svc-report-batch-2026q4",
  "expiration": "90d",
  "metadata": {
    "owner_team": "platform",
    "purpose": "daily report export",
    "ticket": "CHG-2026-1130"
  },
  "role_descriptors": {
    "report-read": {
      "indices": [ { "names": ["reports-*"], "privileges": ["read"] } ]
    }
  }
}
```

- 이름: 용도와 교체 주기가 보이게(`svc-<서비스>-<기간>`)
- 만료: 사람용 30에서 90일, 서비스용은 교체 절차가 있으면 1년 이하
- metadata: 담당 팀, 용도, 변경 관리 번호. `_security/_query/api_key`로 metadata를 조건으로 찾을 수 있습니다

![Kibana API keys 화면에서 lab-로 검색한 결과. lab 실험용 key 12개가 모두 Personal이고, 만료 1분으로 만든 lab-ak-short는 Expired, 나머지는 Expires in a day 또는 Expires in 20 hours로 보입니다.](../../../assets/access/api-keys-lab.jpg)

## 정기 점검

분기에 한 번 아래를 봅니다.

```json
POST _security/_query/api_key
{
  "size": 100,
  "query": {
    "bool": {
      "must": [ { "term": { "invalidated": false } } ],
      "must_not": [
        { "exists": { "field": "expiration" } },
        { "prefix": { "name": "Alerting:" } },
        { "prefix": { "name": "TaskManager:" } }
      ]
    }
  },
  "sort": [ { "creation": "asc" } ]
}
```

- 만료 없는 사람용, 서비스용 key(위 query)
- 소유자가 퇴사했거나 비활성화된 key
- 90일 넘게 쓰이지 않은 key. 9.5.5의 key 조회 결과에는 마지막 사용 시각이 없어(`id`, `name`, `creation`, `expiration`, `invalidated`, `username`, `metadata` 등만 있음) audit log의 `authentication.api_key.id`로 찾습니다([03](../03-audit-log/))

<span id="계정-삭제-뒤에도-검색이-될까"></span>

## 계정 삭제 후 API key의 검색 권한

9.6.0 Trial에서 사용자 관리 서비스 계정에 읽기와 `manage_own_api_key`를 주고 5분짜리 키를 발급했습니다. 두 회차 모두 토큰이 남은 상태에서는 계정 삭제가 400으로 거절됐습니다. 토큰과 계정을 차례로 삭제한 뒤에도 키로 검색하면 삭제 전과 같은 200이었습니다. 키를 무효화한 뒤에야 401이 됐습니다. 퇴역 검증은 이전 키로 성공하는 요청이 0건인지 확인하는 단계까지 포함하세요.

별도로 4초 만료 키를 발급한 뒤 약 0.5초 간격으로 조회했습니다. 생성 응답 이후 첫 401은 3.079 / 3.099초였습니다. 서버 발급 시각과 측정 시작이 다르므로 이 값으로 만료 오차를 계산할 수 없습니다. Kibana의 자격 증명 자동 관리는 이 경로에 포함되지 않습니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [access1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/access1.json) · [access2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/access2.json)

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**정기 교체 때는 새 키로 예약 작업을 확인한 뒤 이전 키를 무효화하세요.**

수동 조회가 성공해도 예약 실행은 이전 키를 쓸 수 있습니다. 새 키로 한 주기 동안 실행한 이력을 대조하고, 기존 키를 무효화한 뒤 그 키로 접근이 거절되는지 확인하세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| 사람용 key | 만료 30에서 90일, 이름에 용도 |
| 서비스용 key | 서비스 전용 사용자 소유, 만료와 교체 절차 |
| rule, workflow | 개인이 아닌 운영 계정으로 저장. workflow는 9.6+에서 service account를 `run_as`로 지정 |
| 담당자 변경 | rule, workflow를 다시 저장한 뒤 계정 비활성화 |
| key 발급 자동화 | derived key는 권한이 없으므로 서비스 전용 사용자나 grant API |
| 점검 | 만료 없는 key, 소유자 없는 key, 안 쓰는 key |
