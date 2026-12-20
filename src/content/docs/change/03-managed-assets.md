---
title: "Elastic integration 업데이트 후에도 유지되는 설정"
description: "integration이 관리하는 template과 pipeline은 업데이트 때 교체될 수 있습니다. 지원하는 @custom 지점에 변경을 분리하고 업데이트 뒤 적용 결과를 확인합니다."
related:
  - change/04-data-definitions
  - ingest/02-where-to-parse
  - change/06-dashboards-as-code
sidebar:
  label: 03. managed 자산
  order: 3
---

로그 수집 패키지를 업데이트했습니다. 마스킹 파이프라인은 그대로 있는데 시험 로그에는 가려야 할 값이 보입니다. 같은 이름의 파이프라인을 다시 만들면 될까요? 새 쓰기 인덱스가 생길 때까지 기다려야 할까요?

:::note[기준과 전제]
2026년 12월 21일에 Elastic Stack 9.6.0 기준으로 검토했습니다. [격리 실습](https://github.com/Munsik/engineering-notes/tree/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary)은 자체 관리형 Elasticsearch Basic에서 정식 지원되는 [컴포넌트 템플릿 API](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-cluster-put-component-template)와 [파이프라인 시뮬레이션](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-ingest-simulate)을 사용했습니다. Fleet과 Kibana는 문서와 이전 화면으로 확인했습니다. 이번 실습에서는 패키지를 교체하거나 유료 기능을 실행하지 않았습니다.
:::

[핵심 판단](#key-takeaway)

<span id="managed-자산은-누가-언제-덮어쓰나"></span>

## Managed 자산 갱신 주체와 시점

Kibana에서 **Managed** 표시를 보면 누가 그 자산을 설치했는지 확인하세요. [Fleet이 설치한 인덱스 템플릿, `@package` 구성 요소와 번들 파이프라인](https://www.elastic.co/docs/reference/fleet/integrations-assets-best-practices)을 직접 수정하면 통합 패키지 업데이트 때 변경 내용이 덮어써집니다. 그 전에도 예고 없이 바뀔 수 있습니다.

![인덱스 템플릿 목록에서 logs와 여러 통합 템플릿에 붙은 Managed 표시](../../../assets/change/index-templates-managed.jpg)

패키지와 통합 정책의 버전을 따로 기록하세요. 예를 들어 Fleet이 기본 설치하는 System 패키지는 자동으로 업데이트됩니다. 정책의 자동 업데이트 여부는 별도로 확인해야 합니다. Elastic APM처럼 자동 패키지 업데이트와 함께 정책도 반드시 바뀌는 [예외](https://www.elastic.co/docs/reference/fleet/upgrade-integration)가 있습니다.

## 수정 위치 정리

| 원하는 변경 | 수정할 곳 | 확인할 대상 |
| --- | --- | --- |
| Nginx 접근 로그만 가공 | [데이터셋 파이프라인](https://www.elastic.co/docs/reference/fleet/data-streams) `logs-nginx.access@custom` | 진입 파이프라인이 같은 이벤트에서 이 단계를 호출하는지 |
| 해당 데이터 스트림의 복제본 수 | 같은 이름의 [컴포넌트 템플릿](https://www.elastic.co/docs/reference/fleet/data-streams) | 새 쓰기 인덱스의 설정 |
| 인덱스 수명 주기 관리(ILM)로 보관 기간 변경 | [내장 정책을 복제](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/tutorial-customize-built-in-policies)하고 필요한 범위의 사용자 템플릿에 `index.lifecycle.name` 지정 | 기존 세대와 새 세대를 각각 관리하는 정책 |

같은 이름이라도 파이프라인은 이벤트를 처리하고 템플릿은 인덱스를 만들 때 쓰입니다. [파이프라인 변경](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-ingest-put-pipeline)은 바로 반영됩니다. [컴포넌트 변경](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-cluster-put-component-template)은 기존 인덱스에 소급되지 않습니다. 마스킹 확인이 목적이면 먼저 진입 파이프라인에 합성 이벤트를 보내세요. 보안을 켠 환경에서 [파이프라인 시뮬레이션](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-ingest-simulate)에는 `read_pipeline`, [템플릿 시뮬레이션](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-indices-simulate-index-template)에는 `manage_index_templates` 클러스터 권한이 필요합니다.

### 호출을 끊으면 어떤 필드가 사라질까

[실행 코드](https://github.com/Munsik/engineering-notes/blob/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary/run.py)는 진입 파이프라인 `demo-entry`에서 [`set`](https://www.elastic.co/docs/reference/enrich-processor/set-processor)으로 `parsed`를 추가합니다. 이 파이프라인이 [다른 파이프라인을 호출](https://www.elastic.co/docs/reference/enrich-processor/pipeline-processor)하면 `logs-demo.access@custom`이 `reviewed`를 추가합니다. 두 번째 단계에서 호출만 빼고 세 번째 단계에서 복구했습니다. 매번 입력은 `{"message":"sample"}` 한 건입니다.

| [시뮬레이션](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-ingest-simulate) 단계 | 사용자 파이프라인 조회 성공 | `parsed` 있음 | `reviewed` 있음 |
| --- | --- | --- | --- |
| 호출 연결 | 2/2 | 2/2 | 2/2 |
| 호출 제거 | 2/2 | 2/2 | 0/2 |
| 호출 복구 | 2/2 | 2/2 | 2/2 |

각 칸은 독립된 두 실행 중 해당 조건을 만족한 횟수입니다. [첫 실행](https://github.com/Munsik/engineering-notes/blob/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary/raw/run1.jsonl)과 [둘째 실행](https://github.com/Munsik/engineering-notes/blob/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary/raw/run2.jsonl)의 단계별 결과는 같았습니다. [검사 코드](https://github.com/Munsik/engineering-notes/blob/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary/check.py)는 요청 순서와 입력, 출력 필드를 대조합니다. 시험용 필드는 호출 여부만 보여 줍니다. 시뮬레이션 응답만 수집했고 저장된 문서는 검사하지 않았습니다. 실제 문서에서 민감한 값이 가려졌는지는 이 결과로 알 수 없습니다.

[실험에서 내릴 판단](#key-takeaway)

## 템플릿을 바꿨는데 값이 다르다면

먼저 실제 스트림 이름으로 [`_simulate_index`](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-indices-simulate-index-template)를 실행하세요. 이름에 맞는 인덱스 템플릿 중 [우선순위가 가장 높은 하나](https://www.elastic.co/docs/manage-data/data-store/templates)가 적용됩니다. 그 안에서는 `composed_of`에 나중에 나오는 구성 요소의 설정이 앞선 값을 덮고 인덱스 템플릿에 직접 지정한 설정이 그보다 우선합니다.

![Nginx 예시의 구성 순서. logs, nginx, logs-nginx.access 범위의 사용자 컴포넌트가 차례로 나온다](../../../assets/change/integration-template-composed-of.jpg)

[패키지 범위](https://www.elastic.co/docs/reference/fleet/data-streams)는 Stack 9.1부터, [네임스페이스별 인덱스 템플릿](https://www.elastic.co/docs/reference/fleet/data-streams-namespace-custom)은 9.5부터 정식 지원됩니다. 통합에 네임스페이스 템플릿을 켜고 `production@custom`을 만들면 해당 네임스페이스에서 패키지 다음, 데이터 스트림 앞에 들어갑니다. 한 데이터셋에만 필요하면 `logs@custom`처럼 넓은 범위를 피하세요. [기본 필드 형식 변경](https://www.elastic.co/docs/reference/fleet/integrations-assets-best-practices)은 대시보드 집계를 깨뜨릴 수 있습니다.

<span id="설정을-되돌린-뒤-남는-매핑"></span>

## 설정을 되돌린 뒤 남는 mapping

[기존 9.6.0 실습](https://github.com/Munsik/engineering-notes/tree/a3a757a845a4ef35a20b71ac80127d0ccc59be05/labs/replay)에서는 기본 `logs` 템플릿으로 시작해 `logs@custom`에 `proof_marker`를 추가하고 [롤오버](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-indices-rollover)했습니다. 이어서 해당 컴포넌트를 지우고 다시 롤오버했습니다. [실행 순서](https://github.com/Munsik/engineering-notes/blob/a3a757a845a4ef35a20b71ac80127d0ccc59be05/labs/replay/controls.py)와 [스트림 A](https://github.com/Munsik/engineering-notes/blob/a3a757a845a4ef35a20b71ac80127d0ccc59be05/labs/replay/results/custom1.json), [스트림 B](https://github.com/Munsik/engineering-notes/blob/a3a757a845a4ef35a20b71ac80127d0ccc59be05/labs/replay/results/custom2.json)의 마지막 기록을 보면 두 스트림 모두 세 인덱스 중 가운데 하나에만 필드 매핑이 남았습니다. 두 결과의 차이는 0개입니다. 전 세대에서 없어야 한다면 이전 인덱스도 확인하세요.

## 업그레이드로 정의가 바뀌는 경우

Stack 9.3부터 Fleet은 예전 `logs`, `metrics`, `synthetics` 정책과 각각의 `{type}@lifecycle` 대체 정책이 모두 원래 상태일 때 해당 참조를 자동으로 옮깁니다. 둘 중 하나라도 고쳤다면 [사용자 정책으로 직접 옮겨야 합니다](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/tutorial-customize-built-in-policies). 화면에 표시된 정책 이름만으로 어떤 기능이 실제로 수명 주기를 관리하는지 판단하지 마세요.

![이전 환경에서 성공적으로 수집한 로그에 적용된 logs-90d 정책 예시](../../../assets/change/data-stream-ilm-after-custom.jpg)

[9.6 업그레이드](https://www.elastic.co/docs/release-notes/elasticsearch/breaking-changes) 뒤에는 [다음 조건](https://www.elastic.co/docs/troubleshoot/elasticsearch/metrics-policy-not-managed-by-ilm)이 모두 맞는 시계열 데이터 스트림의 새 인덱스에 `index.lifecycle.prefer_ilm`이 기본적으로 `false`가 됩니다.

- 템플릿이 기존 `metrics` 정책을 지정합니다. `managed: true`인 버전 1 그대로이며 hot 단계에 50GB 또는 30일 기준의 롤오버만 있습니다.
- 템플릿, 데이터 스트림 설정, 인덱스 생성 요청 어디에도 `index.lifecycle.prefer_ilm`을 지정하지 않았습니다.
- `data_streams.lifecycle.prefer_by_default.metrics_enabled`가 `true`입니다.

기존 인덱스는 ILM에 남지만 새 인덱스는 정책 이름이 남아 있어도 데이터 스트림 수명 주기 관리로 넘어갑니다. 두 기능의 [Explain 결과](https://www.elastic.co/docs/troubleshoot/elasticsearch/metrics-policy-not-managed-by-ilm)를 대조하세요. 해당 스트림에서 앞으로 만들 인덱스에 ILM을 유지하려면 템플릿에 `index.lifecycle.prefer_ilm: true`를 명시하세요. [업그레이드 사례](../11-upgrade-95-96/)에서 다른 조건과 비교할 수 있습니다.

## Kibana의 관리형 자산

### integration dashboard

대시보드에 대한 Kibana **All** 권한이 있으면 **Managed** 배지에서 [Duplicate](https://www.elastic.co/docs/explore-analyze/dashboards/duplicate-dashboards)를 선택해 복사본을 편집할 수 있습니다. 복사본에 필요한 원본 수정 사항은 업데이트 뒤 따로 대조하세요.

![Nginx 대시보드의 Managed 배지와 Duplicate 안내](../../../assets/change/managed-dashboard-badge.jpg)

### prebuilt detection rule

[자체 관리형](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud)의 구독표에서 기본 제공 탐지 규칙 사용과 원본 수정을 구분하세요. [직접 수정](https://www.elastic.co/docs/solutions/security/detect-and-alert/customize-prebuilt-rules)은 Stack Enterprise와 Serverless Security Analytics Complete에서 가능하며 작성자와 라이선스는 수정할 수 없습니다. Stack Basic부터 Platinum까지와 Serverless Essentials에서는 예외나 동작을 설정하거나 규칙을 복제해 수정할 수 있습니다.

![기본 제공 탐지 규칙에서 추가한 태그와 원본 비교](../../../assets/change/prebuilt-rule-modified.jpg)

[규칙 업데이트](https://www.elastic.co/docs/solutions/security/detect-and-alert/update-prebuilt-rules)에서 유형이 바뀌면 업데이트 내용을 편집할 수 없습니다. 수정 사항을 보관하려면 먼저 복제하세요. [복제본](https://www.elastic.co/docs/solutions/security/detect-and-alert/customize-prebuilt-rules)은 이후 원본 업데이트를 받지 않으므로 대조 담당자를 정하세요.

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

**Fleet 패키지**는 검증 환경에서 설치된 통합의 **Settings → Reinstall**로 [Kibana와 Elasticsearch 자산을 다시 설치](https://www.elastic.co/docs/reference/fleet/install-uninstall-integration-assets)할 수 있습니다. 다른 직접 수정도 사라질 수 있으니 영향받는 자산부터 확인하세요.

![Nginx 설정에서 Reinstall과 Uninstall이 별도 작업으로 표시된다](../../../assets/change/fleet-reinstall-assets.jpg)

**Elasticsearch 내장 구성 요소**는 별도로 확인했습니다. 격리 노드의 `logs@settings`에서 [조회](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-cluster-get-component-template)한 `template`, `_meta`, `version`을 저장하고 [새로 고침 간격](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules)만 식별용으로 `37s`로 설정했습니다. [첫 실행](https://github.com/Munsik/engineering-notes/blob/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary/raw/run1.jsonl)과 [둘째 실행](https://github.com/Munsik/engineering-notes/blob/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary/raw/run2.jsonl) 모두 버전 24를 유지한 채 설정이 바뀌었습니다. 저장한 세 값을 [명시적으로 다시 적용](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-cluster-put-component-template)한 직후 두 번 모두 그 세 값이 처음과 일치했습니다.

[Hosted 9.5.5 실행 요약](https://github.com/Munsik/engineering-notes/blob/a3a757a845a4ef35a20b71ac80127d0ccc59be05/labs/change/README.md)만으로는 버전을 생략하면 자동 복구된다는 결론을 뒷받침할 수 없습니다. 새 시험도 내장 정책이나 다른 파이프라인의 자동 복구를 검증하지 않았습니다. 기준 정의가 없거나 차이를 설명할 수 없다면 운영에 덮어쓰지 마세요.

## 업그레이드 전 점검 항목

1. [시험용 Agent](https://www.elastic.co/docs/reference/fleet/upgrade-integration)에서 패키지 버전, 통합 정책과 실제 진입 파이프라인을 기록합니다. 전후에 같은 합성 이벤트를 보냅니다.
2. 사용자 파이프라인만 실행했을 때와 진입점부터 실행했을 때 결과가 다르면 호출 조건과 이후 처리 단계를 비교합니다. 마스킹이 필수라면 저장된 시험 문서에서 노출이 없는지 확인할 때까지 배포를 보류합니다.
3. 인덱스 설정도 바꿨다면 [새 쓰기 인덱스](https://www.elastic.co/docs/reference/fleet/data-streams)와 기존 세대를 따로 대조합니다. [데이터 정의 변경](../04-data-definitions/)에서 반영 시점을 이어서 확인하세요.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**패키지 업데이트 뒤에도 남아야 하는 변환은 지원되는 사용자 정의 지점에 두세요.**

관리 대상 pipeline은 교체될 수 있습니다. 담당자는 업데이트 전후에 같은 이벤트를 넣고 필드가 사라지면 `@custom`이 호출되는 경로부터 확인하세요.

</aside>
