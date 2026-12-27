# 이상 탐지 10 · 경보와 이상 기록의 수를 대조할 때

## 개정 전 계획 · 2026-12-22

- V01 ml/anomaly-detection/10-operating-loop.md 1f136f6의 [직전 기록](batch-loop-review.md)과 한영 [한국어](../../../src/content/docs/ml/anomaly-detection/index.md)·[영어](../../../src/content/docs/en/ml/anomaly-detection/index.md) 색인, 두 본문과 기존 실험 기록을 대조한다. main·열린 PR 및 공통 지침 차이는 통합 기록을 따른다.
- V02 ml/anomaly-detection/10-operating-loop.md 당직 책임자가 야간 배치 예외를 유지할지 결정한다. 높은 점수가 나온 구간 수와 경보 수가 같은가? 경보에 든 점수가 더 적으면 사건을 놓쳤을까? 승인 범위 밖의 사고는 어느 목록으로 확인할까? 05는 예외 도구를 고르고 06은 실제 사고와 알림을 대조한다. 09의 승인 범위를 받아 여기서는 호스트별 결과·경보·판정 기록을 나눠 본다. 같은 장애에서 점수 개수가 달라도 경보 누락을 확정할 수 없는 사례를 재검산한다. 신규 탐지율과 인력 절감은 평가하지 않는다.
- V03 ml/anomaly-detection/10-operating-loop.md 01의 임계값·이상 탐지 선택부터 11의 노드별 배정과 장애 시 여유 점검까지 이어진다. 두 색인의 10과 예외 FAQ가 가리키는 원고에서 승인 호스트와 시간, 판정 기한, 별도 장애 목록을 확보한다. 이번 결과물은 담당자·적용 범위·장애 대조 결과·철회 여부를 담은 변경 기록이다. 대상을 별도 작업으로 분리하려면 11에서 배정 여력을 확인한다.
2026년 12월 22일 화요일 16시 35분 03초 KST

## 대조·재심 · 2026-12-22

- [COUNT_DISTINCT](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/count_distinct)의 Counts are approximate에 따라 집계는 근삿값이라고 바로잡았다. [규칙](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)의 Advanced settings에서 조회 범위와 검사할 구간 수를 확인했다. 현행 문서의 event.ingested 동작을 9.5.5에 소급하지 않았다. [작업 변경](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)의 custom_rules.actions·conditions·scope에서 결과 제외와 모델 학습 제외가 다름을 확인했다. 자체 구축 구독표 각주 5, Hosted 각주 4와 Workflows troubleshooting의 설정 조건에서 이상 탐지 기반 경보는 Platinum·Enterprise, 이 사용자 정의 Workflow는 Enterprise로 대조했다.
- [기존 원본](../../../labs/anomaly-detection/operating-loop/)의 gen_metrics.py와 console에서 50대·5분·15분·마지막 세 밤 02:00 이상 02:30 미만 4배, 두 작업의 범위 및 24시간·90일 질의를 확인했다. 우선순위와 기한은 예시이며 가장 긴급한 등급을 먼저 선택한다. ech-9.5.5.json에서 h07의 100·99·71·51·없음, h12와 h27의 최고 99.27·94.47, 30일·50GB 조건을 재검산했다. 삭제 단계가 없었다는 사실을 무기한 보존 보장으로 쓰지 않는다. agent-recheck.json의 작업 ID 두 개 조회 404와 접두어 조회 200·0건을 구분했다.
- V06 ml/anomaly-detection/10-operating-loop.md h12_incident_records에서 50·75·90 이상은 6·5·4개다. 75 이상 다섯 구간은 09:15~10:15에 15분 간격으로 이어진다. alert는 h12에 발생했으며 한 문서에 점수가 4개였다. 점수별 대응 구간과 통지 성공 여부는 미확인이다. 해당 장애와 통지 기록을 연결할 때까지 누락 여부를 보류한다.
- V10 ml/anomaly-detection/10-operating-loop.md 당직 책임자는 점수가 하나 적으므로 미탐이 한 건이라고 볼 수 있다. 시니어 운영자는 임계값이 90이면 네 개로 같다고 반론할 수 있다. 하지만 저장한 경보 설정은 75이고 90은 우선순위 예시다. 실행 시각별 대응표를 빼면 둘 다 입증할 수 없다. 승인 시간 밖 같은 대상의 필수 경보가 빠지면 철회한다.
- 위 보관 수치와 verdict1·2 입력을 두 번 재계산해 완료 3/5, 정탐 2/3, 미완료 2/5, 중앙값 2분, 별도 미완료 2건의 완료 0을 확인했다. 두 미판정의 가능 범위는 정탐 2~4건이다. counting/verify.py와 review-denominators/check.py를 두 번씩 실행해 중복과 1,000ms 마감의 과거 결과를 대조했다. 검산 편차 0이며 신규 ML 실행은 아니다. 실제 독해와 최종 승인은 보류한다.

## 통합 재심 · 2026-12-22

[출처와 해시](batch-loopwindow-sources.tsv) · [시험 계획과 원본](../../../labs/editorial-103/verdict-and-rank/) · [절별 대리 시험](batch-loopwindow-reader.jsonl) · [전이 시험](../../../labs/editorial-103/reader/transfer/)

PR 100·101·102와 공유 작업 트리를 대조했다. main 8261b4a와 1f136f6에서 출처·문체·용어·보안 기준은 동일하다. PR의 체크리스트 추가 5개와 제3자 권리 고지를 적용했다. 이번 개정에서 V01·02·03·06·10을 검토했다. 전 문헌과 최초 실험 설계, 공개 시점 권리, 글 전체의 문체와 독해·최종 승인은 미결이다.

두 구독표의 이상 탐지 규칙과 Workflows 열을 확인했다. 9.5.5의 h12 기록 99·99·99·99·81·53과 규칙 설정 75, 경보 안 값 4개를 다시 대조했다. COUNT_DISTINCT는 근사 집계이고 연속성의 근거가 되지 않는다. 9.6.0 Basic 합성 시험에서 0분 이상 10분 미만 두 행의 경보 ID가 a·b에서 a·a로 바뀌었다가 복원됐다. 지연과 중복을 함께 넣어 합계를 고정했다. 실제 경보 전달은 측정하지 않았다. 두 회차의 ID 차이는 없다. 절별 모델은 5/6 일치했다. 5초 만에 실제로 통지했는지는 미확인(U)이지만 영어 응답은 미시험을 근거로 N을 골랐다.

수치의 출처와 예시 범위를 구분해 C45를 확인했다. 요점과 입력 해시가 같아 전이 응답을 재사용했다. 단답은 한국어에서 예상 N에 Y, 영어는 일치했다. 설명형은 둘 다 일치했다. 실제 초독자 검증이 아니므로 C26을 유지한다.

Chrome에서 한영 각각 320px·1280px의 일반 진입, 표 마지막 열, 언어 전환과 핵심 판단 직접 진입을 확인했다. 문서 가로 넘침이 없었다. 390px에서도 요점을 읽었다. 두 글에는 예측·초기화 버튼을 누르는 실습이 없다. 별도 실습 및 실제 초독자 확인으로 확대하지 않는다.
이상 탐지 10의 도식 한 개와 이미지 두 개도 표시됐다.

## 2026-12-24 · 모델 전환과 응답 기한 재심

- V08 ml/anomaly-detection/10-operating-loop.md 야간 배치 예외 선택에서 시작해 공유 필터의 범위와 마감 기록을 구분했다. 직전 두 행과 미판정 포함 다섯 건이 섞이지 않게 지시어를 고쳤다. 한영 제목과 절, 용어와 반복을 재독했다.
- V11 ml/anomaly-detection/10-operating-loop.md h07과 h12, 75와 90, 1,000ms 포함과 10분 제외, 미확인과 정탐 범위, 도식 한 개와 이미지 두 개를 확인했다. 한영 320·1280px 일반 및 요점 직행, 표와 언어 전환을 확인했다. 독립 웹 실습 없음. [근거와 독해 미결](batch73-review.md).

## 2026-12-25 · 판정 충돌과 중복 절 재심

- V11 ml/anomaly-detection/10-operating-loop.md · h07의 낮 장애 미확인, h12의 경보, 1,000ms 포함과 판정 충돌, 9.4와 9.5 이후의 출력 경로를 대조했다. 한국어 모델 단답과 설명형이 달라 C26·V09는 남긴다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch98-review.md).

## 2026-12-26 · 단일 기록 범위와 요점 재심

- V04 ml/anomaly-detection/10-operating-loop.md · 정의·구현·관측을 나누고 기능 단계(Stack 9.6·Serverless 실험)와 배포를 출처와 함께 남겼다. [117회차](batch117-review.md)
- V09 ml/anomaly-detection/10-operating-loop.md · 한영 요점의 결정·사례·첫 기록·전환 조건이 같다. 기대 N인 전이 질문에 31b 단답·설명형이 한영 N으로 두 회차 같았다. 320·1280px 한영 화면을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다.

## 152회차 확인 범위

[실행 기록과 예외](batch152-review.md) · [근거와 판정](batch152-sources.tsv)

- V05 ml/anomaly-detection/10-operating-loop.md 아래의 고정 입력과 무처리 대조, 호스트 조건과 값 조건을 구분했다. 계획의 5구간 이상 예상은 두 번 모두 틀렸다. 실패를 4구간 이상으로 사후 조정하지 않는다. 본문에는 관찰된 차이와 실패, 범위 밖의 장애, 배치 경보와 필수 경보를 다시 대조할 조건을 명시했다. 두 언어에서 이 범위에 한해 E로 판정했다.
- V07 ml/anomaly-detection/10-operating-loop.md [합성 입력](../../../labs/anomaly-detection/operating-loop/gen_metrics.py), [요청 예시](../../../labs/anomaly-detection/operating-loop/operating-loop.console), 별도 실행기의 생성·수집·변형과 관측값을 대조했다. 호스트와 팀은 합성 값이다. 로컬 실행의 식별자는 생성된 환경의 것이다. 일반적인 인증 헤더, 비밀값 접두사, 사용자 홈 경로 표식은 원자료 점검에서 확인되지 않았다. 두 과거 Kibana 사진 `loop-alert-row-actions.jpg`와 `loop-explorer-h07.jpg`는 새 실행의 결과를 보여주지 않는다. 양쪽 원고에서 사진과 화면 고유 주장은 제외하고 [기존 파일과 출처](../asset-sources.md)는 보존한다. 이미지를 제외한 두 언어의 근거에 한해 E로 판정했다. 기존 파일의 공개·재허락 권리, 기존 화면의 재사용 조건은 별도다.
- V11 ml/anomaly-detection/10-operating-loop.md 이상 탐지 글은 한영 모두 외부 링크 34종 40회다. 경보와 조사 상태, 실험 기능 및 등급과 실패의 범위를 함께 교정했다. 기존 절 제목·코드 블록과 핵심 판단은 그대로다. 실제 화면 검사 결과는 해당 커밋의 PR 본문에 남긴다.
