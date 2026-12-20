---
title: "OpenSearch와 구버전 Elasticsearch 데이터를 9.x로 이관하기"
description: "원본 버전과 접근 경로로 이관 방법을 좁힙니다. 전환 전에 문서 수와 mapping을 대조하고 같은 query의 검색 및 집계 결과를 비교합니다."
related:
  - change/08-major-upgrade
  - data/06-mappings-and-fields
  - ingest/05-count-reconciliation
sidebar:
  label: 10. 데이터 이관
  order: 10
---

이관 전후 문서 수는 같은데 일별 매출 합계가 다릅니다. 전환을 보류하고 첫 차이가 난 날짜를 찾았다면, 어떤 문서와 mapping, 시간대 설정을 비교해야 할까요?

:::note[기준]
- 대상은 Elasticsearch 9.5.x입니다. 공식 문서는 2026년 11월에 다시 확인했습니다.
- 다른 플랫폼에 대한 평가는 하지 않습니다. 공개 자료로 확인할 수 있는 호환성 차이만 적었습니다.
- 명령 모음과 검증 스크립트는 [`labs/change/data-migration.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/change/data-migration.console)에 있습니다.
- 9.5.5에서는 remote 절을 뺐습니다. 12월 18일에는 로컬 9.6.0 두 클러스터 사이에서 원격 이관을, ECH 9.6.0에서는 같은 클러스터 안에서 재시도를 실측했습니다.

2026년 12월 18일 추가 실측 · [환경·데이터·재현 절차](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)
:::

[핵심 판단](#key-takeaway)

## 이관 방식 비교

| 방식 | 소스 | 조건 | 장점 | 한계 |
| --- | --- | --- | --- | --- |
| reindex from remote | Elasticsearch 거의 모든 버전 | 대상 클러스터 `elasticsearch.yml`의 `reindex.remote.whitelist`, 소스 index의 `_source` | 대상 mapping으로 다시 색인됨. 중간 저장소 불필요 | 네트워크로 모든 문서를 읽음. 대용량은 느림 |
| snapshot 복원 | 호환되는 Elasticsearch 버전 | 대상이 소스보다 새 버전이고 index가 호환 범위 안 | 가장 빠름. 문서를 다시 색인하지 않음 | 소스의 mapping과 설정을 그대로 가져옴. 다른 플랫폼에는 쓸 수 없음 |
| archive index, searchable snapshot | 7.x 이하에서 만든 index의 snapshot | 9.x의 archive 기능 | 오래된 데이터를 다시 색인하지 않고 읽기 | read-only. 기능 제한 |
| Logstash | Elasticsearch, OpenSearch 등 | Logstash `elasticsearch` input이 소스를 읽을 수 있어야 함 | 버전과 플랫폼 차이를 흡수. 중간에 가공 가능 | Logstash 구성과 처리량 관리 |
| 소스 재수집 | 원본 로그, DB, 메시지 큐 | 원본이 남아 있어야 함 | 새 mapping, 새 pipeline으로 깨끗하게 | 원본 보관 기간 안에서만 |

reindex from remote는 공식 문서가 "만날 가능성이 있는 거의 모든 버전의 Elasticsearch"와 동작하도록 만들었다고 설명합니다. 7.10보다 오래된 소스에서는 point in time을 쓰지 못하고 scroll로 읽습니다([Reindex from remote](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reindex-indices#reindex-remote-compatibility)). snapshot은 더 오래된 버전으로 복원할 수 없고, index가 대상 버전과 호환돼야 합니다. 7.17 index를 9.x에 넣으려면 archive 기능이나 searchable snapshot을 써야 합니다([Snapshot compatibility](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore#snapshot-restore-version-compatibility)).

다른 플랫폼과는 snapshot 형식과 API가 달라서 snapshot 복원과 reindex from remote를 그대로 쓸 수 있다고 기대하면 안 됩니다. 이 경우 Logstash의 `elasticsearch` input으로 읽어 Elasticsearch output으로 쓰거나, 소스에서 다시 수집하는 방법이 현실적입니다. Logstash input이 특정 플랫폼 버전을 읽을 수 있는지는 시험해서 확인합니다.

## 고르는 기준

```mermaid
flowchart TB
  A{"원본을 다시<br/>수집할 수 있나"} -- 예 --> B["소스 재수집<br/>새 mapping과 pipeline으로"]
  A -- 아니오 --> C{"소스가<br/>Elasticsearch인가"}
  C -- 아니오 --> D["Logstash"]
  C -- 예 --> E{"mapping을<br/>바꿔야 하나"}
  E -- 아니오 --> F{"index가 9.x와<br/>호환되나"}
  F -- 예 --> G["snapshot 복원"]
  F -- "아니오, 7.x 이하" --> H["archive index<br/>또는 reindex from remote"]
  E -- 예 --> I["reindex from remote"]
```

- 이관을 계기로 mapping을 정리하고 싶다면 snapshot보다 reindex나 재수집이 적합합니다. snapshot은 소스의 문제까지 그대로 옮깁니다.
- 보관 기간이 정해진 로그라면, 오래된 데이터는 옮기지 않고 소스 클러스터를 보관 기간 동안 읽기 전용으로 두는 선택도 있습니다. cross-cluster search로 함께 검색할 수 있는지는 버전 조건을 확인합니다([08의 함께 확인할 것](../08-major-upgrade/#함께-확인할-것)).
- 대용량이라면 방식을 섞습니다. 최근 데이터는 재수집이나 reindex, 오래된 데이터는 snapshot이나 archive로 나눕니다.

## mapping과 수명주기 정책 옮기기

데이터보다 정의를 먼저 옮깁니다.

1. 소스의 index template, mapping, analyzer, ingest pipeline, ILM policy를 export합니다.
2. 대상 버전에서 바뀐 것을 반영합니다. deprecated 설정, 사라진 type, 이름이 바뀐 옵션을 확인합니다. 다른 플랫폼이라면 같은 이름의 설정도 동작이 다를 수 있습니다.
3. 대상에 template과 policy를 먼저 만들고, `_index_template/_simulate_index`로 결과를 확인합니다([04](../04-data-definitions/#적용-전에-확인하는-api)).
4. 로그나 metric이라면 이 기회에 data stream과 LogsDB, TSDS로 옮길지 정합니다([데이터 설계 03](../../data/03-storage-footprint/), [데이터 설계 07](../../data/07-time-series/)).

analyzer는 특히 주의합니다. 같은 문장이라도 tokenizer와 filter가 다르면 검색 결과가 달라집니다. 소스와 대상에서 같은 문장을 `_analyze`로 돌려 token을 비교합니다.

## reindex from remote 실행

```yaml
# 대상 클러스터 elasticsearch.yml. 노드 재시작 필요
reindex.remote.whitelist: ["old-es-01:9200", "old-es-02:9200"]
```

소스가 사설 CA 인증서를 쓰면 대상 노드가 그 CA를 신뢰하도록 설정해야 합니다([Remote reindex with a private CA](https://www.elastic.co/docs/manage-data/migrate/migrate-from-a-self-managed-cluster-with-a-self-signed-certificate-using-remote-reindex)).

```console
POST _reindex?wait_for_completion=false
{
  "source": {
    "remote": {
      "host": "https://old-es-01:9200",
      "username": "migrator",
      "password": "<secret>"
    },
    "index": "app-logs-2026.10.*",
    "size": 2000,
    "query": { "range": { "@timestamp": { "lt": "2026-11-01" } } }
  },
  "dest": {
    "index": "logs-app-default",
    "op_type": "create"
  }
}

# 진행 상황
GET _tasks?actions=*reindex&detailed=true
```

- data stream으로 넣을 때는 `op_type: create`가 필요합니다.
- 원격 reindex는 slicing을 지원하지 않습니다. 처리량을 높이려면 index나 기간을 나눠 여러 요청을 동시에 돌립니다. 소스 클러스터의 부하를 같이 봅니다.
- 원격 요청의 `size`는 배치 크기입니다. 원격 reindex는 대상 노드의 on-heap buffer(기본 최대 100MB)에 배치를 받으므로, 문서가 크면 `size`를 줄입니다.
- 실패한 문서는 응답의 `failures`에 남습니다. 대상 mapping과 맞지 않는 문서가 대부분입니다.

## 검증

문서 수만 맞추고 끝내면 안 됩니다. 네 단계로 확인합니다.

| 단계 | 방법 | 기준 |
| --- | --- | --- |
| 문서 수 | 같은 기간, 같은 조건으로 `_count` 비교 | 일치. 다르면 기간을 나눠 어디서 다른지 좁힘 |
| 표본 문서 | ID나 고유 키로 무작위 표본을 뽑아 필드별 비교 | 의도한 변환 외에는 일치 |
| 집계 결과 | 대표 dashboard와 보고서가 쓰는 집계를 양쪽에서 실행 | 일치. 근사 집계(cardinality 등)는 허용 오차를 미리 정함 |
| 검색 결과 | 대표 query 상위 결과 비교 | analyzer를 바꿨다면 차이를 설명할 수 있어야 함 |

```console
# 기간별 문서 수. 소스와 대상에서 같은 요청을 실행해 비교
GET logs-app-default/_search
{
  "size": 0,
  "query": { "range": { "@timestamp": { "gte": "2026-10-01", "lt": "2026-11-01" } } },
  "aggs": {
    "per_day": { "date_histogram": { "field": "@timestamp", "calendar_interval": "day", "time_zone": "Asia/Seoul" } }
  }
}
```

날짜별 비교에서는 `time_zone`을 양쪽에서 같게 둡니다. 시간대를 빼면 하루 경계가 달라져 날짜마다 조금씩 어긋나 보입니다. 소스 시스템이 날짜를 시간대 없이 저장했는지도 확인합니다. 원본 대비 건수를 맞추는 방법은 [수집 05](../../ingest/05-count-reconciliation/)의 접근을 그대로 쓸 수 있습니다.

### 건수가 같아도 다시 읽어야 하는 이유

**원격 이관.** 로컬 9.6.0 두 클러스터 사이에서 원본 5,000건 중 11월 1일 이전 4,500건을 배치 크기 2,000으로 복사했습니다. 새 index로 두 번 모두 3개 배치에서 4,500건을 생성했습니다(276 / 179ms). 같은 ID로 `create`를 재시도하자 매번 생성 0건, 충돌 4,500건이었습니다(71 / 45ms). 필터를 통과한 원본 대비 저장률은 모두 100%였습니다. loopback 환경이라 구버전·OpenSearch 호환성, TLS와 실제 회선 처리량은 별도 검증이 필요합니다. [원본 결과](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/local-remote.json)

**대상 문서가 바뀌었다면.** ECH 9.6.0의 일반 index에 41건을 복사하고 순번 하나를 1에서 99로 바꿨습니다. [`create`와 `conflicts: proceed`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex)로 재시도하면 두 번 모두 실패 목록이 비어도 41건이 충돌했습니다. 건수는 같지만 순번 합계가 219에서 317로 바뀐 채였습니다. 기본 덮어쓰기는 두 번 모두 41건을 갱신해 합계를 219로 돌렸습니다.

충돌률은 `version_conflicts / total`입니다. 100%라면 이번 요청으로는 한 건도 새로 넣지 못했습니다. 먼저 어느 쪽 변경을 살릴지 정하고 ID별 값을 대조하세요. 합계가 같아도 서로 상쇄되는 오류가 있을 수 있습니다. data stream 대상에는 `create`가 필수입니다. [원본 결과](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-migration.json)

충돌이 일부일 때도 같은 결정을 내려야 합니다. [9.6.0 단일 노드 실험](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/boundaries)에서 원본 3건 중 첫 ID만 대상에 있었고, 그 값은 원본 1, 대상 99였습니다. `create`와 `conflicts: proceed`로 실행하면 두 건을 추가하고 한 건은 충돌해 99가 남았습니다. 같은 초기 상태에서 기본 쓰기 방식은 두 건을 추가하고 99를 1로 바꿨습니다. 두 회차 모두 최종 건수는 양쪽 모두 3건이었습니다.

## 전환 순서

```mermaid
flowchart LR
  A["정의 이관<br/>template, pipeline, policy"] --> B["과거 데이터 이관"]
  B --> C["병행 적재<br/>새 데이터를 양쪽에"]
  C --> D["검증<br/>건수, 표본, 집계"]
  D --> E["읽기 전환<br/>dashboard, 애플리케이션"]
  E --> F["관찰 기간"]
  F --> G["쓰기 중단<br/>소스는 읽기 전용"]
  G --> H["소스 폐기"]
```

- 과거 데이터를 옮기는 동안 들어오는 데이터는 병행 적재로 받습니다. 수집 계층에서 양쪽에 쓰거나, 큐에서 두 소비자를 둡니다. 이관 기준 시각을 하나 정해서 그 이전은 이관으로, 이후는 병행 적재로 채우면 겹치거나 빠지는 구간이 생기지 않습니다.
- 애플리케이션은 index 이름 대신 alias를 보게 하면 전환이 alias 교체 한 번으로 끝납니다.
- 읽기를 전환한 뒤에도 소스는 관찰 기간 동안 쓰기를 유지합니다. 문제가 생기면 읽기만 되돌리면 됩니다.
- Kibana 객체(dashboard, rule)는 [05](../05-kibana-objects/)와 [06](../06-dashboards-as-code/)의 방법으로 옮깁니다. 다른 플랫폼의 시각화 객체는 형식이 다르므로 다시 만드는 것을 전제로 계획합니다.

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**문서 수가 같아도 매출 합계가 다르면 전환을 보류하세요.**

문서 수만으로 어느 합계가 맞는지 알 수 없습니다. 양쪽의 시간 범위와 금액 필드 타입을 맞춘 뒤 같은 집계를 실행하고 차이가 남은 거래를 원장과 대조하세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| 방식 | mapping을 정리하려면 reindex from remote나 재수집, 빨리 옮기려면 snapshot, 다른 플랫폼은 Logstash나 재수집 |
| 대용량 | 최근 데이터는 재수집이나 reindex, 오래된 데이터는 snapshot이나 archive로 나눔 |
| 순서 | 데이터보다 template, pipeline, ILM 같은 정의를 먼저 옮기고 simulate로 확인 |
| analyzer | 양쪽에서 같은 문장을 `_analyze`로 돌려 token을 비교 |
| reindex from remote | data stream은 `op_type: create`. slicing이 없어 기간을 나눠 병렬로. 문서가 크면 `size`를 줄임 |
| 검증 | 문서 수, 표본 문서, 집계 결과, 검색 결과 네 단계. 날짜별 비교는 같은 `time_zone` |
| 전환 | 기준 시각으로 이관과 병행 적재를 나눔. 애플리케이션은 alias로 읽기 전환, 소스는 관찰 기간 동안 쓰기 유지 |

## 참고 문서

- [Reindex indices examples (remote 포함)](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reindex-indices)
- [Reindex from a self-managed cluster using a private CA](https://www.elastic.co/docs/manage-data/migrate/migrate-from-a-self-managed-cluster-with-a-self-signed-certificate-using-remote-reindex)
- [Reindex data stream API](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reindex-data-stream)
- [Snapshot and restore](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)
- [Reading indices from older Elasticsearch versions](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/reading-indices-from-older-elasticsearch-versions)
