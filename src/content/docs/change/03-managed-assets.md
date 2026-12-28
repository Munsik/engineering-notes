---
title: "Elastic integration 업데이트 후에도 유지되는 설정"
description: "통합 패키지를 업데이트한 뒤에도 변환이 적용되려면 지원되는 사용자 pipeline을 실제로 호출해야 합니다. 이벤트의 처리 경로와 새 index의 설정을 따로 확인하세요."
related:
  - change/04-data-definitions
  - ingest/02-where-to-parse
  - change/06-dashboards-as-code
sidebar:
  label: 03. managed 자산
  order: 3
tags: [changes, automation]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

로그 수집 패키지를 업데이트했습니다. 마스킹 pipeline은 그대로 있는데 시험 로그에는 가려야 할 값이 보입니다. 같은 이름의 pipeline을 다시 만들면 될까요? 새 쓰기 index가 생길 때까지 기다려야 할까요?

:::note[기준]
2026년 12월 28일에 공식 문서와 보관해 둔 Elastic Stack 9.6.0 시험 결과를 대조했습니다. [격리 실습](https://github.com/Munsik/engineering-notes/tree/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary)은 자체 관리형 Elasticsearch Basic에서 정식 지원되는 [컴포넌트 template API](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-cluster-put-component-template)와 [pipeline 시뮬레이션](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-ingest-simulate)을 사용했습니다. Fleet과 Kibana 동작은 문서를 근거로 설명합니다. 패키지를 실제로 교체하거나 유료 기능을 실행하지 않았습니다.
:::

[핵심 판단](#key-takeaway)

<span id="managed-자산은-누가-언제-덮어쓰나"></span>

## Managed 자산 갱신 주체와 시점

Kibana에서 `logs`나 통합 패키지의 template에 **Managed** 표시가 있으면 먼저 누가 설치했는지 확인하세요. [Fleet이 설치한 index template, `@package` 구성 요소와 번들 pipeline](https://www.elastic.co/docs/reference/fleet/integrations-assets-best-practices)을 직접 고치면 패키지 업데이트 때 수정한 내용이 덮어써집니다. 업데이트 전에도 예고 없이 바뀔 수 있습니다.

패키지와 통합 정책의 버전을 따로 기록하세요. 예를 들어 Fleet이 기본 설치하는 System 패키지는 자동으로 업데이트됩니다. 정책의 자동 업데이트 여부는 별도로 확인해야 합니다. Elastic APM처럼 자동 패키지 업데이트와 함께 정책도 반드시 바뀌는 [예외](https://www.elastic.co/docs/reference/fleet/upgrade-integration)가 있습니다.

## 수정 위치 정리

| 원하는 변경 | 수정할 곳 | 확인할 대상 |
| --- | --- | --- |
| Nginx 접근 로그만 가공 | [데이터셋 pipeline](https://www.elastic.co/docs/reference/fleet/data-streams) `logs-nginx.access@custom` | 진입 pipeline이 같은 이벤트에서 이 단계를 호출하는지 |
| 해당 data stream의 replica 수 | 같은 이름의 [컴포넌트 template](https://www.elastic.co/docs/reference/fleet/data-streams) | 새 쓰기 index의 설정 |
| index 수명 주기 관리(ILM)로 보관 기간 변경 | [내장 정책을 복제](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/tutorial-customize-built-in-policies)하고 필요한 범위의 사용자 template에 `index.lifecycle.name` 지정 | 기존 세대와 새 세대를 각각 관리하는 정책 |

이름이 같아도 pipeline은 이벤트를 처리하고 컴포넌트 template은 index를 만들 때 쓰입니다. [pipeline 변경](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-ingest-put-pipeline)은 다음에 해당 pipeline이 호출될 때 바로 적용됩니다. [컴포넌트 변경](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-cluster-put-component-template)은 기존 index에 소급되지 않습니다. 마스킹을 확인하려면 먼저 검증 환경에서 실제 진입 pipeline에 합성 이벤트를 보내세요. 보안을 켠 환경에서는 [pipeline 시뮬레이션](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-ingest-simulate)에 `read_pipeline`, [template 시뮬레이션](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-indices-simulate-index-template)에 `manage_index_templates` 클러스터 권한이 필요합니다.

### 호출을 끊으면 어떤 필드가 사라질까

[실행 코드](https://github.com/Munsik/engineering-notes/blob/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary/run.py)는 시험용 진입 pipeline `demo-entry`에서 [`set`](https://www.elastic.co/docs/reference/enrich-processor/set-processor)으로 `parsed`를 추가합니다. 이 pipeline이 [사용자 pipeline을 호출](https://www.elastic.co/docs/reference/enrich-processor/pipeline-processor)하면 `logs-demo.access@custom`이 `reviewed`를 추가합니다. 두 번째 단계에서 호출만 빼고 세 번째 단계에서 다시 연결했습니다. 매번 입력은 `{"message":"sample"}` 한 건입니다.

| [시뮬레이션](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-ingest-simulate) 단계 | `parsed` 있음 | `reviewed` 있음 |
| --- | --- | --- |
| 호출 연결 | 2/2 | 2/2 |
| 호출 제거 | 2/2 | 0/2 |
| 호출 복구 | 2/2 | 2/2 |

표는 [1회차](https://github.com/Munsik/engineering-notes/blob/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary/raw/run1.jsonl)와 [2회차](https://github.com/Munsik/engineering-notes/blob/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary/raw/run2.jsonl) 중 각 필드가 나타난 횟수입니다. 매회 새 노드 한 대에서 세 단계를 순서대로 거쳤습니다. 회차마다 아래 내장 설정 시험을 포함해 요청 17건 모두 HTTP 200이었습니다. 사용자 pipeline 조회는 세 단계 모두 2/2로 성공했지만 호출을 뺀 단계에서는 두 번 모두 `reviewed`가 없었습니다. [검사 코드](https://github.com/Munsik/engineering-notes/blob/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary/check.py)는 기록된 요청 순서와 입력, 출력 필드를 대조합니다.

이 시험의 두 표식은 호출 여부에 따른 출력 차이를 보여 줍니다. 실제 패키지 업데이트가 호출을 끊었다고 판단할 근거는 없습니다. 시뮬레이션 결과만으로는 저장된 문서에서 값이 가려졌는지도 알 수 없습니다.

[핵심 판단](#key-takeaway)

<span id="템플릿을-바꿨는데-값이-다르다면"></span>

## template을 바꿨는데 값이 다르다면

먼저 실제 스트림 이름으로 [`_simulate_index`](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-indices-simulate-index-template)를 실행하세요. 이름에 맞는 index template 중 [우선순위가 가장 높은 하나](https://www.elastic.co/docs/manage-data/data-store/templates)가 적용됩니다. 그 안에서는 `composed_of`에 나중에 나오는 구성 요소의 설정이 앞선 값을 덮고 index template에 직접 지정한 설정이 그보다 우선합니다.

Nginx 예시에서는 사용자 구성 요소가 `logs`, `nginx`, `logs-nginx.access` 범위 순으로 나옵니다. 같은 설정을 여러 곳에 넣었다면 그중 마지막 값과 최종 시뮬레이션 결과를 대조하세요.

[패키지 범위](https://www.elastic.co/docs/reference/fleet/data-streams)는 Stack 9.1부터, [네임스페이스별 index template](https://www.elastic.co/docs/reference/fleet/data-streams-namespace-custom)은 9.5부터 정식 지원됩니다. 통합에 네임스페이스 template을 켜고 `production@custom`을 만들면 해당 네임스페이스에서 패키지 다음, data stream 앞에 들어갑니다. 한 데이터셋에만 필요하면 `logs@custom`처럼 넓은 범위를 피하세요. [기본 필드 형식 변경](https://www.elastic.co/docs/reference/fleet/integrations-assets-best-practices)은 dashboard 집계를 깨뜨릴 수 있습니다.

<span id="설정을-되돌린-뒤-남는-매핑"></span>

## 설정을 되돌린 뒤 남는 mapping

별도의 9.6.0 실습에서는 기본 `logs` template의 `logs@custom`에 `proof_marker`를 추가하고 [rollover](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-indices-rollover)했습니다. 해당 컴포넌트를 지우고 다시 rollover하자 두 스트림 모두 가운데 index에만 mapping이 남았습니다. 각 스트림의 마지막 기록에서 mapping이 남은 index의 비율은 **1/3**이었습니다. 모든 세대에서 없어야 한다면 이전 index도 확인하세요. mapping만 조회했으므로 해당 필드에 값이 저장된 문서 수는 알 수 없습니다.

[실험 환경](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [실행 순서](https://github.com/Munsik/engineering-notes/blob/a3a757a845a4ef35a20b71ac80127d0ccc59be05/labs/replay/controls.py) · [custom1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/custom1.json) · [custom2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/custom2.json)

## 업그레이드로 정의가 바뀌는 경우

Stack 9.3부터 Fleet은 예전 `logs`, `metrics`, `synthetics` 정책과 각각의 `{type}@lifecycle` 대체 정책이 모두 원래 상태일 때 해당 참조를 자동으로 옮깁니다. 둘 중 하나라도 고쳤다면 [사용자 정책으로 직접 옮겨야 합니다](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/tutorial-customize-built-in-policies). 예전 로그 스트림에 `logs-90d` 같은 정책 이름이 표시됐더라도 이름만으로 현재 관리 주체나 실제 삭제 시점을 판단하지 마세요.

[9.6 업그레이드](https://www.elastic.co/docs/release-notes/elasticsearch/breaking-changes) 뒤에는 [다음 조건](https://www.elastic.co/docs/troubleshoot/elasticsearch/metrics-policy-not-managed-by-ilm)이 모두 맞는 시계열 data stream의 새 index에 `index.lifecycle.prefer_ilm`이 기본적으로 `false`가 됩니다.

- template이 기존 `metrics` 정책을 지정합니다. `managed: true`인 버전 1 그대로이며 hot 단계에 50GB 또는 30일 기준의 rollover만 있습니다.
- template, data stream 설정, index 생성 요청 어디에도 `index.lifecycle.prefer_ilm`을 지정하지 않았습니다.
- `data_streams.lifecycle.prefer_by_default.metrics_enabled`가 `true`입니다.

기존 index는 ILM에 남지만 새 index는 정책 이름이 남아 있어도 data stream 수명 주기 관리로 넘어갑니다. 두 기능의 [Explain 결과](https://www.elastic.co/docs/troubleshoot/elasticsearch/metrics-policy-not-managed-by-ilm)를 대조하세요. 해당 스트림에서 앞으로 만들 index에 ILM을 유지하려면 template에 `index.lifecycle.prefer_ilm: true`를 명시하세요. [업그레이드 사례](../11-upgrade-95-96/)에서 다른 조건과 비교할 수 있습니다.

## Kibana의 관리형 자산

### integration dashboard

dashboard에 대한 Kibana **All** 권한이 있으면 Nginx 같은 통합 dashboard의 **Managed** 배지에서 [Duplicate](https://www.elastic.co/docs/explore-analyze/dashboards/duplicate-dashboards)를 선택해 복사본을 편집할 수 있습니다. 업데이트 뒤에는 원본의 변경 사항 중 복사본에 반영할 내용을 따로 대조하세요.

### prebuilt detection rule

[자체 관리형](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud)의 구독표에서 기본 제공 탐지 규칙 사용과 원본 수정을 구분하세요. [직접 수정](https://www.elastic.co/docs/solutions/security/detect-and-alert/customize-prebuilt-rules)은 Stack Enterprise와 Serverless Security Analytics Complete에서 가능하며 작성자와 라이선스는 수정할 수 없습니다. Stack Basic부터 Platinum까지와 Serverless Essentials에서는 예외나 동작을 설정하거나 규칙을 복제해 수정할 수 있습니다.

예를 들어 태그를 추가했다면 업데이트 전에 원본과 비교해 변경 내역을 남기세요. [규칙 업데이트](https://www.elastic.co/docs/solutions/security/detect-and-alert/update-prebuilt-rules)에서 규칙 유형이 바뀌면 기존 수정 사항을 덮어씁니다. 수정한 규칙을 보관하려면 먼저 복제하세요. 원본에 남은 예외와 동작도 새 유형에서 의도대로 작동하는지 확인하세요. [복사본](https://www.elastic.co/docs/solutions/security/detect-and-alert/customize-prebuilt-rules)은 이후 원본 업데이트를 받지 않으므로 대조 담당자를 정하세요.

## 이미 관리형 자산을 수정했다면

업그레이드를 멈추고 같은 버전을 새로 설치한 환경에서 기준 정의를 얻어 현재 정의와 비교하세요. 필요한 수정만 사용자 설정으로 옮기고 어느 쪽이 설치한 자산인지에 따라 복구 방법을 고릅니다.

```mermaid
flowchart TD
  A{"설치 주체와 기준 정의를 확인했나?"} -->|Fleet| B["패키지 자산 재설치 검토"]
  A -->|Elasticsearch| C["같은 버전의 내장 정의와 비교"]
  A -->|미확인| D["변경 보류"]
  B --> E["정의와 시험 이벤트 재확인"]
  C --> E
```

**Fleet 패키지**는 검증 환경에서 설치된 통합의 **Settings → Reinstall**로 [Kibana와 Elasticsearch 자산을 다시 설치](https://www.elastic.co/docs/reference/fleet/install-uninstall-integration-assets)할 수 있습니다. Nginx 설정에서 **Uninstall**은 별도의 제거 작업입니다. 재설치로 다른 직접 수정도 사라질 수 있으니 영향받는 자산부터 확인하세요.

**Elasticsearch 내장 구성 요소**는 별도로 확인했습니다. 격리 노드에서 `logs@settings`의 [조회 결과](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-cluster-get-component-template) 중 `template`, `_meta`, `version`을 저장했습니다. 저장한 정의에서 [새로 고침 간격](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules)만 식별용으로 `37s`로 바꿨습니다. [첫 실행](https://github.com/Munsik/engineering-notes/blob/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary/raw/run1.jsonl)과 [둘째 실행](https://github.com/Munsik/engineering-notes/blob/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary/raw/run2.jsonl) 모두 버전 24를 유지한 채 설정이 바뀌었습니다. 저장한 세 값을 [명시적으로 다시 적용](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-cluster-put-component-template)하고 곧바로 조회하자 두 번 모두 세 값이 처음과 일치했습니다.

응답 전체를 비교하면 두 회차 모두 처음에 보였던 `deprecated: false`가 마지막 조회에서는 빠졌고 `modified_date_millis`도 달라졌습니다. 세 값이 일치한다는 사실만으로 응답 전체가 복원됐다고 볼 수 없습니다. 버전만 비교했다면 중간에 설정이 바뀐 사실도 놓쳤을 겁니다.

[Hosted 9.5.5 실행 요약](https://github.com/Munsik/engineering-notes/blob/a3a757a845a4ef35a20b71ac80127d0ccc59be05/labs/change/README.md)만으로는 버전을 생략하면 자동 복구된다고 판단할 수 없습니다. 격리 시험에서는 세 값을 직접 다시 썼습니다. 내장 정책이나 다른 pipeline의 자동 복구도 검증하지 않았습니다. 기준 정의가 없거나 차이를 설명할 수 없다면 운영에 덮어쓰지 마세요.

## 업그레이드 전 점검 항목

1. [시험용 Agent](https://www.elastic.co/docs/reference/fleet/upgrade-integration)에서 패키지 버전, 통합 정책과 실제 진입 pipeline을 기록합니다. 전후에 같은 합성 이벤트를 보냅니다.
2. 가려야 할 자리에 식별하기 쉬운 합성 값을 넣으세요. 사용자 pipeline만 실행했을 때와 진입점부터 실행했을 때 결과가 다르면 호출 조건과 이후 처리 단계를 비교합니다. 마스킹이 필수라면 저장된 시험 문서의 대상 필드와 원문 복사본까지 대조해 값이 노출되지 않는지 확인할 때까지 배포를 보류합니다.
3. index 설정도 바꿨다면 [새 쓰기 index](https://www.elastic.co/docs/reference/fleet/data-streams)와 기존 세대를 따로 대조합니다. [데이터 정의 변경](../04-data-definitions/)에서 반영 시점을 이어서 확인하세요.

진입점에서 호출하지 않았다면 패키지가 지원하는 연결 지점과 적용 범위를 다시 확인하세요. 호출했는데도 합성 값이 남는다면 사용자 pipeline의 출력과 이후 처리 결과를 차례로 대조하세요. 시험용 표식이 보인다는 사실만으로 마스킹 점검을 끝내지 마세요.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**업데이트 뒤 필수 마스킹이 빠지면 배포를 멈추고 진입 pipeline이 `@custom`을 호출하는지부터 확인하세요.**

업데이트 후에도 필요한 변환은 패키지가 지원하는 사용자 정의 지점에 둡니다. 같은 합성 이벤트를 진입점부터 보내 호출 조건과 이후 처리 결과를 대조하세요. pipeline을 조회할 수 있거나 시험 표식이 보여도 원래 값이 남을 수 있습니다. 저장된 시험 문서의 대상 필드와 원문 복사본에서 값이 가려졌을 때만 배포를 재개하세요.

</aside>
