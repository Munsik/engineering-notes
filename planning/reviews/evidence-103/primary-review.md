# 12월 20일 추가 원전 대조와 재현 기록

[한국어와 영어 원고](https://github.com/Munsik/engineering-notes/tree/684c34a703c01a09c56c06909e0269bf7fbfcec1/src/content/docs) · [검토표](matrix.tsv) · [기존 원전 대조](../sources-103.md) · [증거 원본 목록](records.tsv) · [검산 코드](../../../labs/editorial-103/provenance/records.py)

## 이번에 추가로 확인한 범위

기술 원고 67편과 보안 탐지 첫 글에서 직접 링크한 데이터 파일 137개를 각 링크의 리비전에서 읽었다. main은 기준 브랜치의 `8261b4a`로 고정했다. 폴더만 링크한 실험과 대조 자료 38건은 이전 검토 커밋 `4c48bfe`에서 읽었다. 총 175개 경로에 서로 다른 Git 파일 객체는 173개다. 같은 파일을 다시 읽은 것을 독립된 반복으로 세지 않았다.

[목록](records.tsv)의 article은 직접 연결한 파일이고 review는 이번에 추가로 고른 증거다. count는 JSON 객체의 최상위 키 수, 배열 길이, 줄 단위 JSON의 레코드 수, 표의 머리글을 제외한 물리적 줄 수, 그 밖의 텍스트 줄 수 중 하나다. 이 열을 실험 횟수로 쓰지 않는다. 152개 JSON과 줄 단위 JSON 10개를 파싱했고 표 11개와 절차 문서 2개를 구별했다. 실험 코드와 환경, 현재 남은 기록은 [편별 대조](technical.tsv)를 같이 본다.

## 한영판의 주요 수정

| 원고 | 원전에서 확인한 차이 | 원고에서 달라진 판단 |
| --- | --- | --- |
| 변경 06 | [예제 인덱스와 패널](../../../labs/editorial-103/provenance/README.ko.md). 직접 만든 두 패널은 설치된 인덱스를 가리킨다. | 비어 있는 화면은 배포 실패로 단정하기 전에 공간과 조회 권한부터 본다. 패널의 실제 조회 성공은 배포 응답에서 알 수 없다. |
| 변경 07 · 운영 01 | [인증서 교체](https://www.elastic.co/docs/deploy-manage/security/updating-certificates)의 기존 연결 주의사항과 [조회 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ssl-certificates)의 JRE 및 저장소 예외. | 만료 때 모든 연결이 동시에 종료된다고 쓰지 않았다. 노드에 맞는 인증서와 실제 새 연결에서 제시하는 인증서를 비교한다. |
| 변경 07 · 운영 01 | [라이선스 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-license-get)의 시작 직후 404와 [갱신](https://www.elastic.co/docs/api/elasticsearch/operation/operation-license-post)의 기능 축소 확인 절차. | 404를 만료 판정에서 분리하고 기능이 줄어들 때 승인하기 전에 영향을 확인한다. 30일은 예시다. |
| 운영 01 | [Hosted와 Serverless 지원 리전](https://www.elastic.co/docs/deploy-manage/monitor/autoops/ec-autoops-regions), [자체 구축 구독 범위](https://www.elastic.co/docs/deploy-manage/monitor/autoops/cc-autoops-as-cloud-connected), [지표 저장 리전](https://www.elastic.co/docs/deploy-manage/monitor/autoops/cc-autoops-metrics-storage-locations). | Hosted의 서울 지원을 Cloud Connect 지표의 서울 저장으로 확대하지 않는다. 리전 목록과 반출 기준을 확인한다. |
| 탐지 02 | [정책·분 집계](../../../labs/editorial-103/notifications.py). 97회 호출에 서비스·분 조합이 90개여도 54분의 관측은 4건 또는 8건이 될 수 있다. | 원본 호출·수신 ID가 있어야 중복을 판정한다. [Universal Alerting 알림](https://www.elastic.co/docs/explore-analyze/alerting/esql/setup)의 Enterprise 조건은 규칙 조회와 구별했다. |
| 이상 탐지 07 | [Linux 9.5.5](https://github.com/elastic/kibana/blob/v9.5.5/x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules/security_linux/ml/v3_rare_process_by_host_linux_ea.json), [Linux 9.6.0](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules/security_linux/ml/v3_rare_process_by_host_linux_ea.json), [Windows 9.6.0](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules/security_windows/ml/v3_rare_process_by_host_windows_ea.json)에서 bucket_span과 influencers를 대조했다. | Linux 45분과 Windows 2시간을 구분한다. Linux 9.6.0은 user.id 대신 실행 파일과 인자를 기록한다. 새벽 3시는 교대나 출장으로도 설명될 수 있는 예시다. |
| 이상 탐지 08 | 통합 작업의 반환 건수와 최고 점수는 같았다. 상위 5개에서 시각 1797069600000, 탐지기 0의 두 점수는 77.05267과 84.73632였다. | 80점 이상이라는 가정에서 보관한 5건 중 대상은 4건과 5건이다. 전체 118건의 기준 초과 건수나 편차 원인을 단정하지 않는다. |
| 검색 06 | [당시 수집기](https://github.com/Munsik/engineering-notes/blob/96f74870e018d9a5658c70aa3fb4a738cc7e42ce/labs/search/retrieval-layer/run_in_kibana.js#L136-L140)의 19번째와 두 중앙 관측값의 평균. | 이전 EIS 시간은 19번째로 남긴다. 별도 로컬 실험의 두 중앙 관측값으로 대체하지 않는다. |
| 검색 11 | [기존 재조회](../../../labs/search/agent-traces/results/recheck-9.6.0.json)에는 원래 대화별 지속 시간이 없다. | 가상 대화별 100건과 중복 포함 119행의 p95 차이를 설명했다. 실제 대시보드 백분위 계산 방식으로 일반화하지 않는다. |
| 보안 탐지 01 | [원본 사례](../../../labs/security-detection/results.csv)의 I5와 [네 예약 룰](../../../labs/replay/results/siem.json)의 조건을 독립적으로 대조했다. | 승인 조회에 실패하면 추가 확인한다. 예외 없는 금지와 전송 성공을 별도로 입증하면 즉시 조사한다. 두 판 모두 3분 뒤 같은 계정으로 보낸 같은 파일이다. |

## 예제 및 이용 조건

변경 06과 이상 탐지 07·08에서 [설치 코드, 원본 해시, 사용 범위, 작성자 자료](../../../labs/editorial-103/provenance/README.ko.md)를 확인했다. 두 태그의 고지·설치 코드·압축 파일 6개, 작업과 데이터 피드 72개를 다시 내려받아 대조했다. 설치 코드의 선택 라이선스를 원본 데이터 재배포 허락으로 해석하지 않는다. 저장소에서 다시 배포하는 범위와 [그림 이력](../asset-sources.md)에 한해 C17과 C28을 검토했다. 전체 샘플을 별도 매체에 넣으려면 이용 조건을 다시 확인해야 한다.

[자체 구축](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud)의 구독표에서 Dashboards 행과 API 키 관리·공간 권한은 별도다. 이상 탐지와 기본 작업은 두 표 모두 Platinum과 Enterprise에 표시된다. 탐지 경보 억제도 두 표에서 Platinum과 Enterprise에 표시된다. Entity Analytics의 위험 점수는 자체 구축에서 Platinum과 Enterprise, Hosted에서 Enterprise에 표시된다. [Logstash의 Elastic integration 필터](https://www.elastic.co/docs/reference/logstash/plugins/plugins-filters-elastic_integration)는 활성 Enterprise 구독이 필요하다. 특정 시험의 Trial을 구독 조건의 근거로 쓰지 않는다.

## 반복 조건과 판정

[검산 코드](../../../labs/editorial-103/provenance/records.py)는 아래 비교의 핵심 응답을 직접 연다. [실행 절차](../../../labs/replay/README.md)와 [통제 실험](../../../labs/controlled/README.md)을 함께 본다. 같은 합계를 다시 계산한 횟수는 새 시험 횟수에 넣지 않았다. 여기서 통과한 동작이 원고 전체의 모든 이전 실측을 덮지 않는 경우 C12·13을 남겼다.

| 글 | 같은 입력에서 대조한 두 회차와 차이 | 적용 한계 |
| --- | --- | --- |
| 접근 01·03·04 | 9.6.0 권한 두 조합의 문서 ID는 매번 0·2와 0·1·2·3이었다. 키를 무효화하면 401이었다. 별도 만료 실험의 마지막 200은 2.569초와 2.587초, 첫 401은 3.079초와 3.099초다. 감사 시험은 두 번 모두 요청 22개와 허용 목록으로 추린 이벤트 34개였다. | 폴링 시각을 만료의 정확한 순간으로 해석하지 않는다. 허용 이벤트 수와 문서 수를 구분한다. 예약 실행 교체를 별도로 확인한다. |
| 변경 02·04 · 운영 01·02·10 | 새 9.6.0 Basic 노드 두 대를 순차 실행했다. 요청 43건씩의 순서·본문·상태를 대조했다. 형식이 맞지 않는 쓰기는 400, 템플릿만 원복해도 400, 새 세대에 쓰면 201이었다. 기본 샤드 미할당 시 부분 조회 허용은 200 및 실패 1개, 금지는 503이었다. | 빈 인덱스를 사용했다. 운영 데이터 유실률이나 복구 시간은 확인하지 않았다. 이전 백업과 실제 복원 여부는 이 시험만으로 확인되지 않는다. |
| 변경 03·05·06 | 두 회차 모두 proof_marker 필드는 세 세대 가운데 두 번째에만 있었다. 두 공간의 같은 ID로 배포하면 매회 409였다. 대상 ID를 분리하고 제목 변경 전·후·재배포 뒤의 차이 검사 종료 코드는 두 번 모두 0, 1, 0이었다. | 파일럿의 500은 단독 관측이다. 독립 배포 409와 다르다. 패널 렌더링, 제한된 접근 제어, 예약 경보 수신은 확인하지 않았다. |
| 변경 08·10 | 두 번 모두 업그레이드 뒤 UUID가 같고 순번 0~11이 복원됐다. 원격 재색인은 매회 첫 요청 4,500건 생성, 다음 요청 0건 생성과 버전 충돌 4,500건이었다. | 버전 충돌을 갱신 성공으로 세지 않는다. 건수만으로 금액의 일치 여부를 판정하지 않는다. |
| 수집 01·07 | 같은 입력 16,000건을 7개 경로에서 두 번씩 처리하고 그중 4개 경로는 정지 조건도 두 번씩 확인했다. 22개 파일에서 고유 순번 16,000개, 누락과 추가 0건이었다. 일반 조건의 balanced는 3.7471초와 2.3001초, throughput은 1.3762초와 1.3774초였다. | 첫 16,000건 관측까지의 시간이다. 순간 CPU 비율을 같은 입력의 총 CPU 시간으로 해석하지 않는다. 외부 벤치마크는 여기서 재실행하지 않았다. |
| 수집 02·04·06 | 처리 실패 시험은 매회 300건 중 60건을 복구해 300건이 됐지만 user.name이 있는 문서는 270건이었다. 별도 UDP 시험은 매회 64건을 보냈다. 실제 수신 버퍼 8,192바이트에서 9건 수신과 오류 55건, 262,144바이트에서 64건 수신과 오류 0건이었다. 중복 비율 계산은 분모가 0일 때 두 번 모두 null이었다. | 발송, 커널 수신, 출력 확인과 최종 검색 가능 여부는 다른 단계다. UDP 한 노드의 값을 다른 OS의 보장치로 사용하지 않는다. |
| 이상 탐지 01~05 | Hosted 두 회차에서 각각 작업 5개가 입력 4,032건씩을 처리했다. 저장된 다섯 결과 묶음은 12·4·1·3·5건으로 회차별 차이가 없었고, 각 결과의 count와 보관 배열 길이를 확인했다. | 탐지 기록이며 통지 수나 실제 업무 손실을 나타내지 않는다. 운영 메모리 상한이나 용량 증설 소요 시간은 별도다. |
| 이상 탐지 07·08 | 기본 비교는 16개 작업씩 두 번 실행했다. 입력 시작 시각에서 492시간째의 최고 점수를 다시 계산했다. 06의 다른 23시간 중 25점 이상인 시간은 3개에서 0개가 됐다. 11의 예측 문서는 6건이고 마지막 예측은 149.29였다. 별도 통제 시험은 정상·약한 변화·강한 변화마다 14개씩 두 번, 조건별 입력 해시를 대조했다. 08은 별도 설치가 아니라 같은 샘플로 작업을 새로 만들었다. | 합성 실험 점수는 제공 작업의 보장치가 아니다. 08의 이전 Hosted 9.5.5 화면과 달력 설정 전체를 재실행한 것은 아니다. |
| 이상 탐지 10 · 운영 06·08 | 정탐은 판정한 세 건 중 두 건(66.7%)이고, 판정 완료율은 전체 다섯 건 중 세 건(60%)이다. 별도 미결 두 건의 정탐 비율은 분모가 0이므로 null이다. 재시작 두 회차의 허용·제한·초기화 시험에서 둘째 질의의 HTTP 상태는 200·400·200이었다. 복구 뒤 두 인덱스는 각각 800건이었다. | 800건이라는 합계로 내용의 동일성을 주장할 수 없다. |
| 검색 01 | 두 회차에서 일곱 표현의 정렬한 순번이 모두 같은 677개였다. | 합성 로그와 해당 필드 분석 조건에 한정한다. 질의 언어의 일반적 등가성은 확인하지 않았다. |
| 보안 탐지 01 | 피해 10건, 그 밖의 사례 10건의 실제 라벨을 조건별로 다시 세었다. 승인 불일치, 열람 추가, 별도 금지 위반을 포함한 조건에서 정탐은 각각 7·3·8건, 오탐은 모두 1건이다. 금지 조건을 넣은 1분 주기 룰 4개의 원본 ID는 각 회차의 KQL 결과와 같았다. | E5·E7의 수신 계정 상태는 발신 기록에서 구분되지 않는다. 전송 접수·완료·기록 부재를 구별한다. 실제 정보 유출은 발생시키지 않았다. |

### 보안 자료를 다시 읽은 범위

- [Mandiant 조사](https://cloud.google.com/blog/topics/threat-intelligence/unc5537-snowflake-data-theft-extortion), [미 법무부 발표](https://www.justice.gov/usao-ndca/pr/former-google-engineer-found-guilty-economic-espionage-and-theft-confidential-ai), [OWASP ASI02](https://genai.owasp.org/agentic-applications-2026/asi02-tool-misuse-and-exploitation/)를 사건 사실, 재판에서 제시된 증거, 설계 권고로 각각 읽었다. 첫 시도 성공과 5회 실패는 가정이다. [미리 보기](https://www.elastic.co/docs/solutions/security/detect-and-alert/validate-and-test-rules)와 예약 실행, [경보 억제](https://www.elastic.co/docs/solutions/security/detect-and-alert/alert-suppression)와 전송 차단을 구분했다.
- [Yang 외 표 4](https://www.usenix.org/system/files/usenixsecurity24-yang-limin.pdf)의 원인 미상 3,422,763건은 23.72%다. [MITRE 자료 2쪽](https://insiderthreat.mitre.org/wp-content/uploads/2024/06/MITREInTResearchSolutions-CyberUAM2023Analyses-24-1647_2024-05-24.pdf)의 5,957,005개와 13개는 행동 순서다. [Doodson 외](https://www.sciencedirect.com/science/article/abs/pii/S0167404826003561)는 공개된 초록과 요점의 154명 및 단독 단서의 한계만 인용했다. [호주 지침](https://www.cyber.gov.au/publication/priority-logs-for-siem-ingestion-practitioner-guidance)은 로그 수집 우선순위를 검토하는 자료다. 세 주소의 자동 수집 실패 이력은 지우지 않았다.
- 세 사례의 기록과 [인접 원고 대조](../security-editorial-01-36.md), [판정 경로](paths.tsv)를 다시 검토했다. 기존 승인과 별도 금지의 순서를 혼동하면 I5를 놓치므로 양쪽 문단에서 조건을 명시했다. 업무 책임자는 예외 없는 금지 여부를, 분석가는 승인 이력과 수신 시각을 확인해야 한다. 승인 이력 장애만으로 정상이나 위반을 확정하지 않는다. 도구 실행 전 제한은 설계안이며 외부 발송을 시험하지 않았다.

## 검색 10 · 기준을 고정한 재검산

[Agent Builder](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/get-started) · [Workflows](https://www.elastic.co/docs/explore-analyze/workflows) · [모델 지정 방식](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps) · [입력 생성기](../../../labs/search/retrieval-layer/corpus.py) · [배포 요청](../../../labs/search/rag-eval/build.py) · [보관 자료](../../../labs/search/rag-eval/results/ech-9.6.0.json)

일반 Agent Builder와 Workflows의 Stack 정식 지원 표시는 각각 9.3과 9.4부터다. AI 단계의 개별 기능과 기본 모델 선택은 버전에 따라 다르다. 이 시험은 Hosted 9.6.0에서 수행했다. `ai.prompt`의 모델 선택에는 최상위 `connector-id`를 쓰며 `ai.agent`에는 `inference-id`도 쓸 수 있다. 기존 재채점 템플릿은 요청한 값을 실행 결과인 것처럼 저장했다. 수정한 두 템플릿과 생성한 요청은 입력값과 단계 출력의 커넥터 ID를 구분한다. 9.6.0에 새 템플릿을 등록하거나 유료 모델을 다시 호출한 결과가 아니다.

[검산](../../../labs/editorial-103/provenance/records.py)은 18개 가상 문서와 65개 절을 재구성해 대조한다. 답이 있는 30문항의 참조는 35개이고 중복을 빼면 30개 절이다. 나머지 6문항은 정답 절이 없다. 시작 설정과 워크플로 요청은 생성기 출력과 대조한다. 배포 시각, 실행 ID 및 모델 응답까지 복원하지 않는다.

아래 표의 단위는 36문항 중 수동 판정과 일치한 문항 수다. 자동·수동 중 한쪽만 부정으로 판정한 문항 수를 36에서 뺀다. 왼쪽에서 오른쪽으로 자동 채점 조건을 바꿨다. 각 행의 수동 라벨은 고정했다.

| 구성 | 수동 라벨 | GPT-5.2 기준 답만 | GPT-5.2 인용문 포함 | Gemini 기준 답만 | Gemini 인용문 포함 |
| --- | --- | ---: | ---: | ---: | ---: |
| base | 정답 여부 | 30 | 29 | 21 | 30 |
| base | 근거 여부 | 29 | 34 | 26 | 35 |
| flash | 정답 여부 | 35 | 35 | 30 | 34 |
| flash | 근거 여부 | 34 | 34 | 29 | 35 |

- 원문과 채점 지시가 동시에 달라졌다. 정답 기준에서 GPT-5.2의 base 일치 수는 오히려 한 건 감소했다. 단일 요인 효과나 보편적 개선으로 해석하지 않는다.
- q17의 요약 한 줄과 문항 ID가 충돌한다. 기준 답만 준 GPT-5.2와 Gemini의 거절 목록에 모두 q17이 있다. 전체 사유는 복원할 수 없다. Sonnet 5는 기준 답만 준 회차의 문항별 판정 자료가 부족해 이 표에서 뺐다.
- 커넥터별 답변 단계 수는 148+36=184건이고 입력 토큰이 있는 단계 집계는 146건이다. 개별 실행 ID로 두 집단을 대조하지 못해 차이 38건의 원인을 확정하지 않았다. 기존 요약은 수정하지 않았다.

## 검색 11 · 설정과 관측값의 구분

[추적 설정](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/collect-traces) · [경보 예제](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/create-alerts) · [대시보드](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/agent-traces-dashboard) · [제공 버전](availability.tsv)의 237~239번

- 9.5.5부터 개별 스페이스의 다음 대화 차례에 적용되는 설정을 확인했다. 기본 제공 도구의 이름과 사용자 정의 도구의 이름, 대화 ID와 사용자 식별 정보, 메시지 본문을 구분했다. ID 하나를 확인하려고 대화 내용 수집을 켤 필요는 없다. 변경 전 기록은 바뀌지 않는다.
- 대시보드의 성공률은 도구 호출 기록 186개에서 오류 2개를 뺀 184/186이다. 실행 전 인자 오류 두 건이 빠진 이유를 본문에 적었다. 1시간 범위와 1분 간격을 적용한 두 규칙은 각각 첫 다섯 번에 신규 1회와 활성 5회를 남겼다. [당시 집계](../../../labs/search/agent-traces/results/ech-9.6.0.json)와 [재조회](../../../labs/search/agent-traces/results/recheck-9.6.0.json)의 시작과 종료를 비교했다. 수신 횟수를 추론하지 않는다.

## 이상 탐지 01·02 · 분석 단위와 데이터 지연

- [작업 생성](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)에서 정한 분석 구간과 탐지 함수, 분할 필드는 고정된다. [수정 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)에서는 기존 탐지기 번호로 설명과 규칙을 변경할 수 있다. [일반적인 인플루언서 수](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started)와 Linux·Windows의 서로 다른 기본 작업을 구분했다.
- [최소 데이터와 권장 이력](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting)을 구분했다. 주기성이 있는 시계열에 대한 ‘3주 초과’는 모형 학습의 경험칙이다. 경보를 켜기 전 정상 구간과 알려진 장애 구간의 결과를 따로 확인한다. [드문 이벤트](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions)의 권장 예시와 다른 Windows 작업의 2시간 설정을 함께 실었다.
- [데이터 피드 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed)와 [지연 검사](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-delayed-data-detection)에서 분석 구간, 조회 지연, 뒤를 돌아보는 범위, 그 검사를 실행하는 주기를 분리했다. [집계 조건](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation)의 시간 간격과 조회 주기, 필터를 쓰거나 건수 필드가 맞지 않을 때의 지연 검사 한계를 대조했다.
- [9.6.0 두 회차](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-ml.json)의 반환 순서를 시각순으로 바꿨다. 각 회차의 지연은 200, 207, 203, 60, 56, 52, 59, 55, 51, 58, 54, 50ms 순이다. 첫 세 값의 평균은 203.33ms, 전체 평균은 92.08ms다. 5분·15분·1시간 구간의 최고 점수는 각각 94.89, 94.89, 92.49다. 두 번째 탐지기를 추가하면 같은 시각에 26건이라는 평균 오류 값도 별도 레코드로 남았다. [검산 코드](../../../labs/editorial-103/provenance/records.py)는 각 회차의 모든 확정값과 시간 경계, 두 탐지기 번호를 확인한다.

[화면 검사](../../../labs/editorial-103/provenance/viewport.cjs)는 빌드된 원고 206개를 Chrome의 320px·1280px 화면에서 연다. 언어와 문서 폭, 핵심 판단 링크를 눌렀을 때 대상이 화면 안에 들어오는지 확인한다. 외부 주소를 호출하지 않는다. 이 검사 결과로 독자의 이해도를 판단할 수는 없다.
