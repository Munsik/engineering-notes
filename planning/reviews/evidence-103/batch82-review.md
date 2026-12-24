# 복원 직후의 결과와 답에 필요한 조건

2026-12-24 한국 시각 17:27:40 시작. 열린 Draft #100의 기준 6060c62와 main 8261b4a, #101·102, 작업 트리와 예약을 확인했다. [인계](handoff-7f1a678.md) 원문과 7f1a678의 28개 기준 파일을 대조했다. 012bf2b까지 반영 14편, 부분·보류·대기 각각 0편이고 이번 두 편은 그 밖이다. [직전 PR 본문](pr100-history-6060c62.md)을 보존한다.

두 담당자가 분리한 사본에서 각각 질문을 먼저 정하고 검토한 공통 구간은 17:30:12~17:31:22다. 아래 기획은 이번 개정에만 적용한다. [새 비교 기준](../../../labs/editorial-103/revert-and-context/plan.ko.md)을 실행 전에 별도로 정했다. 로컬 생성과 두 노드 시험은 순서대로 실행했다. [출처표](batch82-sources.tsv)의 번호는 [목록](sources.tsv)의 ID다. 한영 외부 대상은 조각 주소를 빼고 각각 27개와 31개가 일치했다. 문서 응답 SHA-256과 저장소 객체 ID를 구분했다. 아래 제품 문서와 구독표는 12월 24일에 확인했다. [Elasticsearch](https://www.elastic.co/docs/release-notes/elasticsearch)와 [Kibana](https://www.elastic.co/docs/release-notes/kibana)의 9.6.0 항목과 Elasticsearch 9.5.5 항목은 버전 확인용이다. 모든 배포판의 기능 단계까지 판단하지 않았다.

## 이상 탐지 08

[원고](../../../src/content/docs/ml/anomaly-detection/08-hands-on-lab.md) · [English](../../../src/content/docs/en/ml/anomaly-detection/08-hands-on-lab.md) · [컬렉션](../../collections/05-detection-alerting.md) · [기존 검토](batch65-review.md)

- 운영자가 07에서 고른 관측 대상을 재분석할 때 스냅샷 생성일로 돌아갈 구간을 정할 수 있는가? 복원 직후 어느 결과가 사라졌는가? 05·06의 예외 선택 및 복구 절차에 이어 Lab 8에서 시각과 결과 집합을 남기도록 했다. 초기화 예제는 복원과 분리했다.
- C05의 실습 원전. 298의 Sample web logs와 작업 세 개, 146의 Required privileges에서 manage_ml과 원본 read, 149에서 시작 포함·종료 제외를 확인했다. 138은 전체 분할 값 수와 버킷별 최대 influencer 값 수를 구분하며 1400은 근삿값이다. 140의 model_bytes는 실행 통계다. 142는 exclude_interim과 page, 점수 조건을 따로 적용한다. 141의 top_n은 작업별 최댓값 중 상위 값의 평균이다. 147의 skip_result만으로는 학습이 멈추지 않는다. 144의 일정은 기본적으로 결과와 모델 갱신을 모두 생략한다. 139에서 over_field_name 예측은 지원하지 않는다. 566·567의 Machine learning anomaly detection 및 ML 이상 탐지 규칙은 양쪽 Platinum·Enterprise다. 체험판 실험을 Basic 근거로 쓰지 않는다.
- 1708의 timestamp는 생성 시각이고 latest_record_time_stamp와 latest_result_time_stamp는 처리 입력과 버킷 결과의 시각이다. 1494에서 delete_intervening_results 기본값은 false다. 예제의 true와 1495의 전체 초기화를 구분한다. [기존 코드와 원본](../../../labs/replay)에서 web1·2의 advanced.top은 각 118건, 첫 점수 99.62449, 버킷은 UTC 2027-01-16 12시다. 스냅샷은 2026-12-18 14:52:04와 14:52:13에 생성됐다. 보존한 필드만으로 이미 처리한 시각을 정할 수 없다. revert와 reset 사이에 조회가 없고 after는 초기화 뒤다.
- [새 원본과 명령](../../../labs/editorial-103/revert-and-context/README.ko.md)에서 ml1·2의 첫 168시간은 같은 입력이다. 마지막 입력과 결과가 모두 168시간 경계 전이다. 두 노드에서 이후 하루의 확정 레코드는 시작 후 175~178시간 네 건으로 시각과 점수가 모두 일치했다. 복원 전과 재처리 후 최고 74.11339, 두 회차 간 점수 차 0, 삭제 복원 직후와 초기화 뒤 0건이다. 조회 한도 24건보다 적었다. 초기 기본 메모리 한도에서 열기 실패(429) 후 16 MB로 고정한 두 번만 비교했다.
- 책임자가 초기화 후 0건을 복구 증거로 요구해도 중간 조회를 빼면 언제 사라졌는지 모른다. 실무자가 생성일만으로 복원을 제안해도 입력 시각이 없으면 보류한다. 같은 건수라도 대상 시각이 바뀌면 재처리 판단을 철회한다. 업무 복구와 실제 통지 여부는 미확인이다.

## 검색 07

[원고](../../../src/content/docs/search/07-context-assembly.md) · [English](../../../src/content/docs/en/search/07-context-assembly.md) · [컬렉션](../../collections/06-search.md) · [기존 검토](batch-context-review.md)

- 06에서 후보를 찾은 담당자가 같은 판본의 연장 조건이 어디서 잘렸는지, 이용 시간을 묻지 않아도 오답으로 셀지 결정한다. 12의 순위, 10의 답변 평가에 넘기기 전 절 ID와 실제 문장을 대조한다. 도입을 월요일 신청 사례로 바꾸고 단순 필터 실험의 권한 검증 주장을 제한했다.
- C07. 자체 관리형 566과 Hosted 567의 Field- and document-level security는 Platinum·Enterprise, Retrievers의 linear와 text similarity re-ranker, Inference API와 Elastic Inference Service는 Enterprise 열을 확인했다. 1672의 라이선스와 사용량, 1710의 Cloud Connect 전제는 별개다. 자체 관리형 EIS는 9.3 이상과 Enterprise 또는 활성 체험판, Cloud 계정의 체험 또는 결제 조건, 모델 가용성을 확인해야 한다. 234의 역할 합산, 241의 도구 실행 권한, 420의 monitor_inference와 238의 추적도 별개다. 사용료나 모델 제공을 보장하지 않는다. 401·413의 청크 반환과 diversify 대안은 기존 실험에서 사용하지 않았다. 특정 하위 등급에서도 가능하다고 판정하지 않는다.
- [Hosted 9.5.5 Enterprise](../../../labs/search/context-assembly/results/ech-9.5.5.json)의 unit_experiment 재집계는 조건별 8건 중 6·7·8·8건, 문맥 길이 중앙값 150·493·1807·533.5자다. [로컬 원본](../../../labs/replay/results)의 answer1·2는 회차마다 네 조건 각 8건에서 공백을 빼면 6건씩 일치했다. 빠진 값은 4시간과 100GB다. DB 상위 10절 중 2절은 두 번 모두 4위이며 인용까지 됐으나 기본 시간은 없었다. 입력 토큰 중앙값 147.5·309·925·353개와 10절 총 소요 시간 중앙값 1279.10·525.35 ms를 확인했다. 순서와 캐시를 분리하지 못해 성능 우위는 미확인이다.
- [새 비교](../../../labs/editorial-103/revert-and-context/context.py)의 context1·2는 같은 합성 문서로 질문 두 개와 절 구성 두 가지를 두 번씩 처리했다. 기본 시간을 묻지 않으면 2절 유무와 무관하게 네 답에 시간이 없었다. 직접 물었을 때 2절이 없으면 두 번 모두 근거 부족, 있으면 두 번 모두 2절 인용과 기본 4시간이다. 조건별 답변 문자열 편차는 0이었다. 검색이나 Hosted 재실행은 하지 않았다.
- 책임자가 시간 누락을 모두 실패로 세려면 먼저 필수 안내 항목을 정해야 한다. 실무자가 2절만 넣자는 제안은 기존 문의에서 반례가 나왔다. [위치 효과 연구](https://aclanthology.org/2024.tacl-1.9/)와 방해 문단을 구분한 1484의 초록을 대조했다. 문단 위치를 독립적으로 바꾸지 않았으므로 원인으로 지목하지 않는다. 실제 승인, 권한별 업무 결과와 모델 일반화는 미확인이다.

## 재심 범위

한국어 d67b50c, 영어 609eb94와 후속 dc0253e. [독해 입력과 답변](../../../labs/editorial-103/revert-and-context)은 first1·2와 reading1·2에 남겼다. 첫 영어 응답은 두 번 모두 합성 결과 대체 여부를 유보했고, 검색에서는 2절만으로 충분하다고 잘못 결론 냈다. 대체 금지와 두 조건을 명시한 뒤 동일 질문으로 두 번씩 확인했다. 두 언어 모두 시점과 조건을 구분했다. 질문을 알고 고친 문단에 대한 모델 대리 시험이다. 실제 독자와 요점만 읽은 전이 시험을 대체하지 않는다.

두 언어 320·1280px에서 일반 진입과 언어 전환, 요점 직행, Lab 8 및 기본 시간 실험 직행을 각각 8개 조합에서 확인했다. 이상 탐지 표 4개·그림 4개, 검색 표 7개·그림과 도식 각 하나, 페이지 가로 넘침 0이다. API 실습의 실제 실행 범위는 위 기록에 한정한다.

54개 중 이상 탐지 C05와 검색 C07만 근거 기록으로 변경했다. 두 편 모두 C06·12·13·21·26·42~45를 남겼다. 103편 중 41편에 미결 296→294건, 근거 4114건, 범위 밖 1154건이다. 추가 기준은 44편에서 근거 272건·미확인 212건, 59편 미등록이다. 두 편의 V04·05·07·09는 전체 검증이 남아 있다. 빌드, 링크 251쪽, SEO 250쪽, 번역, 저장 원본과 일치 여부 및 검토표 정합성은 통과했다. 완료 요구 검사는 종료 코드 1로 Draft를 유지한다.

### 원본 대조 후속 확인

[ac83bfa 검사](https://github.com/Munsik/engineering-notes/actions/runs/51548137862)가 이상 탐지 08의 영어 00과 한국어 12에서 멈췄다. 영문 월 이름을 숫자 날짜로 적고 UTC 12시 정각은 정오로 표시했다. 관측 시각과 판단은 유지했다. 두 언어에 같은 규칙을 적용하는 labs/replay/check_articles.py는 그대로 두었다. 읽기 시험은 과거 두 판의 입력 해시를 따로 대조하고 표기 수정 뒤 두 번 더 실행해 dates1·2에 보관했다. 한국어 기준 d67b50c와 미결 판정은 유지한다.
