---
title: "Elasticsearch 장기 보관을 위한 cold·frozen tier와 searchable snapshot"
description: "오래된 데이터를 조회하는 빈도와 허용 지연으로 tier를 고릅니다. frozen을 쓰기 전에는 캐시에 없는 데이터를 읽는 시간과 탐지 rule의 조회 범위를 확인합니다."
related:
  - data/03-storage-footprint
  - operations/08-recoverability
  - detection/01-trustworthy-alerting
sidebar:
  label: 05. 오래된 데이터
  order: 5
---

사람이 지난달 로그를 여는 일은 드물지만 탐지 룰은 매시간 그 구간을 읽습니다. 오래된 데이터를 저렴한 계층으로 옮겨도 다음 실행 전까지 조회가 끝날까요?

:::note[정정 · 2026년 12월 19일]
로컬 클라이언트의 왕복 시간과 ECH 서버의 처리 시간을 직접 비교했던 해석을 철회합니다. 같은 환경의 첫 조회와 반복 조회를 비교하고 캐시 쓰기 횟수와 바이트를 구분했습니다.
:::

:::note[기준]
- Elasticsearch 9.5.5 기준입니다. 공식 문서는 2026년 11월에 다시 확인했습니다.
- searchable snapshot은 Enterprise 라이선스가 필요합니다([Searchable snapshots](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots)). data stream lifecycle의 frozen 전환(`frozen_after`)은 Stack 9.5부터 GA이고 Serverless에서는 쓸 수 없습니다. Serverless에는 data tier가 없습니다.
- 실측은 로컬 Elasticsearch 9.5.5 단일 노드(vCPU 1, JVM heap 1GB, shared cache 1GB)에서 trial 라이선스로 했습니다. snapshot repository는 같은 디스크의 `fs` 타입입니다. S3 repository에서의 첫 조회는 Elastic Cloud Hosted 9.5.5에서 따로 쟀습니다(아래 "S3 repository에서 첫 조회"). 실험 코드와 결과는 [`labs/data/tiers-and-retention/`](https://github.com/Munsik/engineering-notes/tree/main/labs/data/tiers-and-retention)에 있습니다.
:::

[핵심 판단](#key-takeaway)

## Tier별 역할

| tier | 데이터 | 저장 방식 | replica | 쓰기 |
| --- | --- | --- | --- | --- |
| hot | 최근 데이터, 쓰기와 잦은 검색 | regular index, 로컬 디스크 | 보통 1개 이상 | 가능 |
| warm | 가끔 검색, 쓰기 거의 없음 | regular index | 보통 1개 이상 | 가능 |
| cold | 드물게 검색 | fully mounted searchable snapshot, 또는 replica를 둔 regular index | searchable snapshot은 기본 0개, snapshot이 복구 원본 | searchable snapshot은 불가 |
| frozen | 아주 드물게 검색 | partially mounted searchable snapshot | 기본 0개 | 불가 |

[Data tiers](https://www.elastic.co/docs/manage-data/lifecycle/data-tiers)와 [Searchable snapshots](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots) 문서를 기준으로 정리했습니다.

- cold의 fully mounted index는 shard 전체를 로컬에 둡니다. 검색 성능은 보통 regular index와 비슷합니다. replica가 없어도 노드가 죽으면 snapshot에서 다시 받아 오므로, 같은 데이터를 regular index로 둘 때보다 노드와 디스크가 절반이면 됩니다.
- frozen의 partially mounted index는 최근에 검색한 부분만 노드의 shared cache에 둡니다. cache에 없는 부분은 검색할 때 repository에서 받아 옵니다. cache는 노드를 재시작하면 비워집니다.
- shared cache 크기는 dedicated frozen node에서 기본으로 "디스크의 90%"와 "디스크에서 100GB를 뺀 값" 중 큰 쪽입니다. 4,000GB 디스크면 3,900GB, 400GB 디스크면 360GB입니다. dedicated frozen node가 아니면 기본 0이라 `xpack.searchable.snapshot.shared_cache.size`를 직접 잡아야 합니다(같은 문서).
- cold와 frozen tier의 데이터도 repository에는 전체가 있어야 합니다. object storage 용량은 frozen까지 보관할 전체 기간의 primary 크기로 잡습니다. 크기 자체를 줄이는 방법은 [03. 저장 용량 비교](../03-storage-footprint/)에서 다뤘습니다.

## 설계 결정

### ILM 단계와 searchable snapshot

hot에서 frozen으로 바로 보내는 ILM 정책의 예입니다.

```console
PUT _ilm/policy/logs-1y
{
  "policy": {
    "phases": {
      "hot": {
        "actions": {
          "rollover": { "max_primary_shard_size": "50gb", "max_age": "1d" }
        }
      },
      "frozen": {
        "min_age": "14d",
        "actions": {
          "searchable_snapshot": { "snapshot_repository": "my-s3-repo" }
        }
      },
      "delete": {
        "min_age": "365d",
        "actions": { "delete": {} }
      }
    }
  }
}
```

ILM `searchable_snapshot` action에서 알아 둘 동작입니다([Searchable snapshot action](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-searchable-snapshot)).

- hot, cold, frozen phase에 쓸 수 있습니다. frozen에서는 partially mounted index(`partial-` 접두사)를, 나머지에서는 fully mounted index(`restored-` 접두사)를 만듭니다.
- hot과 cold 둘 다에 넣지 않습니다. cold로 옮기는 단계가 실패할 수 있습니다.
- data stream의 write index에는 실행되지 않습니다. hot phase에 rollover가 있어야 합니다.
- `force_merge_index` 기본값이 `true`입니다. force merge는 이 action 바로 앞 tier(hot이나 warm)에서 실행되므로, 그 tier 노드에 여유 디스크가 필요합니다([02](../02-merge-and-force-merge/#해도-되는-때) 참고).
- `force_merge_on_clone`(Stack 9.2부터 GA, 기본 `true`)은 replica 0개짜리 clone 위에서 force merge합니다.
- delete phase의 `delete` action은 기본으로 그 snapshot도 지웁니다. 남기려면 `delete_searchable_snapshot: false`를 줍니다.
- `replicate_for`를 주면 지정한 기간만 replica 하나를 붙여 mount합니다. 첫 searchable snapshot action에만 쓸 수 있습니다.

### data stream lifecycle로 frozen 보내기

9.5부터는 ILM 없이 data stream lifecycle만으로도 frozen 전환을 할 수 있습니다([Searchable snapshots for data streams](https://www.elastic.co/docs/manage-data/lifecycle/data-stream/dlm-searchable-snapshots)).

- 클러스터에 default snapshot repository가 등록돼 있어야 합니다.
- `frozen_after: 30d`와 `data_retention: 365d`를 지정한 예를 보겠습니다. [frozen 전환](https://www.elastic.co/docs/manage-data/lifecycle/data-stream/dlm-searchable-snapshots)의 30일은 인덱스를 만든 시각부터 셉니다. 생성 후 30일을 넘기고 전환 조건을 충족한 인덱스가 대상입니다. [실제 적용되는 보존 기간](https://www.elastic.co/docs/manage-data/lifecycle/data-stream)이 365일이면 `generation_time`이 그 기간을 넘어야 삭제 대상이 됩니다. 이 값은 보통 롤오버 후 경과 시간입니다. 문서마다 발생 시각에서 정확히 365일 뒤에 삭제되지는 않습니다.
- 전환 순서는 write block, replica가 있으면 0개짜리 clone, 1 segment force merge, snapshot, partially mounted index로 mount, data stream 안에서 교체입니다. mount된 index 이름은 `dlm-frozen-<원래 이름>`입니다.

## 실측

### mount 방식별 저장 크기

로그 100만 건을 logsdb data stream에 넣고 rollover한 뒤, 이전 backing index를 force merge하고 snapshot했습니다. 같은 snapshot을 fully mounted와 partially mounted로 각각 mount했습니다.

| index | 로컬 `store.size` | `_tier_preference` | mount 시간 |
| --- | --- | --- | --- |
| regular (원본) | 110MB | `data_hot` | 해당 없음 |
| fully mounted | 110MB | `data_cold,data_warm,data_hot` | 0.5초 |
| partially mounted | 0MB | `data_frozen` | 0.3초 |

[생성 기록](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/setup.jsonl)에서 스냅샷 생성은 3.2초였습니다. 로컬 `fs` 저장소에서 측정한 한 번의 결과입니다. 표의 마운트 시간에는 이후 첫 조회 시간이 들어 있지 않습니다.
partially mounted index는 `store.size`가 0으로 나왔습니다. 데이터는 노드의 shared cache에 올라가고, index 자체의 저장 크기로 잡히지 않습니다. frozen node의 디스크 사용량은 index 크기가 아니라 shared cache 크기로 봐야 합니다.

### 첫 조회와 반복 조회

표는 [로컬 클라이언트](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/run.py)가 잰 왕복 시간(ms)입니다. 각 요청 유형의 첫 실행과 이어진 열 번의 중앙값을 반올림했습니다. 셀 안은 1회차 / 2회차 순서입니다. 2회차 전에는 노드를 재시작했습니다. 같은 회차에서 세 요청을 순서대로 보냈으므로 각 행이 완전히 빈 캐시에서 시작했다고 볼 수 없습니다.

| 요청 | regular 첫 실행 | regular 반복 | fully mounted 첫 실행 | fully mounted 반복 | partially mounted 첫 실행 | partially mounted 반복 |
| --- | --- | --- | --- | --- | --- | --- |
| `@timestamp` range + terms 집계 | 157 / 408 | 16 / 30 | 66 / 322 | 18 / 27 | 506 / 595 | 36 / 41 |
| `service.name` term 건수 | 5 / 17 | 4 / 8 | 6 / 11 | 4 / 10 | 103 / 115 | 6 / 9 |
| ERROR 100건, 시간순 정렬 fetch | 241 / 341 | 102 / 113 | 135 / 156 | 117 / 119 | 1,885 / 1,869 | 104 / 100 |

결과 원본은 [`results/latency.jsonl`](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/latency.jsonl)에 있습니다.

- 재시작 후 일반 index의 첫 범위 집계도 157ms에서 408ms로 늘었습니다. 이 비교만으로는 재시작 영향에서 캐시 효과만 분리할 수 없습니다.
- 부분 마운트에서 100건을 처음 가져오는 데 1,885 / 1,869ms, 반복 중앙값은 104 / 100ms였습니다.
- [로컬 캐시 통계](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/cache_stats.jsonl)의 회차별 증가량은 쓰기 7회, 115,769,344바이트였습니다. 영역 크기는 16 MiB입니다. 쓰기 횟수만으로 서로 다른 영역 수를 알 수 없습니다.
- 아래 S3 표는 서버 처리 시간을 사용합니다. 두 표를 빼서 저장소 지연을 추정하지 마세요.

### S3 repository에서 첫 조회

서울 리전 ECH 9.5.5의 frozen 노드 한 대(RAM 4GB), hot 노드 두 대와 기본 S3 저장소 `found-snapshots`를 사용했습니다. 표는 Elasticsearch의 `took`(ms)이며 각 칸은 1회차 / 2회차입니다. 2회차 전에 같은 스냅샷을 부분 마운트했습니다. 노드의 캐시 전체가 비었는지는 기록만으로 확인할 수 없습니다.

| 요청 | regular 첫 실행 | regular 반복 | fully mounted 첫 실행 | fully mounted 반복 | partially mounted 첫 실행 | partially mounted 반복 |
| --- | --- | --- | --- | --- | --- | --- |
| `@timestamp` range + terms 집계 | 14 / 9 | 8 / 6 | 37 / 10 | 7 / 7 | 730 / 679 | 16 / 14.5 |
| `service.name` term 건수 | 0 / 2 | 0.5 / 0 | 2 / 0 | 1 / 0 | 183 / 166 | 5 / 4.5 |
| ERROR 100건, 시간순 정렬 fetch | 30 / 25 | 22 / 23 | 60 / 29 | 31.5 / 30 | 1,832 / 1,789 | 64.5 / 53 |

결과 원본은 [`results/latency_ech_s3.jsonl`](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/latency_ech_s3.jsonl)에 있습니다.

- 부분 마운트의 첫 100건 조회에서 서버의 `took`은 1,832 / 1,789ms였습니다. 같은 요청을 Kibana 콘솔에서 잰 왕복 시간은 1,886 / 1,854ms였습니다. 로컬 클라이언트와 경로가 달라 저장소만 바꾼 대조 실험은 아닙니다.
- ECH에서 두 회차 종료 시 누적 쓰기는 7회와 14회, 바이트는 116,895,744와 233,791,488입니다. 차이를 구하면 2회차에 7회, 116,895,744바이트가 늘었습니다. 첫 회차 직전의 카운터는 기록에 없습니다.
- snapshot은 3.5초, mount는 두 방식 모두 1.3초 안에 끝났습니다.
- 단일 index 실험입니다. 실제 룰이 여러 index를 훑는다면 평소 조회 기간과 최대 조회 기간에서 각각 처음과 반복 실행을 재세요.

### ILM이 frozen으로 보내는 과정

ILM poll 주기를 5초로, 정책을 "10만 건에서 rollover, 20초 뒤 frozen"으로 줄여 12만 건을 넣었습니다. `_ilm/explain`을 2초마다 읽어 단계가 바뀐 시점을 기록했습니다.

| 경과(초) | index | phase / action / step |
| --- | --- | --- |
| 21 | `.ds-ilm-lab-...-000001` | hot / rollover / check-rollover-ready |
| 25 | `.ds-ilm-lab-...-000001` | hot / complete. 새 write index `000002` 생성 |
| 51 | `.ds-ilm-lab-...-000001` | frozen / searchable_snapshot / wait-for-shard-history-leases |
| 55 | `.ds-ilm-lab-...-000001` | frozen / searchable_snapshot / check-ts-end-time-passed |
| 61 | `.ds-ilm-lab-...-000001` | frozen / searchable_snapshot / forcemerge |
| 66 | `.ds-ilm-lab-...-000001` | frozen / searchable_snapshot / segment-count |
| 72 | `.ds-ilm-lab-...-000001` | frozen / searchable_snapshot / wait-for-index-color |
| 74 | `partial-.ds-ilm-lab-...-000001` | frozen / complete |

2초 간격으로 읽었기 때문에 그보다 짧게 끝난 단계는 표에 없습니다. 이 index는 replica가 0개라 clone 단계가 보이지 않았습니다.
data stream의 backing index 목록에서 원본이 `partial-` 접두사 index로 바뀌었고, snapshot 이름은 `<날짜>-<index 이름>-<정책 이름>-<임의 문자열>` 형식이었습니다. 결과 원본은 [`results/ilm.jsonl`](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/ilm.jsonl)에 있습니다.

### regular index로 되돌리기

frozen 데이터를 수정해야 하거나 frozen tier를 없애야 할 때는 원래 snapshot에서 새 regular index로 복원합니다. mount된 index를 제자리에서 바꾸는 방법은 없습니다([Restore searchable snapshot data to a regular index](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/restore-searchable-snapshot-to-regular-index)).

```console
GET partial-lab/_settings?filter_path=**.index.store.snapshot

POST _snapshot/lab-repo/snap-1/_restore?wait_for_completion=true
{
  "indices": ".ds-tier-lab-2026.11.26-000001",
  "rename_pattern": "(.+)",
  "rename_replacement": "rehydrated-lab",
  "include_aliases": false,
  "index_settings": {
    "index.number_of_replicas": 0,
    "index.routing.allocation.include._tier_preference": "data_hot"
  },
  "ignore_index_settings": ["index.lifecycle.name"]
}
```

`indices`에는 mount된 index 이름이 아니라 `index.store.snapshot.index_name` 값을 넣습니다. ILM이 clone 위에서 force merge했다면 `fm-clone-*` 같은 중간 이름이 들어 있습니다.
[일반 index로 복원한 기록](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/restore.jsonl)에도 100만 건, 110MB를 복원하는 데 3.2초가 걸렸습니다. 생성과 복원은 별도로 잰 값이며 한 번씩 같았다고 해서 두 작업의 소요 시간이 같다고 볼 수는 없습니다. 복원 중에는 두 index가 공존하므로 대상 티어에 전체 크기만큼 여유 공간을 확보하세요. 일반 index의 문서 수와 조회를 확인하고 마운트한 index를 제거한 뒤에 원본 스냅샷의 다른 사용처와 보관 정책을 확인하세요.

## Frozen 데이터를 조회하는 query와 rule

### `_tier`로 frozen 제외하기

넓은 index pattern으로 검색하면 frozen index까지 같이 봅니다. `_tier` 메타데이터 필드로 frozen을 뺄 수 있습니다([_tier field](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-tier-field)).

```console
GET .ds-tier-lab-*,full-lab,partial-lab/_search
{
  "size": 0,
  "query": {
    "bool": { "must_not": { "terms": { "_tier": ["data_frozen"] } } }
  },
  "aggs": { "by_index": { "terms": { "field": "_index" } } }
}
```

실측에서 응답의 `_shards`는 total 3, skipped 1이었습니다. partially mounted index의 shard는 검색 전 단계에서 건너뛰어 cache를 읽지 않았습니다.
ES|QL도 요청 본문의 `filter`에 같은 Query DSL을 넣으면 frozen index를 결과에서 뺐습니다(로컬 9.5.5 실측).

```console
POST _query
{
  "query": "FROM .ds-tier-lab-*,full-lab,partial-lab METADATA _index | STATS c = COUNT(*) BY _index",
  "filter": { "bool": { "must_not": { "terms": { "_tier": ["data_frozen"] } } } }
}
```

`_tier`는 index의 `_tier_preference` 첫 번째 값으로 판정합니다. fully mounted index는 `data_cold`로 잡힙니다.

#### frozen shard를 쓸 수 없을 때

frozen node가 재시작하거나 빠지면 그 node의 partially mounted shard를 쓸 수 없습니다. ECH 9.5.5 lab(frozen node 1대)에서 이 상태를 만들어 비교했습니다. node를 실제로 재시작하는 대신, partially mounted index에 frozen node를 제외하는 allocation 설정을 넣고 close, open해서 shard를 할당되지 않은 상태로 두었습니다. 대상은 위 S3 실험의 regular, fully mounted, partially mounted index 세 개(각 100만 건)입니다.

| 요청 | 결과 |
| --- | --- |
| Query DSL, 조건 없음 | HTTP 200. `_shards`는 total 3, failed 1(`no_shard_available_action_exception`). frozen index의 100만 건이 빠진 집계 |
| 같은 요청, `allow_partial_search_results=false` | `search_phase_execution_exception` 오류 |
| Query DSL, `_tier` 제외 | 실패 없음. total 3, skipped 1 |
| ES\|QL, `filter` 없음 | `is_partial: true`. frozen index가 빠진 결과 |
| ES\|QL, `_tier` 제외 `filter` | `is_partial: false` |

넓은 pattern 검색은 오류 없이 일부만 돌려줍니다. 응답의 `_shards.failed`나 `is_partial`을 보지 않으면 데이터가 빠졌는지 알 수 없습니다. frozen이 필요 없는 dashboard와 rule에 `_tier` 제외를 넣어 두면, frozen node 상태와 상관없이 같은 결과가 나옵니다. frozen까지 읽어야 하는 감사 조회는 `allow_partial_search_results=false`로 보내서 빠진 결과를 오류로 받는 편이 안전합니다.

### 탐지 rule

Elastic Security는 cold, frozen 데이터를 rule 실행에서 빼는 방법을 두 가지로 안내합니다([Set rule data sources](https://www.elastic.co/docs/solutions/security/detect-and-alert/set-rule-data-sources)).

- space 단위: Kibana advanced setting `securitySolution:excludedDataTiersForRuleExecution`에 `data_frozen`(필요하면 `data_cold`)을 넣습니다. Data view 필드 목록용 `data_views:fields_excluded_data_tiers`는 따로 있습니다. machine learning rule에는 적용되지 않습니다.
- rule 단위: rule의 Query DSL filter에 위의 `_tier` `must_not` 조건을 넣습니다. ES|QL rule과 ML rule에는 쓸 수 없습니다.

같은 문서의 권고입니다.

- 원본 데이터를 hot이나 warm에 최소 24시간 둔 뒤 cold, frozen으로 보냅니다. 더 빨리 보내면 rule 실행 오류가 날 수 있습니다.
- [Searchable snapshot](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots)은 기본적으로 replica가 없습니다. 업그레이드 도중에도 shard가 재할당되는 동안 일부 조회가 실패하거나 불완전할 수 있습니다. 탐지 규칙의 실행 기록과 실패한 shard를 확인하고, 복구 후에는 누락된 시간대와 중복 경보 가능성을 확인한 뒤 다시 실행하세요.
- indicator match와 event correlation rule은 filter를 넣어도 index pattern에 걸리는 cold, frozen shard를 쓸 수 없는 상태면 실패할 수 있습니다. 이때는 index pattern을 hot 데이터만 가리키게 바꿉니다.

frozen shard를 쓸 수 없을 때 넓은 pattern 검색과 tier 제외 검색이 어떻게 다른지는 위 ["frozen shard를 쓸 수 없을 때"](#frozen-shard를-쓸-수-없을-때)에 적었습니다.

## Snapshot repository 운영 규칙

searchable snapshot index의 유일한 완전한 복사본은 repository의 snapshot입니다. 로컬 cache는 불완전해서 복구에 쓸 수 없습니다([Searchable snapshots](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots)).

| 규칙 | 근거 |
| --- | --- |
| mount된 index가 있는 동안 repository를 등록 해제하지 않는다 | Searchable snapshots |
| mount된 index의 snapshot을 지우지 않는다. 지워도 첫 cache miss 전까지는 정상처럼 보이다가 shard 이동이나 재시작 때 데이터가 사라진다 | 같은 문서 |
| 여러 클러스터가 같은 repository를 쓰면 쓰기는 한 곳만, 나머지는 `readonly: true`로 등록한다 | [Self-managed snapshot repositories](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/self-managed) |
| 다른 클러스터가 쓰기 권한을 가진 repository에서 mount했다면 그 클러스터가 snapshot을 지우지 않게 한다 | Searchable snapshots |
| repository를 쓰는 클러스터는 모두 같은 버전으로 맞춘다 | Self-managed snapshot repositories |
| repository 내용을 저장소 수준에서 백업할 때는 쓰기를 막는다. 등록을 해제하거나 `readonly: true`로 다시 등록한다 | 같은 문서 |
| snapshot repository와 클러스터는 같은 region에 둔다 | Searchable snapshots |
| S3 호환 저장소(MinIO 등)는 repository analysis API로 적합성을 확인한다 | Searchable snapshots |

저장소 점검처럼 repository에 쓰기를 멈춰야 할 때의 순서는 아래가 제가 쓰는 방법입니다.

1. `POST _slm/stop`으로 SLM을 멈추고, 진행 중인 snapshot이 끝났는지 `GET _snapshot/_current`로 확인합니다.
2. 점검 시간 안에 searchable snapshot action이나 delete phase에 들어갈 index가 있는지 `GET */_ilm/explain`으로 봅니다. 있으면 `POST _ilm/stop`으로 ILM도 멈춥니다. data stream lifecycle의 `frozen_after` 전환도 같은 repository를 씁니다.
3. 점검이 끝나면 repository 연결을 `POST _snapshot/<repo>/_verify`로 확인하고 ILM, SLM을 다시 시작합니다.

mount된 index는 점검 중에도 cache에 있는 부분은 검색됩니다. cache에 없는 부분을 읽는 검색과 shard 복구는 실패합니다.

## Frozen보다 비용을 더 줄이는 보관 방법

검색은 거의 하지 않지만 몇 년은 보관해야 하는 데이터가 있습니다. 공식 기능 범위에서는 두 가지 방법이 있습니다.

- ILM delete phase에 `delete_searchable_snapshot: false`를 주면 index는 지우고 snapshot은 repository에 남깁니다. 필요하면 다시 mount합니다. 이때 snapshot은 ILM이 아니라 사람이 관리해야 합니다.
- 일반 snapshot(SLM)만 남기고 필요할 때 restore합니다. 검색하려면 복원을 기다려야 합니다.

Elastic Search Labs의 Deepfreeze 글은 여기서 한 단계 더 나가, repository를 주기적으로 새로 만들고 오래된 repository를 등록 해제한 뒤 그 S3 경로를 Glacier로 옮기는 방법을 소개합니다([Reducing Elasticsearch frozen tier costs with Deepfreeze](https://www.elastic.co/search-labs/blog/s3-glacier-archiving-elasticsearch-deepfreeze)).
Elasticsearch에 내장된 기능이 아니라 별도로 돌리는 Python 도구([elastic/deepfreeze](https://github.com/elastic/deepfreeze), Elastic License 2.0)입니다. 블로그 글은 AWS만 지원한다고 적었지만, 2026년 12월 README는 AWS(Glacier, Glacier Deep Archive), Azure(Archive tier), GCP(Archive storage class)를 모두 지원 대상으로 적고 있습니다. 대상 클러스터는 Elasticsearch 8.x, 9.x의 self-managed와 Elastic Cloud Hosted이고 Serverless는 지원하지 않습니다. archive 저장소로 옮긴 데이터를 다시 쓰려면 클라우드 쪽 복원 시간을 기다린 뒤 mount합니다. README에는 Elastic 기술지원 대상이라는 표시가 없으므로, 운영에 쓰기 전에 지원 여부를 Elastic에 확인합니다.

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**오래된 데이터를 옮기기 전에 실제 탐지 룰의 첫 실행이 기한 안에 끝나는지 확인하세요.**

ECH의 부분 마운트에서 처음 100건을 가져오는 데 서버 기준 1,832 / 1,789ms가 걸렸습니다. 반복 중앙값은 64.5 / 53ms였습니다. 운영 담당자는 실제 룰의 조회 기간을 유지한 채 첫 실행과 반복 실행의 종료 시각을 기록하세요. 첫 실행만 기한을 넘겨도 이동을 보류하고 캐시와 티어 배치를 다시 시험하세요.

</aside>

```mermaid
flowchart TD
    A["이 데이터를<br/>얼마나 자주 보나?"] --> B{"쓰기나 update가<br/>아직 있나?"}
    B -- 예 --> HOT["hot (regular index)"]
    B -- 아니오 --> C{"dashboard, 탐지 rule이<br/>매일 보나?"}
    C -- 예 --> W["hot에 더 두거나 warm"]
    C -- 아니오 --> D{"조회가 몇 초 걸려도 되나?<br/>(조사, 감사, 헌팅)"}
    D -- 아니오 --> COLD["cold (fully mounted)"]
    D -- 예 --> E{"1년에 몇 번<br/>보는 수준인가?"}
    E -- 아니오 --> FROZEN["frozen (partially mounted)"]
    E -- 예 --> ARC["snapshot만 보관<br/>(delete_searchable_snapshot: false)"]
```

| 상황 | 권장 |
| --- | --- |
| 일반 로그, 1년 보관 | hot 7일에서 14일, frozen 나머지. Hot-Frozen 구성이 단순하고 cache만 잘 잡으면 충분하다 |
| 보안 로그 | hot은 최소 24시간 이상, 탐지 rule의 lookback보다 길게. rule에서 frozen을 제외하는 설정을 같이 건다 |
| frozen node sizing | 디스크는 shared cache 크기로 본다. 자주 조회하는 기간의 데이터가 cache에 들어가는지 계산한다 |
| hot에서 frozen으로 넘길 때 | force merge가 hot node에서 돈다. 가장 큰 shard의 세 배 여유를 남긴다 |
| frozen 데이터를 고쳐야 할 때 | 원래 snapshot에서 새 regular index로 복원한다. 복원할 tier에 전체 크기만큼 디스크를 확보한다 |
| repository 운영 | 클러스터마다 쓰기 repository는 하나. 다른 클러스터는 read-only. mount된 snapshot은 지우지 않는다 |

## 참고 문서

- [Data tiers](https://www.elastic.co/docs/manage-data/lifecycle/data-tiers)
- [Searchable snapshots](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots)
- [ILM searchable snapshot action](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-searchable-snapshot)
- [Searchable snapshots for data streams](https://www.elastic.co/docs/manage-data/lifecycle/data-stream/dlm-searchable-snapshots)
- [Restore searchable snapshot data to a regular index](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/restore-searchable-snapshot-to-regular-index)
- [Self-managed snapshot repositories](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/self-managed)
- [_tier field](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-tier-field)
- [Security: Set rule data sources](https://www.elastic.co/docs/solutions/security/detect-and-alert/set-rule-data-sources)
- Search Labs: [Reducing Elasticsearch frozen tier costs with Deepfreeze S3 Glacier archival](https://www.elastic.co/search-labs/blog/s3-glacier-archiving-elasticsearch-deepfreeze)
