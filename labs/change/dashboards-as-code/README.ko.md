# 대시보드 배포 예제

[English](README.md)

이 디렉터리를 별도 저장소 루트로 사용하는 예제다. 자체 관리형 Kibana 9.6.0, Bash, curl, jq가 필요하다. [정의](dashboards/web-logs-overview.json)는 대상에 설치한 Web logs를 참조한다. [과거 실행](../../replay/)의 API 키 테스트와 [새 시간 범위 실험 및 읽기 검사](../dashboard-time/)는 별개다. Hosted 9.5.5의 요청은 요약만 남았다. 이 워크플로를 GitHub에서 실행하지 않았다.

환경 예시에서 .example을 빼고 URL과 공간을 지정한다. 서로 다른 배포를 가정한다. 키는 파일에 넣지 않는다. 기존 정의를 읽을 때는 KIBANA_URL과 KIBANA_API_KEY를 제공하고 작업 사본에서 `./scripts/export.sh web-logs-overview staging`을 실행한다. 경고가 없는 경우 해당 파일을 교체하므로 먼저 변경을 보관한다. 기본 접근 설정만 전송에서 빼는 것은 과거 예제의 처리 방식이다. 접근 정책 변경에는 사용하지 않는다.

[워크플로 예제](github-actions.yml)는 기존 ID 갱신용이다. PR은 정적 검사만 수행한다. main 반영 뒤 검증 환경 배포와 비교를 거친다. 운영 승인자를 별도로 구성하고 KIBANA_API_KEY_STAGING, KIBANA_API_KEY_PROD를 환경별 비밀로 둔다. LAST_DEPLOYED_SHA에는 마지막으로 검증한 운영 커밋 전체 해시를 기록한다. 최초 등록이나 파일 추가·삭제는 별도 검토한다. 기준이 없으면 중단한다.

`./scripts/drift.sh production released/dashboards`는 직전 배포본과 비교한다. 일치할 때만 `./scripts/deploy.sh production` 후 `./scripts/verify.sh production`으로 후보와 비교한다. 운영 조회까지 확인한 후 LAST_DEPLOYED_SHA를 새 커밋으로 갱신한다. 비교와 쓰기 사이에 다른 편집이 가능하므로 변경 창을 통제한다. 여러 파일을 쓰다가 중단되면 각 ID를 다시 읽는다.
