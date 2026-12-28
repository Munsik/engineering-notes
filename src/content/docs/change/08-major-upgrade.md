---
title: "Elasticsearch 8.x에서 9.x로 업그레이드할 때 복구 계획"
description: "Elasticsearch는 이전 버전으로의 다운그레이드를 지원하지 않습니다. 업그레이드 전 snapshot을 별도로 보관하고 호환되는 클러스터에 복원하는 절차를 점검합니다."
related:
  - change/10-data-migration
  - change/11-upgrade-95-96
  - operations/08-recoverability
sidebar:
  label: 08. 메이저 업그레이드
  order: 8
tags: [changes, incidents, storage]
measuredVersions: ["8.19.10", "9.5.5", "9.6.0"]
lastReviewed: '2026-12-27'
---

업그레이드 전 스냅샷을 확보했습니다. 전환 뒤 두 시간 동안 받은 주문까지 이전 버전 환경에서 복구하려면 무엇이 더 필요할까요? 별도 클러스터를 준비하는 시간과 그 사이의 쓰기를 되살릴 경로가 복구 계획에 들어가야 합니다.

:::note[기준]
- 자체 관리형 Elasticsearch 8.19.x에서 9.5.x 또는 9.6.0으로 올릴 때의 복구 계획입니다. 2026년 12월 21일에 지원 경로와 snapshot 복원 조건을, 12월 26일에 알려진 문제를 다시 확인했습니다.
- [2026년 11월 30일 기록](https://github.com/Munsik/engineering-notes/blob/main/labs/change/README.md)에 따르면 Elastic Cloud Hosted 9.5.5에서는 [점검 예시](https://github.com/Munsik/engineering-notes/blob/main/labs/change/upgrade-precheck.console)의 백업 범위를 실습용 data stream과 기능 상태로 좁혔습니다. 공용 Kibana를 덮어쓸 수 있어 복원은 생략했습니다. 개별 응답은 남아 있지 않습니다.
- [분석기 점검](#9x에서-알려진-문제)과 별개로 로컬에서 8.19.10의 스냅샷을 같은 버전으로 복원한 뒤 9.6.0으로 올리는 과정을 두 번 시험했습니다. 전환 뒤 들어온 주문을 이전 버전에서 복구하는 과정은 시험하지 않았습니다.
:::

[핵심 판단](#key-takeaway)

## 되돌릴 수 없는 이유

복구 계획을 세울 때는 버전과 복원 범위를 먼저 확인하세요([Upgrade Elasticsearch](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/elasticsearch), [Prepare to upgrade](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade)).

- Elasticsearch는 이전 버전으로 downgrade를 지원하지 않습니다.
- 노드 하나라도 목표 버전으로 올라가면 클러스터가 되돌릴 수 없는 변경을 할 수 있으므로, 시작한 업그레이드는 마지막 노드까지 끝내야 합니다.
- 중간에 멈춰야 하면 기존 클러스터를 이전 버전으로 돌릴 수 없고, 이전 버전의 빈 클러스터를 새로 만들어 업그레이드 전 snapshot에서 복원해야 합니다.
- snapshot은 더 오래된 버전의 Elasticsearch에 복원할 수 없습니다([Snapshot compatibility](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore#snapshot-restore-version-compatibility)). 9.x에서 만든 snapshot은 8.x 클러스터에 복원되지 않습니다.
- Kibana는 업그레이드 때 saved object를 새 형식으로 바꿉니다. 이전 버전 Kibana로 돌아가려면 업그레이드 전 snapshot의 `kibana` feature state가 필요합니다([Upgrade Kibana](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/kibana)).

## 롤백 대안 비교

변경 승인 전에 이전 환경으로 돌아가는 방법과 그동안 들어온 주문을 복구하는 방법을 함께 정하세요.

| 방법 | 절차 | 업그레이드 뒤 쌓인 데이터 | 비용 |
| --- | --- | --- | --- |
| 업그레이드 전 snapshot 복원 | 이전 버전의 빈 클러스터에 복원 | snapshot에 없는 변경은 따로 복구 | 임시 클러스터와 복원 시간 |
| 소스 재처리 | 복원 후 미리 기록한 파티션별 위치부터 재생 | 원본과 재시도·수정·취소 처리 절차가 필요함 | 재생과 주문별 대조 시간 |
| 병행 클러스터(blue/green) | 수집 계층에서 양쪽에 쓰고 전환 전에 대조 | 한쪽 쓰기만 실패할 수 있으므로 양쪽의 처리 내역 확인 | 두 환경의 운영 비용과 누락 복구 |
| Logstash로 이전 클러스터에 복사 | 9.x에서 읽어 8.19에 쓸 수 있는지 미리 시험 | 현재 문서만 읽으면 삭제된 주문은 확인할 수 없음 | 복사 시간과 별도 변경 이력 검증 |
| CCR로 이전 버전 follower 유지 | 불가 | | follower는 패치까지 비교해 leader와 같거나 더 새 버전이어야 함([CCR version compatibility](https://www.elastic.co/docs/deploy-manage/tools/cross-cluster-replication)) |
| VM이나 디스크 snapshot으로 되돌리기 | 지원하지 않음 | | 공식 문서는 snapshot만이 신뢰할 수 있고 지원되는 백업 방법이며, 파일 시스템 수준의 복사본에서 복원하는 방법은 지원하지 않는다고 명시함. 노드를 멈추고 복사하거나 원자적인 파일 시스템 snapshot을 써도 마찬가지 |

[수집 구성 요소의 호환 범위](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade)에 따르면 Logstash 8.19.x는 Elasticsearch 9.x와 호환됩니다. 9.x에서 변경분을 빠짐없이 읽어 8.19에 복원할 수 있는지는 따로 확인해야 합니다. 두 플러그인 버전을 고정하고 이전 mapping이 변경된 필드를 받을 수 있는지, 수정·취소·삭제가 원장과 일치하는지 확인하세요.

[snapshot에 담기는 시점](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)은 shard마다 다를 수 있습니다. 예를 들어 주문을 담는 shard의 복사가 끝난 뒤, 전체 snapshot이 완료되기 전에 주문 한 건이 들어왔습니다. 완료 시점의 offset부터 재생하면 이 주문이 빠질 수 있습니다.

Kafka를 쓴다면 snapshot을 시작하기 전에 [파티션별 재생 위치와 보관 기한](../../ingest/03-no-gap-ingest/)을 기록하세요. 그 위치보다 앞선 변경이 모두 반영됐는지 확인하고, 복원 후 겹치는 구간은 주문 ID와 변경 순번으로 대조하세요. 복원한 주문보다 오래된 변경을 뒤늦게 재생해 취소된 주문이 되살아나는지도 확인하세요. 재생도 병행 수집도 검증할 수 없다면, 쓰기를 멈추고 대기 중인 변경을 모두 반영한 뒤 snapshot을 만드는 계획이 필요합니다. 복구가 필요한 기간에 재생할 수 없는 쓰기를 다시 받아야 한다면 전환을 보류하세요.

### 복구 클러스터에서 쓸 수 있는 기능

[자체 관리형 구독표 3쪽](https://www.elastic.co/pdf/subscriptions-2026-12-07.pdf)에서 일반 스냅샷 생성·복원 API와 SLM은 Basic부터 사용할 수 있습니다. [현재 구독표](https://www.elastic.co/subscriptions)에서 CCR은 Platinum과 Enterprise에서 제공하지만 9.x의 주문을 8.19로 복제할 수는 없습니다. 이전 버전으로 돌아갈 때 쓸 주문 원본과 재생 위치를 따로 확보하세요.

원격 검색도 [연결 방식별 구독 조건](https://www.elastic.co/subscriptions)을 확인하세요. 자체 관리형에서 기존 인증서 방식의 `_search`는 Basic부터, API 키를 쓰는 고급 보안 방식과 클러스터 간 ES|QL은 Enterprise에서 지원합니다. Platinum은 기존 고객의 갱신과 확장에 한합니다. 클러스터 간 작업에 참여하는 모든 클러스터의 구독 등급이 같아야 합니다.

[자체 관리형 라이선스](https://www.elastic.co/docs/deploy-manage/license)는 클러스터별로 적용됩니다. 리허설에서 클러스터 전역 상태까지 [전체 복원](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/restore-snapshot)하면 스냅샷을 만들 당시의 라이선스도 복원됩니다. 복원 뒤 `monitor` 클러스터 권한이 있는 계정으로 [`GET /_license`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-license-get)를 호출해 복구 클러스터의 등급과 상태를 확인하고 만료일이 있으면 복구 기한과 대조하세요. 이미 만료됐다면 유효한 라이선스를 설치하세요. 필요한 기능을 쓸 수 없다면 대체 절차를 시험할 때까지 전환을 보류하세요. Hosted의 구독은 소속 조직에서 확인합니다.

## 업그레이드 전용 snapshot

변경 담당자는 스냅샷 이름과 완료 상태, 필요한 기능 상태, 보관 만료 시각을 변경 계획과 대조하세요. 복구 기한보다 먼저 스냅샷이 만료되면 장애가 났을 때 쓸 복사본이 없을 수 있습니다.

[SLM 보관 규칙](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/create-snapshots)과 별도로 수동 snapshot을 만드는 예시입니다. 아래 세 기능만 지정했으므로 필요한 다른 기능이 있으면 목록에 추가하세요. 예시 이름의 버전 조합은 업그레이드 경로를 보증하지 않습니다.

```console
# SLM policy에 속하지 않는 수동 snapshot. SLM retention이 지우지 않음
PUT _snapshot/prod-repo/pre-upgrade-8.19.20-to-9.5.7?wait_for_completion=false
{
  "indices": "*",
  "include_global_state": true,
  "feature_states": ["kibana", "security", "fleet"],
  "metadata": { "reason": "pre-upgrade", "change": "CHG-2026-1130" }
}

# 성공 확인
GET _snapshot/prod-repo/pre-upgrade-8.19.20-to-9.5.7?filter_path=snapshots.state,snapshots.indices,snapshots.data_streams,snapshots.feature_states,snapshots.shards,snapshots.failures
```

[`wait_for_completion=false`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-create)일 때 첫 응답의 `accepted: true`는 요청을 접수했다는 뜻입니다. [스냅샷 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-get)에서 `SUCCESS`를 확인하고 필요한 index, data stream과 기능 상태가 모두 있는지 대조하세요. `PARTIAL`이거나 필수 항목이 빠졌다면 업그레이드를 보류하세요. 복구 기한까지 정리 스크립트의 삭제 대상에서도 제외하세요.

리허설에서 운영 클러스터가 스냅샷 저장소에 계속 쓸 수 있다면 복구 클러스터에는 그 저장소를 [읽기 전용으로 등록](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/restore-snapshot)하세요. 두 클러스터가 동시에 쓰면 저장소가 손상될 수 있습니다. 등록 후 복구 클러스터에서 업그레이드 전 스냅샷이 보이는지 확인하세요.

**스냅샷 여덟 개가 모두 성공했는데 네 개에는 필수 데이터가 빠져 있었습니다.**

[12월 27일 격리 시험](https://github.com/Munsik/engineering-notes/tree/ed10811f664e73fa8008bfc004dc72a549298267/labs/change/restore-gate/confirm151)에서는 자체 관리형 Elasticsearch 9.5.5와 9.6.0을 각각 두 번씩 시험했습니다. 매번 Basic 라이선스를 쓰는 새 단일 노드를 준비했습니다. 복구에 필요한 항목은 합성 주문 index와 접수 기록 data stream입니다. 쓰기를 멈춘 채 주문만 선택한 스냅샷과 둘 다 선택한 스냅샷을 하나씩 만들었습니다. 전역 상태와 기능 상태는 제외했습니다.

예상대로 두 스냅샷 모두 매번 `SUCCESS`였습니다. 주문만 지정하면 shard 하나, 스트림까지 지정하면 shard 두 개가 백업됐습니다. 첫 번째 복사본으로는 접수 기록을 복구할 수 없습니다.

두 항목이 담긴 복사본에서 주문 index만 이름을 바꿔 같은 노드에 복원했습니다. 마감 원장에는 A의 취소와 B의 결제가 남아 있어 결제 주문을 조회하면 B만 나와야 합니다. 네 회차의 결과는 같았습니다.

| 복원본에 반영한 변경 | 전체 주문 | 결제 상태인 주문 |
| --- | --- | --- |
| 복원 직후 | A | A |
| B의 결제만 추가 | A, B | A, B |
| A의 취소도 반영 | A, B | B |

B를 추가하면 건수는 맞지만 A가 여전히 결제 상태입니다. A에 업무 순번 2의 취소를 반영한 뒤에야 상태와 조회 결과가 원장과 일치했습니다. 이 시험에서는 data stream을 복원하거나 버전을 바꾸지 않았습니다.

## 준비 절차

### 업그레이드 경로

- 8.x에서 9.1 이상으로 올리려면 8.19.x를 거쳐야 합니다. 8.18.x에서 9.0.x로 가는 경로는 예외입니다. [지원 경로](https://www.elastic.co/docs/deploy-manage/upgrade)를 확인해 현재 버전보다 먼저 출시된 대상은 제외하세요. [업그레이드 준비 지침](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade)은 최신 8.19 패치에서 준비할 것을 권장합니다.
- 8.x에서 Enterprise Search를 사용한다면 App Search, Workplace Search, Elastic Web Crawler로 처리하던 업무를 먼저 이전하세요. 9.0부터 Enterprise Search를 사용할 수 없으므로 업그레이드 전에 제거해야 합니다.
- release candidate 빌드에서 올리는 것은 지원하지 않습니다.

### Upgrade Assistant와 deprecation

최신 8.19 패치에서 [Upgrade Assistant](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade/upgrade-assistant)를 열어 critical 항목을 모두 해결하세요. 자체 관리형에서는 [Basic부터 제공](https://www.elastic.co/pdf/subscriptions-2026-12-07.pdf)하며, 화면을 열려면 클러스터의 `manage` 권한이 필요합니다. Elasticsearch의 deprecation 정보와 로그, Kibana의 deprecation 정보를 로컬에서 수집하므로 폐쇄망에서도 쓸 수 있습니다.

9.0에서는 자체 관리형, ECE, ECK, Hosted 모두 이 화면을 제공합니다. 9.1부터 Hosted에서는 제공하지 않고 자체 관리형, ECE, ECK에서는 기본으로 꺼져 있습니다. 자체 관리형, ECE, ECK에서 이 화면을 사용하려면 Kibana 설정에서 `xpack.upgrade_assistant.ui.enabled`를 `true`로 바꾸고 Kibana를 다시 시작하세요.

- [7.x 이하에서 만든 index](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade)를 찾아 용도별로 분류하세요. 쓰기가 필요하면 reindex하고, 과거 조회만 필요하면 읽기 전용 전환 가능 여부를 확인하세요. 삭제는 보관 의무와 복원 가능성을 확인한 뒤에만 검토합니다. transform 대상 index에는 별도 절차가 있습니다.
- [과거 snapshot의 archive 조회](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/reading-indices-from-older-elasticsearch-versions)에는 자체 관리형 [구독표 3쪽](https://www.elastic.co/pdf/subscriptions-2026-12-07.pdf)의 Enterprise가 필요합니다. 검색은 되더라도 `GET /orders/_doc/42`처럼 ID로 문서 한 건을 읽거나 취소 상태를 쓸 수 없습니다. 복구 후 이 작업이 필요하면 업그레이드 전에 reindex하고 같은 요청으로 검증하세요. reindex로 이름이 바뀌면 기존 이름을 참조하는 알림, transform과 코드를 점검하세요.
- deprecation log에서 애플리케이션이 9.x에서 지원되지 않거나 다르게 동작하는 기능을 쓰는지 봅니다. 목표 버전까지의 모든 9.x release의 breaking changes를 확인합니다.
- 8.19의 Upgrade Assistant에서 이전이 필요한 시스템 index를 확인하고 옮기세요. 화면이 멈춘 듯해도 상태를 확인하려고 POST를 보내지 마세요. [`GET /_migration/system_features`](https://www.elastic.co/docs/api/elasticsearch/v8/operation/operation-migration-get-feature-upgrade-status)는 기능별 진행 상태를 조회합니다. [`POST /_migration/system_features`](https://www.elastic.co/docs/api/elasticsearch/v8/operation/operation-migration-post-feature-upgrade)는 이전을 시작하며, 그동안 일부 기능이 일시적으로 중단될 수 있습니다.
- data stream의 오래된 백킹 index를 옮길 때 8.19에서 기술 미리 보기로 제공하는 [`POST /_migration/reindex`](https://www.elastic.co/docs/api/elasticsearch/v8/operation/operation-indices-migrate-reindex)는 `upgrade` 모드만 지원합니다. 작업이 백그라운드에서 진행되므로 응답을 받은 뒤에도 완료 여부를 확인하세요. mapping을 바꿔야 한다면 [04의 절차](../04-data-definitions/#type을-바꿔야-할-때)를 따르세요.
- 이전 업그레이드에서 남은 archived setting이 있으면 지웁니다([Archived settings](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/archived-settings)).

변경 요청서에 Elasticsearch 경고와 [Kibana 8.19의 준비 상태(기술 미리 보기)](https://www.elastic.co/docs/api/kibana/v8/operation/operation-get-upgrade-status)를 함께 남기려면 Kibana Dev Tools에서 두 응답을 저장하세요.

```console
# Elasticsearch 쪽 deprecation. 항목마다 level이 critical이면 업그레이드 전에 해결
GET _migration/deprecations

# HTTP 200이어도 readyForUpgrade가 false이면 남은 문제를 Upgrade Assistant에서 확인
GET kbn:/api/upgrade_assistant/status
```

[8.19의 `GET _migration/deprecations`](https://www.elastic.co/docs/api/elasticsearch/v8/operation/operation-migration-deprecations)에서 `cluster_settings`, `node_settings`, `index_settings`, `data_streams`, `templates`, `ilm_policies`, `ml_settings`의 경고를 검토하세요. 9.x에서 경고가 없었다는 기록으로 8.19의 준비 상태를 판단할 수 없습니다. 실제로 올릴 8.19 환경에서 두 응답을 확인하세요.

### client

8.x Elasticsearch client는 기본으로 REST API compatibility를 써서 9.x와 통신합니다. 업그레이드 기간에 쓰는 임시 호환 방식이고 같은 동작을 보장하지 않으므로, 업그레이드 뒤 client도 9.x로 올립니다.

### 함께 확인할 것

8.x에서 Enterprise Search를 쓴다면 대체 경로에서 업무 조회를 검증할 때까지 전환을 보류하세요. [Elastic Stack 9.0.0부터 Enterprise Search를 제공하지 않습니다](https://www.elastic.co/docs/deploy-manage/upgrade).

| 항목 | 기준 |
| --- | --- |
| plugin | 목표 버전용 plugin이 있는지([07](../07-cluster-config/#plugin)) |
| Kibana 메모리 | [메모리 지침](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-configure-memory)은 Platinum·Enterprise에서 인스턴스당 2GB 이상을 권장. ECH·ECE에서는 Node.js heap 옵션을 덮어쓰지 않고 배포에서 용량을 조정 |
| monitoring 클러스터 | 운영 클러스터보다 먼저 올림. 감시 대상과 같거나 새 버전이어야 함 |
| remote cluster | cross-cluster search: 9.x는 이전 마이너, 같은 버전, 같은 메이저의 더 새 마이너만 검색 가능. 8.19는 모든 9.x 원격을 검색할 수 있지만 9.x는 8.19 원격을 검색하지 못하므로, 원격 클러스터를 먼저 올리고 검색하는 쪽 클러스터를 나중에 올림([CCS supported configurations](https://www.elastic.co/docs/explore-analyze/cross-cluster-search#ccs-supported-configurations)). CCR: follower가 같거나 새 버전 |
| ML job | 업그레이드 중 부하를 줄이려면 닫았다가 끝나고 엶(선택) |
| managed 자산 | 수정된 managed template, pipeline, ILM이 없는지, 9.3의 policy 이름 변경 대상인지([03](../03-managed-assets/#업그레이드-전-점검-항목)), 9.6 이상으로 간다면 metrics data stream의 lifecycle 전환 대상인지([03](../03-managed-assets/#업그레이드로-정의가-바뀌는-경우)) |
| integration | 자동 업그레이드되는 integration과 index mode 변경 여부 |
| Kibana 디스크 | `.kibana`, `.kibana_task_manager` 크기의 두 배 이상 여유 |

[Kibana 운영 지침](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-in-production-environments)에 따라 자체 관리 환경에서는 Kibana의 서로 다른 버전을 동시에 실행하지 마세요. [자체 관리형 구독표 25·38쪽](https://www.elastic.co/pdf/subscriptions-2026-12-07.pdf)에서 PDF·PNG 보고서는 기존 Gold 계약과 Platinum, Enterprise에 포함됩니다. 업무에 필요하면 업그레이드 후 dashboard를 열고 실제 보고서까지 생성해 보세요. [PDF·PNG 보고서](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-reporting-production-considerations)는 서버에서 Chromium을 실행하므로 운영체제 의존성과 샌드박스도 확인해야 합니다.

### 9.x에서 알려진 문제

목표 패치의 [알려진 문제](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues)를 복구 리허설에 반영하세요.

- **9.6.0의 snapshot 저장소.** Amazon S3와 완전히 호환되지 않는 외부 저장소를 `s3` 유형으로 쓰면 업그레이드 후 snapshot 생성이나 저장소 분석이 실패할 수 있습니다. 해당 환경에서는 대상 버전에서 새 snapshot 생성과 시험 복원까지 확인하세요.
- **Azure 저장소에서 성공으로 표시된 스냅샷.** 9.5.5~9.5.8의 `azure` 저장소에서는 드물게 데이터가 잘못 저장돼 복원할 때 실패할 수 있습니다. 9.5.9에서 수정됐지만 기존 복사본까지 고쳐지지는 않습니다. 저장소 무결성을 점검하고 필요한 스냅샷을 따로 복원해 보세요.
- **`simple_pattern` tokenizer.** 공식 문서는 9.6.0에서 `ab|ac`와 두 날짜 형식을 조합한 식이 실패할 수 있다고 경고합니다. [12월 14일 Hosted 9.6.0 점검](https://github.com/Munsik/engineering-notes/blob/main/labs/change/simple-pattern-96.console)에는 한 회차의 주석만 남았습니다. 두 식 모두 분석에 성공했다고 적혀 있지만 새 index를 만들고 열린 상태까지 확인한 기록은 문자식에만 있습니다. 공식 문서는 이 문제의 수정 버전으로 9.5.7, 9.6.1, 9.7.0을 안내합니다.

  [앞선 로컬 9.6.0 시험](https://github.com/Munsik/engineering-notes/tree/a0e8a8ed20427cb310ad9aeb232ea1996137bbb5/labs/editorial-103/receipt-and-analysis)에서는 두 회차 모두 같은 입력과 정규식을 쓰면 단독 분석과 새 index에서 같은 토큰이 나왔습니다.

  [12월 27일의 네 노드](https://github.com/Munsik/engineering-notes/tree/ed10811f664e73fa8008bfc004dc72a549298267/labs/change/restore-gate/confirm151/raw)에서는 `[a-z]+`가 모두 정상 작동했습니다. `POST _analyze`로 단독 분석을 요청하자 9.5.5 두 노드는 문자식과 날짜식 모두 HTTP 400과 `please determinize the incoming automaton first`를 반환했습니다. 9.6.0 두 노드는 두 식 모두 HTTP 200을 반환했습니다. `abac xx ab`에서는 `ab`, `ac`, `ab`가 나왔고 날짜는 `12/14/2026`, `2026-12-14` 순으로 나왔습니다.

  이번에 두 패턴을 시험할 분석기 index는 9.6.0에서만 만들었습니다. 두 노드 모두 문자식과 날짜식을 설정한 index가 각각 green이었습니다. 짧은 입력 `abac`에는 `ab`와 `ac`가, 같은 날짜 입력에는 앞과 같은 두 토큰이 나왔습니다.

  공개 소스에서도 차이가 보입니다. [9.5.5 태그](https://raw.githubusercontent.com/elastic/elasticsearch/v9.5.5/modules/analysis-common/src/main/java/org/elasticsearch/analysis/common/SimplePatternTokenizerFactory.java)는 패턴 문자열을 그대로 전달합니다. [9.6.0 태그](https://raw.githubusercontent.com/elastic/elasticsearch/v9.6.0/modules/analysis-common/src/main/java/org/elasticsearch/analysis/common/SimplePatternTokenizerFactory.java)는 정규식을 결정적 유한 자동자로 변환해 전달합니다. 이 차이만으로 실제 배포의 호환성을 확정할 수 없습니다. 대상 빌드에서 기존 index의 shard가 열리고 예상한 토큰이 나오는지 확인하기 전까지 전환을 보류하세요.
- **`term` filter와 무거운 절의 조합**: bool query의 `term` filter 값이 segment에 없지만 있는 값들 사이에 정렬되는 경우, 9.x는 그 segment의 다른 필수 절을 건너뛰지 못합니다. 앞에 wildcard가 붙은 `wildcard`나 `query_string`처럼 비용이 큰 절이 함께 있으면 8.19보다 크게 느려질 수 있습니다. 값 하나짜리 `terms` query로 바꾸면 8.19처럼 건너뜁니다. 이것도 Lucene 10 업그레이드로 생긴 결함입니다. 리허설에서 대표 query의 지연을 비교할 때 이 구조의 query를 꼭 넣습니다.
- **cluster state 암호화 password**: 9.5.0부터 올라 있고 9.5.9와 9.6.1에서 수정됐습니다. 암호화 key가 만들어진 뒤에는 password(`cluster.state.encryption.active_password_id`와 짝이 맞는 `cluster.state.encryption.password.<id>`)가 없는 노드가 cluster state를 디스크에 쓰지 못합니다. 모든 노드의 keystore에 password를 넣기 전에 `POST _nodes/reload_secure_settings`를 실행하면 생길 수 있습니다. 오류 메시지에 `cannot wrap PEK for disk`가 나옵니다.

### 리허설

검증 환경에서 같은 경로로 업그레이드를 끝까지 해 봅니다. 단계별 소요 시간, 나온 경고, 해결 방법을 기록합니다. 이 기록이 운영 변경 계획서의 실행 단계와 예상 시간이 됩니다. 롤백 대안도 리허설에서 한 번 실행해 봐야 실제로 쓸 수 있습니다.

## 구성 요소 순서

이 순서는 자체 관리형 환경에서 노드를 직접 교체할 때 적용합니다. [Elastic Cloud Serverless](https://www.elastic.co/docs/deploy-manage/upgrade)에서는 Elastic이 프로젝트 구성 요소를 업데이트합니다. 외부에서 직접 관리하는 수집기와 클라이언트는 담당자가 따로 업데이트하세요.

```mermaid
flowchart TB
  M["monitoring 클러스터<br/>remote 클러스터"] --> E["Elasticsearch<br/>frozen, cold, warm, hot, 그 밖의 data,<br/>data도 master도 아닌 노드, master 후보 순"]
  E --> K["Kibana<br/>모든 인스턴스를 내린 뒤 함께 올림"]
  K --> F["Fleet Server로 쓰는 Agent와<br/>APM(사용 시)"]
  F --> G["Agent, Beats, Logstash"]
  G --> C["애플리케이션 client"]
```

Elasticsearch 노드는 역할별로 한 대씩 올립니다. 역할이 여러 개인 노드는 아래 순서에서 처음 해당하는 그룹에 넣습니다. data 노드를 tier 순서로 먼저(frozen, cold, warm, hot, 그 밖의 data), 그다음 data도 master도 아닌 노드(ml, ingest, coordinating, transform, remote_cluster_client), 마지막에 master 후보입니다. 새 버전 노드는 이전 버전 master가 있는 클러스터에 들어갈 수 있지만, 이전 버전 노드는 새 버전 master가 있는 클러스터에 들어가지 못할 수 있기 때문입니다. 순서를 어기면 여러 오류가 업그레이드가 끝날 때까지 이어질 수 있습니다. 같은 data tier 안에서도 더 많은 노드를 올리기 전까지 `cannot allocate replica shard to a node with version [x] since this is older than the primary version [y]` 같은 shard 할당 오류가 보일 수 있습니다([Nodes upgrade order](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/elasticsearch#upgrade-order)).

Kibana는 Elasticsearch 다음에 같은 버전으로 올립니다. rolling upgrade를 지원하지 않으므로 이전 버전 인스턴스를 모두 내린 뒤 새 버전을 띄웁니다([Upgrade Kibana](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/kibana)).

수집 구성 요소는 Agent, Beats, Logstash, custom client 순서로 올리고, Fleet이 관리하는 Agent라면 Fleet Server로 쓰는 Agent를 먼저 올립니다([Upgrade ingest components](https://www.elastic.co/docs/deploy-manage/upgrade/ingest-components)). 8.19의 Agent, Beats, Logstash는 모든 9.x Elasticsearch와 호환되므로 수집 계층은 Elasticsearch 업그레이드 뒤에 여유를 두고 올려도 됩니다.

## 업그레이드 당일

1. 작업 전에 [알림 억제 범위](../02-change-process/#알림-억제)를 정합니다. [유지보수 시간대](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows)를 만들려면 Kibana의 Maintenance Windows 관리 권한(`All`)이 필요합니다. [자체 관리형 구독표](https://www.elastic.co/pdf/subscriptions-2026-12-07.pdf)는 이 기능을 Platinum과 Enterprise에만 표시합니다. Basic과 Gold에는 표시하지 않습니다. 사용할 수 없다면 당직자에게 예상 경보와 즉시 대응할 장애를 구분해 전달하세요.
2. 사전 점검(GREEN, 진행 중 recovery 없음, 디스크 여유)을 확인합니다.
3. 큐를 쓴다면 파티션별 재생 위치를 기록하고 앞선 변경이 모두 반영됐는지 확인합니다. 재생할 수 없는 쓰기는 계획에 따라 중지합니다.
4. 전용 snapshot의 성공과 포함 범위를 확인하고, 복구에 필요한 변경 기록이 만료되지 않도록 보관합니다.
5. 노드마다 [rolling restart](../07-cluster-config/#rolling-restart) 절차로 올립니다. 노드가 돌아올 때마다 `GET _cat/nodes?v&h=name,version,node.role`로 버전을 확인하고 GREEN을 기다립니다.
6. 모든 노드가 올라가면 Kibana를 올리고, Kibana 로그에서 saved object migration 완료를 확인합니다.
7. [사후 점검](../02-change-process/#사후-점검)을 합니다.

혼합 버전 상태는 업그레이드 동안에만 유효합니다. 이전 버전과 새 버전이 섞인 채로 며칠씩 두면 안 됩니다. 새 버전 노드의 shard는 이전 버전 노드로 복제되지 않기 때문입니다.

## Kibana 롤백

Kibana 업그레이드가 migration 실패로 끝나고 원인을 해결할 수 없을 때의 공식 절차입니다([Roll back Kibana](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/kibana-roll-back)).

1. 롤백할 버전의 Kibana가 현재 Elasticsearch와 호환되는지 확인합니다. 호환되지 않으면 Elasticsearch도 되돌려야 하고, 이는 snapshot에서 새 클러스터로 복원하는 일입니다.
2. migration을 실행 중인 인스턴스가 없도록 모든 Kibana를 내립니다.
3. 업그레이드 전 snapshot에서 `kibana` feature state만 복원합니다.
4. 이전 버전 Kibana를 띄웁니다.

```console
POST _snapshot/prod-repo/pre-upgrade-8.19.20-to-9.5.7/_restore
{
  "indices": "-*",
  "feature_states": ["kibana"]
}
```

복원하면 해당 기능의 기존 데이터가 덮어써집니다. Fleet에는 `fleet`, `kibana`, `security` 상태가 모두 필요할 수 있습니다. [`security` 복원](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/restore-snapshot)은 인증용 system index도 덮어씁니다. 복원 전에 배포 형태에 맞는 별도의 관리자 접속 경로를 확인하세요.

8.x snapshot을 9.x 클러스터에 직접 복원하는 것은 업그레이드 경로를 건너뛰는 지름길이 아닙니다. Kibana 시스템 index가 8.18.0보다 오래된 버전으로 마지막에 쓰였다면 9.x Kibana는 migration을 시작하지 않고 오류를 냅니다. 이 경우 8.19 클러스터에 먼저 복원해 Kibana를 띄워 migration을 끝낸 뒤 다시 snapshot을 만들어 옮깁니다([Kibana compatibility](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore#kib-compatibility)).

## 업그레이드 뒤 관찰

- 주간 배치나 월말 집계처럼 드물게 실행하는 작업도 정상적으로 끝나는지 확인하세요.
- 대표 query의 지연, 적재 처리량, merge 시간, heap 사용 패턴을 업그레이드 전 기준선과 비교합니다.
- failure store와 수집기 오류에서 새 mapping 충돌을 봅니다.
- 다음 메이저를 위해 deprecation log를 계속 모읍니다. 지금 고치면 다음 업그레이드가 가벼워집니다.
- 주간·월말 작업을 확인하고 복구 기한도 지날 때까지 스냅샷과 재생 원본을 보관하세요. 이후 보존 정책에 따라 정리하고 결정과 점검 결과를 변경 계획서에 남기세요.

## patch 버전 고르기

목표 마이너 버전의 최신 패치를 검토할 때는 [알려진 문제](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues)에서 요청 종류와 오류 메시지를 함께 확인하세요. 9.5.5에서 일부 외부 `s3` 저장소에 나타난 두 오류는 임시 대응 조건이 다릅니다. `DeleteObjects` 요청에서 `Content-MD5`가 빠지는 경우에는 9.5.6 이상, 업로드 중 `Content-SHA256`이 일치하지 않는 경우에는 9.5 계열에서 9.5.8 이상, 9.6 계열에서 9.6.1 이상이 해당 대응의 전제입니다.

버전만 올려도 호환된다는 뜻은 아닙니다. Amazon S3와 완전히 호환되지 않는 저장소는 공급사에 수정을 요청하고, 대상 환경에서 스냅샷 생성과 시험 복원을 확인하세요. 버전 선택 기준은 [09의 버전 고르기](../09-security-advisory/#어느-버전으로-갈지-고르기)에 정리했습니다.

## ECH, ECE, ECK

| 배포 | 다른 점 |
| --- | --- |
| [ECH](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/upgrade-on-ech) | 콘솔에서 호스팅 구성 요소를 하나의 변경 계획으로 업그레이드합니다. 최근 성공한 스냅샷이 없으면 시작 전에 직접 만드세요. 메이저 업그레이드 전후에 플랫폼이 자동으로 생성을 시도합니다. 여러 가용 영역에 걸쳐 있어도 Kibana는 잠시 중단됩니다 |
| [ECE](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/upgrade-on-ece) | ECE와 Docker 또는 Podman이 목표 Stack 버전을 지원하는지 먼저 확인하세요. 필요하면 플랫폼을 먼저 올리고, 목표 버전의 Stack 팩을 등록한 뒤 배포를 업그레이드하세요 |
| [ECK](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/upgrade-on-eck) | 호환되는 ECK 버전에서 리소스 매니페스트를 쓴다면 Elasticsearch와 Kibana 각각의 `spec.version`을 바꾸세요. 오퍼레이터는 연결된 Elasticsearch 클러스터의 업그레이드를 마친 뒤 Kibana를 올립니다 |

## 복원한 8.19.10을 9.6.0으로 올려 보니

[실험 코드](https://github.com/Munsik/engineering-notes/blob/1bcd54f87ec8da86243e94378eee06c1a1b1e7a8/labs/replay/major.py)는 스냅샷 생성과 복원 모두 `include_global_state: false`로 실행했습니다. 전역 상태와 라이선스 복원은 시험하지 않았습니다.

회차마다 새 볼륨 한 쌍에 문서 12건과 Kibana 기능 상태를 백업했습니다. Data View를 지우고 Kibana를 내린 뒤 index도 삭제했습니다. 8.19.10에서 복원 요청은 각각 0.50초와 0.61초가 걸렸습니다. 두 번 모두 shard 11개를 빠짐없이 복원했고 문서 수는 12건이었습니다. 같은 데이터 볼륨에서 9.6.0으로 올린 뒤 클러스터 UUID가 유지됐고 순번 0~11과 `fixture*` Data View를 확인했습니다.

9.6.0에서 각 컨테이너를 시작한 뒤 Elasticsearch 상태 확인까지 12.22초와 10.83초, Kibana가 사용 가능해질 때까지 16.16초와 12.96초가 걸렸습니다. [예비 실행 설명](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/README.md)에는 index 생성 중 시간 초과가 있었다고 적혀 있습니다. JSON에는 8.19.10 시작 정보만 남아 원인을 확인할 수 없습니다. 이 시도는 완료한 두 회차에서 제외했습니다. 누락이나 지연이 있으면 shard 복구와 저장 객체 이전 로그를 확인하세요. 보안을 끈 단일 노드에서 운영 중단 시간, rolling upgrade나 전환 뒤 이전 버전으로 복귀하는 과정은 측정하지 않았습니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [major1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/major1.json) · [major2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/major2.json) · [major-timeout.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/major-timeout.json)

### 복원 건수는 맞는데 취소한 주문이 보이면

[별도 시험](https://github.com/Munsik/engineering-notes/tree/368e4b1be414ebf05c3e0bf93bbe98cba033243e/labs/editorial-103/routing-and-restore)에서는 자체 관리형 9.6.0 Trial에서 주문 A와 B를 백업한 뒤 A를 삭제하고 C를 추가했습니다. 두 회차 모두 같은 버전에서 복원본을 두 개씩 만들었습니다. 복원 직후에는 각 복원본에서 두 건이 보였습니다. 마감 원장에는 B와 C가 있는데 복원본에는 A와 B가 있었습니다.

C만 추가한 복원본에는 A·B·C가 남았습니다. 빠진 삭제까지 반영하자 처음부터 두 변경을 모두 재생한 복원본과 같은 B·C가 보였습니다. 전환 담당자는 마감 시점의 원장과 대조해 삭제한 주문이 사라지고 새 주문이 조회될 때까지 읽기 전환을 보류하세요. 여기서는 취소를 문서 삭제로 표현했습니다. 취소 상태를 저장하는 시스템이라면 같은 ID의 상태까지 대조해야 합니다.

[같은 버전에서 복원과 재생을 두 번 시험했습니다](https://github.com/Munsik/engineering-notes/tree/bae74f4be812fa78e124ebe0a38acf9731c6423d/labs/editorial-103/recovery-and-arrays). 자체 관리형 Elasticsearch 9.6.0 Trial에서 주문 A의 순번 1을 두 index로 복원했습니다. 각 복사본에 순번 2(결제)와 3(취소)을 [일반 PUT](https://www.elastic.co/docs/api/elasticsearch/operation/operation-index)으로 썼습니다. 순서대로 쓰면 취소가 남았지만, 3 다음에 2가 도착하면 결제로 돌아갔습니다. 문서에 넣은 업무 순번만으로는 오래된 쓰기를 막지 못했습니다. 다른 쓰기를 차단한 시험 복사본에 원장의 최신 변경인 3을 다시 적용하니 취소가 보였습니다. 주문 ID가 같아도 순번과 상태가 원장과 다르면 전환을 보류하세요.

**409가 오면 원장과 일치할까요?** 자체 관리형 9.6.0 Basic의 [빈 index에서 두 번](https://github.com/Munsik/engineering-notes/tree/1b86ece444d19c4e161db9d00eccbaa5e3c7daa2/labs/editorial-103/replay-and-precision) 주문 A에 취소(3), 결제(2), 취소(3), 결제(3)를 차례로 썼습니다. 일반 PUT에서는 마지막 결제가 남았습니다. 매번 업무 순번을 [외부 버전](https://www.elastic.co/docs/api/elasticsearch/operation/operation-index)으로 지정하자 현재 버전보다 크지 않은 뒤의 세 요청이 모두 409로 거절돼 첫 취소가 남았습니다.

순번 3을 결제로 잘못 쓴 뒤 취소 3에 409가 오면 전환을 보류하세요. 두 번 모두 GET으로 읽은 주문 A는 원장과 달리 결제 상태였습니다. 원장의 새 정정 기록인 순번 4를 적용해 취소로 바로잡았습니다. 복구 담당자는 충돌한 주문을 다시 읽어 순번과 상태가 모두 원장과 맞는지 확인하세요.

[리허설 결과로 전환 결정하기](#key-takeaway)

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**스냅샷이 성공해도 이전 버전으로 돌아갈 수 있다는 보장은 없습니다.** 별도 환경에 업그레이드 전 스냅샷을 복원하고 전환 뒤 받은 주문까지 재생한 다음, 주문별 최신 상태와 대표 업무 조회 결과를 확인하세요.

격리 시험에서 주문만 담은 스냅샷 네 개는 모두 성공했지만 필요한 접수 기록이 빠졌습니다. 주문을 복원한 뒤에도 누락된 결제만 추가하자 건수는 맞았지만 취소된 주문이 결제 목록에 남았습니다.

대표 업무 조회가 실패하면 주문 건수가 맞아도 전환을 보류하세요. 변경 담당자는 복구 기한 안에 이전 버전에서 두 가지를 확인해야 합니다. 모든 주문의 최신 상태가 마감 원장과 일치하고 대표 업무 조회도 성공해야 전환할 수 있습니다.

</aside>

| 결정 | 기준 |
| --- | --- |
| 롤백 계획 | downgrade는 없음. 업그레이드 전 snapshot 복원과 소스 재처리 조합이 기본. 큐가 없으면 병행 클러스터나 Logstash 복사를 검토 |
| 업그레이드 snapshot | 복구에 필요한 데이터와 기능을 대조하고 복구 기한까지 보관 |
| 경로 | 9.1 이상은 8.19.x에서 출발. 출시 순서 확인과 Upgrade Assistant의 critical 항목 해소 |
| 리허설 | 검증 환경에서 끝까지. 롤백 대안도 한 번 실행 |
| 순서 | data 노드(tier 순), 그 밖의 노드, master 후보, Kibana(모두 내린 뒤), 수집 구성 요소 |
| 혼합 버전 | 업그레이드하는 동안만 |
| 관찰 | 드물게 실행하는 작업의 결과를 확인하고 업그레이드 전 기준선과 비교 |
| patch 버전 | 목표 마이너의 최신 patch. 나온 직후라면 known issues를 먼저 봄 |

## 참고 문서

- [Plan your upgrade](https://www.elastic.co/docs/deploy-manage/upgrade/plan-upgrade)
- [Prepare to upgrade](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade)
- [Upgrade Elasticsearch](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/elasticsearch)
- [Upgrade Kibana](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/kibana)
- [Roll back Kibana](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/kibana-roll-back)
- [Upgrade ingest components](https://www.elastic.co/docs/deploy-manage/upgrade/ingest-components)
- [Snapshot and restore](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)
- [Elasticsearch known issues](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues)
