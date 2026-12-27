# 이상 탐지 03 · 처리 건수와 메모리 한도의 근거

## 개정 전 검토 · 2026-12-22 12:34:13 KST 착수

- V01 ml/anomaly-detection/03-memory-and-scale.md 기준 db850b695bb7e24f549c71fcad7870eec968201b에서 [직전 근거](batch-mem-review.md), [기획](../../collections/05-detection-alerting.md), [한국어](../../../src/content/docs/ml/anomaly-detection/index.md)와 [영어](../../../src/content/docs/en/ml/anomaly-detection/index.md) 색인 및 본문을 대조한다. 기존 처리를 소급해 계획하지 않는다.
- V02 ml/anomaly-detection/03-memory-and-scale.md 기존 한도를 유지할지 정하는 ML 운영자다. 대상 이름이 자주 바뀌면 어떤 수를 다시 셀까? 처리 건수가 맞으면 오늘 새로 들어온 호스트도 모두 모델링됐을까? 종료 때 한도보다 큰 사용량과 정상 상태가 함께 보이면 증설할까? 02에서 정한 15분을 유지한다. 06의 설정 변경 순서나 11의 작업 수 한계와 달리 이 글은 한 작업의 사용량과 적용 한도를 비교할 수 있는지 판정한다. 이전 ECH 조회 필터와 누락 필드, 동일 건수의 서로 다른 호스트 집합을 확인한다. 해당 환경을 다시 구축하거나 탐지 성능을 추정하지 않는다.
- V03 ml/anomaly-detection/03-memory-and-scale.md 시리즈는 이상 탐지가 맞는 문제인지부터 묻는다. 03에서는 분할 대상과 시간 구간, 예상·처리 건수와 최고치, 적용 한도, 할당 상태를 기록해 06의 변경 절차와 11의 배치 검토로 넘긴다. 마지막에는 한 작업의 관측값·조사 시점 점수·경보 기준·실제 조치와 규칙 유지 또는 변경 조건을 남긴다. 두 색인의 읽는 순서와 표에서 언어별 대표 주소를 확인했다.

## 개정 출처와 적용 범위 · 2026-12-22

- [추정 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-estimate-model-memory) Request body의 overall_cardinality와 max_bucket_cardinality를 대조했다. 분할 필드는 전체 기간, influencer는 구간별 최대다. 겸하는 경우 양쪽을 넣는다. [통계 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats)의 data_counts와 model_size_stats, [응답 필터](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/common-options)의 Response filtering으로 요청과 표시값을 구별했다.
- [규모별 운영](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale) 1~4·7·9~11절과 [경보](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts) Model memory limit reached를 대조했다. 단일 노드와 총량, 전용 결과 인덱스, 모델 범위, 보관·점수 재조정을 구별한다. 90%는 전용 노드에 한정한 조건부 예시다. 분류 작업의 soft_limit 예외를 추가했다. 임계값을 이용해 과거 상태를 추정하지 않는다.
- [생성 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job) analysis_limits와 model_prune_window의 기본값 및 직접 지정 시 구간 배수 조건을 확인했다. [수정 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)의 model_plot_config.terms는 분할값별 저장에 예외를 둔다. 스냅샷의 10일과 일별 보존 전환 1일은 최신 스냅샷 기준이다. 저장 주기는 3~4시간, 최소 1시간이며 여러 GB일 때 10~20분은 문서 예시다. [Kibana](https://www.elastic.co/docs/release-notes/kibana) #266590은 편집 화면의 추정치 반영 기능이다.
- [열기 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-open-job)의 node, 수정 API의 allow_lazy_open과 [ML 설정](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings)의 max_lazy_ml_nodes는 함께 본다. [자체 구축](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud)의 Machine learning anomaly detection 항목을 확인했다. 등급별 체크 표시는 [이전 검토](batch-mem-review.md)의 범위에서 참고했다. 계약·인스턴스별 권한 및 모든 기능의 단계는 확인하지 않았다.

## 원본 대조와 반론

- V06 ml/anomaly-detection/03-memory-and-scale.md [두 회차의 호스트 집합](../../../labs/editorial-103/scope-and-ranking/)에서 hosts/_search 응답의 all_hosts와 per를 확인했다. 두 구간에 문서가 두 건씩이고 총 네 건이어도 전체 호스트는 2→4→2대였다. [추정 기록](../../../labs/editorial-103/contracts/)의 두 ndjson 파일 6·7행에서 15분당 최대 500대와 전체 500대·5,000대의 결과는 각각 26mb·167mb로 회차 차이가 없다. 이는 두 별도 합성 시험이며 실제 학습량과 증설 효과는 미확인이다.
- [노드가 없는 조건](../../../labs/editorial-103/lazy/)에서 두 회차의 5~20행을 열었다. 작업 옵션과 클러스터 대기 한도가 true·0, false·1, true·1이면 200과 빈 node, 직후 opening이다. false·0은 429와 closed였다. 앞선 작업이 대기 중인 조건을 추가해 네 조합의 독립성을 과장하지 않았다.
- V10 ml/anomaly-detection/03-memory-and-scale.md 운영 책임자가 4,032건을 모두 처리했으니 기존 한도를 유지하자고 해도 같은 건수의 호스트 변경을 배제할 수 없다. 반대로 시니어 운영자가 요청값을 넘었으니 증설하자고 해도 [console.py](../../../labs/repeat-96/console.py)의 jobs 함수는 15분 작업에 16mb를 요청하고 통계에서 적용 한도와 최고치를 제외한다. [ECH 기록](../../../labs/repeat-96/ech-ml.json)의 각 회차 첫 응답에서 -15m 하나씩만 추렸다. 27,570,176 − 27,312,128 = 258,048바이트, 양쪽 모두 closed·ok다. 실제 적용 한도가 없으므로 비율과 상태의 모순을 단정한 문장을 지웠다. 대상과 건수가 일치하고 적용 한도 대비 최고치에도 여유가 있으며 정상 상태가 유지될 때 재심한다.
- 보관값 재검산만 했다. 과거 ECH 상태 복원, 모델 학습 및 실환경 비용 측정은 하지 않았다. 원고 전반의 기능 단계와 모든 예외, 효과 연구와 기존 실험의 한계, 전체 인용·공개 범위·독해·화면 검토는 별도다.

2026-12-22 12:37:05 KST 개별 검토 종료. 기존 링크 대상 25개씩과 절 제목, 요점 한 곳과 두 진입 링크가 유지됨을 확인했다.

## 통합 재심 · 2026-12-22

[새 실험과 원본](../../../labs/editorial-103/limits-and-grades/) · [출처와 해시](batch-limitview-sources.tsv) · [절별 모델 대리 시험](batch-limitview-reader.jsonl) · [전이 시험](../../../labs/editorial-103/reader/transfer/) · [검토표](matrix.tsv)

main 8261b4a와 PR db850b6에서 문체·용어·출처·보안 문서는 같았다. PR의 54개 항목과 제3자 자료를 구분한 권리 고지를 적용했다. 두 언어의 색인과 본문에서 대표 주소와 다음 과제를 확인해 V03을 기록했다. V01·02·06·10은 위 개정 범위에 한한다. 모든 문헌·실험 설계·권리·문체·판단과 독해 확인까지 V04·05·07·08·09·11은 보류한다.

기존 기획과 이번 기획을 구분했다. C05는 03에 적용하는 생성·변경·열기·통계·추정 API와 설정·기능·구독 출처를 기획에 연결해 확인했다. C45는 한영 원고의 요청값과 단위, 두 추정, ECH의 15분 작업, lazy의 네 조합과 설정 기본값을 재확인했다. 재정규화 기간은 기본 30일과 100구간 중 긴 쪽이다. 적용 한도 필드를 시점과 관계없이 바이트로 읽게 하던 문장을 고쳤다. C06·08·13·21·42·43·44는 기능별 제약과 전체 실험 기록, 사실·인용 대조가 더 필요하다.

[실행 전 계획](../../../labs/editorial-103/limits-and-grades/plan.ko.md)은 입력이 없을 때도 전체 통계에서 한도 16,777,216과 최고치가 보일 것이라고 예상했다. run1·2 모두 한도 16에 최고치가 없어 가설을 철회했다. [후속 계획](../../../labs/editorial-103/limits-and-grades/followup.ko.md)으로 새 노드 두 곳에서 같은 조회 후 두 건을 보내고 닫았다. 데이터 API의 202를 첫 검산기가 거부했다. 응답은 보존하고 해당 경로만 202로 고쳐 다시 검산했다. 두 건 처리와 closed, 한도 16,777,216, 최고치 23,068,672와 23,592,960, 상태 ok를 fed1·2에서 확인했다. 필터를 풀어도 입력 전에는 최고치가 없다. 이 실험으로 과거 ECH 실행 중의 상태나 필드 변화 원인을 판정하지 않는다.

모델 자유 답변은 한영 모두 분할 필드의 고유값을 확인했다. 요점에서 작업 수만으로 정할 수 없다고 한 판단은 새 상황 단답과 설명형 모두 맞아 기존 C26을 유지했다. 본문 통계 절 문항은 5/6이 일치했다. 첫 건 처리 직후의 값은 미확인인데 한국어 응답은 입력 전 16을 그 시점의 값으로 옮겼다. 영어는 U지만 근거는 입력 전이다. 시점 구분과 실제 독해는 미결이다.

Chrome에서 한영 320px·1280px 일반 진입, 표와 요점 링크 두 곳, 언어 전환, 핵심 판단 직접 진입을 확인했다. 문서 가로 넘침이 없었다. 390px에서도 요점을 읽었다. 글 안에 예측·초기화 버튼이 있는 실습은 없다. 실제 독자·외부 승인·실사이트는 미확인이다.

## 2026-12-24 · 채점 입력과 모델 한도 재심

- V08 ml/anomaly-detection/03-memory-and-scale.md 야간 서버 교체를 예로 구간별 최대와 전체 고유값을 구별했다. 추정, 생성 설정, 실제 사용량과 최고치를 나눴다. 한영 제목과 절, 용어와 반복을 재독했다.
- V11 ml/anomaly-detection/03-memory-and-scale.md 15분당 500과 월 5000, 누락 시점과 524288바이트 차이, 상한 64mb와 65mb 거절, 기존 설정 유지와 미배정을 구분했다. 한영 320·1280px 일반 및 요점 직행, 표와 언어 전환을 확인했다. 독립 웹 실습 없음. [근거와 독해 미결](batch75-review.md).

## 2026-12-25 · 수집자 대조와 메모리 추정 재심

- V11 ml/anomaly-detection/03-memory-and-scale.md · 전체와 구간의 고유값 수, 추정 실패·복구, 첫 건 직후의 미관측, 종료 후 최고치 차이와 미배정 시 전환 보류를 한영에서 재확인했다. 요점과 전이 응답을 대조해 C26을 유지하고 자유 응답의 누락은 V09에서 재심한다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch96-review.md).

## 109회차 후속

- V04 ml/anomaly-detection/03-memory-and-scale.md 주장을 정의·의무, 구현 동작, 문서 권고로 나눠 출처를 달았다. 메모리 증감은 API 추정값과 실험 관측값으로만 서술하고 성능·탐지 효과 주장이 없다. 효과 문장이 생기면 다시 심사한다. [109회차 검토](batch109-review.md)
- V07 ml/anomaly-detection/03-memory-and-scale.md 입력은 합성 데이터와 저자 실험(labs, MIT)이고 이미지와 제3자 화면이 없다. [109회차 검토](batch109-review.md)
- V09 ml/anomaly-detection/03-memory-and-scale.md 한영 추가 응답이 재생 전후 호스트 목록과 예상·처리 건수 대조, 한도를 모를 때의 보류를 답했다. 31b 진단이 한영 N이다. 320·1280px 일반 진입과 직접 진입을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다. [109회차 검토](batch109-review.md)

## 156회차 보존한 응답 재검산

[반례와 원자료](batch156-review.md) · [인용 대조](batch156-sources.tsv)

- V05 ml/anomaly-detection/03-memory-and-scale.md 이전 ECH 16mb 비교의 사전 기대는 확인되지 않았다. 두 회차 종값과 258,048바이트 차이를 한영 판단 근거에서 모두 철회하고 과거 응답의 필드 누락만 남긴다. 11장 9.6.0 Trial [사전계획 E-S](../../../labs/anomaly-detection/many-jobs/rerun-local/PLAN.md)와 [실행기](../../../labs/anomaly-detection/many-jobs/rerun-local/split.py), [환경 1](../../../labs/anomaly-detection/many-jobs/rerun-local/results/env1/split/stats-unfiltered.json)·[환경 2](../../../labs/anomaly-detection/many-jobs/rerun-local/results/env2/split/stats-unfiltered.json)의 필터 없는 통계로 재계산했다. 각 환경에서 50개씩 순·역순 두 번, 작업당 합성 4,032건을 처리했다. 각각 닫힌 200개 모두 표시 한도 16,777,216보다 최고치와 종값이 컸고 둘은 같았다. 종료 상태 ok, 마지막 할당 실패 초과량 필드 0이었다. 같은 호스트의 최대 차이는 1% 이내라는 예상을 벗어났다. 환경 1·2 첫 회차 h46에서 (26,906,624 − 25,067,520) ÷ 25,067,520 = 7.34%였다. 최고치와 초과량의 대조는 기존 기록을 읽는 03의 사후 해석이다. 실행 중 상태, 한도 적정성, 원인, 운영 실패율은 판정하지 않는다. 전체 고유값 500→5,000→생략→500에서 26mb→167mb→400→26mb가 두 번 돌아온 [기존 사전계획 시험](../../../labs/editorial-103/collector-and-cardinality/plan.ko.md)과 [입력 전 가설 철회 후 두 건 전송 시험](../../../labs/editorial-103/limits-and-grades/followup.ko.md)을 분리했다. 대상·건수가 다르거나 실제 한도·최고치를 모르면 유지 판단을 보류한다.
- V07 ml/anomaly-detection/03-memory-and-scale.md 기존 글에 제품 화면이 없으며 표에 쓴 값은 저장한 작업별 응답에서 추적했다. 입력은 생성기에 정의한 합성 자료다.
- V09 ml/anomaly-detection/03-memory-and-scale.md 작업 수만으로 필요한 메모리를 결정하지 않는다. 추정 입력과 실제 작업의 처리량, 최고치와 상한을 대조한다. 이전 요점 원문을 보존했다.
- V11 ml/anomaly-detection/03-memory-and-scale.md 두 언어의 28종 34회 인용, 원문 항목의 단위와 한도·최고치·종값의 차이, 다른 호스트에 일반화하지 않는 조건을 확인했다.
