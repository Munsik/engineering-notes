# 수집 중단과 통지 누락을 판단할 때 무엇을 세는가

2026-12-25 KST. 01:30:56 시작. PR 5abb81c. GitHub가 표시한 PR 기준 8261b4a와 main을 따로 확인했다. 최초 main dcd1bea에서 363dd28로 이동하자 통합을 멈추고 변경 경로를 다시 대조했다. 게임과 메뉴 변경은 두 원고·검토 기준·실험에 닿지 않으며 별도 트리에서 충돌 여부를 확인했다. 이전 검토에 쓰인 main 자료의 경로와 내용을 재확인했다. [직전 본문](pr100-history-5abb81c.md)과 [인계 이력](handoff-7f1a678.md)을 유지했다. 인계 리뷰의 제목과 커밋, 7f1a678 기준본 28개와 교체 단계별 해시가 일치했다.

## 이번 개정 계획

두 전용 사본에서 계획부터 근거 초안까지 01:33:36~01:36:05에 병렬로 작업했다. 아래는 이번 개정의 범위다.

- 수집 03. 수집 운영자가 02에서 정한 처리 위치를 바꿀 때 어떤 정책이 출력을 공유할 수 있는가? ACK 합계가 맞으면 다음 수집기를 멈춰도 되는가? 실행별 누락과 초과를 적고 중단 여부를 결정한다. 04의 UDP 경계, 05의 상세 대조와 구분한다. 실제 운영 부하와 고객 계약은 범위 밖이다.
- 탐지 01. 06에서 도착을 확인한 당직자는 평가 시점에 검색할 수 있었는가? Index 기록만으로 필수 경로의 전달을 확인할 수 있는가? 마지막 증거와 다음 담당자를 적는다. 02의 이전과 03의 억제 정책, 실제 수신처의 업무 처리 결과는 별도다.

## 공식 문서와 배포

[기록한 주소와 해시](batch90-sources.tsv)의 번호를 쓴다. 한영에서 수집 56개, 탐지 27개의 출처 집합을 대조했다. 12월 25일 각 문서의 지원 표시와 아래 절을 재확인했다. 최근 3년 검색에서 이 조합의 평시 중복률이나 통지 누락률을 산출할 독립 동료 심사 근거를 찾지 못했다. 효과나 확률을 추정하지 않는다.

### 수집 03

- 435·436·1385·1479 Fleet settings, Changing outputs, Integration-level outputs. 정책별 지정과 통합별 지정을 분리했다. 통합별 출력은 받는 클러스터에도 같은 등급이 필요하다. 566 구독표에서 자체 관리형의 정책별 출력·예약 업그레이드는 Platinum과 Enterprise, 통합별 출력·자동 업그레이드는 Enterprise에 표시된다. Hosted 표는 각각 Gold 이상과 Enterprise다. 현재 계약과 설정은 현장에서 별도 확인한다.
- 440·441 Logstash output 설정과 424·458·343 수집 경로. Stack과 Serverless 지원 표시는 Logstash 직접 운영을 대신하지 않는다. Fleet Server·APM 정책의 통합 및 모니터링 출력 제한과 대상 자산 설치를 추가했다. 1332 Elasticsearch output의 Serverless 항목에 따라 443과 API 키를 구분했다. 439 Kafka 출력은 정식 기능이지만 9.4에서 bulk_flush_frequency, channel_buffer_size, full, retry.max 및 retry.backoff가 제거됐다. 451 Kafka Log Consumer는 Stack 9.0+와 Serverless Observability·Security, 342·447·448·345의 Kafka 경로 및 JSON·reroute는 Stack과 Serverless의 정식 범위다.
- 356 filestream의 take_over·Log rotation, 1741 Growing fingerprint와 rollback, 359·450 마이그레이션 경고. 기본 1,024바이트 기준에서 작은 파일 추적은 Stack 9.5+ 정식 기능이며 이전판 복귀 시 중복될 수 있다. 별도 copytruncate 전략의 기술 미리 보기와 기본 fingerprint의 자동 감지를 나눴다. Filebeat의 take_over는 베타다. Fleet 패키지 전환에 읽기 위치 이전을 약속할 수 없다. 현재 확인한 Custom Logs Filestream 패키지의 최소 Kibana는 9.4.0이다.
- 461 Persistent queues와 457 Dead letter queues, 1373 파이프라인 간 전달은 정식 기능이다. 9.1부터 폐기 예정인 checkpoint.interval과 쓰기 횟수인 checkpoint.writes를 구분한다. queue.compression은 9.2+다. 464의 미리 보기 성능 진단을 내구성 보증으로 쓰지 않는다. 355·1375의 중복 방지와 출력 통계, 325·121·128의 쓰기 대상 및 항목별 결과에서 ACK만으로 저장 내역을 단정하지 않았다.
- 445 Upgrade Elastic Agents의 자동 업그레이드(9.1+), 수동 복귀(9.3+)와 423 내장 알림(9.2+)은 정식 기능이다. 복귀에는 전후 버전, 설치 파일, 7일 기한과 패키지 제약이 있다. 421·1742에서 Serverless의 호스팅 서비스와 온프레미스 설치 불가를 구분했다. 배포별 등급이 장비에 실제로 적용됐는지는 시험하지 않았다.

### 탐지 01

- 264 System overview. Universal Alerting은 9.5 실험 단계와 9.6 정식, Serverless Observability 범위를 구분한다. 1407·1408의 룰 유형과 커넥터 유형 API에서 minimum_license_required, enabled_in_license와 enabled_in_config를 따로 본다. 566·567 구독표에서 Index는 자체 관리형 Basic 및 Hosted Standard, Webhook은 Hosted Gold에서 확인했다. 자체 관리형 Basic으로 Webhook이 된다고 가정하지 않는다. 1048 Alerting setup에서 저장할 때의 Elasticsearch API 키와 Serverless의 Elastic Cloud API 키를 구분했다. 실계약과 키를 이용한 전송은 확인하지 않았다.
- 199 Production considerations와 204 Task Manager scaling은 ECE·ECK·Hosted·자체 관리형 기준이다. 250 Maintenance windows는 Stack 9.2+ 정식 및 Serverless Observability·Security다. 248·249 룰 관리와 이벤트 로그의 정식 범위에서 실행과 액션을 분리했다. 1409 Index threshold와 251 Elasticsearch query의 동작을 508 Custom threshold에 그대로 적용할 수 없다.
- 508 Handle missing data와 1744 Observability 릴리스 노트. 그룹이 없으면 쿼리 실패도 데이터 누락 경보로 이어질 수 있다. #251976이 9.4.0과 9.2.8에 모두 있어 색인의 단일 도입 버전을 고쳤다. 그룹별 Do nothing 수정 #289623은 9.4.7·9.5.4·9.6.0에서 확인했다. 다른 패치의 동작은 추정하지 않는다. 1169 GET과 1632 visibility-and-rollover의 검색 가능 시점, 1410 windows-and-turns의 55초 5/60과 111초 60/60은 별개다. 후자는 기존 모의 계산이다.

## 원본과 반례

[이번 비교 계획과 응답](../../../labs/editorial-103/identity-and-receipts/)에서 recount1·2와 run1·2를 구분한다. 두 차례 재집계 결과가 일치했다. 새 시험은 e67fbe4에 보존한 합성 입력으로 01:35:33~01:36:04에 격리한 자체 관리형 9.6.0 Basic에서 각각 새 인덱스에 기록하고 refresh 후 집계했다. 1743의 두 회차에서 아래 누락·초과 편차는 모두 0건이다. 처리량과 도착률을 추정하지 않는다.

- 수집 책임자가 ACK 기준으로 다음 중단을 허용하자고 해도, 1376·1377의 송신·ACK·고유 순번은 각각 4,000으로 같고 출력 total 4,130·4,260, 저장 4,000·4,130이다. 두 번째의 1,950~2,079가 한 번씩 더 있다. 시니어가 순번만 비교하자는 경우를 시험했다. 42번 두 건은 정상 a·b와 결손 a·a에서 같다. 실행까지 보면 b 한 건 누락과 a 한 건 초과가 드러난다. 다음 중단을 보류하고 b만 복구 대상으로 삼는다. a·b 사본에서 둘 다 해소됐다. 실행 ID나 송신 원장이 없으면 누락을 확정할 수 없다. 실제 Filebeat 재전송이나 운영 경로 복구 시험은 아니다.
- 탐지 책임자가 룰 성공으로 조사를 끝내려 해도 1003의 event_log_counts_07_19_to_08_10에는 lab-es-gap-host-b 실행 성공 34건과 lab-broken-webhook 실패 6건이 따로 있다. 둘의 대응과 재시도·미수신 건수는 알 수 없다. 시니어가 사건 X의 수신 기록 두 건으로 충분하다고 하면 메일 두 건인 경우를 놓친다. Webhook 기록을 추가한 뒤에야 두 필수 경로가 모두 확인된다. 초과 메일은 별도 조사한다. 수신 증빙을 빼면 다시 미확인이다. 실제 발송이나 최종 업무 처리는 검증하지 않았다.

## 한영과 독해

수집의 숫자와 순번 경계, 대수 × 0.03초 예시와 복귀 예외, 탐지의 T+6 이상 T+8 미만와 패치 목록, 06 연결, 명령과 판단 강도를 대조했다. 한국어 1ed2838·6b6a123을 각각 영어 f88c83e·d5c6cf0에 연결했다. [요점 대리 시험](../../../labs/editorial-103/reader/retest90/)은 01:38:51~01:39:44에 같은 질문으로 두 번 수행했다. 이후 베타 표기를 추가해도 시험 발췌는 같다. 선택지를 제한하면 수집 한국어와 탐지 영어가 두 번 모두 기대 Y와 다른 N이었다. 이유를 요구하거나 제한을 풀면 양 언어에서 모두 Y였다. 수집 자유 응답에서 평시 비율을 단정하지 않았으나 탐지 영어는 경보 생성 확인을 건너뛰었다. C26·V09는 두 편 모두 미결이다. 실제 독자와 새 문항 평가는 없다.

01:42:43~01:44:53 최종 원고에서 빌드·링크·SEO·번역과 보관 원본을 다시 확인했다. Chrome 320·1280px 한영 일반 진입과 요점 직행 각 8건에서 언어 전환·요점 링크·표 끝·도식을 확인했다. 수집은 표 9개, 탐지는 11개다. 독립 조작 실습은 없다. 이번에 새로 판정한 항목은 두 편의 C06과 V11뿐이다. 과거 원본의 빈자리, 실제 독해와 최종 승인은 보류한다.
