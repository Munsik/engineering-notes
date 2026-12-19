---
title: 변경 관리
description: 버전 업그레이드, 클러스터 구성 변경, template과 pipeline 같은 데이터 정의 변경, dashboard와 rule 같은 Kibana 객체 변경을 롤백할 수 있는 것과 없는 것으로 나누고, 안전하게 바꾸는 절차와 코드로 관리하는 방법을 정리합니다.
sidebar:
  label: 개요
  order: 0
---

Elastic 환경은 한 번 구축하면 끝나지 않습니다. 버전이 오르고, integration이 업데이트되고, 누군가는 template을 고치고, 누군가는 운영 Kibana에서 dashboard를 직접 수정합니다.
문제는 이 변경들이 서로 다른 곳에 기록되거나, 아예 기록되지 않는다는 점입니다. 업그레이드 뒤에 직접 고친 pipeline이 초기화되고, 개발과 운영의 dashboard가 조금씩 달라지고, 롤백하려고 보니 이전 상태가 어디에도 없습니다.
변경 대상을 네 계층으로 나누고, 계층마다 source of truth를 어디에 두고 어떻게 적용하고 롤백하는지를 정리했습니다.

:::note[기준]
- Elasticsearch, Kibana 9.5.x 기준입니다(2026년 11월 현재 최신 9.5.7). 공식 문서는 2026년 11월에 다시 확인했습니다. 9.x 안에서 기능마다 GA 버전이 다른 경우는 본문에 따로 적었습니다.
- 9.6.0은 2026년 12월에 나왔습니다. 9.5에서 9.6으로 올릴 때 달라지는 동작은 [11](11-upgrade-95-96/)에서 로컬 9.5.7 노드를 직접 올려 확인했습니다. 이 시리즈에 영향이 있는 9.6 변경은 [03](03-managed-assets/#업그레이드로-정의가-바뀌는-경우), [04](04-data-definitions/#pipeline-크기와-개수-제한), [06](06-dashboards-as-code/), [08](08-major-upgrade/#9x에서-알려진-문제)에 적었습니다. 일부는 2026년 12월 14일 Elastic Cloud Hosted 9.6.0 lab에서 다시 확인했고, 어디까지 확인했는지는 글마다 기준 블록에 적었습니다.
- self-managed를 기준으로 쓰고, Elastic Cloud Hosted(ECH), ECE, ECK와 다른 점은 글마다 적었습니다.
- 근거는 공식 문서, API reference, Elasticsearch와 Kibana 소스 코드입니다. 출처가 없는 판단과 권장은 제 현장 경험에서 나온 것이고, 공식 문서로 확인하지 못한 내용에는 "확인 필요"라고 표시했습니다.
- 명령 모음과 스크립트는 저장소의 [`labs/change/`](https://github.com/Munsik/engineering-notes/tree/main/labs/change)에 있습니다.
:::

## 변경 대상의 네 계층

```mermaid
flowchart LR
  P["플랫폼<br/>버전, JDK, 노드, 인증서, 라이선스"] --> C["클러스터 구성<br/>cluster settings, role, SLM, repository"]
  C --> D["데이터 정의<br/>template, mapping, pipeline, ILM"]
  D --> K["Kibana 객체와 설정<br/>dashboard, rule, space, kibana.yml"]
  M["managed 자산<br/>Elastic이 설치하고 갱신하는 것"] -.-> D
  M -.-> K
```

상위 계층의 변경은 하위 계층에 영향을 줍니다. 버전을 올리면 built-in template이 갱신되고, template이 바뀌면 dashboard가 기대하는 필드가 달라집니다. 그래서 변경 하나를 계획할 때도 하위 계층까지 같이 봅니다.

## 구성

| 단계 | 글 | 다루는 내용 |
| --- | --- | --- |
| 기반 | [01. 변경 대상과 관리 기준](01-change-map/) | 네 계층의 source of truth, 롤백할 수 있는 변경과 없는 변경, 코드 관리 도구, drift 확인, 누가 바꿨는지 추적 |
| 절차 | [02. 변경 절차](02-change-process/) | 변경 분류, 환경 구성, 변경 계획서, 알림 억제, 사후 점검, 롤백 판단, 성능 회귀 확인 |
| 데이터 정의 | [03. managed 자산](03-managed-assets/) | 업그레이드 때 덮어써지는 template, pipeline, ILM policy, dashboard, prebuilt rule과 `@custom`으로 설정을 바꾸는 방법 |
| 데이터 정의 | [04. 데이터 정의 변경](04-data-definitions/) | template, mapping, pipeline, ILM 변경이 반영되는 시점, 미리 확인하는 API, 영향 분석 |
| Kibana | [05. Kibana 객체와 설정](05-kibana-objects/) | saved objects 이동 규칙, rule과 API key, encryption key, kibana.yml로 고정하는 설정 |
| Kibana | [06. Dashboard CI/CD](06-dashboards-as-code/) | Dashboards API로 dashboard를 Git에 두고 환경마다 배포하는 pipeline |
| 클러스터 | [07. 클러스터 구성 변경](07-cluster-config/) | 노드 교체, rolling restart, 인증서, 라이선스, JDK와 plugin, cluster settings |
| 플랫폼 | [08. 메이저 업그레이드](08-major-upgrade/) | 롤백할 수 없다는 전제의 대안, 준비 절차, 구성 요소 순서, 업그레이드 뒤 관찰 |
| 플랫폼 | [09. 보안 공지 대응](09-security-advisory/) | 공지 읽는 법, 버전 인벤토리, patch 버전 선택, 보고 양식 |
| 플랫폼 | [10. 데이터 이관](10-data-migration/) | reindex from remote, snapshot, Logstash, 재수집 비교와 검증, 전환 순서 |
| 플랫폼 | [11. 9.6 업그레이드](11-upgrade-95-96/) | 9.5에서 9.6으로 올릴 때 바뀌는 TSDS lifecycle, lookup index ILM, pipeline 제한, `dense_vector` 결과와 업그레이드 전 점검 스크립트 |

## 자주 묻는 질문

| 질문 | 먼저 볼 글 |
| --- | --- |
| 업그레이드했더니 직접 고친 ILM, pipeline이 사라졌다 | [03](03-managed-assets/) |
| integration의 shard 수나 보관 기간을 바꾸고 싶다 | [03](03-managed-assets/#수정-위치-정리) |
| template을 고쳤는데 데이터에 반영되지 않는다 | [04](04-data-definitions/#변경-사항별-반영-시점) |
| 필드 type을 바꿔야 한다 | [04](04-data-definitions/#breaking-change와-그렇지-않은-변경) |
| 개발 Kibana의 dashboard를 운영으로 옮기고 싶다 | [05](05-kibana-objects/), [06](06-dashboards-as-code/) |
| 담당자가 퇴사했더니 rule이 멈췄다 | [05](05-kibana-objects/#rule과-api-key) |
| dashboard를 Git으로 관리하고 싶다 | [06](06-dashboards-as-code/) |
| 인증서 만료가 다가온다 | [07](07-cluster-config/#tls-인증서-교체) |
| 업그레이드 롤백 계획이 없으면 승인이 안 난다 | [08](08-major-upgrade/#롤백-대안-비교) |
| 9.6으로 올렸더니 오래된 TSDS index가 지워지지 않는다 | [11](11-upgrade-95-96/#tsds의-lifecycle) |
| 9.6으로 올린 뒤 pipeline 배포가 400으로 실패한다 | [11](11-upgrade-95-96/#pipeline-크기와-개수) |
| 보안 공지가 나왔는데 우리가 해당되는지 모르겠다 | [09](09-security-advisory/) |
| OpenSearch나 오래된 Elasticsearch의 데이터를 옮기고 싶다 | [10](10-data-migration/) |

## 읽는 순서

처음이라면 01과 02로 전체 틀을 잡고, 지금 겪는 문제에 맞는 글로 넘어가면 됩니다. 업그레이드를 앞두고 있다면 03, 08, 09를 이어서 읽기를 권합니다. 9.5에서 9.6으로 올린다면 11을 먼저 봅니다. 업그레이드에서 가장 자주 사고가 나는 곳이 managed 자산이기 때문입니다.
