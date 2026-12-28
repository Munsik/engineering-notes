---
title: "Elastic Stack 변경 전후 점검과 롤백 판단"
description: "index template을 바꿔도 기존 index에는 예전 mapping이 남습니다. 다음 쓰기 index의 첫 주문과 오류율을 확인할 담당자와 복구 시한을 정하세요."
related:
  - change/04-data-definitions
  - detection/03-silencing
  - operations/10-incident-runbook
sidebar:
  label: 02. 변경 절차
  order: 2
tags: [changes, incidents]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

주문 data stream의 index template을 바꿨습니다. 적재 오류는 없지만 다음 쓰기 index가 생기는 시각은 새벽입니다. 지금 다른 서비스에도 같은 변경을 적용해도 될까요? 작업 시간 안에 무엇을 확인하고, 누가 새벽에 결정을 내릴지 정해 봅니다.

:::note[기준과 전제]
2026년 12월 28일에 공식 문서와 보관해 둔 시험 결과를 대조했습니다. [복원과 rollover 시험](https://github.com/Munsik/engineering-notes/tree/078bb55e71a75a417b28eb4641aa7a134bdb3b22/labs/change/restore-gate)은 자체 관리형 Elasticsearch 9.6.0 Basic에서 진행했습니다. Kibana 알림 동작은 9.6 문서를 기준으로 설명합니다. Elastic Cloud Hosted 9.5.5에서 보낸 [이전 요청](https://github.com/Munsik/engineering-notes/blob/384c9adde09f1915e6b228dba9b16e8fcd607f91/labs/change/change-process.console) 13건은 [실행 요약](https://github.com/Munsik/engineering-notes/blob/384c9adde09f1915e6b228dba9b16e8fcd607f91/labs/change/README.md)에 모두 HTTP 200으로 기록됐습니다. 당시에는 기존 스트림을 지우고 복원했습니다. 이번처럼 이름을 바꿔 복원한 경우와 조건이 다르고, 응답 본문이 없어 복구 결과도 확인할 수 없습니다.
:::

[핵심 판단](#key-takeaway)

## 변경을 분류한다

같은 필드를 바꿔도 어떤 입력이 언제 영향을 받는지에 따라 검증 순서가 달라집니다. 아래는 팀 절차의 예입니다. [변경 대상과 원본](../01-change-map/)을 확인한 뒤 영향 범위와 복구 난이도로 분류하세요.

| 분류 | 예 | 시작 전 합의 |
| --- | --- | --- |
| 정기 | 조회용 패널 문구 수정 | 동료가 이전 화면과 비교하고 원본 위치 확인 |
| 일반 | 주문 필드 mapping 변경 | 시험 환경에서 기존 입력을 재생하고 운영 책임자가 확대 여부 결정 |
| 고위험 | 버전 업그레이드나 대량 이관 | 별도 환경에서 복구를 연습하고 중단 시한과 대체 경로 승인 |
| 긴급 | 장애 완화 | 당직자가 영향 범위와 임시 조치 해제 담당자를 기록하고 사후 검토 |

계획서에는 변경 전후 값, 영향받는 수집기와 검색·알림 규칙, 기준 지표, 중단 조건, 실행자와 판단자, 마지막 복구 시작 시각을 적습니다. 결산처럼 변경을 동결하는 기간과 관찰 기간이 겹치면 일정을 앞당기거나 미루세요.

새 쓰기 index가 야간에 생긴다면 주간 담당자가 정상 범위와 시험 입력, 복구 절차를 당직자에게 넘깁니다. 야간에 확대와 복구를 결정할 사람이 없으면 다음 서비스로 확대하지 마세요.

## 검증 환경과 복원

운영과 같은 버전, template, 수집 pipeline, 대표 입력을 준비합니다. 우선 합성 데이터를 쓰고, 실제 스냅샷이 필요하면 접근이 통제된 환경에서 허가된 범위만 복원하세요. [스냅샷](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)은 shard마다 시작과 종료 사이의 서로 다른 시점을 반영할 수 있습니다. 주문 수를 대조할 때는 그 사이에 들어온 주문을 따로 확인하세요.

[복원할 data stream](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/restore-snapshot)의 **대상 이름**에 맞는 template을 먼저 준비하세요. `data_stream`이 있는지, 다른 template과 겹칠 때 [우선순위](https://www.elastic.co/docs/manage-data/data-store/templates)가 맞는지 봅니다. [template 시뮬레이션](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-simulate-index-template)으로 실제 적용될 mapping도 확인합니다. 다음 예는 등록된 [시험 저장소](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/shared-file-system-repository)에 `before` 스냅샷이 있고 대상 이름이 비어 있을 때만 사용합니다.

```console
POST _index_template/_simulate_index/trial-events

POST _snapshot/lab/before/_restore?wait_for_completion=true
{
  "indices": "source-events",
  "include_global_state": false,
  "rename_pattern": "source-(.+)",
  "rename_replacement": "trial-$1"
}
```

[복원 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-restore)에서 `include_global_state: false`이면 기본적으로 기능 상태도 복원하지 않습니다. `wait_for_completion=true`는 primary shard 복구 시도가 끝날 때까지 기다립니다. 일부 시도가 실패해도 응답이 돌아오므로 `snapshot.shards.failed`를 확인하세요. 보안이 켜진 클러스터에서는 복원에 클러스터 `manage` 권한이 필요합니다.

<span id="복원한-문서는-보이는데-롤오버가-실패한다면"></span>

### 복원한 문서는 보이는데 rollover가 실패한다면

[격리 시험](https://github.com/Munsik/engineering-notes/tree/078bb55e71a75a417b28eb4641aa7a134bdb3b22/labs/change/restore-gate)에서는 대상 이름에 맞는 template을 일부러 빼고 복원했습니다. 두 회차 모두 새 단일 노드에서 primary shard 하나와 replica 0개로 시작했습니다. 합성 주문 한 건이 있는 `source-events`의 스냅샷을 `trial-events`로 복원하고, 대상 template 추가 전후에 같은 `POST trial-events/_rollover` 요청을 보냈습니다.

| 시점 | 응답 | 쓰기 세대 / 검색된 주문 |
| --- | --- | --- |
| 복원 직후 | 복원 200, 실패 shard 0 | 1세대 / 1건 |
| 대상 template 없음 | rollover 400 | 1세대 / 1건 |
| template 추가 후 | rollover 200, 새 ID로 쓰기 201 | 2세대 / 2건 |

[1회차](https://github.com/Munsik/engineering-notes/blob/078bb55e71a75a417b28eb4641aa7a134bdb3b22/labs/change/restore-gate/raw/run1.jsonl)와 [2회차](https://github.com/Munsik/engineering-notes/blob/078bb55e71a75a417b28eb4641aa7a134bdb3b22/labs/change/restore-gate/raw/run2.jsonl)에 각각 요청과 응답 21쌍을 기록했습니다. 두 회차 모두 세 번의 상태 조회에서 `green`이 나왔습니다. 그래도 첫 rollover는 일치하는 index template이 없어 실패했습니다. 대상 template을 추가한 뒤에는 두 번 모두 `rolled_over: true`를 확인했습니다.

같은 본문을 새 ID로 쓰자 첫 주문은 1세대에, 두 번째 주문은 2세대에 있었습니다. 두 회차 모두 두 세대의 `amount`는 `keyword`였고, 시점별 세대 번호와 검색 건수의 회차 간 차이는 0이었습니다. 이 시험에서는 mapping 타입을 바꾸지 않았습니다. 재시도에 따른 중복이나 복구 시간도 측정하지 않았습니다.

## 사전 점검

[클러스터 상태](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-health)가 `green`이면 조회 범위의 shard가 모두 할당된 것입니다. 다음 index를 만들 수 있는지는 별도로 확인해야 합니다. 일반 변경에서는 상태가 나빠졌거나 이동 중인 shard가 많다면 [상태 보고서](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report)와 디스크 여유를 먼저 보고, [스냅샷 상태](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-get)가 `SUCCESS`인지와 복원 대상이 포함됐는지도 확인하세요.

```console
GET _cluster/health/trial-events?wait_for_status=green&timeout=20s
GET _health_report
GET _snapshot/lab/before
```

예시의 20초는 대기 한도입니다. `timed_out`이 참이면 다음 단계로 자동 진행하지 말고 실제 상태와 원인을 확인하세요.

## 알림 억제

[Kibana 유지보수 기간](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows)은 Stack 9.2부터 정식 기능입니다. Kibana 9.6의 Classic Alerting에서는 경보를 계속 생성하면서 통지를 억제합니다. [자체 관리형](https://www.elastic.co/subscriptions)과 [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) 구독표 모두 Platinum과 Enterprise에 이 기능을 표시합니다. 관리하려면 해당 공간의 Maintenance Windows에 `All` 권한이 필요합니다. 사용할 수 없다면 당직자에게 예상 경보와 별도 연락 경로를 공유하세요.

예를 들어 서울 시간으로 매일 반복하고 종료일을 `Never`로 두면 작업이 끝난 다음 날에도 같은 시간에 통지가 억제될 수 있습니다. 일회성 작업은 반복을 끄세요. 기본 범위는 해당 공간의 모든 규칙입니다. 9.2부터 새로 만들 때는 규칙 범주를 선택할 수 없고 기존 기간을 편집하면 저장한 범주 제한도 사라집니다. `Filter alerts`를 켜고 KQL로 범위를 좁혀도 Stack Monitoring 등 일부 규칙에는 [필터가 적용되지 않습니다](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows).

기간 중 처음 발생한 경보는 종료 후 회복해도 회복 통지가 오지 않습니다. 기간 전에 발생하고 기간 중이나 이후에 회복한 경보는 평소대로 통지됩니다. 작업이 끝나면 [경보 목록과 규칙 실행 상태](../../detection/03-silencing/)를 직접 확인하세요.

## 실행과 복구 판단

[template 변경](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-index-template)은 기존 index의 mapping을 바꾸지 않습니다. 작업 시간에 [rollover](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-rollover)를 직접 실행하려면 새 index를 만들 여유와 승인 범위를 먼저 확인하세요. 조건 없는 요청은 실제로 쓰기 대상을 바꿉니다. 아래 예시는 시험용이며, 자동 rollover를 기다린다면 그때까지 배포 확대를 보류합니다.

```console
POST trial-events/_rollover
GET _data_stream/trial-events
GET trial-events/_mapping
```

[data stream 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-data-stream)의 `indices` 배열 마지막 항목이 현재 쓰기 index입니다. [mapping 응답](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-mapping)에서 해당 이름을 찾아 의도한 타입인지 확인하고, 시험 문서를 보낸 뒤 응답의 `_index`와 대조합니다. [index 수명 주기 관리(ILM)](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/index-lifecycle)는 단계에 들어갈 때 정의를 저장하고 안전하게 적용할 수 있는 변경만 그 복사본에 반영합니다. 정책 변경이 모두 다음 rollover에서 적용된다고 가정하지 마세요.

확인하는 사이에도 rollover가 일어날 수 있습니다. 응답의 `_index`가 예상한 이름과 다르면 확대를 멈추고 쓰기 시점의 세대와 실제 저장 위치를 먼저 대조하세요.

<span id="템플릿을-되돌렸는데도-쓰기가-실패한다면"></span>

### template을 되돌렸는데도 쓰기가 실패한다면

[기존 9.6.0 별칭 시험](https://github.com/Munsik/engineering-notes/tree/416d56e5286b02e3967a332feec99033248845e5/labs/editorial-103/readiness)에서는 data stream을 복원하는 대신 같은 별칭으로 `amount`가 `pending`인 문서를 같은 ID로 보냈습니다. 두 회차 모두 template을 `keyword`에서 `long`으로 바꾼 직후에는 기존 문서 갱신이 200이었습니다. rollover 후에는 400이었고, template만 되돌려도 여전히 400이었습니다. 다시 rollover해 `keyword`를 적용한 뒤에야 새 index에서 201을 받았습니다.

두 회차 모두 마지막 집계에서 첫 번째와 세 번째 index에 문서가 한 건씩 있었습니다. 재처리할 때는 같은 ID를 썼더라도 이전 세대의 주문까지 대조하세요.

반대로 [별도 pipeline 시험](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)에서는 기존 `long` 필드 `code`에 pipeline이 `pending`을 쓰기 시작하자 rollover **전**에 두 번 모두 400이 나왔습니다. `keyword`로 rollover한 뒤 같은 입력은 201로 처리됐습니다. 변환을 변경했다면 다음 입력부터 살펴보세요. template을 변경했다면 새 세대의 첫 쓰기까지 확인해야 합니다.

[핵심 판단](#key-takeaway)

## 사후 점검

[failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)는 Stack 9.1부터 정식 기능입니다. 9.2부터 기본 `logs` template을 사용하는 새 `logs-*-*` data stream에는 기본으로 켜집니다. 직접 만든 스트림에서는 활성화 여부를 따로 확인하세요. 응답 항목에 `failure_store: used`가 있으면 상태가 201이어도 failure store로 간 것입니다. 권한 오류, 버전 충돌, 과부하에 따른 거절은 클라이언트에서도 확인합니다.

아래는 운영에서 사용할 판단 기준의 예입니다. 위 시험에서 운영 오류율이나 성능을 측정하지는 않았습니다. 변경 전에 비교할 구간과 허용 범위를 정하고, rollover 뒤에는 새 쓰기 index로 보낸 시도를 따로 집계하세요.

| 확인할 것 | 판단과 조치 |
| --- | --- |
| 적재 오류율 | 같은 구간에 거절되거나 failure store로 간 시도 수를 전체 쓰기 시도 수로 나눕니다. 한 시도는 한 번만 세고 재시도는 별도 시도로 셉니다. 시도가 없거나 결과가 빠져 있으면 판단을 미룹니다. |
| 실제 주문 건수 | 오류율이 낮아도 [원본과 대상](../../ingest/05-count-reconciliation/)에서 같은 기간의 주문 ID를 대조합니다. 재전송으로 인한 중복과 누락을 구분합니다. |
| 성능 회귀 | 같은 query와 동시 요청 수로 변경 전후를 각각 두 번 이상 측정합니다. 처리량과 느린 요청의 지연을 회차별로 기록합니다. 평소 변동 폭을 넘으면 확대를 멈추고 원인을 확인합니다. |

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**template 변경 직후에는 배포 확대를 보류하세요.** 기존 index에 쓴 결과로는 새 mapping이 적용됐는지 알 수 없습니다.

검증 환경에서 rollover 전후에 같은 입력을 보내세요. 당직자는 새 쓰기 index의 mapping을 [index template](https://www.elastic.co/docs/manage-data/data-store/templates)과 대조하세요. 첫 주문이 새 index에 저장됐고 적재 오류율이 평소 범위 안에 있을 때만 확대하세요. 시도가 없거나 응답이 빠지면 계속 보류합니다. 주문이 거절되면 즉시 원인을 확인하세요. 거절이 계속되면 배포를 중단하고 시한 내에 복구를 시작하세요.

</aside>

예를 들어 02:00까지 복구를 마쳐야 하고 복구와 확인에 40분이 걸린다면 늦어도 01:20에는 복구를 시작해야 합니다. 여유가 필요하면 더 일찍 시작하세요. 당직자는 그 전에 중단 조건을 확인합니다. 아직 rollover가 일어나지 않았다면 확대를 보류합니다. 실패한 입력이 계속 거절되면 배포를 중단하고 승인된 복구 절차를 시작하세요. 정상화한 뒤에도 이미 실패한 주문은 따로 대조하세요. 다음 담당자에게는 새 쓰기 index, 관찰 구간과 오류 건수, 전체 시도 수, 판단 시각과 미처리 건을 남깁니다. 요청과 응답은 접근이 통제된 기록의 위치만 공유하세요.
