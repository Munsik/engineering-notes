# 06. Dashboard CI/CD

[9.6.0 후속 실험](../../replay/) · API 키로 스크립트를 두 번 실행했습니다. 정확히 기본 ACL만 PUT에서 생략합니다. 같은 ID의 space 간 충돌(409)과 제목 변경에 따른 drift도 기록했습니다. GitHub Actions 배포 자체는 실행하지 않았습니다.

Kibana Dashboards API(9.5 GA)로 dashboard를 Git에 두고 배포하는 예시입니다. 스크립트가 보내는 `PUT`, `GET` 요청은 2026년 11월 30일 Elastic Cloud Hosted 9.5.5 lab에서 같은 순서로 호출해 확인했고, 스크립트 자체는 `bash -n`과 ShellCheck로 문법만 검사했습니다.

예시 dashboard는 `export.sh`로 받은 형태(GET 응답의 `data`, key 정렬)입니다. 손으로 쓴 최소 정의를 배포하면 Kibana가 기본값 필드를 채워 저장하므로 `verify.sh`와 `drift.sh`가 항상 차이를 보고합니다. 새 dashboard는 한 번 배포한 뒤 `export.sh`로 다시 받아 커밋합니다. lab에서 export된 정의는 `PUT` 후 되읽어도 그대로였습니다.

같은 Kibana의 다른 space에 같은 ID로 `PUT`하면 409 conflict가 납니다. `staging`과 `production`이 한 Kibana의 space라면 dashboard ID를 환경마다 다르게 둡니다.

| 파일 | 하는 일 |
| --- | --- |
| [`dashboards/web-logs-overview.json`](dashboards/web-logs-overview.json) | 예시 dashboard. data view 참조 없이 `data_view_spec`으로 자체 완결. 형식은 공식 튜토리얼의 API 예시를 따름 |
| [`environments/staging.env.example`](environments/staging.env.example) | 환경별 `KIBANA_URL`, `SPACE` |
| [`scripts/export.sh`](scripts/export.sh) | GET 응답의 `data`만 key 정렬해 저장 |
| [`scripts/deploy.sh`](scripts/deploy.sh) | `PUT`으로 배포. HTTP 오류나 `warnings`가 있으면 실패 |
| [`scripts/verify.sh`](scripts/verify.sh) | 배포 뒤 되읽어 Git 정의와 비교 |
| [`scripts/drift.sh`](scripts/drift.sh) | 운영과 Git의 차이, 마지막 수정 시각과 사용자 |
| [`github-actions.yml`](github-actions.yml) | `.github/workflows/`에 넣어 쓰는 workflow 예시 |

`environments/*.env.example`을 `staging.env`, `production.env`로 복사해 값을 바꿔 씁니다. 파일 이름이 dashboard ID입니다. 필요: bash, curl, jq. 환경 변수 `KIBANA_API_KEY`는 CI secret으로 넣습니다.

예시 dashboard는 Kibana 샘플 웹 로그(`kibana_sample_data_logs`)를 씁니다. 대상 환경에 샘플 데이터를 설치하면 패널에 값이 나옵니다.
