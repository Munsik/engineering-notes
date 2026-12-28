---
title: "OpenSearch와 구버전 Elasticsearch 데이터를 9.x로 이관하기"
description: "원본 버전과 접근 경로로 이관 방법을 좁힙니다. 전환 전에 문서 수와 mapping을 대조하고 같은 조건으로 검색한 결과와 집계를 비교합니다."
related:
  - change/08-major-upgrade
  - data/06-mappings-and-fields
  - ingest/05-count-reconciliation
sidebar:
  label: 10. 데이터 이관
  order: 10
tags: [changes, storage, audit]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-25'
---

이관 전후 문서 수는 같은데 일별 매출 합계가 다릅니다. 전환을 보류하고 첫 차이가 난 날짜를 찾았다면, 어떤 문서와 mapping, 시간대 설정을 비교해야 할까요?

:::note[기준]
- 대상은 자체 관리형 Elasticsearch 9.6.0입니다. 2026년 12월 24일에 [9.x API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex)와 [릴리스 노트](https://www.elastic.co/docs/release-notes/elasticsearch)를 대조했습니다. Serverless는 범위에서 뺐습니다.
- 9.6.0에서 로컬 두 클러스터 사이의 원격 복사와 Hosted 한 클러스터 안의 재시도를 따로 측정했습니다. 이 글의 수치는 이 측정과 아래 링크한 실험의 저장 응답에서 [다시 계산해](https://github.com/Munsik/engineering-notes/tree/f48e1853867dfe8d494be6361a6287fcd8bb970e/labs/editorial-103/ledger-and-migration) 같은 값을 확인했습니다. 개별 응답이 남지 않은 과거 9.5.5 점검은 근거에서 뺐습니다.
- 아래 요청은 서울 기준 10월을 이관하는 예시입니다. [기존 Console 명령](https://github.com/Munsik/engineering-notes/blob/main/labs/change/data-migration.console)과 과거 실험의 날짜 조건은 다릅니다. 예시 요청의 실행 결과와 OpenSearch 연동은 이 글에서 확인하지 않았습니다.

2026년 12월 18일 추가 실측 · [환경·데이터·재현 절차](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)
:::

[핵심 판단](#key-takeaway)

## 이관 방식 비교

| 방식 | 소스 | 조건 | 장점 | 한계 |
| --- | --- | --- | --- | --- |
| reindex from remote | Elasticsearch | 원본의 `_source`와 원격 호스트 접근이 필요 | 새 mapping으로 색인 | 일치하는 문서를 네트워크로 읽음 |
| snapshot 복원 | 호환되는 Elasticsearch snapshot | snapshot 버전과 index 생성 버전을 각각 확인 | 문서를 다시 색인하지 않음 | 기존 mapping 유지 |
| archive index 또는 searchable snapshot | 이전 버전의 Elasticsearch index | 버전별 호환성과 구독 확인 | 과거 기록을 가끔 조회할 때 적합 | 읽기 전용이며 지원하는 검색에 제한이 있음 |
| Logstash | Elasticsearch 또는 OpenSearch | 원본을 읽을 수 있는 input 필요 | 전송 중 변환 가능 | 플러그인 호환성과 처리량 확인 필요 |
| 재수집 | 로그, DB, 메시지 큐 | 원본과 재처리 경로가 남아 있어야 함 | 새 mapping과 pipeline을 적용 | 보관 기간에 따라 복구 범위가 달라짐 |

[원격 재색인](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reindex-indices)은 query를 원본에 그대로 전달하므로 원본이 지원하는 문법을 쓰세요. 9.6.0은 원본이 Elasticsearch 7.10 이상이면 PIT(point in time)로 문서를 나눠 읽습니다. 이때 요청의 `scroll`은 무시되고 [`cluster.reindex.pit.keep_alive`](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/index-management-settings)가 PIT 유지 시간을 정합니다(기본 15분). 7.10 미만의 원본에서만 `scroll`로 검색 상태 유지 시간을 조정하세요.

[snapshot 호환성 표](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)에서 snapshot을 만든 버전이 대상보다 높지 않은지 먼저 확인하세요. 그다음 index 생성 버전을 확인합니다. 9.6.0에서 5.x와 6.x index를 읽을 때는 archive 기능을, 7.x는 archive 또는 searchable snapshot을 검토합니다. 두 기능 모두 [자체 관리형 구독표 3쪽](https://www.elastic.co/pdf/subscriptions-2026-12-07.pdf)에서 Enterprise에 해당합니다.

[아카이브 index](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/reading-indices-from-older-elasticsearch-versions)에서는 검색과 필드 기능 조회가 가능하지만 ID로 문서 한 건을 읽는 GET과 쓰기는 지원하지 않습니다. 쓰기가 필요하고 `_source`를 읽을 수 있다면 새 index로 재색인하세요.

Logstash로 옮길 때는 원본에 따라 [Elasticsearch input](https://www.elastic.co/docs/reference/logstash/plugins/plugins-inputs-elasticsearch) 또는 [OpenSearch input](https://docs.opensearch.org/latest/tools/logstash/read-from-opensearch/)을 고릅니다. [Elasticsearch output](https://www.elastic.co/docs/reference/logstash/plugins/plugins-outputs-elasticsearch)과 함께 사용할 버전을 정하고, 표본의 ID와 필드가 보존되는지 먼저 시험하세요. 각 플러그인 문서만으로 조합의 호환성을 판단할 수는 없습니다.

## 고르는 기준

```mermaid
flowchart TB
  A{"원본을 다시<br/>수집할 수 있나"} -- 예 --> B["소스 재수집<br/>새 mapping과 pipeline으로"]
  A -- 아니오 --> C{"소스가<br/>Elasticsearch인가"}
  C -- 아니오 --> D["원본 전용 Logstash input 검증"]
  C -- 예 --> E{"mapping을<br/>바꿔야 하나"}
  E -- 아니오 --> F{"일반 복원이 가능한가"}
  F -- 예 --> G["snapshot 복원"]
  F -- 아니오 --> H["읽기 전용이면 버전과 구독 확인<br/>쓰기가 필요하면 원격 복사 검토"]
  E -- 예 --> I{"모든 문서에 _source가 있고<br/>대상에서 원본에 접속할 수 있나"}
  I -- 예 --> J["원격 재색인"]
  I -- 아니오 --> K["복사 보류 후 원본 확보 또는 연결 점검"]
```

- mapping을 바꿔야 해도 원본에서 `_source`를 비활성화했다면 [원격 재색인](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex)을 할 수 없습니다. 원본 로그나 DB에서 문서를 다시 만들 수 있는지 확인하세요. 일반 스냅샷 복원은 기존 mapping을 유지합니다.
- 보관 기간이 얼마 남지 않은 로그는 소스 클러스터를 읽기 전용으로 유지하는 편이 나을 수도 있습니다. 두 클러스터를 함께 검색하려면 [08의 버전 조건](../08-major-upgrade/#함께-확인할-것)을 확인하세요.
- 데이터가 많다면 최근 자료는 재수집이나 reindex로 옮기고, 가끔만 조회할 과거 자료에는 호환되는 snapshot이나 archive를 검토하세요.

## mapping과 수명주기 정책 옮기기

[재색인](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex)은 원본의 mapping이나 shard 수, replica 수를 복사하지 않습니다. 대상 설정을 먼저 준비하세요. 원본에서 이미 변환한 문서라면 [같은 pipeline을 다시 적용](https://www.elastic.co/docs/manage-data/migrate/migrate-data-using-reindex-api)해도 값이 유지되는지 확인하세요. 예를 들어 금액을 100배로 바꿔 저장했다면 과거 자료를 복사할 때는 이 변환을 건너뛰세요.

1. Elasticsearch 원본에서는 index template, mapping, analyzer, ingest pipeline과 ILM 정책을 확보하세요. 다른 플랫폼이라면 각 설정이 하는 일을 먼저 기록하세요.
2. 대상 버전에서 지원하는 설정과 비교하고 폐기 예정이거나 삭제된 옵션을 확인하세요. 이름이 같아도 실제 동작을 대조해야 합니다.
3. 대상에 template과 정책을 만들고 [`_index_template/_simulate_index`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-simulate-index-template)로 새 index에 적용될 설정을 확인합니다([04](../04-data-definitions/#적용-전에-확인하는-api)).
4. 로그는 [LogsDB](../../data/03-storage-footprint/), 시계열 지표는 [TSDS](../../data/07-time-series/)가 해당 데이터에 맞는지 검토하세요.

양쪽 index에서 같은 필드와 문장을 지정해 [`_analyze`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-analyze)로 token을 비교하세요. 두 곳에서 모두 `standard`만 지정하면 실제 필드의 analyzer 차이를 놓칠 수 있습니다.

## reindex from remote 실행

```yaml
# 대상 클러스터 elasticsearch.yml. 노드 재시작 필요
reindex.remote.whitelist: ["old-es-01:9200", "old-es-02:9200"]
```

자체 관리형에서는 요청을 조정할 수 있는 모든 **대상** 노드에 [원본의 `호스트:포트`](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reindex-indices)를 허용하세요. 위 목록에는 프로토콜을 빼고 아래 요청의 `remote.host`에는 `https://`를 포함합니다. [`reindex.remote.blocklist`](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/index-management-settings)에도 일치하면 연결이 차단됩니다.

Elastic Cloud Hosted와 ECE의 [기본 허용 목록](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/index-management-settings)은 `["*.io:*", "*.com:*"]`입니다. 예시의 `old-es-01:9200`은 여기에 없습니다. [사용자 설정에서 목록을 지정하면 기본값을 대체](https://www.elastic.co/docs/manage-data/migrate/migrate-data-using-reindex-api)하므로 계속 사용할 원본도 함께 넣으세요. 대상에서 원본에 실제로 접속할 수 있어야 합니다. 원본이 사설 인증 기관을 쓴다면 대상에서 해당 기관을 신뢰하도록 설정하세요([Hosted 절차](https://www.elastic.co/docs/manage-data/migrate/migrate-from-a-self-managed-cluster-with-a-self-signed-certificate-using-remote-reindex)).

아래 요청은 대상 클러스터에서 실행합니다. 원본 `app-logs`가 10월 거래를 모두 포함하고 대상 `logs-app-default`는 이미 만든 일반 data stream이라고 가정합니다. 여러 원본 index에서 ID가 겹치는지, 각 문서의 [`@timestamp`를 대상의 `date` 또는 `date_nanos`로 읽을 수 있는지](https://www.elastic.co/docs/manage-data/data-store/data-streams) 확인하세요. 보안 기능을 사용하면 [원격 사용자에게 클러스터 `monitor`와 원본 `read`, 대상 사용자에게 `write`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex)가 필요합니다.

```console
POST _reindex?wait_for_completion=false
{
  "source": {
    "remote": {
      "host": "https://old-es-01:9200",
      "username": "migrator",
      "password": "<secret>"
    },
    "index": "app-logs",
    "size": 2000,
    "query": { "range": { "@timestamp": { "gte": "2026-10-01T00:00:00+09:00", "lt": "2026-11-01T00:00:00+09:00" } } }
  },
  "dest": {
    "index": "logs-app-default",
    "op_type": "create"
  }
}

# 응답의 task 값으로 <task_id>를 바꿉니다.
GET _reindex/<task_id>
```

- [Reindex API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex)는 data stream에 쓸 때 `op_type: create`를 요구합니다. 위 요청은 버전 충돌이 나면 중단됩니다. 뒤의 일반 index 실험에서는 `conflicts: proceed`로 충돌을 세면서 복사를 계속했습니다.
- **재시도 전에 거래가 이미 복사됐는지 확인하세요.** 일반 [data stream](https://www.elastic.co/docs/manage-data/data-store/data-streams)은 rollover 때 쓰기 대상이 새 index로 바뀝니다. 이전 index에만 있는 `_id`로 다시 쓰면 충돌 없이 같은 거래가 한 번 더 들어갈 수 있습니다. 첫 복사분이 [검색에 반영된 뒤](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-refresh) `logs-app-default` 전체에서 거래 ID별로 [`_index`와 `_id`](https://www.elastic.co/docs/manage-data/data-store/data-streams/use-data-stream)를 대조하세요. 누락을 확인한 건만 다시 보내세요.
- [원격 복사](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reindex-indices)는 slicing을 지원하지 않습니다. 병렬 처리가 필요하면 범위를 나누고 양쪽 부하를 관찰하세요. 문서가 크면 기본 최대 100 MB인 heap 버퍼에 맞게 배치당 문서 수(`size`)를 줄입니다.
- 9.5부터 [작업 ID로 상태를 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-get-reindex)할 수 있습니다. 조회에는 `monitor`, `monitor_reindex`, `manage_reindex` 중 하나가 필요합니다. 완료 후 `error`와 `response`를 구분하고, 응답에서 시간 초과, `failures`, `version_conflicts`와 생성 건수를 확인하세요. 작업을 찾을 수 없어도 일부 문서는 이미 기록됐을 수 있습니다.

## 검증

먼저 양쪽에서 같은 거래 기간과 처리 시점을 기준으로 삼으세요. 한쪽에만 늦게 도착한 거래가 있다면 그 차이를 따로 기록합니다.

| 단계 | 방법 | 기준 |
| --- | --- | --- |
| 문서 수 | 같은 기간과 조건으로 [`_count`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-count) 비교 | 다르면 기간을 나눠 차이가 나는 구간 확인 |
| 표본 문서 | ID나 고유 키로 무작위 표본을 뽑아 필드별 비교 | 의도한 변환 외에는 일치 |
| 집계 결과 | 양쪽에서 같은 업무 집계 실행 | 금액은 원장과 대조. [cardinality](https://www.elastic.co/docs/reference/aggregations/search-aggregations-metrics-cardinality-aggregation) 같은 근사 집계는 허용 오차를 미리 지정 |
| 검색 결과 | 대표 query 상위 결과 비교 | analyzer를 바꿨다면 차이를 설명할 수 있어야 함 |

```console
# 대상의 일별 건수. 원본에서는 logs-app-default를 app-logs로 바꿉니다.
GET logs-app-default/_search
{
  "size": 0,
  "query": { "range": { "@timestamp": { "gte": "2026-10-01T00:00:00+09:00", "lt": "2026-11-01T00:00:00+09:00" } } },
  "aggs": {
    "per_day": { "date_histogram": { "field": "@timestamp", "calendar_interval": "day", "time_zone": "Asia/Seoul" } }
  }
}
```

[`range`](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-range-query)는 서울 시각 10월 1일 0시를 포함하고 11월 1일 0시는 제외합니다. [`date_histogram`의 `time_zone`](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-datehistogram-aggregation)은 조회된 문서를 어느 날짜에 묶을지 정합니다. 조회 범위는 바꾸지 않습니다. 위 요청은 일별 건수만 셉니다. 기본 설정에서는 첫 문서가 잡힌 날부터 마지막 문서가 잡힌 날까지만 집계 결과에 나옵니다. 원본에 10월 1일과 31일 거래가 한 건씩 있고 대상에는 31일 거래만 있다고 가정해 보세요. 양쪽에 나온 날짜만 비교하면 31일 건수는 일치하지만 1일 거래가 빠진 사실은 알 수 없습니다. 양쪽 응답이 완전한지 확인한 뒤 10월 1일부터 31일까지 날짜별 건수를 원장과 대조하세요. 한쪽이라도 응답이 불완전하면 전환을 보류하고 다시 조회하세요. 매출은 같은 기간의 거래별 금액과 통화, 취소 내역을 원장과 대조하세요. 누락과 중복은 [수집 05](../../ingest/05-count-reconciliation/)처럼 따로 셉니다.

[별도 로컬 시험](https://github.com/Munsik/engineering-notes/tree/7718abae8c1f2081a7f6dd7d3ae8150034641787/labs/editorial-103/udp-and-cutover)에서 10월의 시작과 끝을 전후로 합성 주문 네 건을 넣었습니다. 두 번 모두 UTC와 서울 기준으로 각각 두 건이 조회됐지만 금액 합계는 12와 6이었습니다. 조회 범위만 서울에 맞추자 10월 1일 0시 주문이 UTC 집계에서 9월 30일로 잡혔습니다. 조회와 일별 집계를 모두 서울에 맞춘 뒤에야 10월 1일에 2, 31일에 4가 잡혔습니다. 이 시험은 일반 index에서 날짜 경계를 확인한 것으로 위 원격 복사 요청은 실행하지 않았습니다.

### 건수가 같아도 다시 읽어야 하는 이유

**원격 이관.** 자체 관리형 9.6.0 두 클러스터에서 [합성 문서 5,000건](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/remote.py) 중 날짜가 11월 1일보다 이른 4,500건을 복사했습니다. 이 실험은 일반 index에 `create`와 `conflicts: proceed`를 사용했습니다. 배치 크기는 2,000건입니다.

| [두 회차의 응답](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/local-remote.json) | 생성 | 충돌 | 대상 건수 | 처리 시간(ms) |
| --- | --- | --- | --- | --- |
| 빈 index에 처음 복사 | 4,500 | 0 | 4,500 | 276 / 179 |
| 같은 ID로 재시도 | 0 | 4,500 | 4,500 | 71 / 45 |

두 회차 모두 요청 한 번에 배치 3개를 처리했습니다. 대상 건수는 매번 이관 대상 4,500건과 같았지만 재시도로 추가된 문서는 0건입니다. 로컬 루프백에서 얻은 시간으로 실제 회선 처리량을 추정할 수 없습니다. 구버전, OpenSearch와 TLS 연결은 이 글에서 확인하지 않았습니다.

**대상 문서 변경.** [Hosted 9.6.0 두 회차](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-migration.json)에서는 일반 index에 합성 문서 41건을 복사한 뒤 ID `0`의 순번을 1에서 99로 바꿨습니다. `create`와 `conflicts: proceed`로 재시도하자 두 번 모두 `failures`가 비어 있었지만 41건이 충돌했습니다. 문서는 41건 그대로였고, 순번 합계는 처음 219에서 317로 바뀐 채 남았습니다(219 − 1 + 99). 기본 쓰기 방식으로 41건을 덮어쓰자 두 번 모두 합계가 219로 돌아왔습니다. 여기서 합산한 값은 실험용 순번입니다.

여기서 충돌 비율은 버전 충돌 건수를 미리 확인한 이관 대상 건수로 나눈 값입니다. Hosted의 재시도에서는 41/41입니다. 이관할 원본 건수가 0이거나 확인되지 않으면 비율을 계산하지 않습니다. 덮어쓰기 전에 어떤 변경을 보존해야 하는지 원장과 대조하세요.

**일부 ID만 겹칠 때.** [9.6.0 단일 노드 실험](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/boundaries)에서 원본 3건 중 ID `1`만 대상에 있었고, 값은 원본 1, 대상 99였습니다. 두 회차 모두 `create`와 `conflicts: proceed`는 2건을 추가하고 1건이 충돌해 99가 남았습니다. 같은 초기 상태에서 기본 쓰기는 2건을 추가하고 1건을 갱신해 값이 1로 바뀌었습니다. 이 실험에서 확인한 것은 생성·갱신·충돌 건수와 ID `1`을 다시 읽은 값입니다.

여러 index를 하나로 합친다면 [같은 ID](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reindex-indices)가 같은 거래인지 먼저 확인하세요. 서로 다른 거래라면 복사 전에 대상 ID가 겹치지 않게 정하세요. 한 거래의 여러 판본이라면 원장에서 확인한 최신 상태를 남기세요.

[자체 관리형 9.6.0 Trial 시험](https://github.com/Munsik/engineering-notes/tree/1529192e3647b7408def5ec0ba0f0e2ff0a3f4d6/labs/editorial-103/routing-and-identity)에서는 동부와 서부가 각각 ID 1과 2를 서로 다른 거래에 썼습니다. 동부의 금액은 10과 40, 서부는 20과 30입니다. 미리 만들지 않은 대상에 소스별로 `_reindex`를 한 번씩 실행해 첫 요청이 일반 index를 만들었습니다. 기본 쓰기로 동부를 먼저 복사하면 20과 30, 서부를 먼저 복사하면 10과 40이 남았습니다. 두 대상 모두 두 건에 합계 50으로 원장의 네 건, 합계 100에 못 미쳤습니다. 새 대상에 소스 이름을 ID 앞에 붙여 복사하자 네 건의 금액이 모두 맞았습니다. 합성 거래로 두 번 실행해 같은 결과를 얻었습니다. 이 비교는 요청 두 개를 순서대로 실행한 경우에만 해당합니다.

### 취소된 거래를 다시 복사하면

[자체 관리형 Elasticsearch 9.6.0 Trial에서](https://github.com/Munsik/engineering-notes/tree/5c5ffec1949a5d381d1f446d4ae4f1127a0808ad/labs/editorial-103/retries-and-revisions) A는 취소, B는 결제로 원장 기준을 정했습니다. 과거 자료에는 두 거래 모두 결제로 남아 있고, 대상에는 취소된 A만 있습니다. 같은 초기 상태에서 일반 index 두 곳에 과거 자료를 복사했습니다.

기본 쓰기는 A를 결제로 되돌렸습니다. `create`와 `conflicts: proceed`를 쓰면 A에서 한 번 충돌해 취소가 남았습니다. 두 방식 모두 B를 추가해 문서는 두 건이었습니다. 이 사례에서는 취소가 최신이라서 충돌한 값을 보존하는 쪽이 맞습니다. 어느 값이 최신인지 원장으로 확인할 수 없으면 전환을 미루세요.

일반 data stream에는 A 한 건을 따로 복사했습니다. 같은 ID로 다시 복사하자 한 번 충돌했습니다. rollover 뒤 같은 요청은 충돌 없이 성공했고 전체 검색에서 서로 다른 index에 A가 한 건씩 나왔습니다. 두 실험 모두 새 노드에서 한 번 더 실행해 같은 결과를 얻었습니다. 모두 한 노드 안에서 합성 자료를 복사했습니다.

[검증 결과로 전환 결정하기](#key-takeaway)

## 전환 순서

**조회에서 빠진 거래를 지우기 전에 변경 기록을 확인하세요.** [자체 관리형 Elasticsearch 9.6.0 Trial에서 두 번](https://github.com/Munsik/engineering-notes/tree/5887aeb18e2809af14e3e919a5596d9f726f864f/labs/editorial-103/bulk-and-deletes) 같은 클러스터의 일반 index 사이에 2026년 1월 1일(UTC) 거래 A와 C를 복사했습니다. 한쪽은 원본에서 C를 삭제하고 다른 쪽은 C의 날짜를 1월 2일로 정정했습니다. 1일 범위로 다시 `_reindex`를 실행하니 두 경우 모두 A만 갱신됐고 삭제는 0건이었습니다. 대상에는 A와 C가 남았습니다. 원본에서 삭제를 확인한 경우에만 대상의 C를 지우고 양쪽에 A만 남았는지 확인했습니다. 날짜를 정정했다면 새 날짜의 C까지 대조한 뒤 읽기를 전환하세요.

```mermaid
flowchart TB
  A["정의 준비와 변경 기록 시작"] --> B["과거 자료 복사와 변경분 재생"]
  B --> C{"업무 원장과 일치하는가"}
  C -- 아니오 --> D["전환 보류와 차이 조사"]
  C -- 미확인 --> D
  C -- 예 --> E["읽기 전환 후 양쪽 기록 관찰"]
  E --> F{"되돌릴 기간이 끝나고 검증도 끝났는가"}
  F -- 아니오 --> H["기존 쓰기 유지와 재검증"]
  F -- 예 --> G["새 쓰기 경로 확인 후 기존 쓰기 중지와 최종 대조"]
```

- 과거 자료를 읽기 전에 변경 기록의 시작 위치를 남기세요. 예를 들어 10월 31일 매출이 복사 후 11월 1일에 도착하면 거래 시각으로만 나눈 두 경로에서 모두 빠질 수 있습니다. 기록한 위치부터 늦게 온 거래와 수정·취소·삭제를 반영하고 재시도로 생긴 중복을 거래 ID별로 확인하세요.
- 같은 클러스터에서 같은 종류의 대상끼리 전환할 때는 [alias](https://www.elastic.co/docs/manage-data/data-store/aliases)를 바꿀 수 있습니다. 기존 연결이 없으면 중단하도록 `remove`에 `must_exist: true`를 두고 결과를 확인하세요. 다른 클러스터로 옮길 때는 애플리케이션의 접속 대상도 바꿔야 합니다.
- 관찰 기간에는 기존 환경에서 최신 거래를 읽을 수 있도록 변경분을 계속 반영하세요. 되돌릴 때는 마지막 처리 위치와 거래별 차이를 먼저 확인합니다. 소스가 뒤처졌다면 누락된 변경을 반영하기 전까지 읽기를 되돌리지 마세요.
- 기존 쓰기를 멈추기 전에 새 경로로 시험 거래를 보내고 원장과 대상에 반영됐는지 확인하세요. 확인할 수 없으면 기존 쓰기를 유지하세요.
- Kibana dashboard와 rule은 [05](../05-kibana-objects/)와 [06](../06-dashboards-as-code/)의 절차로 옮깁니다. 다른 플랫폼의 시각화 객체는 이관 가능 여부를 따로 확인하세요.

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**문서 수가 같아도 매출 합계가 다르면 전환을 보류하세요.**

Hosted 실험에서는 41건이 그대로 남아도 순번 합계가 219에서 317로 달라졌습니다. 이관 담당자는 양쪽의 조회 시간대와 금액 필드 타입을 맞춘 뒤 차이가 난 날짜의 거래 ID별 금액과 취소 내역을 원장과 대조하세요. 늦게 도착한 변경분까지 반영하고 모든 거래가 원장과 일치할 때 읽기 전환을 다시 검토하세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| 방식 | 새 mapping이 필요하면 원격 복사나 재수집, 기존 mapping을 유지하면 호환되는 snapshot 검토 |
| 대용량 | 최근 데이터와 과거 데이터의 쓰기 요건을 구분하고 표본으로 이관 시간 추정 |
| 순서 | template, pipeline, ILM을 먼저 준비하고 새 index에 적용할 설정 확인 |
| analyzer | 양쪽 필드에 같은 문장을 넣어 token 비교 |
| reindex from remote | data stream은 `op_type: create` 사용. 충돌이 나면 기존 값과 변경 이력 대조 |
| 검증 | 양쪽 조회 범위와 날짜 경계를 맞추고 건수, 거래별 내역, 집계와 검색 결과 비교 |
| 전환 | 누락과 중복을 해소한 뒤 읽기 전환. 되돌리기 전 소스의 처리 위치 확인 |

## 참고 문서

- [Reindex indices examples (remote 포함)](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reindex-indices)
- [Reindex from a self-managed cluster using a private CA](https://www.elastic.co/docs/manage-data/migrate/migrate-from-a-self-managed-cluster-with-a-self-signed-certificate-using-remote-reindex)
- [Searchable snapshots의 구독 조건](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots)
- [Snapshot and restore](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)
- [Reading indices from older Elasticsearch versions](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/reading-indices-from-older-elasticsearch-versions)
