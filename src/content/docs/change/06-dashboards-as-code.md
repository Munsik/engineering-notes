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
---

개발과 운영에 이름이 같은 dashboard가 있습니다. 운영에서만 숫자가 다르면 query가 바뀐 걸까요, 조회 대상이 다른 걸까요? Kibana의 Dashboards API로 정의를 읽어 Git에 보관한 배포본과 비교할 수 있습니다.

:::note[기준]
- Kibana 9.5.x 기준입니다. [Dashboards API](https://www.elastic.co/docs/api/kibana/group/endpoint-dashboards)와 [Visualizations API](https://www.elastic.co/docs/api/kibana/group/endpoint-visualizations)는 9.4에서 실험 단계였습니다. 9.5에서 정식 출시되면서 호환성이 깨지는 변경이 있었습니다. 9.4에서 쓰던 요청 본문은 배포 전에 대상 버전에서 검증합니다([Create dashboards programmatically](https://www.elastic.co/docs/explore-analyze/dashboards/create-dashboards-programmatically)).
- Terraform의 `elasticstack_kibana_dashboard` 리소스는 tech preview입니다.
- 스크립트, 예시 dashboard, GitHub Actions workflow는 [`labs/change/dashboards-as-code/`](https://github.com/Munsik/engineering-notes/tree/main/labs/change/dashboards-as-code)에 있습니다. 스크립트가 보내는 `PUT`과 `GET` 요청은 2026년 11월 30일 Elastic Cloud Hosted 9.5.5 lab에서 같은 순서로 호출해 확인했고, 당시에는 셸 문법만 확인했습니다. 아래는 9.6.0에서 스크립트를 직접 실행한 결과입니다.
- Export JSON 화면은 2026년 12월 14일 Elastic Cloud Hosted 9.6.0에서 다시 캡처했습니다.
- 로컬 Kibana 9.6.0 환경에서 dashboard 배포와 변경 감지, 복구도 두 차례 확인했습니다.
:::

[핵심 판단](#key-takeaway)

<span id="무엇이-달라졌나"></span>

두 패널이 비어 있다면 먼저 대상 공간에서 `kibana_sample_data_logs`를 읽을 수 있는지 확인하세요. 예시 JSON에는 인덱스를 가리키는 설정만 들어 있습니다. [Kibana에서 Web logs를 설치](https://github.com/Munsik/engineering-notes/blob/87edbea41ecb69450b1eea71859c01b004297e97/labs/editorial-103/provenance/README.md)하면 샘플을 조회할 수 있습니다.

## Dashboards API로 달라진 배포 방식

예전에도 dashboard를 saved objects NDJSON으로 export해서 Git에 둘 수 있었습니다. 문제는 그 파일이 사람이 읽고 리뷰하기 어렵다는 점이었습니다. 패널 설정이 문자열로 직렬화된 JSON 안에 들어 있어서, query 하나를 바꿔도 diff가 한 줄짜리 거대한 문자열로 나옵니다. 공식 문서도 export 결과를 opaque 데이터로 다루라고 안내합니다.

Dashboards API는 dashboard를 구조화된 JSON으로 주고받습니다. 패널, control, section, 표시 옵션이 모두 필드로 나뉘어 있어서 PR diff에서 어느 패널의 어느 query가 바뀌었는지 바로 보입니다.

| | saved objects NDJSON | Dashboards API JSON |
| --- | --- | --- |
| 리뷰 | 어려움. 패널 상태가 문자열 안에 있음 | 쉬움. 필드 단위 diff |
| 손으로 수정 | 권하지 않음 | 가능. schema로 검증됨 |
| 버전 규칙 | 같은 버전, 새 마이너, 다음 메이저로만 import | API schema를 따름 |
| 지원 범위 | 모든 saved object | schema가 있는 패널만 |

Dashboards API가 지원하는 패널은 visualization, Discover session, Markdown, image, control(options list, range slider, time slider, ES\|QL), SLO 패널, synthetics 패널이고, 9.5부터 links, APM service map, ML과 AIOps 패널이 더해졌습니다. Maps처럼 schema가 없는 패널은 쓰기 요청에서 오류가 납니다. 한 dashboard에 최상위 항목(패널과 section 합계) 1,000개, section 하나에 패널 1,000개, pinned control 100개까지이고, 전체 합계도 1,000개를 넘을 수 없습니다([Create dashboards programmatically](https://www.elastic.co/docs/explore-analyze/dashboards/create-dashboards-programmatically#dashboards-api)).

## 흐름

```mermaid
flowchart LR
  A["개발 space에서<br/>UI로 편집"] --> B["Export JSON<br/>또는 GET API"]
  B --> C["Git commit<br/>PR"]
  C --> D["CI: 정적 검사"]
  D --> E["검증 space에 PUT<br/>되읽어 비교"]
  E --> F["승인"]
  F --> G["운영에 PUT<br/>되읽어 비교"]
  G --> H["주기적 drift 검사"]
```

공식 문서가 정리한 네 단계(export, store, review, deploy)에 배포 후 검증과 drift 검사를 더했습니다([Manage dashboards as code](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code#dashboards-as-code-workflow)). dashboard를 코드로 관리하기 시작하면 Git이 유일한 원본이고, UI에서 직접 바꾼 내용은 다음 배포 때 덮어써집니다.

## 설계 결정 1. 환경이 달라도 깨지지 않는 참조

dashboard를 환경 사이에 옮길 때 가장 큰 문제는 참조입니다. dashboard는 data view와 library visualization을 ID로 참조하는데, 자동 생성된 ID는 환경마다 다릅니다. 공식 문서가 제시하는 해법은 자동화 정도가 높은 순서로 세 가지입니다.

| 방법 | 내용 | 적합한 경우 |
| --- | --- | --- |
| Terraform | provider가 환경별 ID 대응을 추적 | 이미 Terraform을 쓰는 조직 |
| ES\|QL 패널 | visualization 정의를 dashboard 안에 두고, query가 index를 직접 읽어 data view가 필요 없음 | 새로 만드는 dashboard |
| ID를 정해서 생성 | dashboard와 visualization은 `PUT`으로, data view는 `id`를 지정해 생성 | 기존 dashboard를 옮겨 오는 경우 |

외부 참조가 없는 dashboard가 가장 다루기 쉽습니다. ES\|QL로 표현하기 어려운 패널은 by value로 두고 ad hoc data view를 씁니다. library visualization은 여러 dashboard가 공유해야 할 때만 씁니다. 공유하는 순간 배포 순서(visualization 먼저, dashboard 나중)를 관리해야 합니다.

integration이 설치한 managed dashboard는 코드로 관리하지 않습니다. 고쳐 쓰려면 복제하고, 복제본을 코드로 관리합니다([03](../03-managed-assets/#integration-dashboard)).

## 설계 결정 2. API 직접 호출과 Terraform

| | Dashboards API 직접 호출 | Terraform `elasticstack_kibana_dashboard` |
| --- | --- | --- |
| 상태 | GA(9.5) | tech preview |
| 정의 형식 | API JSON. UI의 Export JSON 결과를 그대로 씀 | provider의 HCL schema. export한 JSON을 자동 변환하지 않음 |
| 기존 dashboard | export해서 바로 관리 시작 | `terraform import` 후 설정을 손으로 작성 |
| 지원 패널 | API가 지원하는 전부 | 아직 API의 모든 패널 type과 옵션을 지원하지 않음 |
| 변경 미리보기 | 스크립트로 GET 결과와 비교 | `terraform plan` |
| ID 관리 | 직접 정함 | provider가 추적 |

공식 문서는 Terraform 리소스가 처음부터 코드로 작성하는 dashboard에 적합하고, 이미 있는 dashboard를 가져오는 데는 적합하지 않다고 설명합니다([Automate with Terraform](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code#dashboards-as-code-terraform)). 분석가가 UI에서 만들고 운영팀이 배포하는 흐름이라면 API 직접 호출이 맞습니다. 아래 내용은 API 직접 호출을 기준으로 합니다.

배포 가능 시간을 정할 때는 대상 dashboard 수를 맞춘 환경에서 Terraform의 `plan` 소요 시간을 재세요. 상태를 새로 읽는 단계가 오래 걸린다면 그 시간도 작업 창에 포함합니다.

## 저장소 구조

```text
kibana-dashboards/
├── dashboards/
│   ├── web-logs-overview.json        # Dashboards API의 data 부분
│   └── checkout-latency.json
├── environments/
│   ├── staging.env                   # KIBANA_URL, SPACE
│   └── production.env
├── scripts/
│   ├── export.sh                     # GET 후 data만 저장
│   ├── deploy.sh                     # PUT 후 되읽어 비교
│   └── drift.sh                      # 운영과 Git 비교
└── .github/workflows/dashboards.yml
```

파일 이름이 곧 dashboard ID입니다. `web-logs-overview.json`은 `PUT /api/dashboards/web-logs-overview`로 배포합니다. ID는 소문자와 하이픈으로 짓습니다.

## 구현

### export

GET 응답은 `id`, `data`, `meta`로 나뉘고, 검증에 실패한 속성이 있으면 `warnings`가 더해집니다. `data`가 dashboard 정의이고, `meta`에는 생성, 수정 시각과 수정한 사용자, 내부 version이 들어 있습니다([Get a dashboard](https://www.elastic.co/docs/api/kibana/operation/operation-get-dashboard)). Git에는 `data`만 저장합니다. `meta`는 환경마다 다르고 매번 바뀌어서 diff를 어지럽힙니다.

```bash
#!/usr/bin/env bash
# scripts/export.sh <dashboard-id> [space]
set -euo pipefail
ID="$1"; SPACE="${2:-${SPACE:-default}}"
curl -sf "$KIBANA_URL/s/$SPACE/api/dashboards/$ID" \
  -H "Authorization: ApiKey $KIBANA_API_KEY" \
  | jq -S '.data' > "dashboards/$ID.json"
```

`jq -S`로 key를 정렬해서 저장하면 같은 내용이 다른 순서로 나와 생기는 diff를 막습니다.

UI에서는 dashboard의 **Export** 메뉴에서 **Export JSON**을 고르면 API가 받는 형식의 JSON을 볼 수 있습니다. 이 화면은 Stack 9.4와 9.5에서 tech preview였고 9.6에서 GA가 됐습니다. 9.6에서는 panel 하나의 JSON을 내보내는 기능과, 내려받은 JSON을 Dashboards 앱에서 가져오는 기능도 GA로 들어왔습니다. Elastic Cloud Hosted 9.6.0에서는 **Export** 메뉴에 **Export JSON**, PDF와 PNG reports, **Schedule export**가 있고, **Export dashboard as JSON** 플라이아웃에 tech preview 표시가 없습니다. 플라이아웃에는 **Copy to clipboard**, **Open in Console**, **Download JSON** 버튼이 있고, dashboard 목록에는 **Import dashboard** 버튼이 있습니다. 이때 API가 아직 지원하지 않는 패널이나 속성은 빠지고, **Unsupported properties were removed** 아래에 목록으로 표시됩니다([Export JSON](https://www.elastic.co/docs/explore-analyze/dashboards/sharing#export-dashboards)). 이 목록이 비어 있지 않으면 그 dashboard는 아직 코드로 관리할 수 없거나, 빠지는 부분을 다른 패널로 바꿔야 합니다.

![Export dashboard as JSON 플라이아웃(Elastic Cloud Hosted 9.6.0). API가 받는 형식의 JSON을 보여 주고, 복사, Console에서 열기, 내려받기 버튼이 있습니다. API로 만든 dashboard라 빠진 속성 목록은 나오지 않습니다.](../../../assets/change/dashboard-export-json.jpg)

### deploy

만드는 API는 둘입니다.

| API | ID | 쓰는 상황 |
| --- | --- | --- |
| `POST /api/dashboards` | Kibana가 새로 만듦. 호출할 때마다 새 dashboard | 공용 template에서 팀별 dashboard를 한 번 찍어 내고 이후는 각 팀이 UI로 관리할 때 |
| `PUT /api/dashboards/{id}` | 요청한 ID. 없으면 만들고 있으면 바꿈 | Git에서 관리하는 dashboard를 환경마다 같은 ID로 배포할 때. CI/CD는 항상 이쪽 |

CI/CD에서 `POST`를 쓰면 배포할 때마다 같은 dashboard가 하나씩 늘어납니다.

`PUT /api/dashboards/{id}`는 없으면 만들고 있으면 통째로 바꿉니다. 요청에 없는 패널은 지워집니다([Upsert a dashboard](https://www.elastic.co/docs/api/kibana/operation/operation-upsert-dashboard)). 일부만 바꾸는 요청은 없으니, 항상 Git의 전체 정의를 보냅니다.

```bash
#!/usr/bin/env bash
# scripts/deploy.sh <env>  예: deploy.sh staging
set -euo pipefail
source "environments/$1.env"
fail=0
for f in dashboards/*.json; do
  id="$(basename "$f" .json)"
  resp="$(jq 'if .access_control == {"access_mode":"default"} then del(.access_control) else . end' "$f" | curl -s -w '\n%{http_code}' -X PUT "$KIBANA_URL/s/$SPACE/api/dashboards/$id" \
    -H "Authorization: ApiKey $KIBANA_API_KEY" -H 'kbn-xsrf: true' \
    -H 'Content-Type: application/json' --data-binary @-)"
  code="$(tail -n1 <<<"$resp")"; body="$(sed '$d' <<<"$resp")"
  if [[ "$code" != 200 && "$code" != 201 ]]; then
    echo "FAIL $id HTTP $code: $body"; fail=1; continue
  fi
  # 응답의 warnings: 검증에 실패해 빠진 패널이나 속성
  if [[ "$(jq '.warnings // [] | length' <<<"$body")" != 0 ]]; then
    echo "WARN $id"; jq '.warnings' <<<"$body"; fail=1
  fi
  echo "OK   $id ($code)"
done
exit $fail
```

응답의 `warnings`는 검증에 실패해서 빠진 패널이나 속성을 알려 줍니다. 빠진 채로 저장된 것이므로 배포 실패로 처리합니다.

### 배포 후 검증

배포한 뒤 다시 GET해서 Git의 정의와 비교합니다. API는 요청에 없는 필드를 기본값으로 채워 저장합니다. 2026년 11월 lab(Kibana 9.5.5)에서 손으로 쓴 최소 정의를 `PUT`하고 되읽자 `options`, `filters`, `pinned_panels`, `tags`, `access_control`과 패널마다 `id`, `sampling`, `styling`, `ignore_global_filters`, metric의 `color`가 더해져 있었습니다. 그래서 손으로 쓴 정의는 아래 비교에서 항상 `MISMATCH`가 납니다.

처음 한 번은 배포한 뒤 `export.sh`로 다시 받아 커밋합니다. 그 정의를 다시 `PUT`하고 되읽으면 lab에서 한 글자도 다르지 않았습니다. 그다음부터는 export된 형태를 고치면 차이가 없어야 정상입니다.

![Dashboards API로 배포한 "Web logs overview (as code)". data view 저장 객체 없이 샘플 웹 로그를 읽어 두 metric 패널에 값이 나옵니다.](../../../assets/change/dashboard-deployed.jpg)

```bash
for f in dashboards/*.json; do
  id="$(basename "$f" .json)"
  diff <(jq -S . "$f") \
       <(curl -sf "$KIBANA_URL/s/$SPACE/api/dashboards/$id" -H "Authorization: ApiKey $KIBANA_API_KEY" | jq -S '.data') \
    || { echo "MISMATCH $id"; exit 1; }
done
```

패널이 실제로 데이터를 보여 주는지는 API로 알 수 없습니다. 대상 환경에 index가 없거나, ES\|QL query가 그 환경의 필드와 맞지 않으면 빈 패널이 됩니다. 패널마다 쓰는 ES\|QL query를 `_query` API로 대상 환경에서 한 번씩 실행해 보는 smoke test를 두면 이 경우를 잡을 수 있습니다.

### CI pipeline

```yaml
# .github/workflows/dashboards.yml
name: dashboards
on:
  pull_request:
    paths: ['dashboards/**']
  push:
    branches: [main]
    paths: ['dashboards/**']

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: JSON 형식과 필수 필드
        run: |
          for f in dashboards/*.json; do
            jq -e '.title and (.panels | type == "array")' "$f" > /dev/null || { echo "invalid: $f"; exit 1; }
            n=$(jq '[.panels[] | (.panels // [.]) | length] | add // 0' "$f")
            [ "$n" -le 1000 ] || { echo "too many panels: $f ($n)"; exit 1; }
          done

  staging:
    needs: validate
    runs-on: ubuntu-latest
    environment: staging
    steps:
      - uses: actions/checkout@v4
      - run: ./scripts/deploy.sh staging
        env: { KIBANA_API_KEY: '${{ secrets.KIBANA_API_KEY_STAGING }}' }
      - run: ./scripts/verify.sh staging
        env: { KIBANA_API_KEY: '${{ secrets.KIBANA_API_KEY_STAGING }}' }

  production:
    if: github.ref == 'refs/heads/main'
    needs: staging
    runs-on: ubuntu-latest
    environment: production   # 승인자를 지정한 환경
    steps:
      - uses: actions/checkout@v4
      - run: ./scripts/deploy.sh production
        env: { KIBANA_API_KEY: '${{ secrets.KIBANA_API_KEY_PROD }}' }
      - run: ./scripts/verify.sh production
        env: { KIBANA_API_KEY: '${{ secrets.KIBANA_API_KEY_PROD }}' }
```

PR에서는 정적 검사와 검증 space 배포까지만 하고, main에 merge되면 승인을 거쳐 운영에 배포합니다. 운영 Kibana가 폐쇄망에 있으면 GitHub-hosted runner 대신 내부망의 self-hosted runner를 씁니다.

### 배포 계정

API key는 배포 대상 space의 Dashboard 권한만 가진 전용 계정에서 만듭니다. 사람 계정의 key를 쓰면 `meta.updated_by`가 그 사람으로 기록되고, 그 사람이 떠나면 key도 사라집니다([01의 CI/CD 계정 설계](../01-change-map/#cicd-계정-설계)). 환경마다 key를 따로 두고 만료와 교체 일정을 정합니다.

### 롤백

롤백은 `git revert` 후 같은 pipeline으로 배포하면 됩니다. 운영에서 급히 되돌려야 하면 이전 커밋의 JSON을 `PUT`하면 됩니다. dashboard를 지울 때는 Git에서 파일을 지우는 것만으로는 운영에서 사라지지 않습니다. 삭제는 `DELETE /api/dashboards/{id}`를 따로 실행하거나, 배포 스크립트가 Git에 없는 관리 대상 dashboard를 지우게 만듭니다. 후자라면 관리 대상을 tag나 ID 접두어로 분명히 구분해서, 사람이 만든 dashboard를 지우지 않게 합니다.

## drift 검사

운영에서 누군가 UI로 dashboard를 고치면 Git과 달라집니다. 정기적으로 비교합니다.

```bash
# scripts/drift.sh production
source "environments/$1.env"
for f in dashboards/*.json; do
  id="$(basename "$f" .json)"
  live="$(curl -sf "$KIBANA_URL/s/$SPACE/api/dashboards/$id" -H "Authorization: ApiKey $KIBANA_API_KEY")"
  if ! diff -q <(jq -S . "$f") <(jq -S '.data' <<<"$live") > /dev/null; then
    echo "DRIFT $id updated_at=$(jq -r '.meta.updated_at' <<<"$live") updated_by=$(jq -r '.meta.updated_by' <<<"$live")"
  fi
done
```

`meta.updated_by`는 사용자 프로필 ID입니다. 누가 고쳤는지 따라가려면 Kibana audit log의 `saved_object_update` 이벤트와 같이 봅니다.

drift를 발견했을 때의 정책은 미리 정합니다([01의 UI 변경 정책](../01-change-map/#source-of-truth를-정한다)).

| 정책 | drift를 발견하면 | 막는 장치 |
| --- | --- | --- |
| UI 변경 금지 | 다음 배포로 덮어씀. 변경한 사람에게 PR로 다시 올리도록 안내 | 운영 space의 Dashboard 권한을 읽기로, dashboard에 `write_restricted` 접근 모드 |
| UI 변경 되가져오기 | export해서 PR을 자동으로 만들고 리뷰 | drift 검사를 배포 직전에도 실행해서, 되가져오지 않은 변경이 있으면 배포를 멈춤 |

예를 들어 두 dashboard를 함께 배포하면 한쪽의 UI 수정이 다른 쪽의 변경과 함께 덮일 수 있습니다. 배포 직전에 대상 전체와 승인된 정의의 차이를 확인하세요.

## 운영 중 주의할 점

- 시간 범위: dashboard 정의에 `time_range`를 넣으면 dashboard와 함께 저장되고, 열 때마다 그 시간 범위로 바뀝니다. 빼면 시간 범위를 저장하지 않는 dashboard가 되어, 사용자가 보던 시간 범위를 그대로 씁니다. lab(Kibana 9.5.5)에서 `time_range` 없이 `PUT`한 dashboard는 saved object의 `timeRestore`가 `false`였고, 넣은 dashboard는 `true`였습니다. UI의 **Store time with dashboard**를 끈 것과 같습니다.
- 지원되지 않는 패널: Maps 패널이 있는 dashboard는 API로 쓸 수 없습니다. 그 dashboard는 saved objects NDJSON으로 관리하거나, 지도 패널을 다른 패널로 바꿉니다.
- drilldown과 links 패널이 다른 dashboard를 ID로 가리키면 그 dashboard도 같은 ID로 배포돼야 합니다. 배포 대상 목록에 같이 넣습니다.
- 여러 dashboard가 공유하는 library visualization은 Visualizations API로 먼저 배포하고, dashboard를 나중에 배포합니다.
- tag는 ID로 참조됩니다. tag도 같은 ID로 환경마다 만들거나, tag 없이 운영합니다.
- 큰 dashboard 하나보다 작은 dashboard 여러 개가 리뷰와 배포 모두 쉽습니다.

## 배포 성공과 원상 복구를 따로 확인하기

Kibana 9.6.0에서 API 키로 배포했을 때 기본 `access_control`을 명시한 예비 요청은 HTTP 500이었습니다. 정확히 기본값인 경우에만 전송에서 빼고, 제한된 접근 설정은 그대로 둡니다. 다른 space에서 같은 ID로 PUT하면 두 회차 모두 409가 났습니다. 독립 복사본에만 대상별 ID를 부여했습니다.

두 쌍 모두 배포 후 drift 종료 코드가 0, 제목을 직접 바꾼 뒤 1, 다시 PUT(200)하고 검증한 뒤 0이었습니다. 1이면 로그에서 실제 차이와 요청 오류를 구분하세요. 의도된 변경은 Git에 반영하고 나머지만 재배포하세요. 단일 예제의 정의 비교이며 패널 렌더링과 제한된 ACL은 시험 범위 밖입니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [objects1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/objects1.json) · [objects2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/objects2.json) · [objects-pilot.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/objects-pilot.json) · [objects-conflict.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/objects-conflict.json)

## 정리

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**운영 환경에만 있는 문서가 배포한 dashboard에 나타나는지 확인하세요.**

문서 ID와 시각으로 조회하세요. 화면이 열려도 문서가 보이지 않으면 dashboard가 참조하는 data view ID와 Git에 기록한 변경분을 대조하세요.

</aside>

| 결정할 것 | 권하는 기본값 |
| --- | --- |
| 도구 | Dashboards API 직접 호출. 이미 Terraform을 쓰고 새로 작성하는 dashboard라면 Terraform 검토 |
| 패널 | ES\|QL 패널이나 by value 패널로 외부 참조 없이 |
| ID | 파일 이름 = dashboard ID, 사람이 읽을 수 있게 |
| 저장 형식 | GET 응답의 `data`를 key 정렬해서 |
| 배포 | `PUT` 후 `warnings` 확인, 되읽어 비교 |
| 운영 UI 변경 | 금지가 기본. 배포 직전 drift 검사 |
| 계정 | 환경별 전용 API key, 대상 space 권한만 |

## 참고 문서

- [Manage dashboards as code](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code)
- [Create dashboards programmatically](https://www.elastic.co/docs/explore-analyze/dashboards/create-dashboards-programmatically)
- [Export and share dashboards](https://www.elastic.co/docs/explore-analyze/dashboards/sharing)
- [Import a dashboard](https://www.elastic.co/docs/explore-analyze/dashboards/import-dashboards)
- [Dashboards API reference](https://www.elastic.co/docs/api/kibana/group/endpoint-dashboards)
- [Upsert a dashboard](https://www.elastic.co/docs/api/kibana/operation/operation-upsert-dashboard)
- [elasticstack_kibana_dashboard resource](https://registry.terraform.io/providers/elastic/elasticstack/latest/docs/resources/kibana_dashboard)
- [Kibana dashboards as code: GitOps with Terraform](https://www.elastic.co/search-labs/blog/kibana-dashboards-as-code-terraform-api)
