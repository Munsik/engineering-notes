# 이상 탐지 11 · 재시작 후 대기와 용량 판단

2026-12-21 · bb48be6 · [한국어](../../../src/content/docs/ml/anomaly-detection/11-many-jobs.md) · [영어](../../../src/content/docs/en/ml/anomaly-detection/11-many-jobs.md)

- V02 ml/anomaly-detection/11-many-jobs.md 운영자가 재시작 후 무엇부터 확인할까? 순차 기동으로 대기가 풀릴까? 한 호스트만 복구해야 해도 통합할까? 03에서 작업별 메모리를 추정하고 01에서 비교 대상을 정한다. 11은 노드별 배정과 복구 단위를 다룬다. 비용 예측과 다중 노드 처리량 추정은 제외한다.
- V03 ml/anomaly-detection/11-many-jobs.md [한국어 색인](../../../src/content/docs/ml/anomaly-detection/index.md)과 [영어 색인](../../../src/content/docs/en/ml/anomaly-detection/index.md) 11번 및 두 FAQ를 대조했다. 용량 문제는 두 작업 유형의 노드별 할당 수와 메모리를 기록하고, Kibana에서 보이지 않는 경우 Space와 권한을 확인한 뒤 동기화 목록을 미리 본다.
- V06 ml/anomaly-detection/11-many-jobs.md 기존 13개가 유지되면 시험 작업은 512 − 13 = 499개만 배정된다. 600개 중 101개가 기다린다. 시작 순서로는 빈자리가 생기지 않는다. 여유가 있는 노드라면 대기 사유를 확보하고 순차 기동 결과를 비교한다. 메모리가 부족하면 512개에 못 미쳐도 대기한다.
- V10 ml/anomaly-detection/11-many-jobs.md 비용 담당자가 제안할 수 있는 45배 감축을 로컬 1.09배와 대조했다. 처리량과 동시 최대 사용량이 없어 감축 결론은 보류한다. 운영자 입장에서 재할당 즉시 복구됐다는 해석도 검토했다. 494개 중 480개만 추적했으며 전체 처리 재개 시각은 알 수 없다. 한영 모두 재할당과 처리 재개를 분리하고 한 노드가 이미 있는 경우의 설정 해석을 수정했다.

## 원본과 재검산

C12·13 · [9.5.5 기록](../../../labs/anomaly-detection/many-jobs/results/ech-9.5.5.json)의 alloc_first_open, alloc_reopen, upgrade_mode를 대조했다. 재개 요청 종료와 480개 배정 확인 사이가 82.3초다. 별도 업그레이드 시험 두 회차의 재할당 관측 차이는 28초다. 중간 시각과 요청별 응답이 없어 완료 시점의 정밀 비교는 어렵다.

[9.6.0 설정](../../../labs/repeat-96/README.md)과 [ECH 코드](../../../labs/repeat-96/console.py), [로컬 코드](../../../labs/repeat-96/ml.py)를 읽었다. 12월 3일 00시 이상 17일 00시 미만 UTC 합성 지연값, 15분 high_mean이다. [ECH](../../../labs/repeat-96/ech-split.json)의 ID 접미사와 [로컬](../../../labs/repeat-96/local-ml.json)의 runs 키로 각각 두 회차를 분리했다. 204개 모두 closed, ok이며 50 × 4,032 = 201,600건이다. 호스트별 합계와 통합값은 바이트 단위로 ECH 1,378,050,048 / 30,085,120과 1,378,832,384 / 30,019,584, 로컬 두 번 모두 2,301,766 / 2,119,362다. 배율 차이는 0.126058과 0이다. 16 MiB를 넘는 종료값은 ECH 100/100, 로컬 0/100이다. 두 코드 모두 filter_path에서 적용 한도와 최대값을 제외했다. 요청 한도, influencer, 조회 범위가 함께 바뀌고 실행이 겹친 정도도 다르다. 저장된 결과를 다시 계산했으며 제품을 재실행하지 않았다.

## 출처와 적용 범위

C05·06·08 · [기획 5-1-11](../../collections/05-detection-alerting.md)의 [ML 설정](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings) max_open_jobs, node_concurrent_job_allocations, max_lazy_ml_nodes와 [규모별 운영](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)의 전용 노드 메모리 절을 확인했다. 현재 1대와 설정값 1이 같으면 추가 lazy node를 가정하지 않는다. [업그레이드 준비](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade)의 ML 작업 중지 절과 [모드 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-set-upgrade-mode)의 권한과 timeout을 대조했다. 변경 거부 사례로 모든 배포의 설정 권한을 일반화할 수 없다.

C21·42·43 · [이상 탐지](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats)와 [분석 작업](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-data-frame-analytics-stats)의 Required privileges와 응답 필드, [모드 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-info)의 upgrade_mode를 대조했다. [동기화](https://www.elastic.co/docs/api/kibana/operation/operation-mlsync)의 기본 Space, 권한과 simulate, [알림](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)의 그룹 선택과 제외를 확인했다.

C44·47 · 두 언어의 외부 URL과 코드 블록을 대조했다. 한영 모두 메모리 메시지 뒤에 두 작업 유형의 통계를 조회하고 배정 대기 건을 따로 기록하도록 했다. 구독 등급별 최신 표와 전체 링크의 실제 이동, 화면별 조작은 이 검산으로 확인할 수 없다.

## 통합 재심 · 2026-12-21

[출처와 해시](batch-capacity-sources.tsv) · [새 실행과 실패 기록](../../../labs/editorial-103/forecast-and-limits/README.ko.md) [7f87c7f](https://github.com/Munsik/engineering-notes/commit/7f87c7f4f926fbdfa737292faea6613674696ec4) · 한국어 [9f881d2](https://github.com/Munsik/engineering-notes/commit/9f881d21d3df9de6a2dc61b1cad4e414a6340392) · 영어 [625feff](https://github.com/Munsik/engineering-notes/commit/625feff0ba6c2055bfb10977e7a61168123b6dd1) · 재심 [4f94002](https://github.com/Munsik/engineering-notes/commit/4f94002876d2036dafed133e565baa35b91b50fe) / [34a8c1e](https://github.com/Munsik/engineering-notes/commit/34a8c1e6a43350d0d7d92d59a62d39bf041b6b62)

보관본 재집계와 별개로 자체 관리형 9.6.0 Trial 노드 두 개를 하나씩 실행했다. 매번 합성 입력 336건을 사용했다. [자체 구축](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud)의 Machine learning anomaly detection 행에서 Platinum·Enterprise 표시를 다시 확인했다. Trial 성공으로 운영 환경의 권한이나 가용 용량을 보장할 수 없다.

16 MiB의 설정과 응답 한도를 대조했다. 현재량과 최고치는 모두 한도보다 컸고 초과량은 0이었다. 두 회차 현재량 차이는 +131,072바이트였다. 32 MiB 작업에서는 −524,288바이트였다. 한도 필드를 빼면 과거처럼 실제 적용값을 확인할 수 없다. 통계 조회 예시에 상태와 초과량을 추가했다. 업그레이드 후 처리 재개 시각은 여전히 미확인이다.

작업이 열리지 않을 때 동시 기동과 메모리를 따로 볼지 물었다. 첫 문장을 다듬고 작업 통계에서 확인할 기록을 추가한 뒤에도 두 언어의 단답은 N, 설명 포함은 Y였다. C26은 다시 열었다. ‘업그레이드와 재시작’과 ‘Upgrades and restarts’에서 배정 확인과 데이터 처리 재개를 구분하는지도 물었다. 두 언어 모두 494개가 124초 안에 처리를 재개했는지 묻자 정보 부족(U) 대신 아니요(N)를 골랐다. 미기록은 실패를 입증하지 않는다.

모델 대리 시험의 [첫 응답](batch-capacity-first.jsonl)과 [재시험 발췌 응답](batch-capacity-reader.jsonl)을 구분한다. 재시험 기호 일치는 4/6이다. [문항과 기대값](section-questions.tsv), [자유 응답](../../../labs/editorial-103/reader/after.jsonl), [단답](../../../labs/editorial-103/reader/transfer/responses.jsonl), [설명](../../../labs/editorial-103/reader/transfer/explain.jsonl)을 별도로 남겼다. 실독자 시험은 미확인이다.

로컬 빌드의 320px와 1,280px에서 한영 본문, 표 끝 열, 판단으로 가는 첫 링크와 마지막 링크, 언어 전환을 확인했다. 이 글에는 자체 대화형 실습이 없다. 외부 링크별 전수 대조와 실사이트는 미확인이다. V02·03·06·10의 이번 개정 근거만 확인했다. [미결](decisions.tsv)이 남아 발행은 보류한다.

## 2026-12-24 · 보관 자료와 개정본 재심

재배치 후 새 입력의 처리를 작업별로 대조한다. 기존 13개와 한도 512개라면 600개 중 101개는 동시 시작 수를 줄여도 자리가 없다. 두 회차에서 494개 중 480개의 재배치를 확인한 96초와 124초를 처리 재개 시각으로 쓰지 않는다. [대조 기록](batch65-review.md)에서 V02·03·06·10의 추가 근거와 나머지 검토 범위를 구분한다. C26 P · 단답 두 언어에서 자원과 동시 기동 한도를 따로 확인하지 않았다.

## 2026-12-24 · 비교 범위 재심

- V01 ml/anomaly-detection/11-many-jobs.md main 8261b4a와 PR 689611f의 출처·문체·용어 지침, 체크리스트 추가 항목과 권리 고지 차이, 열린 #100·101·102, 양 언어 색인과 03·06·11 경로를 대조했다. 발행 시 권리 고지는 재확인한다.
- V08 ml/anomaly-detection/11-many-jobs.md 작업을 나눠 열지 노드를 늘릴지 묻는 첫 문단과 업그레이드 절을 따로 읽었다. 배정·처리와 최근 조회 범위를 나누고, 재시작을 보류할 조건부터 썼다.
- V11 ml/anomaly-detection/11-many-jobs.md 13건과 추가 1건, 15분 경계와 UTC, 확정 5·6개, epoch 밀리초·event_count와 입력 ID 예외, 배정 시점과 복구 판단, 그림을 대조했다. 320·1280px 한영 일반 진입·핵심 판단 직행·표·언어 전환 확인. 독립 웹 실습 없음. 실제 독자와 승인은 미확인. [근거와 반례](batch77-review.md).

## 2026-12-25 · 노드 배정과 구문 판정 재심

- ml/anomaly-detection/11-many-jobs.md 기존 V11 재확인. 작업 두 개와 배정 0개, 중복 페이지, 512개 한도, 두 작업 유형과 동시 시작 조건, 규칙 생성 전 오류 예외를 대조했다. V09는 양 언어 단답 N과 설명 Y가 갈려 미결이다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch91-review.md).

## 2026-12-26 · 설정 주체와 화면 범위 재심

- V04 ml/anomaly-detection/11-many-jobs.md · 효과 주장은 배율뿐이고 본문이 노드 증감 판단에 쓰지 말라고 제한한다. 정의(설정·운영자 권한 문서)와 구현 관측(ECH 9.5.5, 로컬)을 나눠 버전·배포·구독을 남겼다. [118회차](batch118-review.md)
