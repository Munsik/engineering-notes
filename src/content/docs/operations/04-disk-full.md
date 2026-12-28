---
title: "Elasticsearch 디스크 부족과 flood-stage 읽기 전용 차단 해제"
description: "flood-stage 쓰기 차단이 걸리면 먼저 공간을 확보합니다. 대상 index의 shard가 있는 모든 노드에서 high 기준과 여유 공간을 대조하고 차단 해제 뒤 쓰기를 시험합니다."
related:
  - operations/02-red-yellow
  - data/02-merge-and-force-merge
  - data/05-tiers-and-retention
sidebar:
  label: 04. 디스크 부족
  order: 4
tags: [storage, incidents]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

로그를 쓰던 index에서 HTTP 429와 함께 `cluster_block_exception`이 돌아왔습니다. 오류에 `flood-stage`와 `read-only-allow-delete`가 보입니다. 공간을 비운 직후에도 같은 요청이 실패한다면, 디스크 사용률과 index 차단 설정 중 무엇을 확인해야 할까요?

:::note[적용 범위]
- 직접 운영하는 Elasticsearch 9.x 기준입니다. 2026년 12월 28일 [공식 문서](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors)를 대조했습니다. 12월 20일에는 Elasticsearch 9.6.0 Basic에서 [단일 노드 실험](https://github.com/Munsik/engineering-notes/tree/d219c56e5eabba872079a85abb73240f242b7e2c/labs/operations/flood-release)을 두 번 진행했습니다. Serverless에는 이 노드 관리 절차를 적용하지 않습니다.
- [조회 명령 모음](https://github.com/Munsik/engineering-notes/blob/d219c56e5eabba872079a85abb73240f242b7e2c/labs/operations/disk-full.console)에서 `water`를 대상 index 이름으로 바꾸세요. 클러스터와 해당 index에 대한 모니터링 권한, 설정 조회 권한을 먼저 확인하세요.
:::

[핵심 판단](#key-takeaway)

## watermark 단계

[디스크 할당 기준](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings)에서 watermark는 사용량에 따라 shard 배치나 쓰기를 제한하는 임계값입니다. 일반 데이터 노드의 기본값은 다음과 같습니다.

| 단계 | 사용률 / 필요한 여유 공간의 상한 | 임계값을 넘으면 |
| --- | --- | --- |
| low | 85% / 200GB | 새 shard 할당을 제한합니다. 새 index의 primary shard는 예외지만 replica에는 적용됩니다. |
| high | 90% / 150GB | 기존 shard도 다른 노드로 옮기려고 합니다. 같은 데이터 티어에 할당 조건을 만족하는 노드가 없으면 이동하지 못합니다. |
| flood-stage | 95% / 100GB | 이 노드에 shard가 하나라도 있는 index는 전체 쓰기가 차단됩니다. |

[차단 설정](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-block) 이름의 `allow_delete`는 index 전체 삭제를 허용한다는 뜻입니다. 개별 문서 삭제는 일시적으로 공간을 더 쓸 수 있어 차단됩니다.

### 큰 디스크에서는 남은 공간이 기준이 된다

비율 기준에서 필요한 여유 공간은 비율로 계산한 값과 상한(max headroom) 중 작은 쪽입니다. [기본 상한](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings)은 해당 임계값을 직접 지정하지 않았을 때만 적용됩니다. 전용 frozen 노드의 flood-stage 상한 기본값은 20GB입니다.

예를 들어 일반 데이터 노드의 디스크가 10TB라면 5%는 약 500GB입니다. 기본 설정에서는 상한이 100GB라서 사용률이 약 99%를 넘어야 차단됩니다. 세 임계값을 각각 `85%`, `90%`, `95%`로 직접 지정하고 상한을 생략하면 약 500GB를 남겨야 합니다. [클러스터 설정](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings)에서 직접 지정한 값과 기본값을 함께 확인하세요. 비율은 사용량, 바이트는 남은 공간을 뜻합니다. low, high, flood-stage에 두 방식을 섞어 쓸 수 없습니다.

## read-only 풀기

먼저 실패한 항목의 오류에 `cluster_block_exception`과 flood-stage 사유가 함께 있는지 확인하세요. 429만으로는 디스크 차단을 판별할 수 없습니다. 비율 기준이면 사용률이 실제 high 기준보다 낮아야 하고, 바이트 기준이면 여유 공간이 지정한 값보다 많아야 합니다.

```mermaid
flowchart TD
    A["오류에서 flood-stage 확인"] --> B["해당 index의 shard와 노드별 여유 공간 확인"]
    B --> C["공간 확보 후 shard 이동 점검"]
    C --> D{"해당 노드 모두 high 기준을<br/>충족할 만큼 공간이 있나?"}
    D -- 아니오 --> F["이동 제약과 증설 필요성 확인"]
    D -- 미확인 --> G["최신 통계와 설정 다시 확인"]
    D -- 예 --> E{"차단 설정이 사라졌나?"}
    E -- 아니오 또는 미확인 --> G
    E -- 예 --> H["실패했던 경로에서 승인된 쓰기 시험"]
```

```console
GET _cluster/settings?include_defaults=true&flat_settings=true
GET _cat/allocation?v&s=disk.percent:desc
GET _cat/indices?v&h=index,pri,rep,store.size,creation.date.string&s=store.size:desc&bytes=gb
GET _health_report/disk
GET _cat/shards/water?v
GET water/_settings?flat_settings=true
GET _cat/recovery?v&active_only=true
```

[shard 목록](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-shards)에서 찾은 노드를 [디스크 사용량](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-allocation)과 대조합니다. [index 크기](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-indices)는 삭제 후보를 찾는 데 쓰고, [디스크 상태 보고서](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report)로 영향 범위를 봅니다. [진행 중인 복구](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-recovery)가 없는데도 shard가 남으면 [할당 설명 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-allocation-explain)에 해당 index와 shard 번호, primary shard 여부를 지정해 이동을 막은 조건을 확인하세요. 여러 replica 중 하나를 조사한다면 `current_node`로 해당 노드를 지정하세요.

| 선택지 | 먼저 확인할 사항 |
| --- | --- |
| [용량 증설](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-data-node-out-of-disk) | 증설에 걸리는 시간과 대상 티어를 확인합니다. |
| [보관 기한이 지난 index 삭제](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-delete) | 삭제 승인과 복구 요건을 확인합니다. data stream의 현재 쓰기 index는 먼저 rollover해 쓰기 대상을 바꿔야 합니다. |
| [replica 임시 축소](https://www.elastic.co/docs/troubleshoot/elasticsearch/decrease-disk-usage-data-node) | 해당 노드에 줄일 replica가 있는지 봅니다. 이미 미할당인 replica를 줄여도 공간은 늘지 않습니다. [replica가 0개](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules)면 유일한 복사본을 잃을 수 있습니다. |

[임계값 임시 상향](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors)으로 디스크 용량이 늘지는 않습니다. 임시 변경 전에 replica 수와 임계값, 상한을 기록하고 증설 후 원래 값으로 복원하세요. 해당 index의 shard가 있는 모든 노드에서 high 기준에서 요구하는 양보다 여유 공간이 많아지면 차단이 자동으로 풀립니다. [index 설정](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-settings)에서 `index.blocks.read_only_allow_delete`가 사라졌는지 확인한 뒤 허용된 시험 문서로 쓰기를 확인하세요. 전용 [마스터 노드](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-master-node-out-of-disk)와 [다른 역할의 노드](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-other-node-out-of-disk)는 각각의 공간 확보 절차를 따르세요.

rollover로 쓰기 대상이 바뀌었다면 새 index에 기록한 결과와 이전 index의 차단 해제 여부를 따로 확인하세요. 밀린 요청을 재개하기 전에 벌크 응답의 항목별 오류와 이미 처리한 문서 ID를 대조하세요.

## 디스크가 이유 없이 늘 때

[`disk.used`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-allocation)에는 운영체제와 다른 프로그램, translog(최근 작업 기록)가 포함됩니다. `disk.indices`는 shard 저장 공간만 집계하며 translog를 제외하고 하드 링크 파일을 중복 계산할 수 있습니다. 두 값의 차이만으로 누수나 원인을 확정할 수 없습니다.

- 같은 디스크의 로그와 [JVM heap 덤프 경로](https://www.elastic.co/docs/reference/elasticsearch/jvm-settings)를 확인하세요. 데이터 디렉터리에서 파일을 직접 지우면 안 됩니다.
- [shard별 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-stats)에서 `GET _stats/translog?level=shards`의 `size_in_bytes`와 `uncommitted_size_in_bytes` 추세를 따로 봅니다. [강제 병합](../../data/02-merge-and-force-merge/)이 진행 중인지도 확인하세요.
- [9.5.0부터 9.5.2까지 알려진 결함](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues)도 있습니다. primary shard가 있는 노드에서 색인 압력 한도를 넘는 순간 처리 중인 벌크 요청 일부가 복제되지 않으면 복사본이 서로 달라져 translog 정리가 막힐 수 있습니다. 이때 검색에 보이더라도 성공 응답을 받지 못한 항목은 사라질 수 있습니다. 9.5 계열은 수정 버전인 9.5.3 이상으로 올리세요.

## 재발 방지

- [ILM rollover](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-rollover)의 `max_primary_shard_size: 50gb`는 가장 큰 primary shard를 기준으로 쓰기 대상을 바꾸는 예입니다. 노드 용량의 상한은 아닙니다. [삭제 단계](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-delete)를 보관 정책에 맞추고 [ILM 오류](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ilm-explain-lifecycle)는 `GET */_ilm/explain?only_errors=true`로 확인하세요.
- [직접 운영하는 환경의 구독표](https://www.elastic.co/subscriptions)에서 ILM은 Basic에 포함됩니다. [frozen 티어](https://www.elastic.co/docs/manage-data/lifecycle/data-tiers)에 일부만 마운트하는 searchable snapshots는 Enterprise와 스냅샷 저장소가 필요합니다. [티어 선택 기준](../../data/05-tiers-and-retention/)도 확인하세요.
- 노드 하나가 빠져도 같은 티어의 다른 노드가 그 shard를 받을 여유가 있는지 계산하세요.

<span id="공간을-확보하고-몇-초-뒤에-다시-쓸-수-있었나"></span>

## 공간 확보 후 쓰기 재개 시간

2026년 12월 18일의 기록은 Rancher Desktop에서 Elasticsearch 9.6.0 노드 세 대로 구성한 한 클러스터의 두 회차입니다. replica가 없는 index를 한 노드에 고정하고, 256 MiB 메모리 파일 시스템(tmpfs)에 247 MiB 시험 파일을 만들었습니다. 호스트 디스크는 채우지 않았습니다. 당시 구독 유형을 확인할 라이선스 응답은 남아 있지 않습니다.

디스크 통계 갱신 주기는 10초로 설정했습니다. [flood-stage](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors) 95%와 high 90%는 기본값입니다. 이전 실험에서 두 임계값을 따로 지정하거나 실제 적용값을 조회한 기록은 없습니다.

| 세 노드의 과거 기록 | 1회 | 2회 |
| --- | --- | --- |
| 차단 관측 시 사용률 | 96.55% | 96.57% |
| 파일 생성 후 차단 관측까지 | 7.328초 | 9.879초 |
| 파일 제거 후 해제 관측까지 | 9.933초 | 9.921초 |
| 차단 전·차단 중·해제 후 쓰기 HTTP 상태 | 201 → 429 → 200 | 200 → 429 → 200 |

사용률은 100 × (1 − 사용 가능 바이트 ÷ 전체 바이트)입니다. 차단 설정을 조회하고 다음 조회까지 0.5초 기다렸습니다. 같은 index와 문서 ID를 다시 사용해 최초 생성만 201이고 두 번째 회차의 첫 쓰기는 200입니다. 회차 간 차이는 차단 관측까지 2.551초, 해제 관측까지 0.012초였습니다.

두 회차 모두 차단 중 쓰기는 `cluster_block_exception`과 함께 HTTP 429를 반환했습니다. 파일을 지운 뒤 차단 설정이 사라진 것을 확인하고 다시 썼습니다. 이때는 파일을 지운 직후의 쓰기를 시험하지 않았습니다.

[환경·재현 절차·계산식](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks) · [disk.py](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/disk.py) · [water.json](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/results/water.json)

### 공간을 비운 직후의 쓰기

2026년 12월 20일 [단일 노드 실험](https://github.com/Munsik/engineering-notes/tree/d219c56e5eabba872079a85abb73240f242b7e2c/labs/operations/flood-release)의 예비 실행에서는 설정 응답에 필터를 적용하자 빈 객체가 돌아왔습니다. 조회 90회 안에 차단 설정을 확인하지 못해 중단했습니다. 이 기록만으로 차단이 걸리지 않았다고 볼 수 없습니다. 정식 두 회차에서는 필터를 빼고 index 설정 전체를 읽었습니다.

정식 회차마다 Elasticsearch 9.6.0 Basic 노드 한 대를 새로 띄웠습니다. primary shard는 하나, replica는 0개였습니다. 두 회차 모두 클러스터 설정 응답의 `defaults`에서 flood-stage 95%, high 90%, 디스크 통계 갱신 주기 10초를 확인했습니다. 갱신 주기는 실험에서 10초로 지정했습니다. 제품 기본값은 30초입니다.

실행 전에는 256 MiB tmpfs에서 여유 공간이 253 MiB 이상인지 먼저 확인하도록 정했습니다. 247 MiB 시험 파일을 만든 뒤 차단 설정이 나타나고, 파일을 지운 뒤 그 설정이 사라지는지 확인하는 절차입니다. 각 단계에서 최대 90회까지 조회하고, 해제를 확인하면 같은 문서 ID와 본문으로 다시 쓰도록 했습니다.

| 단일 노드 관측 | 1회 | 2회 |
| --- | --- | --- |
| 차단 확인 뒤 사용률 | 96.56% | 96.56% |
| 파일 생성 후 차단 관측까지 | 8.253초 | 7.645초 |
| 즉시 재시도 완료 후 해제 관측까지 | 10.058초 | 9.503초 |
| 문서 생성 | 201 | 201 |
| 차단 중 쓰기 | 429 | 429 |
| 차단 중 문서 삭제 | 429 | 429 |
| 파일 제거 직후 쓰기 | 429 | 429 |
| 해제 확인 뒤 쓰기 | 200 | 200 |

두 회차 모두 차단 설정이 `true`로 나타났다가 사라졌고, 해제 확인 뒤 같은 문서를 갱신했습니다. 차단 중 쓰기와 문서 삭제, 시험 파일을 지운 직후의 쓰기에서 돌아온 429는 모두 `cluster_block_exception`이었습니다. 첫 정식 회차가 끝난 뒤 이 세 요청의 429 응답과 오류 유형을 검산 조건에 넣었습니다. 즉시 재시도가 언제나 실패한다고 가정하지 않았습니다.

표의 시간은 각 회차에서 관측한 값입니다. 차단과 해제 관측까지 걸린 시간의 회차 간 차이는 각각 0.608초와 0.555초였습니다. 조회 사이의 0.5초 대기와 요청 처리 시간도 포함합니다. 해제 관측 시간은 세 노드 실험에서는 파일을 제거한 직후부터, 단일 노드 실험에서는 즉시 재시도를 마친 뒤부터 쟀습니다.

두 실험의 시간으로 운영 환경의 재시도 간격을 정할 수 없습니다. 물리 디스크의 처리량과 shard 이동 시간, 밀린 쓰기를 모두 처리하는 데 걸리는 시간은 측정하지 않았습니다.

[핵심 판단](#key-takeaway)

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**flood-stage로 쓰기가 막히면 먼저 디스크 공간을 확보하세요. 공간이 부족한 상태에서 차단을 수동으로 풀지 마세요.**

단일 노드 실험에서는 시험 파일을 지운 직후에도 두 번 모두 쓰기가 429로 실패했습니다. 차단 설정이 사라진 것을 확인한 뒤 같은 문서를 쓰자 두 번 모두 200이었습니다.

해당 index의 shard가 있는 모든 노드에서 여유 공간과 shard 이동을 확인하세요. 한 곳이라도 high 기준에 필요한 공간이 부족하면 같은 티어에서 shard를 받을 노드를 찾거나 용량을 늘리세요.

공간이 충분해도 차단 설정이 남아 있으면 최신 통계와 설정을 다시 확인하세요. 차단이 풀리면 실패했던 경로에서 승인된 시험 문서를 써 보세요. 오류가 달라졌다면 이 절차를 멈추고 새 원인을 조사하세요.

</aside>

차단이 계속되면 실패 응답의 차단 사유를 다시 읽으세요. 다른 종류의 차단이면 이 복구 절차를 중단하고 해당 설정부터 조사하세요.
