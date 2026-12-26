# 검색 08 · 모델을 전환하기 전에 대조할 질문

## 개정 전 검토 · 2026-12-22 16:34 KST

- V01 search/08-model-dependency.md 1f136f6에서 [직전 기록](batch-model-review.md), [기획](../../collections/06-search.md), [한국어](../../../src/content/docs/search/index.md)와 [영어](../../../src/content/docs/en/search/index.md)의 대표 주소와 FAQ, 양 언어 원고와 실험 경로를 대조한다. main·권리·공통 지침은 통합 기록을 따른다.
- V02 search/08-model-dependency.md 검색 당직자가 필수 패치 절이 필요한 질의를 보고 모델 교체를 승인할지 결정한다. 1위 비율의 분모는 같은가? 65건을 모두 옮겼어도 특정 질문의 결과가 빠졌는가? 복귀한 뒤 같은 순위를 확인했는가? 검색 06의 질문과 정답 절을 고정하고 07에서 문맥을 구성하기 전의 검색 결과만 대조한다. 10의 생성 답변 품질과 실제 패치 승인 여부는 판단하지 않는다.
- V03 search/08-model-dependency.md 01의 언어 선택부터 12의 필수 문맥 검증까지, 검색 방법을 바꿔도 필요한 근거를 찾는지 확인한 뒤 허용할 비용·오류와 복귀 조건을 남긴다. 양 언어 목차와 FAQ가 연결한 08에서 바로 시작하려면 06의 질문별 정답 절과 노출 순위를 확보한다. 변경 전·후와 복귀 후의 대상, 모델, 순위, 미확인을 기록한다. 09에서는 예약 실행과 결과의 대조를 다룬다.

## 원본 재검산과 반론 · 2026-12-22

- [ECH 9.5.5](../../../labs/search/model-dependency/results/ech-9.5.5.json)의 default_endpoint·dot_product_unit_length·alias_switch에서 1,024차원, 벡터 길이 5종, 65건·실패 0건·540ms와 중복 절 점수 0.706·0.699를 확인했다. [실험 C](../../../labs/search/retrieval-layer/results/ech-9.5.5.json)의 C1과 C4는 차원을 기록한다. v3도 cosine이라는 단정은 뺐다. [채점기](../../../labs/search/retrieval-layer/run_in_kibana.js)의 첫 적중과 소수점 세 자리 반올림을 따라 0~36개를 대입했다. 절과 문서의 일치 건수는 32·34, 0·2, 31·33으로 각 한 조합이다. 질문별 순위가 모두 남은 것은 아니다.
- [로컬 코드](../../../labs/replay/retrieval.py)의 build와 swap에서 준비·승인 시계와 건수 조회 순서를 확인했다. [첫 회](../../../labs/replay/results/rank1.json)와 [둘째](../../../labs/replay/results/rank2.json)의 모든 질문을 06 corpus와 07 unit_experiment 원본에 대조했다. 뒤 8개에는 정답 절을 할당하지 않았다. 준비 시간은 BGE-M3 3507.4·2052.8ms, EmbeddingGemma 4467.2·1560.6ms다. 전환 승인 35.09·25.76ms, 복귀 승인 30.12·27.09ms다. 과거 건수와 순위의 두 번 검산 차이는 0이다. 모델을 새로 실행하지 않았다.
- [기본값](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-setup-configuration)의 9.4 이전 생성 예외, [매핑](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-reference)의 호환 조건, [벡터 유사도](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/dense-vector)의 단위 길이, [별칭](https://www.elastic.co/docs/manage-data/data-store/aliases)의 remove 조건, [Cloud Connect](https://www.elastic.co/docs/deploy-manage/cloud-connect)의 9.3·Enterprise 또는 체험, [한도](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-rate-limits)의 Jina v5 Small 색인 열을 확인했다. 모델별 제공 단계와 전환 시 실제 비용은 보류한다.
- V06 search/08-model-dependency.md 9.6.0에서 두 회차 모두 vec 상위 3건과 gold 교집합이 있는 질문은 36개에서 32개로 줄었다. 17~20번째 질문의 첫 정답 순위는 1·1·2·1에서 4·5·6·4로 바뀌었다. 화면에 5개를 보여도 당직 절이 밀린다. 실제 당직 조치와 패치 승인 결과는 미확인이다.
- V10 search/08-model-dependency.md 책임자가 5개 노출로 해결하자는 경우 19번의 정답 6위가 반례다. 시니어가 문서 ID만 맞으면 된다고 봐도 oncall#3이 oncall#2의 절차를 대신하는지 별도 검증해야 한다. 문서만 필요한 업무라면 절 기준을 다시 정한다. 전환 후 순위와 복귀 후 건수를 구분했다. 실제 독자와 최종 승인은 미확인이다.

## 통합 재심 · 2026-12-22

[출처와 해시](batch-modelrank-sources.tsv) · [시험 계획과 원본](../../../labs/editorial-103/verdict-and-rank/) · [절별 대리 시험](batch-modelrank-reader.jsonl) · [전이 시험](../../../labs/editorial-103/reader/transfer/)

PR 100·101·102와 공유 작업 트리를 대조했다. main 8261b4a와 1f136f6에서 출처·문체·용어·보안 기준은 동일하다. PR의 체크리스트 추가 5개와 제3자 권리 고지를 적용했다. 이번 개정에서 V01·02·03·06·10을 검토했다. 전 문헌과 최초 실험 설계, 공개 시점 권리, 글 전체의 문체와 독해·최종 승인은 미결이다.

두 구독표의 Elastic Inference Service와 색인 한도 열을 확인했다. 표의 0.889·0·0.861은 36개 중 32·0·31개로 환산되고, 로컬 두 회차에서 19번의 첫 정답은 2위에서 6위로 바뀌었다. 새 9.6.0 Basic 합성 시험에서 질의 좌표만 바꾸면 a·b 두 절이 b·a로 바뀌었다가 복원됐다. 두 회차 순위 차이는 없다. 첫 절만 전달하는 조건에서 발생하는 누락이다. 실제 임베딩 모델의 품질이나 전환 비용은 이 실험으로 설명할 수 없다. 절별 모델은 6/6 일치했다.

수치의 출처와 예시 범위를 구분해 C45를 확인했다. 요점과 입력 해시가 같아 전이 응답을 재사용했다. 단답은 한국어에서 예상 N에 Y, 영어는 일치했다. 설명형은 둘 다 일치했다. 실제 초독자 검증이 아니므로 C26을 유지한다.

Chrome에서 한영 각각 320px·1280px의 일반 진입, 표 마지막 열, 언어 전환과 핵심 판단 직접 진입을 확인했다. 문서 가로 넘침이 없었다. 390px에서도 요점을 읽었다. 두 글에는 예측·초기화 버튼을 누르는 실습이 없다. 별도 실습 및 실제 초독자 확인으로 확대하지 않는다.

## 2026-12-24 · 모델 전환과 응답 기한 재심

- V08 search/08-model-dependency.md 연말 패치 절차를 검색하는 상황에서 시작해 모델 호환성과 제품 기본값을 나눴다. 매핑 시점과 재색인 시점의 조건을 별도로 설명했다. 한영 제목과 절, 용어와 반복을 재독했다.
- V11 search/08-model-dependency.md 65개 절과 36개 질문, 3위와 4위, 무응답 재시도, 두 배와 영벡터, 모델 전환과 복귀 승인 단위를 대조했다. 한영 320·1280px 일반 및 요점 직행, 표와 언어 전환을 확인했다. 독립 웹 실습 없음. [근거와 독해 미결](batch73-review.md).

## 2026-12-25 · 판정 충돌과 중복 절 재심

- V11 search/08-model-dependency.md · 44개 중 채점한 36개, 필수 절 1위에서 5위, 정렬한 세 자리의 중복, 기존 색인과 질의 모델 복구 후 재확인까지 양쪽에 맞췄다. 한국어 모델 단답과 설명형이 달라 C26·V09는 남긴다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch98-review.md).

## 2026-12-26 · 배포별 기본값과 요점 재심

- V09 search/08-model-dependency.md · 한영 요점의 결정·사례·첫 기록·전환 조건이 같다. 기대 N인 전이 질문에 31b 단답·설명형이 한영 N으로 두 회차 같았다. 320·1280px 한영 화면을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다. [119회차](batch119-review.md)

## 2026-12-26 · 효과 주장과 출처 계보 재심

- V04 search/08-model-dependency.md · 2026-12-26 Elastic 원문 13개(sha batch119와 동일)와 ECH 9.5.5·replay rank1/2·models.json 원본을 다시 받아 정의·의무(EIS 9.3+·라이선스·구독, 매핑 시점 기본값, 호환 endpoint 변경, 재색인·alias 조건, GA·Stack 9.3·EOL 빈칸, 속도 한도)와 구현 관측을 효과 주장과 나눴다. 효과 주장(질의 모델만 바꾸면 순위 변화, 점수 혼합, v3/v5 0/36, 재임베딩 후 Hit@3 36→32·1→5위)은 원본 재계산과 같고 1회·2회·합성 조건으로 한정된다. Drift-Adapter(EMNLP 2025)·Embedding-Converter(ACL 2025)·vec2vec(NeurIPS 2025)·MMTEB(ICLR 2025)와 재사용 반론 프리프린트를 대조해 모델 간 공간 비호환 전제와 일치하고 어댑터 대안은 범위 밖임을 확인했다. 모델 계보(BGE-M3 Findings ACL 2024, Jina v3·v5·EmbeddingGemma 2 프리프린트)를 남겼다(일반 웹 검색 기준). 133회차에 retrieval.py가 작업 접두어 없이 임베딩한 조건과 EmbeddingGemma 2 모델 카드의 정밀도 저하 설명을 본문에 한영 모두 넣어, 두 모델의 품질 비교로 읽지 않게 했다. 문헌은 일반 웹 검색과 초록 기준이며 학술 데이터베이스와 전문을 직접 확인하지 않았다. [133회차](batch133-review.md)
