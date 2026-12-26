---
title: "Elastic Stack 변경 전후 점검과 롤백 판단"
description: "변경 전에 정상 범위와 롤백 조건을 정합니다. 새 backing index에 적용되는 template 변경은 다음 rollover 이후 적재까지 확인합니다."
related:
  - change/04-data-definitions
  - detection/03-silencing
  - operations/10-incident-runbook
sidebar:
  label: 02. 변경 절차
  order: 2
---

주문 데이터 스트림의 인덱스 템플릿을 바꿨습니다. 적재 오류는 없지만 다음 쓰기 인덱스가 생기는 시각은 새벽입니다. 지금 다른 서비스에도 같은 변경을 적용해도 될까요? 작업 시간 안에 무엇을 확인하고, 누가 새벽에 결정을 내릴지 정해 봅니다.

:::note[기준과 전제]
2026년 12월 21일 기준입니다. [복원과 롤오버 시험](https://github.com/Munsik/engineering-notes/tree/078bb55e71a75a417b28eb4641aa7a134bdb3b22/labs/change/restore-gate)은 자체 관리형 Elasticsearch 9.6.0 Basic에서 진행했습니다. Kibana 알림 동작은 9.6 기준으로 문서를 확인했습니다. Elastic Cloud Hosted 9.5.5의 [기존 점검 요청](https://github.com/Munsik/engineering-notes/blob/384c9adde09f1915e6b228dba9b16e8fcd607f91/labs/change/change-process.console)은 [실행 요약](https://github.com/Munsik/engineering-notes/blob/384c9adde09f1915e6b228dba9b16e8fcd607f91/labs/change/README.md)에 13건 모두 HTTP 200으로 기록돼 있습니다. 당시 응답 원본이 없어 복구 여부까지 확인할 수는 없습니다.
:::

[핵심 판단](#key-takeaway)

## 변경을 분류한다

같은 필드를 바꿔도 어떤 입력이 언제 영향을 받는지에 따라 검증 순서가 달라집니다. 아래는 팀 절차의 예입니다. [변경 대상과 원본](../01-change-map/)을 확인한 뒤 영향 범위와 복구 난이도로 분류하세요.

| 분류 | 예 | 시작 전 합의 |
| --- | --- | --- |
| 정기 | 조회용 패널 문구 수정 | 동료가 이전 화면과 비교하고 원본 위치 확인 |
| 일반 | 주문 필드 매핑 변경 | 시험 환경에서 기존 입력을 재생하고 운영 책임자가 확대 여부 결정 |
| 고위험 | 버전 업그레이드나 대량 이관 | 별도 환경에서 복구를 연습하고 중단 시한과 대체 경로 승인 |
| 긴급 | 장애 완화 | 당직자가 영향 범위와 임시 조치 해제 담당자를 기록하고 사후 검토 |

계획서에는 변경 전후 값, 영향받는 수집기와 검색·알림 규칙, 기준 지표, 중단 조건, 실행자와 판단자, 마지막 복구 시작 시각을 적습니다. 결산처럼 변경을 동결하는 기간과 관찰 기간이 겹치면 일정을 앞당기거나 미루세요.

## 검증 환경과 복원

운영과 같은 버전, 템플릿, 수집 파이프라인, 대표 입력을 준비합니다. 우선 합성 데이터를 쓰고, 실제 스냅샷이 필요하면 접근이 통제된 환경에서 허가된 범위만 복원하세요. [스냅샷](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)은 샤드마다 시작과 종료 사이의 서로 다른 시점을 반영할 수 있습니다. 주문 수를 대조할 때는 그 사이에 들어온 주문을 따로 확인하세요.

[복원할 데이터 스트림](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/restore-snapshot)의 **대상 이름**에 맞는 템플릿을 먼저 준비하세요. `data_stream`이 있는지, 다른 템플릿과 겹칠 때 [우선순위](https://www.elastic.co/docs/manage-data/data-store/templates)가 맞는지 봅니다. [템플릿 시뮬레이션](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-simulate-index-template)으로 실제 적용될 매핑도 확인합니다. 다음 예는 등록된 [시험 저장소](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/shared-file-system-repository)에 `before` 스냅샷이 있고 대상 이름이 비어 있을 때만 사용합니다.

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

[복원 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-restore)에서 `include_global_state: false`이면 기본적으로 기능 상태도 복원하지 않습니다. `wait_for_completion=true`는 기본 샤드 복구 시도가 끝날 때까지 기다립니다. 일부 시도가 실패해도 응답이 돌아오므로 `snapshot.shards.failed`를 확인하세요. 보안이 켜진 클러스터에서는 복원에 클러스터 `manage` 권한이 필요합니다.

### 복원한 문서는 보이는데 롤오버가 실패한다면

[격리 시험](https://github.com/Munsik/engineering-notes/tree/078bb55e71a75a417b28eb4641aa7a134bdb3b22/labs/change/restore-gate)에서는 실패 조건을 만들기 위해 대상 이름에 맞는 템플릿을 일부러 뺐습니다. 기본 샤드 하나, 복제본 없는 데이터 스트림에 합성 주문 한 건을 넣어 스냅샷을 만들었습니다. 이름을 바꿔 복원한 뒤 같은 `POST trial-events/_rollover` 요청을 템플릿 추가 전후로 보냈습니다.

| 관측 시점 | 요청 결과 | 쓰기 세대 | 검색된 주문 |
| --- | --- | ---: | ---: |
| 복원 직후 | 복원 200, 실패 샤드 0 | 1 | 1 |
| 대상 템플릿 없음 | 롤오버 400 | 1 | 1 |
| 템플릿 추가 후 새 ID로 쓰기 | 롤오버 200, 쓰기 201 | 2 | 2 |

[1회차](https://github.com/Munsik/engineering-notes/blob/078bb55e71a75a417b28eb4641aa7a134bdb3b22/labs/change/restore-gate/raw/run1.jsonl)와 [2회차](https://github.com/Munsik/engineering-notes/blob/078bb55e71a75a417b28eb4641aa7a134bdb3b22/labs/change/restore-gate/raw/run2.jsonl) 모두 세 시점에서 대상 상태가 `green`이었습니다. 첫 롤오버는 두 번 모두 일치하는 템플릿이 없다는 이유로 실패했습니다. 템플릿을 추가한 뒤에는 두 번 모두 새 쓰기 인덱스에 두 번째 주문을 넣었습니다. 각 단계에서 세대 번호와 검색 건수의 회차 간 차이는 0입니다. 복구 소요 시간은 비교하지 않았습니다.

## 사전 점검

[클러스터 상태](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-health)가 `green`이면 조회 범위의 샤드가 모두 할당된 것입니다. 다음 인덱스를 만들 수 있는지는 별도로 확인해야 합니다. 일반 변경에서는 상태가 나빠졌거나 이동 중인 샤드가 많다면 [상태 보고서](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report)와 디스크 여유를 먼저 보고, [스냅샷 상태](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-get)가 `SUCCESS`인지와 복원 대상이 포함됐는지도 확인하세요.

```console
GET _cluster/health/trial-events?wait_for_status=green&timeout=20s
GET _health_report
GET _snapshot/lab/before
```

예시의 20초는 대기 한도입니다. `timed_out`이 참이면 다음 단계로 자동 진행하지 말고 실제 상태와 원인을 확인하세요.

## 알림 억제

[Kibana 유지보수 기간](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows)은 Stack 9.2부터 정식 기능입니다. 9.6의 일반 알림 규칙에서는 경보를 계속 생성하면서 통지를 억제합니다. [자체 관리형](https://www.elastic.co/subscriptions)과 [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) 구독표 모두 Platinum과 Enterprise에 이 기능을 표시합니다. 관리하려면 해당 공간의 Maintenance Windows에 `All` 권한이 필요합니다. 사용할 수 없다면 당직자에게 예상 경보와 별도 연락 경로를 공유하세요.

![유지보수 기간 생성 예시. 서울 시간으로 매일 반복하고 종료일은 Never이며 경보 필터가 켜져 있습니다.](../../../assets/change/maintenance-window-create.jpg)

화면 예시는 종료일 없이 매일 반복합니다. 일회성 작업이면 반복을 끄세요. 기본 범위는 해당 공간의 모든 규칙입니다. 9.2부터 새로 만들 때 규칙 범주를 선택할 수 없으며 기존 기간을 편집하면 저장했던 범주 제한도 사라집니다. `Filter alerts`에서 KQL로 범위를 좁혀도 Stack Monitoring 등 일부 규칙에는 [필터가 적용되지 않습니다](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows).

기간 중 처음 발생한 경보는 종료 후 회복해도 회복 통지가 오지 않습니다. 기간 전에 발생하고 기간 중이나 이후에 회복한 경보는 평소대로 통지됩니다. 작업이 끝나면 [경보 목록과 규칙 실행 상태](../../detection/03-silencing/)를 직접 확인하세요.

## 실행과 복구 판단

[템플릿 변경](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-index-template)은 기존 인덱스의 매핑을 바꾸지 않습니다. 작업 시간에 [롤오버](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-rollover)를 직접 실행하려면 새 인덱스를 만들 여유와 승인 범위를 먼저 확인하세요. 조건 없는 요청은 실제로 쓰기 대상을 바꿉니다. 아래 예시는 시험용이며, 자동 롤오버를 기다린다면 그때까지 배포 확대를 보류합니다.

```console
POST trial-events/_rollover
GET _data_stream/trial-events
GET trial-events/_mapping
```

[데이터 스트림 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-data-stream)의 `indices` 배열 마지막 항목이 현재 쓰기 인덱스입니다. [매핑 응답](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-mapping)에서 해당 이름을 찾아 의도한 타입인지 확인하고, 시험 문서를 보낸 뒤 응답의 `_index`와 대조합니다. [인덱스 수명 주기 관리(ILM)](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/index-lifecycle)는 단계에 들어갈 때 정의를 저장하고 안전하게 적용할 수 있는 변경만 그 사본에 반영합니다. 정책 변경이 모두 다음 롤오버에서 적용된다고 가정하지 마세요.

### 템플릿을 되돌렸는데도 쓰기가 실패한다면

[기존 9.6.0 별칭 시험](https://github.com/Munsik/engineering-notes/tree/416d56e5286b02e3967a332feec99033248845e5/labs/editorial-103/readiness)은 위 데이터 스트림 복원 시험과 별개입니다. 두 회차 모두 `amount`에 `pending`을 보냈습니다. 템플릿을 `keyword`에서 `long`으로 바꾼 직후에는 기존 문서 갱신이 200이었습니다. 롤오버 후에는 400이었고, 템플릿만 되돌려도 여전히 400이었습니다. 다시 롤오버해 `keyword`를 적용한 뒤 새 인덱스에서 201을 받았습니다.

반대로 [별도 파이프라인 시험](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)에서는 기존 `long` 필드에 파이프라인이 `pending`을 쓰기 시작하자 롤오버 **전**에 두 번 모두 400이 나왔습니다. `keyword`로 롤오버한 뒤 같은 입력이 201로 처리됐습니다. 변환을 바꿨다면 바로 관찰하고, 템플릿을 바꿨다면 새 세대의 첫 쓰기까지 확인하세요.

## 사후 점검

[실패 저장소](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)는 Stack 9.1부터 정식 기능입니다. 9.2부터 기본 `logs` 템플릿을 사용하는 새 `logs-*-*` 데이터 스트림에는 기본으로 켜집니다. 직접 만든 스트림에서는 활성화 여부를 따로 확인하세요. 응답 항목에 `failure_store: used`가 있으면 상태가 201이어도 실패 저장소로 간 것입니다. 권한 오류, 버전 충돌, 과부하에 따른 거절은 클라이언트에서도 확인합니다.

| 확인할 것 | 판단과 조치 |
| --- | --- |
| 적재 오류율 | 같은 구간의 전체 쓰기 시도 중 거절되거나 실패 저장소로 간 시도의 비율입니다. 한 시도는 한 번만 세고 재시도는 별도 시도로 셉니다. 시도가 없으면 판단을 미룹니다. |
| 실제 주문 건수 | 오류율이 낮아도 [원본과 대상](../../ingest/05-count-reconciliation/)에서 같은 기간의 주문 ID를 대조합니다. 재전송으로 인한 중복과 누락을 구분합니다. |
| 성능 회귀 | 같은 질의와 동시 요청 수로 변경 전후를 각각 두 번 이상 측정합니다. 처리량과 느린 요청의 지연을 회차별로 기록합니다. 평소 변동 폭을 넘으면 확대를 멈추고 원인을 확인합니다. |

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**Template을 저장한 직후 오류가 없더라도 배포 확대는 보류하세요.**

아직 이전 설정으로 쓰고 있을 수 있습니다. [Index template](https://www.elastic.co/docs/manage-data/data-store/templates)이 적용된 새 index에서 첫 쓰기와 적재 오류율을 확인하세요. Rollover 전후에 같은 문서를 보내고 새 세대의 오류율이 평소 범위 안에 있을 때만 다음 단계로 넘어가세요.

</aside>

예를 들어 새벽 2시까지 복구해야 하고 복구와 확인에 40분이 필요하다면, 추가 여유를 제외해도 늦어도 1시 20분에는 복구를 시작해야 합니다. 실패한 입력이 계속 거절되면 배포를 멈추고 승인된 복구 경로로 전환하세요. 정상화한 뒤에도 이미 실패한 주문은 따로 대조하고, 다음 담당자에게 실제 요청과 응답, 판단 시각과 미처리 건을 남깁니다.
