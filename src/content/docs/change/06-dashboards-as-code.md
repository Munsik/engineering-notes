---
title: "Kibana dashboard를 Git과 CI/CD로 배포하기"
description: "Git에서 리뷰한 dashboard 정의를 검증 space와 운영에 차례로 배포합니다. 환경마다 data view 참조가 맞는지, 배포 후 운영본이 달라졌는지 확인합니다."
related:
  - change/05-kibana-objects
  - change/01-change-map
  - ingest/06-flow-dashboard
sidebar:
  label: 06. Dashboard CI/CD
  order: 6
tags: [automation, changes]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-27'
---

운영 dashboard에서 방금 들어온 주문이 빠졌습니다. 배포한 파일을 다시 올릴까요, 조회 시간을 바꿔 볼까요? 먼저 운영에 남은 정의를 **직전에 배포한 커밋**과 비교하세요. 이번에 승인한 파일부터 대조하면 아직 배포하지 않은 수정도 운영에서 누군가 바꾼 것처럼 보입니다.

:::note[기준]
- 2026-12-21에 자체 관리형 Elasticsearch와 Kibana 9.6.0 Basic에서 [저장된 시간 범위](https://github.com/Munsik/engineering-notes/blob/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboard-time/README.md)를 두 번 확인했습니다. [Dashboards API](https://www.elastic.co/docs/api/kibana/group/endpoint-dashboards)는 Stack 9.5부터 정식 지원합니다. [Terraform의 dashboard 리소스](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code)는 기술 미리 보기 단계입니다. 여기서는 API로 기존 dashboard를 갱신합니다.
- [자체 관리형 Basic](https://www.elastic.co/subscriptions)과 [Hosted Standard](https://www.elastic.co/subscriptions/cloud)에는 Dashboards와 Kibana Spaces가 포함됩니다. 대상 공간에서의 [기능 권한](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/kibana-privileges)과 문서를 읽을 권한은 별도로 확인하세요. [예제 워크플로](https://github.com/Munsik/engineering-notes/blob/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboards-as-code/github-actions.yml)는 별도 저장소에서 쓰는 설계 예시입니다. GitHub에서 운영 배포를 실행하지 않았습니다.
:::

[핵심 판단](#key-takeaway)

<span id="무엇이-달라졌나"></span>

## 내보낸 파일에 빠진 내용부터 확인하기

운영 dashboard를 [GET](https://www.elastic.co/docs/api/kibana/operation/operation-get-dashboard)으로 읽었는데 응답에 `warnings`가 있습니다. 이 상태에서 제목만 고쳐 [PUT](https://www.elastic.co/docs/api/kibana/operation/operation-upsert-dashboard)으로 보내면 어떻게 될까요? PUT은 지정한 ID가 없으면 새로 만들고, 있으면 전체 정의를 교체합니다. **읽을 때 빠진 패널이 쓰는 순간 삭제될 수 있습니다.**

| 경로 | 파일을 채택하기 전 확인할 사항 |
| --- | --- |
| [Export JSON](https://www.elastic.co/docs/explore-analyze/dashboards/sharing) | Stack 9.6의 dashboard 메뉴에서 내보냅니다. 지원하지 않는 속성을 제거했다는 메시지가 있으면 Show details에서 누락 항목을 확인합니다. 개별 패널 내보내기에는 dashboard 전체의 필터와 시간 범위가 빠집니다. |
| [Dashboards API](https://www.elastic.co/docs/explore-analyze/dashboards/create-dashboards-programmatically) | Maps처럼 스키마가 없는 패널이나 검증을 통과하지 못한 설정이 누락될 수 있습니다. [예제](https://github.com/Munsik/engineering-notes/blob/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboards-as-code/scripts/read-dashboard.sh)는 경고가 있거나 응답이 비어 있으면 파일을 교체하지 않습니다. 정상 응답의 `data`를 키 순으로 정렬해 저장합니다. |
| [저장된 객체](https://www.elastic.co/docs/explore-analyze/find-and-organize/saved-objects) | 지원되지 않는 패널까지 옮겨야 하면 [이전 글](../05-kibana-objects/)의 이관 절차를 검토하세요. [NDJSON 내보내기](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-export) 파일은 그대로 보관합니다. |

내보낸 JSON의 `panels`에서 운영에 필요한 패널을 하나씩 찾으세요. 예를 들어 응답 크기와 방문자 수를 함께 보던 화면이라면 두 지표가 모두 있어야 합니다. 하나라도 빠졌다면 PUT을 보류하세요.

Stack 9.6에서 [Dashboards 앱으로 JSON을 가져올 때](https://www.elastic.co/docs/explore-analyze/dashboards/import-dashboards)는 Dashboard의 All 권한과 1 MB 이하 파일이 필요합니다. 이 경로는 참조하는 data view, 태그와 라이브러리 시각화를 함께 설치하지 않습니다. 예를 들어 `config.ref_id`로 연결한 [라이브러리 시각화](https://www.elastic.co/docs/api/kibana/group/endpoint-visualizations)는 대상에서 해당 ID를 먼저 확인하세요.

## 배포 전후에 비교 기준 바꾸기

[예제 저장소](https://github.com/Munsik/engineering-notes/blob/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboards-as-code/README.md)에서는 파일 이름에서 `.json`을 뺀 값이 dashboard ID입니다. 예를 들어 `web-logs-overview.json`을 배포하기 전에 다음 경로로 대상 공간을 확인합니다. [새 ID를 발급하는 POST](https://www.elastic.co/docs/api/kibana/operation/operation-create-dashboard)는 기존 dashboard를 갱신할 때 쓰지 않습니다.

```console
GET kbn:/s/staging/api/dashboards/web-logs-overview
```

```mermaid
flowchart TD
  A["운영 정의 읽기"] --> B{"경고 없이 직전 배포본과 일치?"}
  B -->|아니요| C["배포 중지 후 누락과 현장 수정 확인"]
  B -->|예| D["승인한 전체 정의로 교체"]
  D --> E["새 정의와 비교한 뒤 운영 주문 조회"]
```

1. **검증 환경.** [워크플로](https://github.com/Munsik/engineering-notes/blob/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboards-as-code/github-actions.yml)는 PR에서 JSON 형식과 패널 수를 검사합니다. [API 제한](https://www.elastic.co/docs/explore-analyze/dashboards/create-dashboards-programmatically)은 최상위 항목 1,000개, 섹션별 패널 1,000개, 고정 컨트롤 100개입니다. 패널과 섹션, 고정 컨트롤을 합친 총수도 1,000개 이하여야 합니다. main 반영 뒤에만 검증 환경에 쓰고 다시 읽습니다.
2. **운영에 쓰기 전.** 직전 운영 커밋을 `LAST_DEPLOYED_SHA`에 지정합니다. [drift.sh](https://github.com/Munsik/engineering-notes/blob/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboards-as-code/scripts/drift.sh)는 그 커밋의 `released/dashboards`와 운영을 비교합니다. 차이가 있으면 의도한 긴급 수정인지 먼저 확인합니다. 기준본이 없거나 파일이 추가·삭제됐다면 이 예제에서는 배포를 멈춥니다.
3. **운영에 쓴 뒤.** [배포 스크립트](https://github.com/Munsik/engineering-notes/blob/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboards-as-code/scripts/deploy.sh)를 실행한 뒤에는 승인한 새 파일과 대조합니다. 운영에만 있는 주문까지 확인한 다음 기준 커밋을 갱신합니다. 비교와 쓰기 사이에 다른 편집이 끼어들 수 있으므로 작업 중에는 UI 변경을 조율하세요. 도중에 실패하면 ID별로 다시 읽은 뒤 복구할 대상을 고릅니다.

[셸 시험](https://github.com/Munsik/engineering-notes/blob/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboard-time/guards.sh)에서는 실제 GET 응답을 재생하면서 후보 파일의 제목만 바꿨습니다. 운영이 직전 배포본과 같아도 후보와 비교하면 차이가 났습니다. 운영 제목까지 따로 바꾸자 직전 배포본과도 차이가 났습니다. [두 회차의 기록](https://github.com/Munsik/engineering-notes/blob/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboard-time/raw/guards.txt)에서 합성 경고와 빈 응답은 모두 내보내기를 중단했고 원래 파일이 남았습니다.

## 배포 성공과 원상 복구를 따로 확인하기

이전 Kibana 9.6.0 실험에서는 API 키로 기본 `access_control`을 명시한 예비 요청이 HTTP 500으로 끝났습니다. 응답만으로 원인을 확정할 수는 없습니다. [당시 스크립트](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/change/dashboards-as-code)는 정확히 기본값인 경우에만 이 필드를 전송에서 뺐습니다. [접근 모드 변경](https://www.elastic.co/docs/api/kibana/operation/operation-upsert-dashboard) 권한이 부족할 때 문서에 명시된 응답은 403입니다. 제한된 접근 모드를 바꾸는 시험은 하지 않았습니다.

같은 Kibana의 다른 공간에 같은 ID를 쓰자 두 회차 모두 409가 나왔습니다. 독립 복사본에 대상별 ID를 부여하자 201로 생성됐습니다. 두 회차 모두 배포 직후, 제목만 바꾼 뒤, 다시 PUT(200)한 뒤의 비교 종료 코드는 차례로 0, 1, 0이었습니다. 이 기록의 1은 제목 차이였습니다. 실제 배포에서는 로그에서 조회 오류와 내용 차이를 구분하세요.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [objects1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/objects1.json) · [objects2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/objects2.json) · [objects-pilot.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/objects-pilot.json) · [objects-conflict.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/objects-conflict.json)

### 시간 범위를 빼고 다시 보내면

이번에는 [새 환경 두 곳](https://github.com/Munsik/engineering-notes/blob/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboard-time/run.py)에 2026-12-01 10:30 UTC의 주문 `receipt`를 한 건씩 넣었습니다. 같은 dashboard ID와 패널을 유지하고 `time_range`만 바꿨습니다. 각 단계에서 GET으로 정의를 읽고 저장된 객체를 내보내 시간 복원 여부를 나타내는 `timeRestore`를 [대조했습니다](https://github.com/Munsik/engineering-notes/blob/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboard-time/check.py).

| 보낸 정의 | GET에서 읽은 시간 범위(UTC) | [1회차](https://github.com/Munsik/engineering-notes/blob/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboard-time/raw/run1.jsonl) timeRestore | [2회차](https://github.com/Munsik/engineering-notes/blob/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboard-time/raw/run2.jsonl) timeRestore |
| --- | --- | --- | --- |
| 시간 지정 | 10:00–11:00 | true | true |
| 시간 생략 | 필드 없음 | false | false |
| 같은 시간 복원 | 10:00–11:00 | true | true |

두 회차 모두 **시간을 생략하자 이전 시간 범위가 사라졌습니다.** 별도로 Elasticsearch에 [검색 요청](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-search)을 보냈습니다. [시작 포함, 끝 제외](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-range-query)로 10:00–11:00을 조회하면 1건, 11:00–12:00은 0건이었습니다. 같은 구간의 회차 간 차이는 각각 0건입니다. 두 구간은 실험자가 직접 지정했습니다. 시간 생략 후 브라우저가 어느 시간을 선택했는지, 화면에 어떤 숫자가 표시됐는지는 측정하지 않았습니다.

2026-12-27에 [같은 절차를 새 환경 두 곳에서 반복했습니다](https://github.com/Munsik/engineering-notes/tree/006509778ac489433ee2eb3b1d922268e236143b/labs/change/dashboard-time). 저장·생략·복원 순서로 `timeRestore`는 두 곳 모두 `true → false → true`였습니다. 두 시간대를 직접 검색한 결과도 각각 1건과 0건으로 같았습니다. 배포한 화면에서 주문이 보이는지는 별도로 확인해야 합니다.

[핵심 판단으로 이동](#key-takeaway)

## 정의가 같은데 주문이 보이지 않는다면

[dashboard 시간 필터와 패널별 시간 범위](https://www.elastic.co/docs/explore-analyze/dashboards/using)를 함께 확인하세요. 운영 문서의 시각이 범위 안에 있으면 패널의 실제 요청에서 index와 필터를 확인합니다. 라이브러리 패널이라면 참조한 시각화의 정의도 비교하세요.

[웹 로그 예제](https://github.com/Munsik/engineering-notes/blob/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboards-as-code/dashboards/web-logs-overview.json)는 저장된 data view ID 대신 패널 안의 `data_view_spec`으로 `kibana_sample_data_logs`와 `timestamp`를 지정합니다. 이 경우에는 [Web logs 설치 기록](https://github.com/Munsik/engineering-notes/blob/87edbea41ecb69450b1eea71859c01b004297e97/labs/editorial-103/provenance/README.md)과 대상 index의 읽기 권한부터 살펴보세요. 두 패널에는 예제 웹 로그를 씁니다. 앞선 시간 범위 시험에는 별도의 주문 데이터를 썼습니다.

| 패널 제목 | JSON의 연산과 필드 | 값의 의미 |
| --- | --- | --- |
| Median response size | `median` · `bytes` | 응답 크기의 중앙값 |
| Unique visitors | `unique_count` · `clientip` | 서로 다른 클라이언트 IP 수의 [추정치](https://www.elastic.co/docs/reference/aggregations/search-aggregations-metrics-cardinality-aggregation)입니다. 여러 사람이 한 IP를 공유할 수 있습니다 |

제목이 같아도 참조하는 필드가 바뀌면 지표의 의미가 달라집니다. 두 패널의 집계 방식과 필드도 승인한 정의와 대조하세요.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**운영 데이터를 보여 주는지는 제목만으로 알 수 없으니 운영에만 있는 주문 한 건으로 확인하세요.**

먼저 주문 ID와 시각을 조회하고 해당 주문이 화면에 보이는지 확인하세요. 실험에서는 같은 dashboard에서 `time_range`를 빼고 다시 저장하자 이전 시간 범위가 사라졌습니다. 주문이 보이지 않으면 dashboard와 패널의 시간 범위가 주문 시각을 포함하는지부터 살펴보세요.

시간 범위가 맞으면 패널이 참조하는 데이터 뷰(ID 또는 패널 안의 `data_view_spec`)와 실제 요청의 index·필터를 확인하세요. 승인한 Git 정의와 일치하고 운영 주문까지 보일 때 배포 기준 커밋을 갱신하세요.

</aside>
