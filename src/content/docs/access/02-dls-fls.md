---
title: "Elasticsearch DLS·FLS로 문서와 필드 접근 제한하기"
description: "같은 index에서 DLS는 읽을 문서를, FLS는 읽을 필드를 정합니다. 같은 index에 제한 없는 권한을 주는 다른 role이 있는지 함께 확인합니다."
related:
  - access/01-roles-and-spaces
  - access/05-security-review
  - search/07-context-assembly
sidebar:
  label: 02. DLS와 FLS
  order: 2
---

두 부서가 index를 공유합니다. 다른 부서의 문서는 숨기고, 자기 부서 문서에서도 급여는 숨겨야 합니다. 문서 수준 보안(DLS)과 필드 수준 보안(FLS)을 함께 적용할 때 조회 결과와 응답 시간은 어떻게 달라질까요?

:::note[기준]
- Elasticsearch 9.x 기준입니다. 공식 문서는 2026년 11월에 다시 확인했습니다([Controlling access at the document and field level](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level)).
- 실측은 Elastic Cloud Hosted 9.5.5에서 했습니다. lab의 syslog 200만 건을 reindex하며 `dept`(20개 부서), `grade`(5%가 `secret`), `owner`, `salary`, `ssn_masked` field를 붙인 index(`lab-acl`, shard 1개, segment 1개)를 썼습니다. 권한은 DLS, FLS를 건 API key로 바꿔 가며 같은 요청을 보냈습니다.
- 실험 코드와 결과는 [`labs/access/`](https://github.com/Munsik/engineering-notes/tree/main/labs/access)에 있습니다.

DLS와 FLS는 두 구독표에서 모두 Platinum과 Enterprise에 표시됩니다. 일반적인 role 기반 권한만으로 같은 제한이 적용되지는 않습니다. ([자체 구축](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), 2026-12-19)
:::

[핵심 판단](#key-takeaway)

## 설정

DLS는 role의 index 권한에 query를, FLS는 `field_security`를 넣습니다.

```json
POST _security/role/data-payment-logs-read
{
  "indices": [
    {
      "names": ["logs-app-*"],
      "privileges": ["read", "view_index_metadata"],
      "query": { "term": { "org.id": "payment" } },
      "field_security": {
        "grant": ["*"],
        "except": ["user.ssn", "user.salary"]
      }
    }
  ]
}
```

- DLS query는 검색 요청의 query와 같은 문법입니다. 문서마다 권한을 판단할 field(`org.id` 같은)가 색인 시점에 들어 있어야 합니다. 수집 단계에서 이 field를 빠짐없이 넣는 것이 DLS 설계의 대부분입니다.
- 사용자 속성으로 query를 만드는 template도 씁니다. `{{_user.metadata.group_id}}`처럼 사용자 metadata를 넣을 수 있습니다. SSO 사용자라면 template에서 쓸 metadata가 실제로 채워지는지 `GET _security/_authenticate`로 먼저 확인합니다.
- multi-field는 따로 가려야 합니다. `city`를 가렸어도 `city.keyword`는 보입니다. `except`에 `city`, `city.*`를 함께 적습니다.
- DLS, FLS가 걸린 사용자는 그 index에 쓰지 않는 것을 전제로 합니다. update API와 bulk의 update는 지원하지 않습니다.

## 성능

권한별로 검색, 집계, 전체 건수 조회를 실행했습니다. 각 조합에서 query cache와 request cache를 비운 뒤 첫 요청을 따로 기록하고 같은 요청을 12회 더 보냈습니다. 모든 요청에서 request cache는 껐습니다. [기존 수집기](https://github.com/Munsik/engineering-notes/blob/96f74870e018d9a5658c70aa3fb4a738cc7e42ce/labs/access/run_in_kibana.js#L55-L59)는 12개를 정렬한 뒤 7번째 값만 [요약 파일](https://github.com/Munsik/engineering-notes/blob/main/labs/access/results/ech-9.5.5.json)의 `median`에 저장했습니다. 6번째 값이 없어 중앙값인 두 값의 평균을 구할 수 없습니다. 표의 반복 값은 모두 7번째 값이며 단위는 서버가 기록한 `took`(ms)입니다.

| 권한 | 보이는 문서 | 검색(match, 10건) 첫 요청 / 7번째 | 집계(owner top 10 + 평균 salary) 7번째 | count 7번째 |
| --- | --- | --- | --- | --- |
| 제한 없음 | 2,000,000 | 0 / 0ms | 128ms | 1ms |
| DLS 1개 부서(5%) | 100,101 | 4 / 1ms | 60ms | 0ms |
| DLS 10개 부서(50%) | 1,001,022 | 4 / 2ms | 104ms | 1ms |
| DLS bool(3개 부서, `secret` 제외) | 260,324 | 13 / 2ms | 69ms | 1ms |
| FLS(`salary`, `ssn_masked` 제외) | 2,000,000 | 8 / 2ms | 78ms | 1ms |

DLS를 적용한 세 조건에서 첫 검색은 4~13ms, 반복 검색의 7번째 값은 1~2ms였습니다. FLS로 급여를 가리면 평균은 null입니다. 반환하는 정보가 달라진 집계 시간을 같은 작업의 성능 향상으로 계산할 수 없습니다. 이 기록으로는 캐시 효과도 분리할 수 없습니다.

[로컬 9.6.0 trial 대조 실험](https://github.com/Munsik/engineering-notes/tree/3d8a83328dbc1b5ed922994ec6f7f03a99588762/labs/access)에서는 새 노드 두 대에 각각 합성 문서 20,000건을 넣고 다섯 가지 권한 조합의 실행 순서를 뒤집었습니다. 부서 3만 허용하고 급여를 가리면 두 회차 모두 1,000건과 평균 null이었습니다. 같은 index에 제한 없는 읽기 권한을 더하자 두 번 모두 20,000건과 평균 6,349.5가 나왔습니다.

제한 없는 계정의 첫 요청은 맨 먼저 실행했을 때 43ms, 맨 뒤에서는 2ms였습니다. 두 role을 합친 계정은 반대 순서에서 1ms와 38ms였습니다. 두 회차 모두 가장 먼저 실행한 조합의 첫 요청이 가장 느렸습니다. 이후 12회 중앙값은 다섯 조합 모두 1~2ms 범위였습니다. 운영 환경에서는 같은 업무 결과를 돌려주는 조건끼리 실행 순서를 바꿔 비교하세요.

## 새는 정보

### FLS

`salary`, `ssn_masked`를 가린 key로 여러 방법을 시도했습니다.

| 시도 | 결과 |
| --- | --- |
| `_source` | 두 field 없음 |
| `avg` 집계 | null |
| `range` query(`salary >= 9000`) | 0건. 관리자는 284,634건 |
| `exists` query | 0건 |
| `_field_caps` | 두 field가 목록에 없음 |

FLS로 가린 field는 그 사용자에게 없는 field처럼 동작했습니다. 값으로 조건을 걸어 건수를 세는 방식으로도 알아낼 수 없었습니다.

### DLS

`dept: d3`만 보이는 key로 시도했습니다.

| 시도 | 결과 | 새는 정보 |
| --- | --- | --- |
| `terms` 집계(`dept`) | d3 100,101건만 | 없음 |
| `_field_caps` | `salary`, `ssn_masked` 포함 모든 field | field 이름 |
| `significant_terms`의 `bg_count` | 2,000,000 | index 전체 문서 수 |
| `explain`의 BM25 통계 | N = 2,000,000 | index 전체 문서 수, term 빈도 |
| `_terms_enum` | 빈 목록 | 없음 |
| `profile: true` | 거부: `A search request cannot be profiled if document level security is enabled` | 없음 |

DLS는 문서를 가리지만 index 단위 정보는 남습니다. 공식 문서도 점수 계산에 쓰는 index 통계는 role query를 반영하지 않으며, 집계로 접근할 수 없는 문서의 term이나 건수를 알아낼 수 있다고 적고 있습니다.
실무에서 문제가 되는 경우는 두 가지입니다.

- field 이름 자체가 민감한 경우(특정 사업, 프로젝트 이름이 field명에 들어감). DLS로는 가릴 수 없으므로 FLS를 함께 걸거나 index를 나눕니다.
- 다른 부서의 데이터 규모가 민감한 경우(전체 거래 건수). index를 나눕니다.

## 여러 role이 합쳐질 때

같은 index에 대한 role이 여러 개면 DLS는 OR로, FLS는 field 합집합으로 합쳐집니다. lab에서 확인한 결과입니다.

| 조합 | 보인 문서 | `salary` |
| --- | --- | --- |
| d3만 허용하고 급여를 가린 role + `lab-*` `read` role | 2,000,000 | 보임 |
| d3(FLS 없음) + d4(FLS로 `salary` 제외) | 200,390 | d3, d4 모두 보임 |

마지막 조합에서 d4 role은 `salary`를 가리려 했지만, d3 role에 FLS가 없어 index 전체에 "모든 field"가 적용됐습니다. 부서마다 다른 field를 가려야 한다면 DLS, FLS 조합으로 풀지 말고 index를 나눕니다. role 설계는 [01](../01-roles-and-spaces/#여러-role이-합쳐질-때)에서 다뤘습니다.

## 운영에서 같이 볼 것

- 위 `term` 조건은 `org.id`가 빠진 문서와 일치하지 않습니다. 특정 부서를 `must_not`으로 제외하기만 하면 부서가 없는 문서가 남을 수 있습니다. 실제 role 전체를 적용한 계정으로 양쪽을 시험하고, 누락 건수는 전체 문서를 볼 수 있는 점검 계정으로 세세요.

```sql
FROM logs-app-*
| WHERE @timestamp > NOW() - 1 day AND org.id IS NULL
| STATS missing = COUNT(*) BY data_stream.dataset
```

- 지원하지 않는 query: DLS role query에는 `has_child`, `has_parent`, terms lookup, `now`가 들어간 date math를 쓸 수 없습니다. DLS가 걸린 사용자에게는 suggester가 무시됩니다.
- request cache: role query를 stored script template으로 만들면 request cache가 꺼집니다. dashboard처럼 같은 요청이 반복되는 화면은 inline template이나 고정 query를 씁니다.
- RAG와 agent: semantic 검색과 agent tool도 사용자 권한으로 돌면 DLS가 그대로 적용됩니다. [Search 07](../../search/07-context-assembly/#권한)에서 같은 방식으로 확인했습니다.

## 판단 기준 요약

두 문서에 각각 `team`과 `private`을 넣었습니다. 제한된 역할로는 A팀 문서의 `team`만 보였고, 같은 index의 읽기 역할을 더하자 두 팀 모두 `private`까지 보였습니다. 이 비교에서는 응답 시간을 평가하지 않았습니다. [로컬 9.6.0에서 두 번 확인한 결과](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**급여를 숨겨야 하는 팀원이 동료의 급여를 볼 수 있다면 접근 승인을 보류하세요.**

다른 부서의 문서가 안 보이는지만 확인하면 자기 부서의 급여 노출을 놓칠 수 있습니다. 실험에서 같은 인덱스에 제한 없는 읽기 권한을 더하자 두 부서의 급여가 모두 보였습니다. 사용자의 역할을 모두 적용한 상태에서 허용된 문서만 보이고 급여 필드가 숨겨지는지 다시 확인한 뒤 승인하세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| index 분리와 DLS | 데이터 규모나 field 이름도 민감하면 index 분리, 문서 내용만 민감하면 DLS |
| DLS query | keyword field의 `term`, `terms`. 복잡한 조건은 수집 단계에서 권한 field로 |
| FLS | 민감 field와 그 multi-field를 함께 `except`에 |
| 여러 role | 같은 index에 제한 없는 role이 함께 붙지 않게. 부서마다 다른 FLS가 필요하면 index 분리 |
| 성능 확인 | 운영 index에서 첫 요청과 반복 요청을 나눠 측정 |
| 운영 감시 | 권한 field가 빠진 문서 수 |
