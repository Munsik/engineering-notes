---
title: "Kibana saved objects와 rule을 다른 환경으로 옮기기"
description: "Kibana 객체를 다시 가져올 때 대상 ID와 복사본 수를 대조합니다. 알림 룰은 대상에서 실행한 기록과 당직자의 시험 통지 수신 결과로 이관 여부를 판단합니다."
related:
  - change/06-dashboards-as-code
  - access/04-api-keys
  - detection/01-trustworthy-alerting
sidebar:
  label: 05. Kibana 객체와 설정
  order: 5
tags: [changes, access]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

운영 공간에서 dashboard가 정상적으로 열립니다. 그런데 시험 주문을 넣어도 당직자에게 알림이 오지 않습니다. 배포 기록에는 ‘가져오기 성공’이라고만 적혀 있습니다. 같은 파일을 다시 넣으면 기존 객체가 바뀔까요? 룰이 데이터를 읽고 알림을 보냈는지는 어디서 확인할까요?

:::note[기준]
- 2026년 12월 21일 자체 관리형 Elasticsearch와 Kibana 9.6.0 Basic의 [저장된 객체](https://www.elastic.co/docs/explore-analyze/find-and-organize/saved-objects) 가져오기를 [격리된 환경](https://github.com/Munsik/engineering-notes/blob/63574a4edfe8f6c0699cd9761e4ad517510ca99c/labs/change/import-identity/README.md)에서 확인했습니다. 공간은 한 Kibana 배포 안에서 객체를 구분하는 단위입니다. 이 시험에서 옮긴 객체는 데이터 뷰 하나입니다.
- 2026년 12월 28일에 공식 문서와 기존 결과를 다시 대조했습니다. [dashboard API](https://www.elastic.co/docs/api/kibana/group/endpoint-dashboards)를 이용한 [dashboard 코드 관리](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code)는 Stack 9.5부터 정식 지원합니다. 여기서는 기존 데이터 뷰 API와 저장된 객체의 내보내기·가져오기를 사용합니다. [데이터 뷰 전체 정의를 코드로 관리](https://www.elastic.co/docs/api/kibana/group/endpoint-data-views)할 때는 v2 API가 권장됩니다. 룰 실행과 외부 발송은 운영 전 확인 절차로만 다룹니다.
:::

[핵심 판단](#key-takeaway)

## 이름이 같아도 참조가 끊기는 이유

dashboard가 열려도 룰이 데이터를 읽었는지는 별도로 확인해야 합니다. 데이터 뷰는 조회할 index를 가리킵니다. 예를 들어 표시 이름이 `Web logs`인 데이터 뷰의 ID를 `logs-web-prod`로 지정할 수 있습니다. 저장된 데이터 뷰를 참조하는 dashboard와 룰에서는 각각 **대상에서 참조하는 ID**를 확인하세요. index를 직접 지정한 [인라인 ES|QL 패널](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code)은 그 뷰 없이도 동작할 수 있습니다. dashboard 정의 배포는 [다음 글](../06-dashboards-as-code/)에서 다룹니다.

| 옮길 대상 | 준비할 파일과 확인할 항목 |
| --- | --- |
| 저장된 객체 | [내보내기](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-export)에서 `objects`로 개별 객체를 고르거나 `type`으로 유형을 고릅니다. 참조를 따라가려면 기본값이 `false`인 `includeReferencesDeep`을 `true`로 바꿉니다. |
| Elastic Security의 사용자 정의 탐지 룰 | [룰 내보내기](https://www.elastic.co/docs/api/kibana/operation/operation-exportrules)에서 데이터 뷰는 ID로만 참조합니다. 같은 배포에서는 [뷰를 공간 간에 공유](https://www.elastic.co/docs/solutions/security/detect-and-alert/manage-detection-rules)하고, 다른 배포에서는 같은 ID로 뷰를 준비할 수 있습니다. 가져온 뒤 룰에서 대상 뷰를 다시 선택해도 됩니다. |

두 파일 모두 한 줄에 JSON 객체 하나를 담는 NDJSON 형식이지만 가져오기 API는 서로 다릅니다. 저장된 객체 파일은 `coreMigrationVersion`과 `typeMigrationVersion`을 포함해 그대로 보관합니다. [저장된 객체를 가져올 수 있는 버전](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-import)은 같은 버전, 같은 메이저의 상위 마이너, 바로 다음 메이저입니다. 이전 버전으로 되돌리는 용도로는 쓸 수 없습니다.

<span id="덮어쓸-객체는-어떻게-정해질까"></span>

## 덮어쓸 객체를 찾는 순서

[기존 객체를 확인](https://www.elastic.co/docs/explore-analyze/find-and-organize/saved-objects)하면 대상 공간에서 같은 ID를 먼저 찾고, 없으면 출처(`origin`)가 같은 객체를 찾습니다. 둘 다 없는데 다른 공간이 이미 같은 ID를 쓰고 있으면 새 ID를 부여하고 출처를 유지합니다. 그런 충돌도 없으면 원본 ID를 씁니다. dashboard 설명에 직접 붙여 넣은 링크는 ID가 바뀌면 끊어질 수 있으니 열어 보세요.

- [파일 가져오기](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-import)에서 `overwrite`와 `createNewCopies`의 기본값은 모두 `false`입니다. 기존 대상을 갱신하려면 `overwrite=true`, 복사본을 따로 만들려면 `createNewCopies=true`를 고릅니다. 복사본에는 새 ID가 부여되고 출처가 초기화됩니다. 이 옵션은 `overwrite`나 `compatibilityMode`와 함께 쓸 수 없습니다.
- [공간 간 복사](https://www.elastic.co/docs/api/kibana/operation/operation-post-spaces-copy-saved-objects)에는 `copySavedObjectsToSpaces` 권한이 필요하고 `createNewCopies`의 기본값이 `true`입니다. [기존 대상 갱신 예제](https://github.com/Munsik/engineering-notes/blob/63574a4edfe8f6c0699cd9761e4ad517510ca99c/labs/change/kibana-objects/kibana-objects.console)는 이 값을 `false`로 바꾸고 `overwrite`를 켭니다. 원본 ID가 유지된다고 가정하지 마세요.

[가져오기 응답](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-import)이 `success: false`이거나 오류가 있으면 배포를 멈춥니다. `missing_references`가 있으면 빠진 객체를 찾으세요. 데이터 뷰를 성공적으로 가져왔다면 `successResults`에서 해당 항목의 `destinationId`를 확인합니다. 이 값이 없으면 그 항목의 `id`를 사용합니다. [대상 공간의 데이터 뷰 목록](https://www.elastic.co/docs/api/kibana/operation/operation-getalldataviewsdefault)에서 해당 ID가 실제로 보이는지 확인하세요. `/s/{space_id}`를 생략하면 기본 공간을 조회합니다.

<span id="가져오기를-다시-하면-몇-개가-남을까"></span>

## 두 번째 가져오기 후 남은 객체

11월 30일 [Hosted 9.5.5 기록](https://github.com/Munsik/engineering-notes/blob/63574a4edfe8f6c0699cd9761e4ad517510ca99c/labs/change/README.md)에는 공간 간 복사에서 새 ID가 나왔다는 요약만 남았습니다. 12월 18일의 별도 9.6.0 셸 시험은 새 공간 두 쌍에 `replay-events-*`를 각각 두 번 가져왔습니다. 네 번 모두 같은 제목이 하나씩 보였지만 대상 ID는 기록하지 않았습니다. 제목만으로는 첫 대상 ID가 유지됐는지 판단할 수 없습니다.

첫 가져오기는 회차별로 932.08 ms와 929.18 ms(절대 차이 2.90 ms), 두 번째는 923.04 ms와 969.59 ms(46.55 ms)였습니다. 스크립트 전체를 잰 값이므로 서버 처리 시간이나 가져오기 옵션별 속도를 비교할 근거로 삼지 않았습니다.

예비 실행에서는 내보내기 0건, 가져오기 1건으로 표시됐습니다. 마지막에 개행이 없는 한 줄짜리 파일에서는 `wc -l`이 0을 반환할 수 있습니다. 예비 실행의 파일이 없어 원인을 확정할 수는 없습니다. [수정한 스크립트](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/change/kibana-objects)는 JSON 객체를 셉니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/replay) · [objects1.json](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/replay/results/objects1.json) · [objects2.json](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/replay/results/objects2.json) · [objects-pilot.json](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/replay/results/objects-pilot.json)

<span id="같은-파일을-다시-넣으면-id도-같을까"></span>

### 같은 파일을 두 번 가져온 뒤의 대상 ID

12월 21일 [두 회차](https://github.com/Munsik/engineering-notes/blob/63574a4edfe8f6c0699cd9761e4ad517510ca99c/labs/change/import-identity/run.py)는 매번 새 배포에서 시작했습니다. 원본 공간에 `order-view`를 만들되 `orders-*`에 일치하는 index나 문서는 만들지 않았습니다. 회차마다 같은 배포 안에 빈 대상 공간 두 곳을 마련하고 옵션을 하나씩 배정했습니다. 두 회차 모두 [첫 회차의 내보내기 파일](https://github.com/Munsik/engineering-notes/blob/63574a4edfe8f6c0699cd9761e4ad517510ca99c/labs/change/import-identity/raw/sample.ndjson)을 각 공간에 두 번씩 넣고 매번 대상 ID를 전부 조회했습니다.

가져오기 요청 여덟 건은 모두 `successCount=1`이었습니다. 이 값은 **그 요청에서 성공한 건수**입니다. 표는 첫 번째와 두 번째 가져오기 후 대상 공간에 남은 데이터 뷰의 개수를 보여 줍니다.

| 가져오기 옵션 | [1회차](https://github.com/Munsik/engineering-notes/blob/63574a4edfe8f6c0699cd9761e4ad517510ca99c/labs/change/import-identity/raw/run1.jsonl) 대상 객체 수 | [2회차](https://github.com/Munsik/engineering-notes/blob/63574a4edfe8f6c0699cd9761e4ad517510ca99c/labs/change/import-identity/raw/run2.jsonl) 대상 객체 수 |
| --- | --- | --- |
| `overwrite=true` | 1개 → 1개 | 1개 → 1개 |
| `createNewCopies=true` | 1개 → 2개 | 1개 → 2개 |

두 옵션 모두 첫 대상 ID는 원본 `order-view`와 달랐습니다. 원본 공간에 이미 그 ID가 있었습니다. 두 번째 덮어쓰기는 **첫 대상 ID**를 그대로 썼습니다. 새 복사본을 만들 때는 먼저 만든 뷰가 남고 다른 ID의 뷰가 하나 더 생겨 총 두 개가 됐습니다. 제목은 같았습니다. 옵션별 최종 개수는 두 회차에서 같았습니다. [ID 대조 결과](https://github.com/Munsik/engineering-notes/blob/63574a4edfe8f6c0699cd9761e4ad517510ca99c/labs/change/import-identity/check.py)를 보면 가져오기 응답의 대상 ID가 매번 해당 공간의 목록에 있었습니다.

기존 뷰 하나를 갱신하려 했는데 같은 제목의 뷰가 두 개라면 배포를 멈추고 룰이 어느 ID를 참조하는지 확인하세요. 이 시험에서 인증은 꺼져 있었고 외부망은 차단됐습니다. 룰이 주문을 읽을 수 있는지, 당직자가 시험 알림을 받았는지는 확인하지 않았습니다.

[핵심 판단](#key-takeaway)

<span id="rule과-api-key"></span>

## 룰 종류에 따른 API 키 갱신 조건

데이터 뷰가 있어도 룰의 실행 권한은 따로 확인해야 합니다. 권한 변경을 조사할 때는 먼저 룰의 종류를 확인하세요.

- [Kibana Classic 알림 룰](https://www.elastic.co/docs/explore-analyze/alerts-cases/alerts/alerting-setup)을 Stack 화면에서 만들거나 수정하면 그 시점의 사용자 권한이 API 키에 반영됩니다. 마지막으로 룰을 저장한 사용자와 그때 읽을 수 있었던 index를 확인하세요.
- [Universal 알림 룰](https://www.elastic.co/docs/explore-analyze/alerting/esql/manage/authorization)에서는 편집만으로 키가 바뀌지 않습니다. 룰을 만들거나 마지막으로 활성화하거나 키를 교체한 사용자를 확인하세요. 마지막으로 룰을 편집한 사람과 다를 수 있습니다.

Elastic Security에서 [탐지 룰](https://www.elastic.co/docs/api/kibana/operation/operation-patchrule)을 배포할 때는 생성 시 지정할 수 있는 `rule_id`와 자동 생성되는 `id`를 구분하세요. API 키로 [룰을 가져와 생성하거나 갱신](https://www.elastic.co/docs/api/kibana/operation/operation-importrules)하면 요청에 쓴 키가 연결됩니다. 이 키를 삭제하거나 사용자가 비활성화되면 해당 룰이 멈출 수 있습니다.

탐지 룰 가져오기 결과의 `success_count`에는 변경이 없어 건너뛴 룰도 포함됩니다. 앞서 저장된 객체를 가져올 때 확인한 `successCount`와 구분하세요. `rules_summary`에서 `created`, `updated`, `skipped`를 나눠 확인하세요. [같은 `rule_id`의 탐지 룰을 덮어쓸 때](https://www.elastic.co/docs/solutions/security/detect-and-alert/manage-detection-rules) Stack 9.5.0~9.5.5에서는 일치하는 룰을 매번 갱신했습니다. 9.5.6부터는 활성화 상태까지 같고 변경점이 없으면 성공으로 집계하고도 기존 키와 소유자를 유지합니다. 9.6.0에서 키를 바꾸려면 권한을 확인한 계정으로 룰의 API 키 갱신 작업을 수행한 뒤 실행 이력을 확인하세요.

실행 이력에 인증 실패가 남고 액션이 실행되지 않았다면 실패 시각과 연결된 키의 변경 이력을 대조하세요. 인증 실패만으로 키가 폐기됐다고 단정할 수 없습니다.

## 커넥터와 암호화 키

커넥터는 알림을 어느 서비스로 보낼지 정합니다. [탐지 룰 파일](https://www.elastic.co/docs/api/kibana/operation/operation-importrules)에 액션과 커넥터가 들어 있어도 인증 정보는 빠집니다. 대상에서 누락된 값을 다시 입력하세요. 예외 조건에 쓰는 값 목록도 별도로 옮깁니다.

| 대상에서 확인할 사항 | 판단 기준 |
| --- | --- |
| [권한](https://www.elastic.co/docs/api/kibana/operation/operation-importrules) | 액션이 포함된 탐지 룰을 가져오려면 Actions and Connectors 권한이 최소 Read여야 합니다. 커넥터를 추가하거나 덮어쓰려면 All이 필요합니다. |
| [자체 관리형 Basic](https://www.elastic.co/subscriptions)과 [Hosted Standard](https://www.elastic.co/subscriptions/cloud) | 두 구독 모두 Spaces와 Server Log·Index 커넥터를 포함합니다. Connectors (Actions) 항목의 [웹훅](https://www.elastic.co/docs/reference/kibana/connectors-kibana/webhook-action-type)은 두 기본 등급에서 제공하지 않습니다. 계약한 등급을 확인하세요. |
| [시험 대상](https://www.elastic.co/docs/reference/kibana/connectors-kibana/index-action-type) | 목표가 시험용 index 기록이라면 Index 커넥터가 쓴 문서를 확인합니다. 당직자 통보가 목표라면 해당 수신처의 도착 기록도 필요합니다. |

자체 관리형에서 커넥터를 파일로 관리한다면 [`kibana.yml`의 `xpack.actions.preconfigured`](https://www.elastic.co/docs/reference/kibana/configuration-reference/alerting-settings)에 커넥터 ID와 유형별 설정을 정의하고 인증 정보는 Kibana 키스토어에 보관하세요. [사전 설정 커넥터](https://www.elastic.co/docs/reference/kibana/connectors-kibana/pre-configured-connectors)는 저장된 객체와 별도로 관리합니다. 저장된 커넥터와 ID가 겹치면 Kibana는 사전 설정 커넥터를 불러오지 않습니다. 배포 전에 ID와 수신처를 대조하세요. ECH는 사전 설정 커넥터를 추가할 수 없습니다.

자체 관리형에서는 [저장된 객체의 암호화 키](https://www.elastic.co/docs/deploy-manage/security/secure-saved-objects)와 룰 실행용 API 키를 구분하세요. 같은 배포의 [Kibana 인스턴스](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-load-balance-traffic)마다 `xpack.encryptedSavedObjects.encryptionKey`와 이전 키 목록을 맞춥니다. 새 키로 바꿀 때 기존 키를 `xpack.encryptedSavedObjects.keyRotation.decryptionOnlyKeys`에 남기고, 기존 객체를 다시 암호화한 뒤 이전 키가 더 필요한지 확인하세요. 키 값은 Git에 넣지 않습니다.

## 당직자가 받지 못한 경보를 확인하는 순서

1. 시험 주문의 시각과 ID를 기준으로 룰 실행 이력을 찾습니다. 대상 공간과 데이터 뷰, 검색 시간 범위에 주문이 포함되는지 확인합니다. [룰 실행이 실패했다면](https://www.elastic.co/docs/troubleshoot/kibana/alerts) Kibana 로그에서 `alerting`과 인증 오류를 먼저 확인합니다.
2. 경보가 생겼는데 액션이 실행되지 않았다면 유지보수 시간대에 해당하는지 살펴보고 [액션 조건과 실행 주기](https://www.elastic.co/docs/explore-analyze/alerts-cases/alerts/create-manage-rules)를 확인합니다. 액션이 실패했다면 `actions` 로그에서 커넥터 ID와 오류를 확인합니다.
3. 액션이 성공했어도 커넥터 ID와 발송 대상을 같은 시험 통지의 수신 기록과 대조합니다. 일치하는 기록이 없으면 이관을 보류하고 전달 경로를 확인합니다.

[dashboard의 Can view](https://www.elastic.co/docs/explore-analyze/dashboards/sharing)는 공간 사용자의 편집과 삭제를 제한합니다. 사용자는 복사본을 만들 수 있고 소유자나 Kibana 관리자는 설정을 바꿀 수 있습니다. 이 설정만 보고 룰 실행 권한을 판단할 수 없습니다.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**당직자가 시험 알림을 받았는지 확인할 때까지 이관을 보류하세요.**

가져오기에 성공해도 룰이 실행됐는지는 알 수 없습니다. 실행 이력에서 룰이 시험 주문을 읽었는지 확인하세요. 해당 경보의 액션 결과와 커넥터 ID, 발송 대상도 확인하세요.

액션이 성공해도 수신 기록이 없으면 전달 경로를 추적하세요. 문제를 고친 뒤 발송 조건을 충족하는 새 시험 주문을 넣고, 그 경보와 실제 수신처의 도착 기록이 일치할 때 이관을 마칩니다.

</aside>
