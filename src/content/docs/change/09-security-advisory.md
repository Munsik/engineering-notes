---
title: "Elastic 보안 공지로 영향 범위와 패치 버전 판단하기"
description: "보안 공지의 영향 버전과 적용 조건을 실제 설치한 구성 요소별로 대조합니다. 번들 JDK가 관련되면 실행 중인 JDK도 확인합니다."
related:
  - access/05-security-review
  - change/08-major-upgrade
  - change/11-upgrade-95-96
sidebar:
  label: 09. 보안 공지 대응
  order: 9
tags: [changes, audit]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-21'
---

스캐너가 Elasticsearch 설치 경로에서 보안 공지에 나온 JDK를 찾았습니다. 지금 주문 검색을 처리하는 노드도 그 JDK를 쓸까요? 설치 파일만 보고 긴급 작업을 잡기 전에 실행 중인 프로세스와 공지의 조건을 맞춰 봅니다.

:::note[기준]
- 2026년 12월 21일 기준입니다. 자체 관리형 Elastic Stack 9.x의 패치 판단을 다룹니다. [9.6.0에서 수집한 보고서](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/inventory.json)와 [합성 입력으로 다시 실행한 집계](https://github.com/Munsik/engineering-notes/blob/74836db21030ccda8065bc4d183815a6beee2f2c/labs/change/inventory-scope/README.md)를 구분합니다.
- [자체 관리형 구독표](https://www.elastic.co/subscriptions)에서 Fleet 앱과 Elastic Agent는 Basic에 포함됩니다. 각 API를 호출할 권한은 별도로 확인하세요. 여기서는 실제 패치나 유료 기능 전환을 시험하지 않았습니다.
:::

[핵심 판단](#key-takeaway)

## 버전 범위와 적용 조건

[Elastic 보안 공지(ESA)](https://www.elastic.co/product-security)에서 공지 번호와 CVE, 해당 제품과 버전 범위, 심각도, 해결 방법과 완화책을 읽습니다. 외부 의존성 문제라면 원래 공급자가 부여한 CVE를 참조할 수 있습니다. [공지 포럼](https://discuss.elastic.co/c/announcements/security-announcements/31)이나 [RSS](https://discuss.elastic.co/c/announcements/security-announcements.rss)를 구독하고 누가 새 공지를 검토할지 정하세요.

| 확인한 사실 | 보고서에 남길 판단 |
| --- | --- |
| 실행 버전이 공지 범위에 들고 필요한 조건도 충족합니다. | 조치 대상입니다. 공지가 제시한 수정 버전과 그때까지 적용할 수 있는 완화책을 확인합니다. |
| 공지에서 요구한 기능이 꺼져 있음을 설정과 실행 기록에서 확인했습니다. | 해당 조건이 성립하지 않는 범위와 확인 시점을 적습니다. 기능을 켤 때 다시 검토합니다. |
| 일부 노드가 응답하지 않았거나 버전을 모릅니다. | 그 노드는 미확인으로 남기고 담당자와 재확인 기한을 지정합니다. |

## 실행 중인 JDK 확인

[노드 정보 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-info)는 클러스터의 `monitor` 또는 `manage` 권한이 필요합니다. 먼저 예상한 노드 목록과 응답을 맞추고 실패한 노드가 있는지 봅니다.

```console
GET _nodes/jvm,plugins?filter_path=_nodes,nodes.*.name,nodes.*.version,nodes.*.jvm.version,nodes.*.jvm.using_bundled_jdk,nodes.*.plugins.name,nodes.*.plugins.version
```

`jvm.using_bundled_jdk`가 참이면 그 노드는 번들 JDK를 사용합니다. [Elastic의 JVM 지원 범위](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/installing-elasticsearch)에 따르면 Elasticsearch는 JVM 기능의 일부만 사용합니다. 따라서 파일의 버전이 일치하더라도 문제가 된 기능을 쓰는지 확인해야 합니다. 반대로 ESA를 찾지 못했다는 사실만으로 안전하다고 결론 내릴 수도 없습니다.

별도 JDK를 지정했다면 `ES_JAVA_HOME`과 실제 `jvm.version`을 대조합니다. [지원 조합](https://www.elastic.co/support/matrix)을 확인하고 해당 JDK 공급자의 보안 공지도 살펴보세요. 판단이 어려우면 민감한 정보를 가린 스캔 결과와 노드별 실행 버전을 정리해 [Elastic의 제품 보안 문의 절차](https://www.elastic.co/product-security)를 따릅니다.

## 버전 인벤토리의 범위

[버전 수집 스크립트](https://github.com/Munsik/engineering-notes/blob/main/labs/change/version-inventory.sh)는 노드별 JVM과 [플러그인 목록](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-plugins), [Kibana 상태](https://www.elastic.co/docs/api/kibana/operation/operation-get-status), Fleet의 버전별 대수를 파일에 씁니다. 플러그인 표는 사람이 읽는 용도입니다. 자동 판정에는 위의 노드 정보 API를 사용하세요. 스크립트는 `filter_path`로 `nodes` 아래 값만 남겨 응답하지 않은 노드가 노드 표에 나타나지 않습니다. 실패 수는 위 요청의 `_nodes` 값으로 확인하세요. Kibana가 여러 대라면 로드 밸런서 뒤의 한 응답에 의존하지 말고 인스턴스마다 버전을 확인합니다.

[Fleet 목록 API](https://www.elastic.co/docs/api/kibana/operation/operation-get-fleet-agents)에는 `fleet-agents-read` 권한이 필요합니다. 스크립트는 기본 공간을 조회합니다. 기본적으로 비활성 Agent는 빠지고 agentless 항목은 포함됩니다. 아래는 비활성 항목까지 포함하고 agentless 항목을 뺀 첫 페이지의 예입니다. 보고서를 비교하기 전에 공간, 필터, 수집 시점과 페이지 범위를 맞추세요.

```console
GET kbn:/api/fleet/agents?page=1&perPage=100&showInactive=true&showAgentless=false
```

![Fleet에서 9.5.4로 필터링한 별도 화면에 오프라인 Agent 세 대가 보입니다.](../../../assets/change/fleet-agent-versions.jpg)

이 화면은 2026년 11월 28일 Elastic Cloud Hosted 9.5.5에서 캡처한 필터 사용 예입니다. 아래 실험에서 수집한 목록과 다릅니다.

## 보고서와 원본 대조

[Hosted 9.5.5의 요약](https://github.com/Munsik/engineering-notes/blob/main/labs/change/README.md)에는 API 호출과 셸 문법 확인만 남았습니다. 2026년 12월 18일에는 [로컬 9.6.0 환경](https://github.com/Munsik/engineering-notes/tree/main/labs/ops-checks)에서 [실행기](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/inventory.py)가 회차마다 별도 출력 경로와 만료 시간 10분의 API 키를 사용했습니다. 같은 날에는 보고서 파일 이름이 같기 때문입니다.

[두 보고서](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/inventory.json)에 번들 JDK 27.0.1.1을 쓰는 노드 한 대가 기록됐습니다. Agent는 9.5.4 두 대, 9.5.5 한 대였습니다. [별도 조회](https://github.com/Munsik/engineering-notes/blob/main/labs/field-validation/server.py)에서 얻은 버전 목록과 두 번 모두 3대 중 3대가 일치했습니다. 실행 시간은 0.218초와 0.208초로 0.010초 차이였습니다. 한 페이지에 담긴 세 항목의 비교라서 여러 페이지를 빠짐없이 읽었다는 근거로 쓸 수 없습니다.

### 버전별 대수가 같아도 대상이 바뀌는 경우

[새 실험](https://github.com/Munsik/engineering-notes/blob/74836db21030ccda8065bc4d183815a6beee2f2c/labs/change/inventory-scope/replay.py)에서는 실제 클러스터에 연결하지 않고 기존 셸 스크립트에 합성 응답을 넣었습니다. 기준 목록에서 A와 B는 9.5.4, C는 9.5.5입니다. A와 C의 버전만 서로 바꾸면 보고서에서 차이를 찾을 수 있을까요?

버전별로 기준과 관측 중 작은 대수를 더하면 분포가 얼마나 겹치는지 알 수 있습니다. 별도로 기준 목록에서 ID와 버전이 모두 일치하는 대수를 셉니다. 분모는 각각 3대입니다. 보고서에 ID가 없어 두 번째 계산에는 합성 원본을 썼습니다.

| 합성 입력으로 실행한 결과 | [1회차](https://github.com/Munsik/engineering-notes/blob/74836db21030ccda8065bc4d183815a6beee2f2c/labs/change/inventory-scope/run1.json) | [2회차](https://github.com/Munsik/engineering-notes/blob/74836db21030ccda8065bc4d183815a6beee2f2c/labs/change/inventory-scope/run2.json) |
| --- | --- | --- |
| 변경 전 버전별 일치 | 3/3 | 3/3 |
| 변경 전 ID와 버전 일치 | 3/3 | 3/3 |
| 변경 후 버전별 일치 | 3/3 | 3/3 |
| 변경 후 ID와 버전 일치 | 1/3 | 1/3 |

각 행의 회차 간 차이는 0대였습니다. 변경 후에도 보고서에는 9.5.4가 두 대였지만 실제 대상은 A와 B에서 B와 C로 바뀌었습니다. **패치 대상은 집계표만으로 확정할 수 없습니다.** 작업 직전에 Agent ID와 버전을 다시 대조하고 버전이 빠진 항목은 미확인으로 남겨 두세요.

[핵심 판단으로 이동](#key-takeaway)

## 어느 버전으로 갈지 고르기

공지에 수정 버전이 명시된 제품부터 확인합니다. 현재 마이너 버전에 수정 패치가 있으면 후보에 넣습니다. 없다면 [유지보수 정책](https://www.elastic.co/support/eol)과 [업그레이드 경로](https://www.elastic.co/docs/deploy-manage/upgrade)를 함께 확인하세요. 지원을 받을 수 있는 기간과 새 수정본을 제공하는 기간은 다를 수 있습니다.

후보를 정한 뒤에는 해당 제품의 [릴리스 노트](https://www.elastic.co/docs/release-notes/elasticsearch)와 [알려진 문제](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues)를 읽고 업무 요청을 검증 환경에서 재현합니다. 자체 관리형에서 Kibana에만 공지가 나왔더라도 [Kibana 업그레이드 절차](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/kibana)는 Elasticsearch를 먼저 올리고 Kibana를 같은 버전으로 맞추도록 안내합니다. 영향을 받는 제품과 함께 변경해야 하는 제품을 보고서에 따로 적으세요.

## 보안팀에 전달할 기록

- 공지 원문과 확인 일시, 노드 또는 Agent ID, 실행 버전, 버전 범위와 적용 조건을 각각 확인한 결과
- 미확인 대상과 담당자, 임시 조치의 근거와 재검토 기한, 목표 버전과 검증 일정
- 작업 후 다시 읽은 실행 버전, 업무 요청 결과와 아직 확인하지 못한 예외

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**공지의 적용 여부는 실제 실행 중인 구성 요소별로 판단하세요.**

번들 JDK 관련 공지는 제품 버전만으로 영향 범위를 확정하기 어렵습니다. 노드별 런타임과 공지 조건을 대조하고 확인하지 못한 노드는 조사 대상에 남겨 두세요. 버전별 대수가 같아도 대상은 바뀔 수 있으니 작업 직전에 Agent ID와 버전을 다시 대조하세요. 꺼져 있던 기능을 켜거나 공지 조건이 바뀌면 다시 판단하세요.

</aside>
