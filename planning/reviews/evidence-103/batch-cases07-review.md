# 이상 탐지 07 · 편집 전 기획 · 2026-12-23

PR #100 cdaecbfdaf6ba485a8e9818e210b2f49bc356507의 한영 07-scenarios.md를 개정한다. 05에서 예외의 적용 범위를 고르고 06에서 원본과 확정 구간, 규칙 이력 중 확인할 단계를 정한 뒤, 07에서는 모니터링 당직자가 호스트의 CPU I/O 대기 비율(iowait) 결과에 제공 예외를 그대로 적용할지 결정한다. 08에서는 작업을 합칠 때 비교할 detector와 입력을 고른다. 새 글이나 새 주소는 필요 없다.

- 점수 기준을 낮추면 누락한 시간을 조사할 수 있나?
- 0.16도 조사 대상이면 0.25 미만 예외를 유지해도 되나?
- 결과에서 사라진 시간에 원본이 있었는지 어떻게 구분하나?
- 다른 시간의 조사 건수가 줄면 승인할 근거가 되나?

기존 원고의 수치를 이미 읽었다. 아래는 저장 원본을 대조하기 전의 기대이며 실험 전 등록한 가설이 아니다. 같은 회차와 입력 강도에서 호스트, 1시간 간격, 492시간째 구간, 조사 기준 25 이상을 고정한다. 예외 없는 작업과 actual < 0.25에 skip_result만 준 작업을 비교한다. 약한 사건(0.16)은 제외 조건을 충족하며 강한 사건(0.85)과 경계(0.25)는 충족하지 않는다. 조건을 벗어나도 결과 생성과 점수는 보장할 수 없다. 두 회차별 해당 한 시간과 나머지 23시간을 분리한다. 강한 사건만 남는 경우가 반례다. 입력·확정 여부나 점수 0과 결과 부재 구분이 불명확하면 적용을 보류한다. 보호 대상이 달라지면 다시 비교한다. 실제 통지, 탐지율, 비용, 공격 여부와 전 배포·구독 일반화는 범위 밖이다.

출발점은 planning/collections/05, 한영 색인, PR과 main의 공통 체크리스트, 출처 및 문체 지침, matrix.tsv, project-v1.md다. 기존 project-v1.tsv에 이 글의 행이 없어 V01~11은 새 근거로 각각 점검하며 기존 C 판정을 승계하지 않는다.

# 이상 탐지 07 · 제공 예외를 그대로 쓸 때 빠지는 구간

2026-12-23. PR #100의 cdaecbfdaf6ba485a8e9818e210b2f49bc356507에서 한영 원고와 색인, 기획 05, 공통 체크리스트, 기존 matrix와 project-v1, main의 출처·한영 문체·체크리스트를 대조했다. 기존 C05·06·08·21·42~45·47은 P다. 기존 project-v1.tsv에는 이 경로의 행이 없었다. 아래는 편집 검토 범위이며 승인 기록이 아니다.

## 출처와 반론

2026-12-23에 확인한 [작업 생성 API v9](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)의 analysis_config.detectors.custom_rules.actions와 conditions.operator에 따르면 skip_result 단독은 모델 갱신을 유지하고 결과를 생성하지 않는다. lt는 0.25 자체를 포함하지 않는다. [기록 조회 API v9](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)의 exclude_interim과 응답 actual, initial_record_score, record_score를 대조했다. 확정 기록의 정규화 점수도 이후 변할 수 있다. [예측 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-forecast)의 본문과 duration, max_model_memory에 따라 503번 시각의 중첩, 메모리 제한과 population 미지원을 표기했다. 혼합 작업의 과거 실습 관찰은 지원 보장으로 다루지 않았다. [count 계열](https://www.elastic.co/docs/reference/machine-learning/ml-count-functions)의 low_count와 [rare 계열](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions)의 일반 데이터 학습 구간과 예측 제한도 대조했다.

[자체 구축](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud)의 Machine learning anomaly detection, Prebuilt anomaly detection jobs 행은 있으나 텍스트 추출에서 등급별 기호를 판독하지 못했다. 경보 규칙 각주를 작업 구독으로 확장하지 않았다. [Kibana 작업 마법사](https://www.elastic.co/docs/reference/machine-learning/supplied-anomaly-detection-configurations)에서 iowait 값을 찾지 못했다. 제공 설정은 [버전별 대조 기록](../../../labs/editorial-103/provenance/README.md)과 본문의 해당 태그 파일에 의존한다. 18개 설정과 18개 datafeed 원문 전수 재조회, 배포별 단계 및 계약 확인, 나머지 모든 참조 URL 확인은 미결이다.

- 운영 책임자가 다른 3시간이 모두 줄었으니 적용하자고 할 경우, 486번의 0.18도 16% 이상이다. 487·493번에 업무 영향이 있었는지 알 수 없다. 시간 수만으로 절약 비용이나 오탐 수를 계산하지 않았다.
- 실무자가 0점이면 점수만 낮춰도 된다고 할 경우, 약한 조건의 06은 확정 기록 0건이고 06base에는 12건이 있다. 0.85에서 98.21점이 나왔다는 사실도 0.16을 보존한다는 근거가 되지 않는다. 입력 완료를 확인하지 못하면 규칙 탓으로 결론내리지 않는다.
- 지표를 25% 미만에서 보지 않기로 정하고 운영 분석 간격에서도 모든 필수 사건이 남을 때만 재검토한다. 기존 실험에 없는 정확히 0.25는 연산자 해석으로 구별했다.

## 저장 결과 재검산

[생성 함수](../../../labs/controlled/anomaly.py)의 fixture와 [작업·조회](../../../labs/replay/signals.py)의 gen, run에서 504시간, 마지막 24시간과 492번 구간, 호스트 4대와 필드를 확인했다. 로컬 Python에서 HTTP 의존성을 빈 모듈로 대체하고 입력 생성 함수만 호출했다. [1회](../../../labs/controlled/results/anomaly1.json)와 [2회](../../../labs/controlled/results/anomaly2.json)의 각 프로필에 대해 json.dumps(list(fixture(profile))).encode()의 SHA-256이 저장 값과 일치했다. 정상 30,954건, 약한 변화 30,952건, 강한 변화 31,210건이다. 두 번째 회차는 역순이다. 각 프로필 안에서 06과 06base는 같은 호스트 입력 2,016건을 처리했다. 다른 프로필 사이에는 웹 요청 등도 달라진다.

저장한 모든 84개 작업에서 records.count와 목록 길이를 비교했다. h는 (timestamp − 1794528000000)을 3600000으로 나눈 몫이다. 492번의 최대 점수와 나머지 23시간에서 score가 25 이상인 서로 다른 시간 수가 저장값과 일치했다. 해당 기록이 없을 때만 집계용 0을 썼다. 두 회차 모두 정상 0.03 → 없음(다른 시간 2 → 0), 약한 변화 88.24 → 없음(3 → 0), 강한 변화 92.07 → 98.21(3 → 0)이었다. 08과 08user의 확정 기록도 없었다. [별도 재생 1회](../../../labs/replay/results/ml1.json)와 [2회](../../../labs/replay/results/ml2.json)는 11의 첫 예측 중첩과 12의 2번 99.64, 0번 부재, 12s0 부재를 구별했다. 새 Elasticsearch 실행이나 실제 통지 시험은 없었다.

## 항목별 인계

- V01 ml/anomaly-detection/07-scenarios.md 고정 원고와 두 체크리스트를 비교했다. 원격 Draft와 최종 SHA는 조정자 확인 사항이다.
- V02 ml/anomaly-detection/07-scenarios.md 06에서 입력 완료를 확인한 당직자가 16%도 조사할 때 제공 규칙을 채택할지 정한다. 05의 예외 범위 판단과 구별했다.
- V03 ml/anomaly-detection/07-scenarios.md 호스트·구간·전후 기록을 남기고 08에서는 웹 로그를 합칠 때 비교한다. 두 색인의 06~08 안내와 맞췄다.
- V04 ml/anomaly-detection/07-scenarios.md API 및 구독 확인 범위는 위와 같다. 성능 우위나 효과 추정을 주장하지 않는다. 기능 단계, 구독별 표시와 전수 재조사는 미결이다.
- V05 ml/anomaly-detection/07-scenarios.md 저장 원본 대조 전 기대를 적었으며 기존 글의 수치는 이미 읽은 상태였다. 재계산과 실험을 구분했다. 경계 입력 및 운영 간격의 추가 실행은 없다.
- V06 ml/anomaly-detection/07-scenarios.md 저강도 사건 보존과 다른 23시간을 분리했다. 실제 업무 손실, 전달, 복구는 미측정이다. 접근 통제나 실행 위임을 시험하는 글은 아니다.
- V07 ml/anomaly-detection/07-scenarios.md 생성 함수와 버전별 출처 기록을 참고했다. 새 화면이나 제3자 자료는 추가하지 않았다. 기존 그림과 이력, 재허가 여부는 독립 재확인하지 않았다.
- V08 ml/anomaly-detection/07-scenarios.md 한영 모두 호스트 예외로 시작한다. IP 단독으로 스캐닝을 단정하거나 DNS 정보량만으로 유출을 판정하는 표현을 덜었다. 기존 절 주소를 보존했다.
- V09 ml/anomaly-detection/07-scenarios.md 언어별 고정 앵커 한 곳과 도입·결과 링크 두 곳, 담당자·대조 기록·보류·역전 조건을 확인했다. 이 글에 별도 대화형 실습은 없다.
- V10 ml/anomaly-detection/07-scenarios.md 책임자와 실무자의 예상 반론을 위에서 점검했다. 실제 독자 의견은 아니다. 10분 구간으로 바꿀 때의 결과는 미확인이다.
- V11 ml/anomaly-detection/07-scenarios.md 두 언어의 16개 절과 표 145행 수, 코드 블록 동일성, 0.25 미만, 25점 이상, 점수와 기록 없음, 12:00 이상 13:00 미만 UTC를 대조했다. 렌더링, 언어 전환, 빌드 및 최종 승인과 발행은 별도다.

## 조정자 재심 · 2026-12-23

기준 main 8261b4abce6278db30227b168e53723195e7247f과 열린 Draft의 cdaecbfdaf6ba485a8e9818e210b2f49bc356507를 확인했다. [출처별 식별자와 대조값](batch-cases07-sources.tsv)에서 기존 식별자는 유지했다. 각 문서의 본문과 구독표를 재조회했다. 본문 조회와 모든 주장에 대한 판정은 별개다.

[검산 계획과 원본](../../../labs/editorial-103/scope-and-rules/)에 두 번의 오프라인 비교를 남겼다. Python 3.12.16의 두 출력이 일치했고 3.13.7에서도 버전 필드를 제외한 JSON이 같았다. 제품이나 부하를 새로 실행하지 않았다. 한국어 67a919e와 영어 7c1ed1f 이후 원본 검사에서 발견한 사항을 5996aba와 4ab38be에서 고쳤다. 이때 요점 문단과 문항은 그대로였다.

구독표 열 제목과 아이콘을 다시 대조했다. Machine learning anomaly detection과 Prebuilt anomaly detection jobs 모두 자체 구축 Basic·Platinum·Enterprise·Gold 순으로 미포함·포함·포함·미포함, Hosted Standard·Gold·Platinum·Enterprise 순으로 미포함·미포함·포함·포함이다. 자체 구축 Platinum은 기존 고객용이다. 개별 계약은 미확인이다.

기본 예외를 둘지 정하는 한 문장에 조사할 비율과 제외할 비율을 함께 두고, 표의 25점과 분리했다. 영문도 담당자가 미룰 조치로 시작한다. 긴 대시가 없고 두 언어에서 임계값 변경과 기록 부재를 구분했다. UTC 날짜는 2026-12-03으로 통일하고, 요약에서 0.00으로 채운 네 작업의 값은 별도 표로 되살려 06과 08의 원본을 함께 확인할 수 있게 했다. 이전 표 행 수는 초안 기준이다.

작업 12에서 같은 시각의 전체 입력과 서비스별 입력은 다른 질문에 답한다. 생성기에서 468번과 492번의 web 요청은 30→1인데 합산 건수는 53→245다. 2번의 99.64점을 0번 탐지기의 탐지 성공으로 읽을 수 없다.

호스트별 집계를 점검할지 묻는 기존 시험에서 단답은 한영 모두 N, 설명형은 모두 Y였다. 자유 응답은 두 언어 모두 집계 기준을 언급했다. 추가 질문 중 영문 알림 지연은 U로 맞혔지만 인용한 점수가 알림 지연에 대한 근거가 되지 못한다. C26을 다시 열었다. C05·06·08·21·42~45도 보류한다. 기능 단계와 제공 구성 전수, 10분 입력과 통지 여부는 추가 확인이 필요하다.

[요점 단독 추가 응답](section57-cases07-reader.jsonl)의 [세 질문과 두 언어](section-questions.tsv)는 분류 6개가 기대와 일치했다. 모델 대리 시험이며 실제 독자 시험과 최종 승인은 미확인이다. 기존 실패를 상쇄하지 않는다.

## 합본 확인

12월 23일 한국 시각 17:36:20 시작. 분리한 후보의 기획 작성부터 검토 초안 저장까지 두 편의 작업이 겹친 구간은 17:38:26~17:41:15이다. 공유 저장소 예약은 17:44:28에 확보했다. 이전 초안의 미확인은 아래 결과가 있는 부분만 갱신한다.

한영 일반 진입과 요점 직행, 도입과 결과에서의 이동, 언어 전환, 표 끝 열을 320·1280px에서 확인했다. 표 18개와 그림 1개를 확인했고 페이지 너비 초과는 0이었다. 390px 요점 화면을 별도로 읽었다. 독립적인 대화형 채점 화면은 이 글에 없다. 연결된 별도 실습 전체와 실제 독자 이해도는 미확인이다.

최종 한영 원고의 빌드, 251쪽 링크, 250쪽 SEO, 번역 기준, 재생 25쌍과 controlled의 원본 표를 확인했다. 한영 홈에서 실측 버전은 모두 9.6.0이다. [공통 판정](matrix.tsv)과 [추가 근거](project-v1.tsv)를 구분한다. V04·05·07·09·11은 보류한다. 편집 승인과 공개는 하지 않았다.

## 2026-12-24 · 비교 범위 재심

- V11 ml/anomaly-detection/07-scenarios.md 25점, 25%, lt 경계와 10분 표본 6개, 과거 시간별 점수·예외 방향, low_count와 그림을 대조했다. 320·1280px 한영 일반 진입·핵심 판단 직행·표·언어 전환 확인. 독립 웹 실습 없음. 실제 독자 미확인. [근거와 반례](batch76-review.md).

## 2026-12-24 · 요점과 근거 재심

- V11 ml/anomaly-detection/07-scenarios.md 호스트별 집계와 16%·25%·25점의 차이, 88.24점과 기록 부재, 입력과 분석 완료 전 보류를 대조했다. 한영 320·1280px 일반 진입과 핵심 판단 직행을 확인했다. V04와 V05는 이번 범위만 재심했다. V09와 C26은 단답과 설명 불일치로 보류한다. 실제 독자와 승인은 미확인이다. [원전과 비교](batch81-review.md).

## 2026-12-26 · 배포 범위와 요점 재심

- V04 ml/anomaly-detection/07-scenarios.md · 정의(문서·Kibana 태그 JSON)와 구현 동작, 효과 주장(없음)을 나누고 버전·배포·구독을 남겼다. [117회차](batch117-review.md)
- V09 ml/anomaly-detection/07-scenarios.md · 한영 요점의 결정·사례·첫 기록·전환 조건이 같다. 기대 Y인 전이 질문에 31b 단답·설명형이 개정 전후 한영 Y로 두 회차 같았다. 320·1280px 한영 화면을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다.
