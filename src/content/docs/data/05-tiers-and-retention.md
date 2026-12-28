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
tags: [storage, performance]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-27'
---

사람이 지난달 로그를 여는 일은 드물지만 탐지 룰은 매시간 그 구간을 읽습니다. 로그를 저렴한 계층으로 옮겨도 룰이 필요한 기록을 빠짐없이 읽고 다음 실행 전에 끝날까요?

:::note[정정 · 2026년 12월 19일]
로컬 클라이언트의 왕복 시간과 ECH 서버의 처리 시간을 직접 비교했던 해석을 철회합니다. 같은 환경의 첫 조회와 반복 조회를 비교하고 캐시 쓰기 횟수와 바이트를 구분했습니다.
:::

:::note[기준]
- 2026년 12월 22일에는 보존 기간을, 25일에는 전환 조건과 구독 등급을 확인했습니다. 27일에는 Elasticsearch 9.5.5와 9.6.0에서 검색 범위와 복원 후 쓰기를 확인했습니다. 닫힌 장부 사례는 9.6.0에서만 시험했습니다.
- [검색 가능한 스냅샷](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots)은 [자체 관리형](https://www.elastic.co/subscriptions)과 [Elastic Cloud Hosted(ECH)](https://www.elastic.co/subscriptions/cloud) 모두 Enterprise 등급이 필요합니다. 이전할 배포의 구독 등급을 먼저 확인하세요. Serverless에서는 이 글의 티어 전환 절차를 적용할 수 없습니다.
- [이전 실험](https://github.com/Munsik/engineering-notes/tree/main/labs/data/tiers-and-retention)의 README에 따르면 로컬은 Elasticsearch 9.5.5 Trial 단일 노드(heap 1GB, 공유 캐시 1GB)와 같은 디스크의 `fs` 저장소를 썼습니다. 버전 응답은 남아 있지 않습니다. S3 첫 조회는 ECH 9.5.5에서 별도로 쟀습니다.
- [추가 실험의 계획과 응답 기록](https://github.com/Munsik/engineering-notes/tree/ed10811f664e73fa8008bfc004dc72a549298267/labs/data/tiers-and-retention/confirm151)에는 버전별로 두 회차가 있습니다. 매번 새 로컬 단일 노드에서 Trial, CPU 1개, 메모리 3GiB, heap과 공유 캐시 각 1GiB, `fs` 저장소를 썼습니다. 모든 티어 역할을 한 노드에 두었습니다. 실제 탐지 룰이나 S3 지연은 측정하지 않았습니다.
:::

[핵심 판단](#key-takeaway)

## Tier별 역할

| tier | 데이터 | 저장 방식 | replica | 쓰기 |
| --- | --- | --- | --- | --- |
| hot | 쓰기와 조회가 잦은 최근 데이터 | 일반 index 또는 ILM 전체 마운트 | 일반 index는 보통 1개 이상 | 일반 index만 가능 |
| warm | 가끔 검색, 쓰기 거의 없음 | regular index | 보통 1개 이상 | 가능 |
| cold | 드물게 검색 | 전체 마운트 또는 일반 index | 전체 마운트는 기본 0개 | 마운트한 index는 읽기 전용 |
| frozen | 아주 드물게 검색 | partially mounted searchable snapshot | 기본 0개 | 불가 |

[Data tiers](https://www.elastic.co/docs/manage-data/lifecycle/data-tiers)와 [Searchable snapshots](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots) 문서를 기준으로 정리했습니다. hot에서도 ILM이 스냅샷을 전체 마운트한 index는 읽기 전용입니다.

- cold에서 스냅샷을 전체 마운트하면 shard 전체를 로컬에 둡니다. replica 하나를 둔 일반 index와 비교하면 replica 없는 전체 마운트는 같은 크기의 shard를 한 벌만 저장합니다. 필요한 노드 수는 조회 부하와 장애 시 복구 기한까지 고려해서 정하세요.
- frozen의 partially mounted index는 최근에 검색한 부분만 노드의 shared cache에 둡니다. cache에 없는 부분은 검색할 때 repository에서 받아 옵니다. cache는 노드를 재시작하면 비워집니다.
- shared cache 크기는 dedicated frozen node에서 기본으로 "디스크의 90%"와 "디스크에서 100GB를 뺀 값" 중 큰 쪽입니다. 4,000GB 디스크면 3,900GB, 400GB 디스크면 360GB입니다. dedicated frozen node가 아니면 기본 0이라 `xpack.searchable.snapshot.shared_cache.size`를 직접 잡아야 합니다(같은 문서).
- 마운트한 index는 원본 스냅샷에 의존합니다. [스냅샷](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)은 저장소에서 같은 segment를 공유하므로 보존 기간과 segment 변경량을 함께 확인하세요. [03. 저장 용량 비교](../03-storage-footprint/)에서 index 자체의 크기를 다룹니다.

## 설계 결정

### ILM 단계와 searchable snapshot

이 ILM 정책은 hot에서 frozen으로 바로 넘어갑니다. frozen의 `min_age: 14d`와 delete의 `min_age: 365d`는 모두 [rollover 시각부터](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/index-lifecycle) 셉니다. frozen으로 옮길 때 삭제 기한을 새로 계산하지 않습니다. 각 단계는 최소 기간이 지나고 앞 단계의 작업이 끝나야 시작할 수 있습니다.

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
- hot과 cold 양쪽에 지정하면 cold로 옮기는 단계가 실패할 수 있습니다. hot에서 지정했다면 이후 단계에 `shrink`나 `forcemerge`를 넣을 수 없습니다.
- data stream의 쓰기 index에는 적용되지 않습니다. 예제에서는 rollover로 쓰기 대상을 바꿉니다.
- `force_merge_index` 기본값이 `true`입니다. 병합은 전환 직전의 티어에서 실행됩니다. 위 정책에서는 hot 노드에 여유 디스크가 필요합니다([02](../02-merge-and-force-merge/#해도-되는-때) 참고).
- `force_merge_index`가 켜져 있으면 `force_merge_on_clone`(기본 `true`)으로 replica가 없는 클론 index에서 병합할 수 있습니다.
- [삭제 작업](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-delete)은 기본적으로 같은 정책에서 만든 스냅샷도 삭제합니다. 남기려면 `delete_searchable_snapshot: false`로 설정합니다.
- `replicate_for`를 주면 지정한 기간만 replica 하나를 붙여 mount합니다. 정책에서 처음 실행하는 searchable snapshot 작업에만 쓸 수 있습니다. 다음 단계에 `min_age`가 있으면 그보다 짧게 지정하세요.

### data stream lifecycle로 frozen 보내기

Elastic Stack 9.5부터는 data stream lifecycle의 frozen 전환이 정식 지원됩니다. ILM은 필요하지 않습니다([Searchable snapshots for data streams](https://www.elastic.co/docs/manage-data/lifecycle/data-stream/dlm-searchable-snapshots)).

- 기본 스냅샷 저장소와 Enterprise 라이선스를 확인하세요. `frozen_after`는 기본 data stream의 수명 주기에만 지정할 수 있습니다. failure store에는 적용할 수 없습니다.
- `frozen_after: 30d`를 지정하면 index를 만든 지 30일이 지나야 [frozen 전환](https://www.elastic.co/docs/manage-data/lifecycle/data-stream/dlm-searchable-snapshots) 대상이 됩니다. 새 전환을 막으려면 수명 주기를 갱신할 때 `frozen_after`를 빼거나 `null`로 설정하세요. 이미 전환 대상으로 표시된 index는 계속 전환됩니다.
- `data_retention: 365d`를 지정하고 [실제 적용되는 보존 기간](https://www.elastic.co/docs/manage-data/lifecycle/data-stream)도 365일이라면, frozen으로 옮긴 index도 `generation_time`이 365일을 넘으면 삭제 대상이 됩니다. 이 값은 보통 rollover 후 경과 시간입니다. 각 이벤트가 발생한 날부터 정확히 365일 뒤에 삭제된다는 보장은 없습니다.
- 전환 중에는 쓰기를 막습니다. replica가 있다면 replica 수를 0으로 설정한 복제 index를 만듭니다. shard당 segment 하나로 병합한 뒤 스냅샷을 만들고 부분 마운트해 data stream 안에서 기존 index를 교체합니다. mount된 index 이름은 `dlm-frozen-<원래 이름>`입니다.

## 실측

### mount 방식별 저장 크기

로그 100만 건을 logsdb data stream에 넣고 rollover한 뒤, 이전 backing index를 force merge하고 snapshot했습니다. 같은 snapshot을 fully mounted와 partially mounted로 각각 mount했습니다.

| index | 로컬 `store.size` | `_tier_preference` | mount 시간 |
| --- | --- | --- | --- |
| regular (원본) | 110MB | `data_hot` | 해당 없음 |
| fully mounted | 110MB | `data_cold,data_warm,data_hot` | 0.5초 |
| partially mounted | 0MB | `data_frozen` | 0.3초 |

[이전 실험의 생성 기록](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/setup.jsonl)에서 스냅샷 생성은 3.2초였습니다. 로컬 `fs` 저장소에서 생성과 각 마운트를 한 번씩 쟀습니다. 마운트 시간은 green을 확인할 때까지이며 첫 조회는 그 뒤에 했습니다.
부분 마운트의 `store.size`가 MB 단위로 0이어도 노드의 공유 캐시와 전체 디스크 사용량은 따로 확인해야 합니다.

추가 실험에서는 첫 대조 검색 전에 같은 문서 f1과 f2를 담은 세 index의 primary shard 크기를 비교했습니다. 원본·전체 마운트·부분 마운트 순으로 9.5.5에서는 5,641·5,641·0바이트, 9.6.0에서는 5,894·5,894·0바이트였습니다. 같은 버전의 두 회차 간 차이는 모두 0바이트였습니다. 공유 캐시는 별도로 1GiB씩 잡혀 있었습니다. 두 건으로 운영 용량을 추산할 수 없습니다.

### 첫 조회와 반복 조회

표는 [로컬 클라이언트](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/run.py)가 잰 왕복 시간(ms)입니다. 각 요청 유형의 첫 실행과 이어진 열 번의 중앙값을 반올림했습니다. 셀 안은 1회차 / 2회차 순서입니다. 2회차 전에는 노드를 재시작했습니다. 같은 회차에서 세 요청을 순서대로 보냈으므로 각 행이 완전히 빈 캐시에서 시작했다고 볼 수 없습니다.

| 요청 | regular 첫 실행 | regular 반복 | fully mounted 첫 실행 | fully mounted 반복 | partially mounted 첫 실행 | partially mounted 반복 |
| --- | --- | --- | --- | --- | --- | --- |
| `@timestamp` range + terms 집계 | 157 / 408 | 16 / 30 | 66 / 322 | 18 / 27 | 506 / 595 | 36 / 41 |
| `service.name` term 건수 | 5 / 17 | 4 / 8 | 6 / 11 | 4 / 10 | 103 / 115 | 6 / 9 |
| ERROR 100건, 시간순 정렬 fetch | 241 / 341 | 102 / 113 | 135 / 156 | 117 / 119 | 1,885 / 1,869 | 104 / 100 |

이전 로컬 실험의 [요청별 요약](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/latency.jsonl)에는 반복 조회 열 번의 개별 시간이 없습니다.

- 재시작 후 일반 index의 첫 범위 집계도 157ms에서 408ms로 늘었습니다. 이 비교만으로는 재시작 영향에서 캐시 효과만 분리할 수 없습니다.
- 부분 마운트에서 100건을 처음 가져오는 데 1,885 / 1,869ms, 반복 중앙값은 104 / 100ms였습니다.
- [로컬 캐시 통계](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/cache_stats.jsonl)의 회차별 증가량은 쓰기 7회, 115,769,344바이트였습니다. 영역 크기는 16 MiB입니다. 쓰기 횟수만으로 서로 다른 영역 수를 알 수 없습니다.
- 아래 S3 표는 서버 처리 시간을 사용합니다. 두 표를 빼서 저장소 지연을 추정하지 마세요.

### S3 repository에서 첫 조회

서울 리전 ECH 9.5.5의 frozen 노드 한 대(RAM 4GB), hot 노드 두 대와 기본 S3 저장소 `found-snapshots`를 사용했습니다. 표는 Elasticsearch의 `took`(ms)이며 각 칸은 1회차 / 2회차입니다. 실행 코드에 따르면 2회차 전에 같은 스냅샷을 다시 부분 마운트하고 나머지 두 index의 캐시를 비웠습니다. 실행 로그는 없습니다. 노드의 캐시 전체가 비었는지는 기록만으로 확인할 수 없습니다.

| 요청 | regular 첫 실행 | regular 반복 | fully mounted 첫 실행 | fully mounted 반복 | partially mounted 첫 실행 | partially mounted 반복 |
| --- | --- | --- | --- | --- | --- | --- |
| `@timestamp` range + terms 집계 | 14 / 9 | 8 / 6 | 37 / 10 | 7 / 7 | 730 / 679 | 16 / 14.5 |
| `service.name` term 건수 | 0 / 2 | 0.5 / 0 | 2 / 0 | 1 / 0 | 183 / 166 | 5 / 4.5 |
| ERROR 100건, 시간순 정렬 fetch | 30 / 25 | 22 / 23 | 60 / 29 | 31.5 / 30 | 1,832 / 1,789 | 64.5 / 53 |

Kibana 콘솔 출력을 옮겨 적은 요약은 [`results/latency_ech_s3.jsonl`](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/latency_ech_s3.jsonl)에 있습니다. 응답 원문은 보존하지 않았습니다.

- 부분 마운트의 첫 100건 조회에서 서버의 `took`은 1,832 / 1,789ms였습니다. 같은 요청을 Kibana 콘솔에서 잰 왕복 시간은 1,886 / 1,854ms였습니다. 로컬 클라이언트와 경로가 달라 저장소만 바꾼 대조 실험은 아닙니다.
- ECH에서 두 회차 종료 시 누적 쓰기는 7회와 14회, 바이트는 116,895,744와 233,791,488입니다. 차이를 구하면 2회차에 7회, 116,895,744바이트가 늘었습니다. 첫 회차 직전의 카운터는 기록에 없습니다.
- 스냅샷 생성은 3.5초, 전체 마운트는 1.3초, 부분 마운트는 1.2초였습니다.
- 각 index에서 요청 캐시를 끄고 요청별 첫 실행과 이후 10회의 중앙값을 기록했습니다. 두 환경 모두 개별 반복 시간은 남아 있지 않습니다. 여러 index를 읽는 룰은 평소와 최장 조회 기간에서 각각 처음과 반복 실행을 재세요.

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

경과 시간은 12만 건의 입력을 시작하기 직전부터 잰 값입니다. 각 단계를 처음 확인한 시각을 초 단위로 반올림했습니다. 2초 간격의 조회 사이에 단계가 끝날 수도 있습니다. 한 번 실행한 기록이라 단계별 시간의 편차는 알 수 없습니다. 이 기록에는 복제 단계가 보이지 않습니다.
[이전 기록](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/ilm.jsonl)의 data stream에서 원래 배킹 index가 `partial-`로 시작하는 index로 바뀌었습니다. 스냅샷 이름은 `<날짜>-<index 이름>-<정책 이름>-<임의 문자열>` 형식이었습니다.

추가 실험은 문서 두 건에서 rollover하도록 설정했습니다. 확인 주기 5초와 rollover 후 최소 연령 20초는 유지했습니다. 매번 새 쓰기 index가 생겼고, 교체된 부분 마운트에서 i1과 i2를 모두 읽었습니다. 첫 문서 생성 요청부터 frozen 완료와 교체를 확인할 때까지 9.5.5에서 40.454초와 46.591초, 9.6.0에서 46.549초와 46.512초가 걸렸습니다. 약 2초 간격으로 관찰했고 입력 건수도 달라, 위 74초와 속도를 비교할 수 없습니다.

### regular index로 되돌리기

frozen 데이터를 수정해야 하거나 frozen tier를 없애야 할 때는 원래 snapshot에서 새 regular index로 복원합니다. mount된 index를 제자리에서 바꾸는 방법은 없습니다([Restore searchable snapshot data to a regular index](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/restore-searchable-snapshot-to-regular-index)). 아래는 replica가 없는 단일 노드 실험용 요청입니다.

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

마운트한 index의 설정에서 저장소와 스냅샷 이름을 읽고, `indices`에는 `index.store.snapshot.index_name` 값을 그대로 쓰세요. ILM이 복제한 index에서 강제 병합했다면 `fm-clone-*` 같은 중간 이름이 들어 있을 수 있습니다.

[이전 복원 기록](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/restore.jsonl)에서도 100만 건(110MB)을 복원하는 데 3.2초가 걸렸습니다. 생성과 복원을 한 번씩 따로 잰 값이 우연히 같았습니다. 복원 후 쓰기 결과는 없습니다.

**수정이 목적이라면 복원한 일반 index에 쓸 수 있을까요?** 위 예제는 [복원에서 제외할 설정](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-restore)에 `index.lifecycle.name`만 지정합니다. 추가 실험에서는 스냅샷을 만들기 전에 원본의 [쓰기 차단](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-block)(`index.blocks.write=true`)을 켰습니다. 두 버전 모두 두 차례씩 복원했는데, 매번 새 일반 index에 차단이 남았습니다. green 상태에서 f1과 f2를 읽었지만 r1 생성은 HTTP 403(`cluster_block_exception`)으로 거절됐습니다. 실험용 일반 index에서만 차단을 풀고 같은 요청을 보내자 HTTP 201이 왔고, r1은 그곳에만 생겼습니다.

운영에서 복원할 때는 다음 순서로 확인하세요.

1. 기존 마운트를 유지한 채 frozen 이외의 대상 티어에 새 일반 index와 필요한 replica를 모두 저장할 공간을 확보하세요. ILM에서 관리하던 index라면 복원 요청의 `index_settings`에서 `index.lifecycle.name`과 `index.lifecycle.rollover_alias`를 모두 `null`로 지정하세요.
2. `wait_for_completion=true`로 기다려도 shard 복구에 실패할 수 있습니다. 새 index에 `index.store.snapshot` 설정이 없는지, shard가 정상이고 문서와 조회 결과가 맞는지 확인하세요. 기존 ILM 실행 정보가 남아 있으면 복원을 확인한 뒤 새 index에 `_ilm/remove`를 실행하세요.
3. 쓰기가 필요하다면 차단 사유와 변경 권한을 확인하고 실제 쓰기를 시험하세요. 별칭을 쓰면 별칭의 대상, data stream을 쓰면 배킹 index 구성을 전환하고 소비자가 새 index를 읽는지 확인하세요. 그 뒤에 기존 마운트를 제거하세요. 원본 스냅샷은 모든 마운트와 다른 사용처, 보존 요건을 확인할 때까지 보관하세요.

## Frozen 데이터를 조회하는 query와 rule

### `_tier`로 frozen 제외하기

지난달 로그가 frozen에만 남아 있다면 그 로그를 읽어야 하는 룰에 아래 필터를 쓰지 마세요. [`_tier` 필드](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-tier-field)는 index의 `_tier_preference`에서 첫 값만 봅니다. 아래 검색은 첫 값이 `data_frozen`인 index의 문서를 결과에서 제외합니다.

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

한 번 실행한 [로컬 응답](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/tier.jsonl)에서 필터를 넣자 `_shards.total`은 3, `skipped`는 1이었습니다. index별 집계에서 `partial-lab`이 빠졌습니다. 나머지 두 index에는 각각 같은 원본 100만 건이 있으므로 두 건수를 합쳐 고유 이벤트 수로 쓰지 마세요. 이 기록으로 캐시를 읽었는지는 알 수 없습니다.

같은 로컬 9.5.5 실행에서 ES|QL API 요청 본문의 `filter`에 같은 조건을 넣자 `is_partial: false`였지만 결과에는 `partial-lab`이 없었습니다. 이 예는 API를 직접 호출한 결과입니다. Elastic Security의 ES|QL 탐지 룰에서는 룰별 Query DSL 필터를 지원하지 않습니다.

```console
POST _query
{
  "query": "FROM .ds-tier-lab-*,full-lab,partial-lab METADATA _index | STATS c = COUNT(*) BY _index",
  "filter": { "bool": { "must_not": { "terms": { "_tier": ["data_frozen"] } } } }
}
```

전체 마운트 index `full-lab`의 설정은 `data_cold,data_warm,data_hot`이었습니다. 예를 들어 cold 노드가 없어 shard가 warm에 배치되더라도 `_tier`는 첫 값인 `data_cold`에 일치합니다. 이 배치는 직접 시험하지 않았습니다. 실제 위치를 알려면 shard가 어느 노드에 할당됐는지 확인하세요.

[Elasticsearch 9.6.0 Trial에서 두 번](https://github.com/Munsik/engineering-notes/tree/bffb67a8d01fb3ef9878284f891d0e7e215d41bf/labs/editorial-103/tier-and-synonym) 일반 index에 장부 문서 `a`를 넣고 shard가 같은 노드에 있는지 확인했습니다. `_tier_preference`를 `data_hot,data_cold`에서 `data_cold,data_hot`으로 바꿨다가 되돌렸습니다. 전체 검색은 매번 `a`를 찾았지만 `_tier`가 `data_hot`인 문서만 찾으면 순서를 바꾼 동안에는 결과가 없었습니다. 이 시험에서는 스냅샷을 마운트하거나 탐지 룰을 실행하지 않았습니다.

#### frozen shard를 쓸 수 없을 때

이전 ECH 9.5.5 실험에서 frozen 노드는 한 대였습니다. 부분 마운트의 할당 대상에서 이 노드를 제외하고 index를 닫았다가 열어 shard를 미할당 상태로 두었습니다. 노드는 계속 가동했습니다. 위 S3 실험의 일반 index와 전체·부분 마운트를 대상으로 한 번 비교했습니다. 적재 코드의 기본값은 100만 건이지만 당시 각 index의 전체 건수는 확인할 수 없습니다.

| 요청 | 결과 |
| --- | --- |
| Query DSL, 조건 없음 | `_shards` 전체 3개 중 1개 실패(`no_shard_available_action_exception`) |
| 같은 요청, `allow_partial_search_results=false` | `search_phase_execution_exception` 오류 |
| Query DSL, `data_frozen` 제외 | 실패 없음. total 3, skipped 1 |
| ES\|QL, `filter` 없음 | `is_partial: true` |
| ES\|QL, `data_frozen` 제외 필터 | `is_partial: false` |

[ECH 기록](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/latency_ech_s3.jsonl)의 마지막 행에는 HTTP 상태와 누락 건수, shard 상태가 없습니다. 이때 부분 결과를 금지한 요청은 Query DSL뿐이었습니다. 복구 후 조회 기록도 없습니다.

**세 장부의 네 건이 모두 필요합니다. 재시도하거나 frozen을 제외하면 어떤 문서가 돌아올까요?**

[추가 로컬 실험](https://github.com/Munsik/engineering-notes/tree/ed10811f664e73fa8008bfc004dc72a549298267/labs/data/tiers-and-retention/confirm151)에서는 2026년 11월(UTC)의 합성 문서만 넣었습니다. 일반 index `tier151-hot`에 h1, 전체 마운트 `tier151-full`에 c1, 부분 마운트 `tier151-part`에 f1과 f2가 있습니다. 저장 크기를 잴 때 쓴 전체 마운트 대조군 `tier151-control`은 검색 대상에서 뺐습니다. 세 장부의 이름을 직접 지정하고 날짜 필터 없이 최대 20건을 조회했습니다.

각 장부에 primary shard 하나를 두고 replica는 두지 않았습니다. 부분 마운트에서만 유일한 노드를 할당 대상에서 제외하고 index를 닫았다가 열었습니다. 해당 primary shard만 미할당인 상태에서 같은 요청을 한 번 더 보냈습니다. 그 뒤 할당 제외를 해제하고 green을 확인한 다음 다시 조회했습니다. 각 요청 묶음 전후에 shard 상태를 확인했습니다.

[검색 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search)는 `allow_partial_search_results`, [ES|QL API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-esql-query)는 `allow_partial_results`를 썼습니다. 전체 대상에 부분 결과를 허용한 요청에서 옵션을 `false`로 바꾸거나, 허용한 채 `data_frozen`을 제외했습니다. 두 API 모두 아래와 같았습니다.

| 요청 | 정상 | 미할당 | 복구 전 재시도 | 복구 후 |
| --- | --- | --- | --- | --- |
| 전체 대상, 부분 허용 | 4건 | 2건, 부분 응답 | 2건, 부분 응답 | 4건 |
| 전체 대상, 부분 금지 | 4건 | HTTP 503 | HTTP 503 | 4건 |
| frozen 제외, 부분 허용 | 2건 | 2건 | 2건 | 2건 |

건수가 적힌 칸은 모두 HTTP 200입니다. 2건이면 h1과 c1만 남았습니다. 부분 응답에서 검색 API는 `_shards.failed: 1`, ES|QL은 `is_partial: true`를 반환했습니다. frozen을 제외한 요청은 실패한 shard가 0개이고 건너뛴 shard가 1개였으며, ES|QL에서는 `is_partial: false`였습니다. HTTP 503일 때는 두 API 모두 결과가 없었습니다.

9.5.5와 9.6.0에서 각각 두 회차에 걸쳐 48건씩 요청했습니다(4개 상태 × 3개 조건 × 2개 API × 2회). 버전별로 frozen을 제외한 16건 모두 f1과 f2가 빠졌습니다. 재시도는 같은 미할당 상태의 관찰입니다. 복구 후 필터 없이 네 건의 `_index`, `_id`, `entry`가 사전 목록과 한 번씩 일치했습니다. 검색 범위는 확인됐습니다. 룰의 완료 시각은 실행 이력에서 따로 확인해야 합니다.

### 탐지 rule

Elastic Security는 cold, frozen 데이터를 rule 실행에서 빼는 방법을 두 가지로 안내합니다([Set rule data sources](https://www.elastic.co/docs/solutions/security/detect-and-alert/set-rule-data-sources)).

- space 단위: Elastic Stack에서는 Kibana의 `securitySolution:excludedDataTiersForRuleExecution`에 `data_frozen`을 지정합니다. 이 설정은 machine learning rule에는 적용되지 않습니다. 필드 목록용 설정은 `data_views:fields_excluded_data_tiers`입니다.
- rule 단위: rule의 Query DSL filter에 위의 `_tier` `must_not` 조건을 넣습니다. ES|QL rule과 ML rule에는 쓸 수 없습니다.

같은 문서의 권고입니다.

- Elastic은 탐지 원본 데이터를 hot에 최소 24시간 보관하도록 권장합니다. cold나 frozen으로 옮기기 전에는 hot과 warm을 합쳐 최소 24시간을 확보하고 실제 조회 범위와 수집 지연도 반영하세요. Elastic Security가 관리하는 경보와 목록 index의 ILM 정책은 변경하지 마세요.
- [Searchable snapshot](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots)은 기본적으로 replica가 없습니다. shard가 빠지면 룰 실행이 일부 실패할 수 있고, 업그레이드 도중이나 이후에도 같은 일이 생길 수 있습니다. shard가 정상으로 돌아오면 영향받은 시간대의 룰을 수동으로 다시 실행하세요. 그 전에 룰 실행 기록과 실패한 shard로 누락 구간을 확인하세요.
- indicator match와 event correlation rule은 필터를 적용해도 대상 shard를 읽을 수 없으면 실패할 수 있습니다. hot으로 대상을 좁히기 전에 필요한 이벤트가 모두 포함되는지 확인하세요.

부분 결과를 금지했을 때와 조회 대상을 줄였을 때의 차이는 [frozen shard 미할당 실험](#frozen-shard를-쓸-수-없을-때)에서 확인하세요.

## Snapshot repository 운영 규칙

searchable snapshot index의 유일한 완전한 복사본은 repository의 snapshot입니다. 로컬 cache는 불완전해서 복구에 쓸 수 없습니다([Searchable snapshots](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots)).

| 규칙 | 근거 |
| --- | --- |
| mount된 index가 있는 동안 repository를 등록 해제하지 않는다 | Searchable snapshots |
| 마운트 중인 스냅샷을 삭제하면 복구할 원본을 잃는다. 캐시에 없는 데이터를 읽거나 shard를 옮기거나 노드를 재시작할 때까지 문제가 드러나지 않을 수 있다 | 같은 문서 |
| 여러 클러스터가 같은 repository를 쓰면 쓰기는 한 곳만, 나머지는 `readonly: true`로 등록한다 | [Self-managed snapshot repositories](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/self-managed) |
| 다른 클러스터가 쓰기 권한을 가진 repository에서 mount했다면 그 클러스터가 snapshot을 지우지 않게 한다 | Searchable snapshots |
| repository를 쓰는 클러스터는 모두 같은 버전으로 맞춘다 | Self-managed snapshot repositories |
| 저장소 파일을 복사해 백업할 때는 쓰기를 막는다. 사용 중인 마운트가 있으면 저장소 등록과 읽기 경로를 유지한다 | 같은 문서, Searchable snapshots |
| snapshot repository와 클러스터는 같은 region에 둔다 | Searchable snapshots |
| S3 호환 저장소(MinIO 등)는 repository analysis API로 적합성을 확인한다 | Searchable snapshots |

저장소 점검 전에 다음을 확인하세요.

1. 기본 저장소와 data stream 수명 주기(DLM), SLM, ILM, 수동 작업, 다른 클러스터의 쓰기를 확인하세요. 기본 저장소는 읽기 전용으로 둘 수 없습니다. 해당 저장소를 읽기 전용으로 바꿔야 한다면 다른 쓰기 가능한 저장소를 먼저 기본값으로 지정하세요.
2. 쓰기를 막고 진행 중인 작업이 모두 끝났는지 확인하세요. 마운트된 index에는 읽기 경로를 유지하세요.
3. 점검 후 `POST _snapshot/<repo>/_verify`로 연결을 확인하세요. 복구 가능 여부는 별도로 복원해서 검증하세요.

읽기까지 막히면 캐시에 없는 데이터의 조회와 shard 복구가 실패할 수 있습니다.

## Frozen보다 비용을 더 줄이는 보관 방법

검색은 거의 하지 않지만 몇 년은 보관해야 하는 데이터가 있습니다. 공식 기능 범위에서는 두 가지 방법이 있습니다.

- ILM delete phase에 `delete_searchable_snapshot: false`를 주면 index는 지우고 snapshot은 repository에 남깁니다. 필요하면 다시 mount합니다. 이때 snapshot은 ILM이 아니라 사람이 관리해야 합니다.
- 일반 snapshot(SLM)만 남기고 필요할 때 restore합니다. 검색하려면 복원을 기다려야 합니다.

Elastic Search Labs의 Deepfreeze 글은 여기서 한 단계 더 나가, repository를 주기적으로 새로 만들고 오래된 repository를 등록 해제한 뒤 그 S3 경로를 Glacier로 옮기는 방법을 소개합니다([Reducing Elasticsearch frozen tier costs with Deepfreeze](https://www.elastic.co/search-labs/blog/s3-glacier-archiving-elasticsearch-deepfreeze)). 해당 저장소에 마운트된 index가 하나라도 남아 있으면 등록을 해제하지 마세요.
별도 Python 도구인 [elastic/deepfreeze](https://github.com/elastic/deepfreeze)의 README는 AWS, Azure, GCP를 지원 대상으로 명시합니다. Elasticsearch 8.x와 9.x의 자체 관리형 및 Elastic Cloud Hosted에서 사용하며 Serverless는 지원하지 않습니다. 다시 마운트하기 전에는 해당 공급자가 요구하는 복원 절차를 마치고 Elasticsearch가 파일을 읽을 수 있는지 확인하세요. 도구의 라이선스는 Elastic License 2.0입니다. 운영에 적용하기 전에 기술지원 범위는 Elastic에 확인하세요.

## 성공한 검색에서 빠진 장부

감사에 필요한 문서는 `ledger-old`의 a와 `ledger-new`의 b입니다. 이전 장부를 닫으면 검색이 실패할지, 어떤 문서가 나올지 먼저 예상해 보세요.

[격리 실험](https://github.com/Munsik/engineering-notes/tree/fb3b79906c12560bd44ba22a1a14af49544f25f7/labs/editorial-103/search-scope)에서는 자체 관리형 Elasticsearch 9.6.0 Basic에 일반 index 두 개를 만들었습니다. [Search API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search)로 `ledger-*`를 검색할 때 `allow_no_indices=false`와 `allow_partial_search_results=false`를 지정했습니다. 와일드카드는 기본적으로 열린 index로 확장되므로 새 장부 하나만 열려 있어도 검색 대상이 생깁니다.

두 환경 모두 처음에는 a와 b가 나왔습니다. 이전 장부를 닫자 실패한 shard가 0개인데도 b만 나왔습니다. 다시 열자 두 ID가 돌아왔습니다. [Resolve index API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-resolve-index)에서 `expand_wildcards=all`로 확인하면 닫힌 장부도 목록에 보입니다. 감사 대상 목록과 먼저 대조하고 누락 구간을 다시 조회하세요. 이 실험은 검색 범위만 확인했습니다. frozen의 응답 시간은 측정하지 않았습니다.

이전 장부가 열려 있어도 검색에서 빠질 수 있습니다. [추가 시험](https://github.com/Munsik/engineering-notes/tree/a495ad4ba0ed833170e3c48f9845d7dab68f02e5/labs/editorial-103/scope-recheck)에서는 두 장부를 열어 두고 이전 장부만 숨겼습니다. 두 회차 모두 `ledger-*`에 `expand_wildcards=open`을 쓰면 b만, `open,hidden`을 쓰면 a와 b가 나왔습니다. 숨김을 해제하면 `open`으로도 둘 다 나왔습니다. 감사 범위에 속하는 index를 먼저 확인한 뒤 조회 범위를 정하세요.

건수와 [문서 ID](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-id-field)가 모두 같으면 안심해도 될까요? [별도 실험](https://github.com/Munsik/engineering-notes/tree/14c5a442af25f8572ab140f865be5282ad7e9b09/labs/editorial-103/scope-and-clauses)에서는 이전 장부 `old`와 예비 장부 `spare`에 각각 a를, 현재 장부 `new`에 b를 넣었습니다. 조회 대상을 `old,new`에서 `spare,new`로 바꿨다가 되돌려 보세요. 자체 관리형 9.6.0 Basic에서 두 번 시험한 결과, 매번 a와 b가 나왔습니다. 중간 조회에서만 a의 출처가 달랐습니다. 감사 목록과 대조할 때는 각 문서의 `_index`와 `_id`를 함께 남기세요.

[핵심 판단](#key-takeaway)

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**룰의 첫 실행이 기한을 넘기거나 필수 장부가 하나라도 빠지면 frozen 이전을 보류하세요.** 반복 조회가 빨라도 결정은 같습니다.

9.5.5와 9.6.0의 로컬 실험에서 frozen을 제외한 ES|QL 검색은 매번 `is_partial: false`였지만 필수 네 건 중 두 건만 찾았습니다. shard가 정상일 때도 같았습니다.

운영자는 먼저 감사 목록과 실제 조회한 장부를 `_index`와 `_id`로 대조하세요. 누락이 있으면 검색 범위나 shard 문제를 해결하고 해당 구간의 룰을 다시 실행하세요. 조회 내역과 룰 실행 이력에서 필요한 데이터가 캐시에 없던 첫 실행을 확인하세요. 모든 필수 장부를 읽고 기한 안에 끝났다는 기록이 있어야 이전을 다시 검토할 수 있습니다.

</aside>

```mermaid
flowchart TD
    A["이 데이터를<br/>얼마나 자주 보나?"] --> B{"쓰기나 update가<br/>아직 있나?"}
    B -- 예 --> HOT["hot (regular index)"]
    B -- 아니오 --> C{"dashboard, 탐지 rule이<br/>매일 보나?"}
    C -- 예 --> W["hot에 더 두거나 warm"]
    C -- 아니오 --> D{"조회가 몇 초 걸려도 되나?<br/>(조사, 감사, 헌팅)"}
    D -- 아니오 --> COLD["cold (fully mounted)"]
    D -- 예 --> E{"드물게 조회하고<br/>복원까지 기다릴 수 있나?"}
    E -- 아니오 --> G{"캐시가 비어도 모든 필수 기록을 읽고<br/>첫 실행이 기한 안에 끝났나?"}
    G -- 예 --> FROZEN["frozen 검토<br/>(부분 마운트)"]
    G -- 아니오 또는 미확인 --> HOLD["현재 티어 유지"]
    E -- 예 --> ARC["snapshot만 보관<br/>(delete_searchable_snapshot: false)"]
```

| 상황 | 권장 |
| --- | --- |
| 일반 로그, 1년 보관 | 필수 기록을 모두 읽고도 첫 실행이 기한을 지키는지 확인한 뒤 frozen 전환 시점을 정한다 |
| 보안 로그 | hot과 warm을 합쳐 최소 24시간을 확보하고 룰 조회 범위와 지연을 반영한다 |
| frozen node sizing | 자주 읽는 데이터가 공유 캐시에 들어가는지 계산하고, 캐시 밖의 데이터를 읽을 때도 조회 기한을 지키는지 확인한다 |
| hot에서 frozen으로 넘길 때 | 전환 전 force merge를 실행하는 노드의 여유 공간과 동시 작업 수를 확인한다 |
| frozen 데이터를 고쳐야 할 때 | 새 일반 index와 replica를 저장할 공간을 확보하고 원본 스냅샷에서 복원한다. 쓰기 차단과 실제 쓰기 결과를 확인한다 |
| repository 운영 | repository마다 쓰기 클러스터는 한 곳. 다른 클러스터는 read-only. mount된 snapshot은 지우지 않는다 |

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
