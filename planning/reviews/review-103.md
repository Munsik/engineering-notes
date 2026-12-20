# 103편 병합 전 재검토

[12월 20일 최신 검토 · 54개 항목, 실측 정정과 독자 시험](evidence-103/README.md)

## 12월 20일 · 알림, 송신 원장, 동의어와 대화 지연 시간

[한영 본문 수정](https://github.com/Munsik/engineering-notes/commit/35c65ecd053df6a524206b8c715f2151166e19d8) · [편별 질문](reader-decisions-103.md) · [원전](sources-103.md) · [검산](../../labs/editorial-103/quantities.py)

| 원고 | 반론과 재검증 | 한영 원고에 적용한 판단 |
| --- | --- | --- |
| [탐지 02](../../src/content/docs/detection/02-universal-alerting.md) · [EN](../../src/content/docs/en/detection/02-universal-alerting.md) | 같은 분에 두 번 왔다면 실행별로 구분할 수 있어야 한다. [집계](../../labs/detection/silencing/08-results.console)는 `VALUES`로 같은 값을 한 번만 남긴다. [분 단위 요약](../../labs/detection/silencing/results/ech-9.6.0.json)은 `rep1`의 서비스별 수신 분 합계가 90이고 `notified`가 97이다. 발송 집계의 종료 시각도 비어 있다. [합성 반례](../../labs/editorial-103/notifications.py)에서 08:54에 4건과 8건을 받은 경우에 같은 합계가 나왔다. | 초 단위 실행 시각과 중복 건수, `int3`의 회복 묶음에 대한 단정을 양쪽에서 뺐다. 상태가 바뀐 통지와 재시도는 실행·상태·수신 기록으로 나눈다. 과거 실행의 원본을 복원한 결과로 쓰지 않는다. |
| [수집 03](../../src/content/docs/ingest/03-no-gap-ingest.md) · [EN](../../src/content/docs/en/ingest/03-no-gap-ingest.md) | 수량이 같아도 누락과 반복은 함께 생길 수 있다. [원장 16쌍](../../labs/editorial-103/delivery/ledgers.py)에서 송신 64,000행과 저장 64,260행을 재대조했다. 정상 종료 10회 중 8회는 원장, 2회는 실행 요약이다. | 송신 집합에서 저장 집합을 빼 누락을 구한다. 반복된 키와 초과 사본을 별도로 센다. 자동 ID와 응답 지연을 함께 적용한 두 회차에서만 각 130건이 늘었다. 이 설명을 과거 중지 실험에 소급하지 않는다. |
| [검색 05](../../src/content/docs/search/05-synonyms.md) · [EN](../../src/content/docs/en/search/05-synonyms.md) | [실험 B](../../labs/search/synonyms/results/exp_b.json)는 `galaxy`가 0→0이었다. [실험 H](../../labs/search/synonyms/results/exp_h.json)에 캐시 삭제 후 size 10 값은 없다. [새 9.6.0 실험](../../labs/editorial-103/synonym-cache/README.ko.md)에서는 두 번 모두 size 0의 쿼리를 유지하고 캐시만 우회하자 0→1이었다. | 서로 다른 실험을 분리하고 관측하지 않은 표의 칸을 제거했다. 각 회차에서 캐시 삭제 후 count와 size 0을 각각 두 번 확인했다. 이번 비교는 토크나이저가 다른 단일 문서 기능 시험이다. 성능이나 이전 결과의 지속 시간으로 확대하지 않는다. |
| [검색 11](../../src/content/docs/search/11-agent-traces.md) · [EN](../../src/content/docs/en/search/11-agent-traces.md) | [대시보드 요약](../../labs/search/agent-traces/results/ech-9.6.0.json)의 대화 150건, 요청 487건과 다른 기간의 chat span 462건을 구분했다. | p95 8.05초는 대시보드에 표시된 값이다. 대화별 지연 시간이 없어 독립적으로 계산할 수 없다. 임계값을 정하려면 동일 구간의 개별 처리 시간을 확보해야 한다. |

### 103편에서 다시 확인한 범위

- 23편의 한영 원고를 변경했다. 본문을 고친 4편과 병합 전 열리지 않던 자료 경로를 바꾼 22편 중 3편은 겹친다. 기존 기준 브랜치에 없던 경로 14개를 [실험 보관 커밋](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs)에 고정했다. [경로 검사](../../labs/editorial-103/references.py)로 기준 커밋의 237개와 고정 커밋의 207개를 확인했다. 파일과 디렉터리를 구분했다.
- GitHub 이외의 기본 주소 488개를 분류했다. 기존에 확보한 응답 481개에 [VALUES](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/values)를 추가하고, 직접 요청이 거부됐던 [여섯 출처](sources-103.md)도 공개된 구간을 다시 열었다. 구독자 전용 본문이나 원고와 연결한 모든 문장을 확인했다는 의미는 아니다.
- [검토 위치](../../labs/editorial-103/coverage.py)는 103쌍의 목차, 질문, 출처, 반론, 핵심 판단과 보안 36편의 추가 검토 기록을 연결한다. 한영 표기에서 숫자가 달랐던 핵심 판단 10쌍을 비교했다. 숫자·수사 표기, 만 단위, 날짜 및 시각 표기가 달랐다. 수집 03의 누락 방향과 검색 11의 지연 시간 근거는 위와 같이 보강했다.
- **병합 보류.** 검토표와 실행 결과만으로 모든 사실 문장과 원전의 대응, 편별 적용 기준의 최종 편집 판정, 독자가 원고를 읽고 실제로 내린 결정을 입증하지 않는다. 아래의 수치와 판단은 각 검토 당시의 기록이다.

## 12월 20일 · 강제 병합의 실제 측정 간격

[데이터 02 한글](../../src/content/docs/data/02-merge-and-force-merge.md)과 [영어](../../src/content/docs/en/data/02-merge-and-force-merge.md)에서 150ms 간격으로 읽었다는 설명을 수정했다. [기존 수집기](https://github.com/Munsik/engineering-notes/blob/88e61fba2ab331342af56882fe9bbdbbaedb00ec/labs/data/segments-and-merge/lab.js)는 통계 조회와 작업 상태 확인 후 150ms를 기다렸다. [원본과 CSV 63개 표본 대조](../../labs/data/segments-and-merge/check-samples.py) 결과 replica가 없는 인덱스의 간격은 278~315ms, 하나인 인덱스는 237~293ms였다. [인덱스 통계의 집계 범위](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-stats)를 확인했다. 720.9MB는 두 복사본의 합계다. 각 복사본의 시작 시각, 병합 중 파일별 용량과 단계별 소요 시간은 이 자료에서 확인할 수 없다.

두 보관 기록에서 마지막 표본 시각과 종료 시간의 차이는 각각 200ms, 5,046ms다. 기존 코드가 마지막 대기 5초를 포함하는 것과 첫 기록이 일치하지 않아 두 실행의 병합 소요 시간을 근거에서 뺐다. [수정한 함수의 모의 시계 시험](../../labs/data/segments-and-merge/check-peak.mjs)에서 완료 확인과 대기를 분리하고 오류 일곱 종류를 확인했다. ECH에서 다시 성능을 측정한 결과는 아니다. 두 표본 사이의 더 높은 순간값은 여전히 놓칠 수 있다. 양쪽 원고 모두 [공식 여유 공간 안내](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge)와 관측한 총량을 구분하고, 쓰기 종료와 각 노드의 공간을 먼저 확인하도록 했다.

이하 주소·문구 수는 해당 시점 기준이다. 이 추가 대조로 전체 문장 확인이나 모든 편의 편집 판정을 마쳤다고 보지 않는다. 저자가 확인한 공개 범위에는 변화가 없다.

## 12월 20일 · 공개 권한 확인과 103편 재심

[심사한 한영 원고](https://github.com/Munsik/engineering-notes/tree/7e9a29075414e28c0fd91f8718e784a58fef59ac/src/content/docs) · [54개 기준](../ARTICLE-CHECKLIST.md) · [저자 확인](asset-sources.md) · [독자 질문](reader-decisions-103.md) · [한영 핵심 판단](site-editorial-103.md)

**공개 권한은 저자 확인을 마쳤고 병합은 보류한다.** 저자는 기존 글과 코드의 공개 및 현행 라이선스 적용 권한을 확인했다. 35편의 그림 70개에 대해서는 직접 실험하고 기록한 자료를 사이트에 게시해도 된다고 확인했다. 다른 사람이 화면에 포함된 제품 인터페이스와 상표까지 재사용할 수 있다는 뜻은 아니다. 아래의 과거 미결 표시는 각 검토 시점의 기록이다.

### 54개 기준을 적용한 범위

아래 번호는 공통 체크리스트 첫 항목부터의 순서다. [검토 위치 확인](../../labs/editorial-103/coverage.py)의 `--rows`로 각 원고의 목차·질문·원전·반론·핵심 판단과 별도 보안 검토 위치를 한 줄에서 찾을 수 있다. [실행 방법](../../labs/editorial-103/README.md)에 적은 명령은 원고를 수정하지 않는다.

| 기준 | 적용 대상과 판단 | 확인하거나 보류한 이유 |
|---|---|---|
| 1~4 | 103편의 질문 두 개, 독자 결정과 겹치는 주제를 대조했다. | [후속 질문](reader-decisions-103.md)과 아래 편별 반론을 연결했다. 제품에 종속되지 않는 합성 정책에서는 제품 버전 대신 사건 원장과 정책 버전을 기준으로 삼는다. |
| 5~9 | [원전 검토](sources-103.md)와 [기능별 적용 범위](evidence-recheck.md)를 대조했다. 전면 승인은 보류한다. | 문서 안에서 기능마다 달라지는 버전·구독과 개별 주장의 연결은 링크 확인만으로 확정할 수 없다. 내부 자료는 공개 근거로 사용하지 않았다. |
| 10~17 | 실험·지표·외부 데이터가 등장하는 범위에 적용한다. [수치 검산](numeric-688.md)과 이번 추가 대조를 구분했다. | 같은 시험으로 여러 글을 뒷받침하면 공통 README와 회차 원본을 연결했다. 합성 판정은 운영 성능이나 실제 탐지율로 확대하지 않는다. 외부 데이터셋을 사용하지 않은 합성 시험에는 외부 데이터셋 이용 조건이 적용되지 않는다. 개별 원자료가 남지 않은 요약은 독립 재집계로 승인하지 않았다. |
| 18~23 | 기존 글 개정이므로 새 파일을 템플릿으로 만들어 초안 상태에서 시작하는 18번은 해당하지 않는다. | 전제와 한계, 현장 정보, 출처, 조건에 따른 결과 및 도식을 검토했다. 도식 검토는 도식이 있는 글에 한정한다. 21번의 문장별 입증은 아래 범위까지다. |
| 24~29 | 103쌍의 도입 링크, 단일 핵심 판단, 후속 조치, 저자와 출처 표시를 확인했다. | 원고의 첫 판단 문장과 비교해 접근 통제 01·03, 변경 06, 데이터 02·04·05, 수집 03, 검색 02의 과거 검토표를 고쳤다. 실제 독자에게 응답을 받은 결과는 없다. |
| 30~38 | [보안 36편](security-editorial-01-36.md)에 적용한다. 다른 67편에도 공통 한영 기준은 유지한다. | 직접 진입과 본문 진입, 예측과 실제 결과, 기록 누락 시 조치, 모바일 화면을 구분했다. 입력을 바꾸는 실습 기준은 정적인 설명 표에는 적용하지 않는다. |
| 39~41 | 보안 36편의 책임자·실무자 반론과 반례를 [합성 시험](../../labs/editorial-103/security.py)에 대조했다. | 예를 들어 보안 28의 G는 경보가 있어도 정상이고 H는 일부 기록이 없어도 위반이다. 같은 입력과 다른 기대 판정이 공존하면 판정식만으로 해소할 수 없는 오차를 남겼다. |
| 42~45 | 모든 글에 적용한다. 문장·수치 전체의 사실 확인은 미결이다. | 아래는 원문과 비교해 고친 내용과 확인 범위다. HTTP 응답이나 같은 숫자의 등장만으로 기준을 통과시키지 않았다. |
| 46~49 | 원고와 이미지의 공개 범위, 한영 문체, 독자의 다음 행동 및 관련 링크를 검토했다. | 저자 확인, 이미지 검사, 편집 판단을 구분했다. 모든 문장의 의미 일치와 반론 해소까지 일괄 승인하지 않았다. |
| 50~54 | 빌드, SEO, 링크, 초안 표시, 14개 컬렉션 목차와 [로드맵](../ROADMAP.md), 예정 목록을 대조했다. | 기존 글을 개정해 글 수와 예정 주제는 바뀌지 않았다. 103쌍 모두 양쪽 목차에서 연결된다. |

### 실측과 원본 대조에서 바뀐 판단

- [검색 01](../../src/content/docs/search/01-query-languages.md), [검색 03](../../src/content/docs/search/03-esql.md), [운영 06](../../src/content/docs/operations/06-expensive-queries.md). [공식 LIMIT 문서](https://www.elastic.co/docs/reference/query-languages/esql/commands/limit)와 [Discover 표시 기준](https://www.elastic.co/docs/explore-analyze/discover/esql-results)을 나눠 확인했다. [9.6.0 단일 노드 두 회](../../labs/editorial-103/esql-limits/README.ko.md)에서 일반 FROM 질의의 상한만 높이자 명시한 10,003행이 반환됐다. LIMIT 생략 시에는 계속 1,000행이었다. LIMIT 5를 집계 앞에 놓으면 5건, 뒤에 놓으면 10,003건을 셌다. 입력 전송에 실패한 개발 중 시도는 제외했다.
- [데이터 01 원본 재계산](../../labs/editorial-103/segments.py). 5만 건 간격의 표본 최댓값은 45개와 46개였다. 적재 직후 집계한 45개와 47개는 별도 관측이다. 같은 회차의 30초 설정과 비교한 저장 크기 차이는 35.0%와 33.9%였다. 커밋 수와 검색 가능 개수의 합이 전체를 넘으므로 두 집합이 겹친다. 27개가 모두 검색 불가능했다는 결론을 철회했다.
- [수집과 검색의 분모·단위](../../labs/editorial-103/quantities.py). 수집 06의 8,000 EPS 중지 두 회는 64,000건 중 38,520개와 50,063개의 고유 ID를 확인했다. 수신 기준 ACK 비율과 송신 기준 도착률을 따로 계산했다. 수집 08은 최초 온라인 정책 확인 시각, 검색 07은 두 역할의 도구 호출 수와 별도 실험의 중앙값, 검색 11은 대시보드의 대화 수·요청 수·지연 요약을 대조했다. 검색 11의 원시 대화별 지연 분포를 복원했다는 뜻은 아니다.

### 빌드와 실습

최종 원고에서 251페이지의 링크, 공개 HTML과 사이트맵 250개, 한영 번역 기준 125개를 검사했다. 206개 원고의 날짜·저자·라이선스·인용과 핵심 판단을 확인했다. 320px와 1280px에서 각각 103편의 한영 왕복 전환, 화면 폭당 표 1,196개를 확인했다. 가로 스크롤이 필요한 표는 각각 402개와 2개였고, 끝 열에 접근하지 못한 표는 없었다. 핵심 판단 진입 검사는 Elastic 268건과 보안 216건을 통과했다. 이 원고 변경 전에 완료한 보안 실습 272개 조합과 추가 반례 104개 조합은 입력과 코드를 변경하지 않았다.

### 발행 판단에 남긴 한계

원고의 GitHub 외부 기본 주소 486개 중 기존 475개에서 추출한 본문이 이전과 일치했다. 공지 목록 한 곳은 조회 수만 달라졌고, 새로 인용한 한도와 결과 표시 문서 2개를 확인했다. 나머지 8개는 아래 공개 자료 대조 범위를 유지한다. 컬렉션 계획의 추가 주소 23개와 저장소의 파일·폴더 참조 438개도 확인했다. 고정된 리비전의 191개는 해당 커밋에서, main을 가리키는 247개는 병합을 가정한 원고 트리에서 대조했다.

본문·표에서 추출한 29,299개 구절의 원전 후보를 다시 찾았다. 그중 숫자 표기가 자동으로 대응되지 않은 구절은 784개, 검색어가 겹치지 않은 구절은 1,257개였다. 질문, 예시와 버전 표기까지 포함한 검토 후보로, 두 수는 합산하지 않는다. 실제로 시간·반올림·단위·질의 순서의 차이는 원본으로 따로 확인했다. 코드와 표를 포함한 별도 행 목록은 양쪽 표가 각각 4,139행, 비어 있지 않은 코드가 한국어 4,169행, 영어 4,170행이었다. 한 줄 차이는 제조 예제 YAML 설명의 줄바꿈이었다. 이 대조로 모든 문장이 참이거나 독자가 모두 이해했다고 결론 내릴 수 없다.

## 앞선 검토 · 0c097da 당시 저자와 한영 원고 재검토

[검토 대상 원고](https://github.com/Munsik/engineering-notes/tree/e1a08ea1624967bb6920a9ebd172666de0c48cea/src/content/docs) · [103편의 독자 질문과 판단 기준](reader-decisions-103.md) · [저자와 그림 출처](asset-sources.md)

두 작성자 표기가 같은 계정을 가리킨다는 저자의 확인을 받았다. [프로필 README](https://github.com/Munsik/Munsik)에 맞춰 이름은 Munsik Kim, 계정은 [@Munsik](https://github.com/Munsik)으로 쓴다. 글과 코드의 기존 이용 조건은 유지한다. 저자 확인으로 회사나 외부 자료의 공개 허락까지 확인한 것은 아니다.

| 원고 | 근거와 수정한 판단 |
|---|---|
| 접근 통제 01 | 부서 이동 후 권한 조합을 재현한 테스트 계정으로 허용 문서와 제외 문서를 각각 조회한다. |
| 운영 03 | [Red Hat 공개 질문](https://access.redhat.com/solutions/3726391)의 조건은 RHEL 7과 TuneD 미사용이다. TuneD가 실행되는 환경의 별도 점검 항목을 분리했다. 구독자용 답변을 인용하지 않았다. |
| 보안 01 | [MITRE 보고서와 Doodson 외 초록](../../src/content/docs/security-detection/01-what-to-detect.md)의 관련 분석을 한 번만 센다. 분모 5,957,005는 순서 후보의 수다. |
| 이상 탐지 01·04·08 | [영향 요인 결과](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results)는 원인 조사의 단서다. 점수만으로 원인을 확정하지 않는다. |
| 이상 탐지 09 | [두 번의 실행 결과](../../labs/editorial-103/rounding/README.ko.md)에서 0.01%p 차이로도 정수 표기가 바뀌었다. 저장 정밀도와 변환 순서에 한정한 시험이다. |
| 데이터 02 | [샤드별 병합 한도](../../src/content/docs/data/02-merge-and-force-merge.md)의 기본값 계산에 쓰는 프로세서 수를 9.4.0~9.4.5, 9.5.0~9.5.5, 9.6.0 소스에서 확인했다. 9.4.4와 9.4.5 사이, 9.5.0과 9.5.1 사이에 계산 기준이 달라졌다. |
| 데이터 04 | [9.5.5](https://github.com/elastic/elasticsearch/blob/v9.5.5/server/src/main/java/org/elasticsearch/cluster/metadata/DataStreamLifecycle.java#L94-L97)와 [9.6.0](https://github.com/elastic/elasticsearch/blob/v9.6.0/server/src/main/java/org/elasticsearch/cluster/metadata/DataStreamLifecycle.java#L94-L97)에서 데이터 스트림 수명 주기의 기본 롤오버 조건을 대조했다. ILM의 내장 정책과 따로 표기했다. |

### 대조 범위와 남은 판단

- 한영 본문에서 추출한 이 저장소의 파일·폴더 참조 435개를 Git 객체와 대조했다. 191개는 고정된 리비전에서, main을 가리키는 244개는 병합 뒤의 경로를 확인하기 위해 PR 원고 트리에서 검사했다.
- GitHub 외부 링크는 절 표시를 포함하면 531개, 절 표시를 빼면 484개다. 476개는 두 번 추출한 본문이 일치했다. [접근 제한이 있던 여섯 출처](sources-103.md)와 [RFC 7009 §2.1](https://www.rfc-editor.org/rfc/rfc7009.html#section-2.1), [MITRE의 기법 매핑 주의 사항](https://attack.mitre.org/resources/pre-introduction/)은 공개된 범위에서 별도로 대조했다. 후자는 검색 결과에 노출된 해당 절을 확인했다.
- 표와 본문을 나눠 추출한 한영 29,273개 구절에서 출처와 실험 기록을 검색했다. 이 중 780개에는 자동으로 대응시키지 못한 수치나 버전 표기가 있었고 1,262개에는 출처와 겹치는 검색어가 없었다. 두 집합은 겹칠 수 있다. 예시, 질문과 표 제목도 포함되므로 사실 문장 수나 오류 건수로 해석하지 않는다. [버전별 적용 범위](evidence-recheck.md)와 위 사례를 직접 대조했지만 모든 사실 문장의 입증이 끝나지는 않았다.
- 원고의 코드 블록은 언어별 392개다. 217쌍은 동일하고 48쌍은 공백·주석 정리 후 같았다. 도식 85쌍은 별도로 구분했다. 나머지 42쌍에서 템플릿 변수, URL과 두 자리 이상 숫자 등을 비교했을 때 차이가 난 두 쌍은 제조 예제의 사유와 메모에 표시할 기본 문구다. 실행 동등성을 증명하는 검사는 아니다.
- 보안 36편을 포함해 글마다 후속 질문과 예상 답변을 추가했다. 독자 이해도, 편별 기준의 최종 충족 여부, 공개 권한 확인이 남아 있어 병합을 보류한다.

## 앞선 검토 기록

> [12월 20일 운영 지침 대조 및 ECH 추가 시험](production-guidance-103.md)에서 단일 노드 비교의 범위를 좁혔다. 기존 500 EPS 중지 2회차는 전환 판단 근거에서 제외하고 확인 응답 지연 실험으로 대체했다.

> 12월 20일 후속 검토는 [수치 표기와 재실측](numeric-688.md) 및 [그림별 이력](asset-sources.md)에 기록했다. 아래 원고와 링크 수는 각 검토 시점 기준이다. 병합 보류를 유지한다.

[최신 재심과 숫자 대조 위치](evidence-recheck.md)에서 이번 수정분과 남은 확인 항목을 함께 확인할 수 있다.

2026-12-19 KST · [기준 원고](https://github.com/Munsik/engineering-notes/tree/7e52ab2d0dd74c5393f5d9c0934dc4fbb60ae9a1) · [공통 기준](../ARTICLE-CHECKLIST.md) · [보안 검증](../SECURITY-VALIDATION.md) · [두 회차 원본과 판정식](../../labs/editorial-103/)

**후속 검토** · [103편별 원전과 추가 실측](sources-103.md)에서 이번에 수정한 판단과 재실행 범위를 확인할 수 있다. 아래의 14편·53편 구분과 링크 수는 앞선 검토 시점의 기록이다. 병합 보류는 유지한다.

## 앞선 검토 범위

**수정 범위는 한국어 103편과 영어 103편이다.** 보안 36편의 실습과 Elastic 14편에서 다룬 일부 동작을 두 번씩 새로 실행했다. Elastic의 나머지 53편은 기존 자료를 사용했다. 표의 각 행은 그 글의 한영판을 한 쌍으로 다룬다. 새 실험은 여러 글이 공유한다. 이전 [핵심 판단 대조표](site-editorial-103.md)와 [보안 36편 기록](security-editorial-01-36.md)은 각 시점의 기록으로 남긴다.

## 병합 판정 · 보류

[PR #100](https://github.com/Munsik/engineering-notes/pull/100)의 대상은 보안 36편과 Elastic 67편의 두 언어 원고다. 아래 표는 글별 검토 내역이다. [병합 조건](../ARTICLE-CHECKLIST.md#병합-조건)을 충족하려면 다음 사항까지 확인하고 여섯 단계의 미결 항목이 모두 없어야 한다.

- 각 사실 문장과 수치를 원전의 해당 절 또는 실험 원본에 대조한다. 원고에서 다룬 버전·배포 형태·기능 단계·라이선스별로 주장이 성립하는지 확인한다. HTTP 응답 성공만으로 인용을 승인하지 않는다.
- 기존 기록을 사용한 53편을 포함해 근거가 본문의 비교와 결론을 지지하는지 확인한다. 재실측이 필요한 경우 입력, 분모와 원본을 남기고 재심한다. 실제로 확인할 수 없는 해석은 한영 원고에서 함께 걷어낸다.
- 한영판과 실습에서 독자가 같은 근거로 판단에 도달하는지 확인한다. 제목·본문·핵심 판단의 결론, 예외와 다음 행동을 대조하고 적용되지 않는 항목은 이유를 남긴다.

[직전 검토본](https://github.com/Munsik/engineering-notes/tree/5f8b4aa9a051e1370a62b827e271741c8156d511) 이후 데이터 02, 운영 03, 검색 06·10·11의 두 언어 원고에 정정 내용과 날짜를 표시했다. 한국어 제품 용어를 정리하고 한영 소제목 82곳을 고쳤다. 기존 절 주소를 보존하고 문서 안의 링크는 새 제목으로 연결했다.

## 여섯 단계와 판정 기준

1. **독자 질문과 문체**. Elastic 원고는 일반적인 빈도·경험 단정이나 목차 예고를 덜고 판단이 갈리는 업무 상황으로 시작한다. 보안 글은 기존 사례로 시작해 핵심 판단에 인계할 증거와 예외를 보완했다. 새 글이나 URL을 만들지 않았다. [첫 개정](https://github.com/Munsik/engineering-notes/compare/7e52ab2...1a5cb2e)에서 양쪽 문안을 비교할 수 있다.
2. **출처와 기술 범위**. 한영 본문의 외부 Markdown 링크 대상을 대조했다. 이 저장소의 blob·tree 경로 382개를 참조 리비전으로 확인했다. GitHub 외 주소는 앵커를 제외하고 464개를 요청했다. 455개가 HTTP 200이었고 여기에는 www.elastic.co 406개가 포함된다. 아래 참조 열은 대표 원본과 문서이며 한 출처를 여러 번 인용해도 독립 증거로 더하지 않는다. 내려받은 문서는 저장소에 복제하지 않았다.
3. **반론**. 아래 질문은 책임자가 판단할 비용과 우선순위다. 그 옆의 반례는 해당 주장을 뒤집을 관측 또는 시험 조건이다. 별도 외부 심사자가 참여하지 않았다. 운영 효과를 새로 단정하지 않는다.
4. **재실행**. [실험 등록부](../../labs/editorial-103/README.md)의 행 번호는 두 NDJSON 파일에서 같다. 9.6.0 단일 노드 두 회차에서 입력, 상태 코드, 결과 집합을 비교했다. 보안 원본, 공통 조건, 누락 시점은 해당 실습의 계획과 판정표에 있다. 저장 자료에서 계산한 비율이나 이전 실행을 이번 회차에 포함하지 않았다.
5. **한영 대조**. 역할, 시간 경계, 확인한 결과와 미확인 상태를 두 판에 함께 반영했다. 본문 코드 블록을 이전 판과 비교하고 한영 차이가 있는 설명, 예제 텍스트, 프롬프트를 구분했다. 언어가 다른 프롬프트를 새 모델에 입력해 동등성을 시험하지 않았다. 반복되는 실험 환경과 출처 고지는 직접 진입 독자를 위해 유지했다.
6. **재심**. ‘재현’은 명시한 조건의 결과만, ‘기록’은 기존 기록을 근거로 한 제한된 편집 판단만 인정한다. ‘절차’는 시험이나 확인 순서에 한한다. ‘보류’에 적힌 확대 해석은 승인하지 않는다. 원고 수정과 검토 기록은 병합·배포 승인과 별개다.

## 결과가 달라지는 사례

| 글 | 수정 전 문제 | 재검토 결과와 반영 |
|---|---|---|
| 보안 01·21·28 | 규칙을 더하는 비용이나 기록 누락이 단일 성공 건수에 가려짐 | 01은 추가 조건으로 사라진 조사 4건이 전부 실제 피해였다. 추가 21의 C·F는 같은 입력에 반대 판정이 필요하다. 추가 28의 G는 경보가 울린 정상, H는 기록이 불완전한 위반이다. 반복 실행 뒤에도 이 불일치를 보존했다. |
| 데이터 02 | 디스크 사용률 기준과 여유 공간의 방향이 바뀜 | [설정 예시](../../labs/data/segments-and-merge/expunge-by-policy.console)는 허용 사용률을 95%에서 99%로 올리면서 headroom도 바꾼다. 단독 원인 주장을 걷고 원고와 README, 예제 주석을 함께 수정했다. |
| 운영 03 | 배포판 전체에 동일한 우선순위를 적용 | Ubuntu 재현과 RHEL 설정 확인을 분리했다. TuneD 재적용과 재부팅 후의 실제 값을 확인한다. |
| 이상 탐지 10 | 판정한 3건의 정탐 비율을 전체 감시 효과로 읽을 수 있음 | 경보 5건에서 미판정 2건에 따른 하한과 상한을 2/5와 4/5로 추가했다. 경보가 없는 사고는 별도 원장으로 확인한다. |
| 검색 06·10 | 질의 한 건의 비중과 실제 변동 폭을 혼동. 토큰 비율을 비용으로 단정 | 1/36은 이진 적중 한 건의 변화다. 같은 답의 판정은 33·34·33·32였다. 최댓값과 최솟값 차이는 2/36이다. 수동 실행의 경보는 correctness 조건만 만족했다. 두 채점 입력 평균의 합은 답변 평균의 12.1%이며 청구액은 미확인이다. |
| 검색 11·12 | 경보 상태와 발송 수를 혼동. 예측 전에 결과가 보임 | 11은 수신 기록이 없는 상태에서 발송 횟수를 확정하지 않는다. 12는 최초 예상, 입력 관측, 입력 범위 조절, 초기화, 원문 복귀 순서로 바꿨다. |

## 보안 36편

[발행 순서](../SECURITY.md) 기준이다. 각 행의 첫 실습과 추가 시험을 합산하지 않는다. [NIST SP 800-53 Rev. 5](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) [OSCAL 5.2.0](https://github.com/usnistgov/oscal-content/blob/main/nist.gov/SP800-53/rev5/json/NIST_SP-800-53_rev5_catalog.json)에서 03~36의 참조 84개, 고유 통제·강화 항목 37개의 식별자와 제목을 확인했다. 이 매핑은 제품 인증이나 운영 효과의 증거가 아니다. 원문 SHA-256은 `64ca6b4161de51ab6af098a7d101d326f14c95e1abf721396cd8a049e8115eeb`이다.

| 순번과 원고 | 책임자 질문 | 실무 반례와 수정 초점 | 기준과 두 회차 근거 | 판정 |
|---|---|---|---|---|
| 01 [한](../../src/content/docs/security-detection/01-what-to-detect.md) · [영](../../src/content/docs/en/security-detection/01-what-to-detect.md) | 조사량을 줄인 대가로 놓칠 피해는 얼마인가 | 열람 조건을 추가했는데 오탐은 그대로 | [합성 룰](../../labs/security-detection/) | 재현 · 실습 한정 |
| 02 [한](../../src/content/docs/security/architecture/01-control-placement.md) · [영](../../src/content/docs/en/security/architecture/01-control-placement.md) | 한 곳만 바꾼다면 어느 잔여 경로를 용인할까 | 공통 검사를 거치지 않는 P2의 수신 기록 27 | [로컬 수신](../../labs/security/architecture/01-control-placement/) | 재현 · 실습 한정 |
| 03 [한](../../src/content/docs/security-detection/02-path-length.md) · [영](../../src/content/docs/en/security-detection/02-path-length.md) | 이미 읽힌 정보의 피해와 예방 중 어느 것이 급한가 | 경유 횟수와 급여 원본 열람이 불일치 | [RA-3, AU-6](../../labs/security/decisions/03-path-length/) | 재현 · 실습 한정 |
| 04 [한](../../src/content/docs/security/identity/01-account-cutoff.md) · [영](../../src/content/docs/en/security/identity/01-account-cutoff.md) | 계약 종료 뒤 결산을 누가 인계받는가 | 새 로그인만 거절해도 기존 세션과 예약 실행이 남을 수 있음 | [AC-2.3, AC-12, AC-3.8](../../labs/security/decisions/04-account-cutoff/) · [추가](../../labs/security/rechecks/04/) | 재현 · 실습 한정 |
| 05 [한](../../src/content/docs/security/data-loss/01-read-vs-send.md) · [영](../../src/content/docs/en/security/data-loss/01-read-vs-send.md) | 외부 전송을 승인할 사람은 누구인가 | 사내 저장 허용과 수신처 확인만으로 발송을 판단 | [AC-3, AC-4, AC-21](../../labs/security/decisions/05-read-vs-send/) | 재현 · 실습 한정 |
| 06 [한](../../src/content/docs/security/assurance/01-enforcement-proof.md) · [영](../../src/content/docs/en/security/assurance/01-enforcement-proof.md) | 후속 처리된 주문의 정정 비용은 누가 부담하는가 | 거절 기록이 있어도 동일 버전 원장에 저장 | [CA-2, AU-3, AU-6](../../labs/security/decisions/06-enforcement-proof/) · [추가](../../labs/security/rechecks/06/) | 재현 · 실습 한정 |
| 07 [한](../../src/content/docs/security/agents/01-agent-scope.md) · [영](../../src/content/docs/en/security/agents/01-agent-scope.md) | 요약까지 다시 시키는 비용이 필요한가 | 요약 위임만 있고 발송 위임이 없음 | [AC-6, AC-3](../../labs/security/decisions/07-agent-scope/) | 재현 · 실습 한정 |
| 08 [한](../../src/content/docs/security-detection/04-event-link.md) · [영](../../src/content/docs/en/security-detection/04-event-link.md) | 조사 중복을 어떻게 줄일까 | 동일 작업의 권한 변경이 늦게 도착 | [AU-6, AU-8, SI-4](../../labs/security/decisions/08-event-link/) | 재현 · 실습 한정 |
| 09 [한](../../src/content/docs/security-detection/03-after-sign-in.md) · [영](../../src/content/docs/en/security-detection/03-after-sign-in.md) | 정상 출장자까지 계정을 중지해야 하는가 | 본인 로그인과 지점 권한 변경 승인을 혼동 | [AC-2.12, AU-6.3](../../labs/security/decisions/09-after-sign-in/) · [추가](../../labs/security/rechecks/09/) | 재현 · 실습 한정 |
| 10 [한](../../src/content/docs/security-detection/05-alert-exceptions.md) · [영](../../src/content/docs/en/security-detection/05-alert-exceptions.md) | 야간 경보 감소가 정상화의 증거인가 | 같은 정산 계정의 다른 수신처까지 예외 처리 | [SI-4.5, AU-6](../../labs/security/decisions/10-alert-exceptions/) | 재현 · 실습 한정 |
| 11 [한](../../src/content/docs/security/data-loss/02-small-exports.md) · [영](../../src/content/docs/en/security/data-loss/02-small-exports.md) | 분할 전송의 노출 규모를 얼마로 보고할까 | 네 번에 걸쳐 같은 자료가 반복됨 | [SI-4, AU-6.3](../../labs/security/decisions/11-small-exports/) | 재현 · 실습 한정 |
| 12 [한](../../src/content/docs/security/assurance/02-log-receipts.md) · [영](../../src/content/docs/en/security/assurance/02-log-receipts.md) | 경보 지연의 책임을 어느 단계에서 확인할까 | 동일 번호 두 건이 누락 한 건을 가림 | [AU-5, AU-12, AU-8](../../labs/security/decisions/12-log-receipts/) · [추가](../../labs/security/rechecks/12/) | 재현 · 실습 한정 |
| 13 [한](../../src/content/docs/security/architecture/04-outage-policy.md) · [영](../../src/content/docs/en/security/architecture/04-outage-policy.md) | 승인 장애 중 지급을 얼마나 보류할 수 있나 | 복구 뒤 원래 지급 요청이 재처리될 가능성 | [SC-24, CP-2](../../labs/security/decisions/13-outage-policy/) | 재현 · 실습 한정 |
| 14 [한](../../src/content/docs/security/data-loss/03-changed-file.md) · [영](../../src/content/docs/en/security/data-loss/03-changed-file.md) | 재승인한 파일로 실제 전송되었나 | 대기열에 남은 이전 파일 | [AC-4, SI-10](../../labs/security/decisions/14-changed-file/) | 재현 · 실습 한정 |
| 15 [한](../../src/content/docs/security/identity/02-needed-rights.md) · [영](../../src/content/docs/en/security/identity/02-needed-rights.md) | 결산을 중단하지 않고 권한을 줄일 수 있는가 | 월간 관측에서 분기 업무가 제외됨 | [AC-6, AC-6.7](../../labs/security/decisions/15-needed-rights/) | 재현 · 실습 한정 |
| 16 [한](../../src/content/docs/security-detection/06-technique-evidence.md) · [영](../../src/content/docs/en/security-detection/06-technique-evidence.md) | 미실시와 수신 누락을 누가 각각 해결하는가 | 기법 여러 개가 동일 행위를 가리킴 | [CA-2, SI-4](../../labs/security/decisions/16-technique-evidence/) | 재현 · 실습 한정 |
| 17 [한](../../src/content/docs/security/assurance/03-denominator.md) · [영](../../src/content/docs/en/security/assurance/03-denominator.md) | 분기 탐지율로 어느 범위까지 책임질 수 있는가 | 미확인 5건을 빼면 19/20, 전체 경계는 19/25와 24/25 | [CA-2, CA-7](../../labs/security/decisions/17-denominator/) | 재현 · 실습 한정 |
| 18 [한](../../src/content/docs/security/agents/02-document-boundary.md) · [영](../../src/content/docs/en/security/agents/02-document-boundary.md) | 문서 발행자에게 발송 지시권도 있는가 | 공식 문서에 삽입된 전송 요청 | [AC-3, SI-10](../../labs/security/decisions/18-document-boundary/) | 재현 · 실습 한정 |
| 19 [한](../../src/content/docs/security/agents/03-approval-drift.md) · [영](../../src/content/docs/en/security/agents/03-approval-drift.md) | 승인자가 일괄 발송 위험을 인지했는가 | 문안은 같고 대상만 일괄로 바뀜 | [AC-3, CM-3](../../labs/security/decisions/19-approval-drift/) · [추가](../../labs/security/rechecks/19/) | 재현 · 실습 한정 |
| 20 [한](../../src/content/docs/security/architecture/05-intervene.md) · [영](../../src/content/docs/en/security/architecture/05-intervene.md) | 회수 가능한 지급을 차단 실적으로 셀까 | 중단 요청과 적용 사이 송금 완료 | [IR-4, RA-3](../../labs/security/decisions/20-intervene/) | 재현 · 실습 한정 |
| 21 [한](../../src/content/docs/security/architecture/02-second-control.md) · [영](../../src/content/docs/en/security/architecture/02-second-control.md) | 추가 차단이 오차단 비용을 상쇄할까 | 보충 C와 F의 입력은 동일하나 업무 기준은 반대 | [SC-7, CA-2](../../labs/security/decisions/21-second-control/) · [추가](../../labs/security/rechecks/21/) | 재현 · 불일치 유지 |
| 22 [한](../../src/content/docs/security/architecture/03-network-boundary.md) · [영](../../src/content/docs/en/security/architecture/03-network-boundary.md) | 지점 간 열람과 정상 보고를 모두 보장했나 | 직접 연결 금지 후 보고서 서비스의 우회 접근 가능성 | [SC-7, AC-3, AC-4](../../labs/security/decisions/22-network-boundary/) | 재현 · 실습 한정 |
| 23 [한](../../src/content/docs/security/identity/03-combined-roles.md) · [영](../../src/content/docs/en/security/identity/03-combined-roles.md) | 두 명의 승인자를 실제로 확보했나 | 두 계정이 한 사람에게 겹치는 위임 기간 | [AC-5, AC-6](../../labs/security/decisions/23-combined-roles/) | 재현 · 실습 한정 |
| 24 [한](../../src/content/docs/security/identity/04-service-owner.md) · [영](../../src/content/docs/en/security/identity/04-service-owner.md) | 정산 계정의 운영 인계를 언제 승인할까 | 성공한 재시도가 여전히 이전 인증 정보를 사용 | [AC-2, IA-5, PS-5](../../labs/security/decisions/24-service-owner/) | 재현 · 실습 한정 |
| 25 [한](../../src/content/docs/security/identity/05-temporary-admin.md) · [영](../../src/content/docs/en/security/identity/05-temporary-admin.md) | 진행 중인 복구와 새 변경의 승인자가 같은가 | 접속은 만료 전, 저장은 만료 뒤 | [AC-2.2, AC-2.7, AC-12](../../labs/security/decisions/25-temporary-admin/) | 재현 · 실습 한정 |
| 26 [한](../../src/content/docs/security/data-loss/04-receipt-evidence.md) · [영](../../src/content/docs/en/security/data-loss/04-receipt-evidence.md) | 보고 범위를 열람과 재공유까지 넓힐 수 있는가 | 발신 성공과 수신처 저장 기록의 차이 | [AU-3, IR-4, AC-21](../../labs/security/decisions/26-receipt-evidence/) · [추가](../../labs/security/rechecks/26/) | 재현 · 실습 한정 |
| 27 [한](../../src/content/docs/security/data-loss/05-handover.md) · [영](../../src/content/docs/en/security/data-loss/05-handover.md) | 승인된 인수인계까지 중지할 근거가 있는가 | 이전 승인과 일치하지 않는 단 한 건 | [AC-21, PS-4, IR-4](../../labs/security/decisions/27-handover/) | 재현 · 실습 한정 |
| 28 [한](../../src/content/docs/security/assurance/04-joint-misses.md) · [영](../../src/content/docs/en/security/assurance/04-joint-misses.md) | 오탐 조사 부담을 줄이면 어떤 피해가 감춰지는가 | 보충 G의 단일 경보는 오탐, H는 기록이 빠진 실제 위반 | [SI-4, CA-2](../../labs/security/decisions/28-joint-misses/) · [추가](../../labs/security/rechecks/28/) | 재현 · 불일치 유지 |
| 29 [한](../../src/content/docs/security/agents/04-delegation-chain.md) · [영](../../src/content/docs/en/security/agents/04-delegation-chain.md) | 재위임이 요청 범위를 넓힐 수 있는가 | 하위 도구의 넓은 읽기 권한 | [AC-6, AC-3](../../labs/security/decisions/29-delegation-chain/) · [추가](../../labs/security/rechecks/29/) | 재현 · 실습 한정 |
| 30 [한](../../src/content/docs/security/agents/05-trace-outcomes.md) · [영](../../src/content/docs/en/security/agents/05-trace-outcomes.md) | 고객에게 한 번만 환불됐다고 답할 수 있나 | 응답 없는 호출과 재시도가 같은 환불에 연결 | [AU-3, AU-6.3, IR-5](../../labs/security/decisions/30-trace-outcomes/) | 재현 · 실습 한정 |
| 31 [한](../../src/content/docs/security-detection/07-rule-lifetime.md) · [영](../../src/content/docs/en/security-detection/07-rule-lifetime.md) | 한 달간 조용했던 룰을 폐기할 수 있나 | 변환 복구로 오늘 경보만 돌아옴 | [CA-7, SI-4, CM-3](../../labs/security/decisions/31-rule-lifetime/) · [추가](../../labs/security/rechecks/31/) | 재현 · 실습 한정 |
| 32 [한](../../src/content/docs/security/assurance/05-exception-expiry.md) · [영](../../src/content/docs/en/security/assurance/05-exception-expiry.md) | 보완 절차 없는 예외를 유지할 수 있나 | 대조 완료 여부와 기한 내 완료 여부의 차이 | [CA-5, CA-7, AC-2.2](../../labs/security/decisions/32-exception-expiry/) | 재현 · 실습 한정 |
| 33 [한](../../src/content/docs/security/data-loss/06-existing-copies.md) · [영](../../src/content/docs/en/security/data-loss/06-existing-copies.md) | 누가 남은 사본의 위험을 수용할까 | 링크를 닫아도 재전달한 사본이 남음 | [AC-3.8, AC-21, IR-4](../../labs/security/decisions/33-existing-copies/) | 재현 · 실습 한정 |
| 34 [한](../../src/content/docs/security/agents/06-agent-stop.md) · [영](../../src/content/docs/en/security/agents/06-agent-stop.md) | 중지 확인만으로 언제 종결할 수 있는가 | 예약 시각 뒤 외부 시스템에서 처리 완료 | [IR-4, AC-3.8, AU-6](../../labs/security/decisions/34-agent-stop/) · [추가](../../labs/security/rechecks/34/) | 재현 · 실습 한정 |
| 35 [한](../../src/content/docs/security/architecture/06-restore-test.md) · [영](../../src/content/docs/en/security/architecture/06-restore-test.md) | 영업을 다시 열 수 있는가 | 두 거래의 반대 방향 오차가 같은 잔액을 만듦 | [CP-9.1, CP-10.2](../../labs/security/decisions/35-restore-test/) · [추가](../../labs/security/rechecks/35/) | 재현 · 실습 한정 |
| 36 [한](../../src/content/docs/security/assurance/06-quarter-evidence.md) · [영](../../src/content/docs/en/security/assurance/06-quarter-evidence.md) | 분기 전체에 대한 의견을 낼 근거가 있는가 | 마지막 날 정상이어도 배포 실패와 예외 연장 기간은 별개 | [CA-7, AU-6, CA-2](../../labs/security/decisions/36-quarter-evidence/) · [추가](../../labs/security/rechecks/36/) | 재현 · 실습 한정 |

보안 공통 보류 범위는 실환경의 사고 발생률, 미탐률, 손실 절감액, 실제 고객 환경에서의 차단 성공이다. 기존 [검증 03~08](countercheck-03-08.md), [09~20](countercheck-09-20.md), [21~30](countercheck-21-30.md), [31~36](countercheck-31-36.md)과 함께 읽는다. 보안 01의 예약 룰은 이번 합성 판정 재실행과 구분한다.

## Elastic 67편

행 번호가 있는 글만 이번 9.6.0 새 실행에 연결했다. ‘기록’의 날짜와 버전은 해당 글에 연결한 기존 원본을 따른다. 관련 제품 문서는 구현과 상태를 확인하는 기준이고, 효과는 실험 입력과 분모 안에서만 해석한다.

### 접근 통제

역할 조합은 실제 매핑에 따라 달라진다. SSO, 감사 보존과 예약 실행의 연속성은 보류한다.

| 원고 | 책임자 질문 | 실무 반례와 수정 초점 | 대표 근거 | 판정 |
|---|---|---|---|---|
| 01 [한](../../src/content/docs/access/01-roles-and-spaces.md) · [영](../../src/content/docs/en/access/01-roles-and-spaces.md) | 인사 이동 때 이전 부서 열람을 언제 종료할까 | Space만 바꾸고 인덱스 조회 권한은 유지 | [자료](../../labs/access) · [문서](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level) | [재현 11–16](../../labs/editorial-103/) |
| 02 [한](../../src/content/docs/access/02-dls-fls.md) · [영](../../src/content/docs/en/access/02-dls-fls.md) | 성능 이득 때문에 급여 노출을 감수할 수 있는가 | 같은 인덱스에 제한 없는 읽기 권한 추가 | [자료](../../labs/access) · [문서](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level) | [재현 11–16](../../labs/editorial-103/) |
| 03 [한](../../src/content/docs/access/03-audit-log.md) · [영](../../src/content/docs/en/access/03-audit-log.md) | 본문 수집의 민감정보 비용을 감당할 수 있는가 | 검색 허용 기록에서 응답 문서를 추론 | [자료](../../labs/access/03-audit-log.console) · [문서](https://www.elastic.co/docs/reference/elasticsearch/elasticsearch-audit-events) | 기록 |
| 04 [한](../../src/content/docs/access/04-api-keys.md) · [영](../../src/content/docs/en/access/04-api-keys.md) | 권한 회수와 업무 중단 중 어느 위험이 큰가 | 키 목록은 바뀌었지만 기존 예약 실행이 이전 키를 사용 | [자료](../../labs/access) · [문서](https://www.elastic.co/docs/deploy-manage/api-keys/elasticsearch-api-keys) | 기록 |
| 05 [한](../../src/content/docs/access/05-security-review.md) · [영](../../src/content/docs/en/access/05-security-review.md) | 전송 근거를 못 내는 기능을 승인할 것인가 | 인증 성공과 전송된 필드 목록은 별개 | [자료](../../labs/field-validation/access.py) · [문서](https://www.elastic.co/trust) | 기록 |
### 변경 관리

공용 객체 덮어쓰기, 운영 전환 및 이전 버전 복구 성공은 보류한다.

| 원고 | 책임자 질문 | 실무 반례와 수정 초점 | 대표 근거 | 판정 |
|---|---|---|---|---|
| 01 [한](../../src/content/docs/change/01-change-map.md) · [영](../../src/content/docs/en/change/01-change-map.md) | 원본 없는 변경을 허용할 것인가 | Git 버전과 운영 객체가 이미 달랐음 | [자료](../../labs/change/change-map.console) · [문서](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/elasticsearch) | 절차 |
| 02 [한](../../src/content/docs/change/02-change-process.md) · [영](../../src/content/docs/en/change/02-change-process.md) | 관찰 당직을 언제 해제할까 | 기존 인덱스만 쓰는 동안 새 템플릿은 미검증 | [자료](../../labs/change/change-process.console) · [문서](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/restore-snapshot#restore-feature-state) | [재현 40–49](../../labs/editorial-103/) |
| 03 [한](../../src/content/docs/change/03-managed-assets.md) · [영](../../src/content/docs/en/change/03-managed-assets.md) | 마스킹 확인 전에 재개 가능한가 | 사용자 처리 단계가 남아도 상위 호출이 빠짐 | [자료](../../labs/change/managed-assets.console) · [문서](https://www.elastic.co/docs/reference/fleet/integrations-assets-best-practices#assets-restrictions-editing-assets) | 기록 |
| 04 [한](../../src/content/docs/change/04-data-definitions.md) · [영](../../src/content/docs/en/change/04-data-definitions.md) | 오류가 나면 어느 설정을 먼저 되돌릴까 | 새 변환과 기존 매핑이 동시에 적용되는 구간 | [자료](../../labs/change/data-definitions.console) · [문서](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-index-template) | [재현 40–49](../../labs/editorial-103/) |
| 05 [한](../../src/content/docs/change/05-kibana-objects.md) · [영](../../src/content/docs/en/change/05-kibana-objects.md) | 알림이 도착하기 전에 전환할 수 있는가 | 가져오기가 성공해도 대상 커넥터 설정은 별도 | [자료](../../labs/change/kibana-objects) · [문서](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-import) | 기록 |
| 06 [한](../../src/content/docs/change/06-dashboards-as-code.md) · [영](../../src/content/docs/en/change/06-dashboards-as-code.md) | 운영에서 직접 고친 내용을 덮어써도 되는가 | 동일한 제목이 다른 데이터 뷰를 참조 | [자료](../../labs/change/dashboards-as-code) · [문서](https://www.elastic.co/docs/explore-analyze/dashboards/create-dashboards-programmatically) | 기록 |
| 07 [한](../../src/content/docs/change/07-cluster-config.md) · [영](../../src/content/docs/en/change/07-cluster-config.md) | 작업 시간 단축을 위해 동시 교체할까 | 가입 직후 샤드 복구가 끝나지 않음 | [자료](../../labs/change/cluster-config.console) · [문서](https://www.elastic.co/docs/deploy-manage/security/updating-certificates) | 기록 |
| 08 [한](../../src/content/docs/change/08-major-upgrade.md) · [영](../../src/content/docs/en/change/08-major-upgrade.md) | 재입력 불가능한 쓰기를 언제 멈출까 | 스냅샷 이후 주문이 복원 대상에서 빠짐 | [자료](../../labs/change/upgrade-precheck.console) · [문서](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/elasticsearch) | 기록 |
| 09 [한](../../src/content/docs/change/09-security-advisory.md) · [영](../../src/content/docs/en/change/09-security-advisory.md) | 긴급 중단을 정당화할 근거가 충분한가 | 설치 경로와 실제 사용 중인 런타임이 다름 | [자료](../../labs/change/version-inventory.sh) · [문서](https://www.elastic.co/product-security) | 절차 |
| 10 [한](../../src/content/docs/change/10-data-migration.md) · [영](../../src/content/docs/en/change/10-data-migration.md) | 차이가 남은 채 원본 쓰기를 끊을까 | 합계가 같아도 날짜 경계에서 서로 다른 주문이 이동 | [자료](../../labs/change/data-migration.console) · [문서](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reindex-indices#reindex-remote-compatibility) | 기록 |
| 11 [한](../../src/content/docs/change/11-upgrade-95-96.md) · [영](../../src/content/docs/en/change/11-upgrade-95-96.md) | 전환 승인 전에 어떤 업무를 시험할까 | 빈 응답으로 이후 첫 실행의 호환성까지 판단 | [자료](../../labs/change/upgrade-95-96) · [문서](https://www.elastic.co/docs/release-notes/elasticsearch/breaking-changes) | 기록 |
### 데이터 설계

작은 기능 시험을 운영 용량·지연·공간 절감률로 환산하지 않는다.

| 원고 | 책임자 질문 | 실무 반례와 수정 초점 | 대표 근거 | 판정 |
|---|---|---|---|---|
| 01 [한](../../src/content/docs/data/01-segments.md) · [영](../../src/content/docs/en/data/01-segments.md) | 검색 지연을 줄이려다 쓰기 비용을 늘릴까 | 실시간 GET 성공 직후 검색은 0건 | [자료](../../labs/data/segments-and-merge) · [문서](https://www.elastic.co/docs/manage-data/data-store/near-real-time-search) | [재현 4–10](../../labs/editorial-103/) |
| 02 [한](../../src/content/docs/data/02-merge-and-force-merge.md) · [영](../../src/content/docs/en/data/02-merge-and-force-merge.md) | 임시 공간을 확보하고도 작업할 이득이 있는가 | 병합 후 쓰기 재개로 큰 세그먼트에 삭제분이 쌓임 | [자료](../../labs/data/segments-and-merge/expunge-by-policy.console) · [문서](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed) | 기록 |
| 03 [한](../../src/content/docs/data/03-storage-footprint.md) · [영](../../src/content/docs/en/data/03-storage-footprint.md) | 보관비 절감이 원문 재구성 비용보다 큰가 | 이미 압축한 기준선에 기본 설정 대비 절감률을 적용 | [자료](../../labs/data/storage-footprint) · [문서](https://www.elastic.co/docs/reference/elasticsearch/columnar) | 기록 |
| 04 [한](../../src/content/docs/data/04-shards-and-bulk.md) · [영](../../src/content/docs/en/data/04-shards-and-bulk.md) | 배치 대기를 늘려도 처리량 이득이 있는가 | 특정 라우팅 값에 쓰기가 집중 | [자료](../../labs/data/shards-and-bulk) · [문서](https://www.elastic.co/docs/deploy-manage/deploy/elastic-cloud/differences-from-other-elasticsearch-offerings) | 기록 |
| 05 [한](../../src/content/docs/data/05-tiers-and-retention.md) · [영](../../src/content/docs/en/data/05-tiers-and-retention.md) | 비용 절감 때문에 탐지 마감 시각을 넘겨도 되는가 | 사람의 조회 빈도에서 예약 룰 제외 | [자료](../../labs/data/tiers-and-retention) · [문서](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots) | 기록 |
| 06 [한](../../src/content/docs/data/06-mappings-and-fields.md) · [영](../../src/content/docs/en/data/06-mappings-and-fields.md) | 수집 지속을 위해 일부 검색 누락을 허용할까 | 원문에는 값이 남아도 존재 쿼리에서 누락 | [자료](../../labs/data/mappings-and-fields) · [문서](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit) | [재현 33–39](../../labs/editorial-103/) |
| 07 [한](../../src/content/docs/data/07-time-series.md) · [영](../../src/content/docs/en/data/07-time-series.md) | 얼마나 오래 지연된 값을 받아야 하는가 | 시각이 같아도 장비 차원 값이 다름 | [자료](../../labs/data/time-series) · [문서](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-series-data-stream-tsds) | 기록 |
### 알림

외부 채널의 실제 도착률, 실행 지연 분포와 중복의 원인 단정은 보류한다.

| 원고 | 책임자 질문 | 실무 반례와 수정 초점 | 대표 근거 | 판정 |
|---|---|---|---|---|
| 01 [한](../../src/content/docs/detection/01-trustworthy-alerting.md) · [영](../../src/content/docs/en/detection/01-trustworthy-alerting.md) | 통지 경로가 복구될 때까지 누가 감시하는가 | 경보 생성 뒤 수신 실패 | [자료](../../labs/detection/trustworthy-alerting) · [문서](https://www.elastic.co/docs/solutions/observability/incident-management/create-custom-threshold-rule#observability-create-custom-threshold-alert-rule-trigger-no-data-alerts-optional) | 기록 |
| 02 [한](../../src/content/docs/detection/02-universal-alerting.md) · [영](../../src/content/docs/en/detection/02-universal-alerting.md) | 중복 통지 비용을 언제부터 감수하지 않을까 | 같은 경보 상태에서 전달 정책만 달라짐 | [자료](../../labs/detection/universal-alerting) · [문서](https://www.elastic.co/docs/explore-analyze/alerting/esql/setup) | 기록 |
| 03 [한](../../src/content/docs/detection/03-silencing.md) · [영](../../src/content/docs/en/detection/03-silencing.md) | 점검과 무관한 서비스의 통지를 누가 보장할까 | 점검 전부터 열린 경보가 종료 후에도 유지 | [자료](../../labs/detection/silencing) · [문서](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows) | 기록 |
### 수집

전송 경로의 실손실률, 장시간 부하와 대규모 Fleet 변경 효과는 보류한다.

| 원고 | 책임자 질문 | 실무 반례와 수정 초점 | 대표 근거 | 판정 |
|---|---|---|---|---|
| 01 [한](../../src/content/docs/ingest/01-choose-collector.md) · [영](../../src/content/docs/en/ingest/01-choose-collector.md) | 버퍼를 한 단계 더 운영할 가치가 있는가 | 첫 버퍼에 도착하기 전 손실 | [자료](../../labs/field-validation) · [문서](https://www.elastic.co/docs/reference/edot-collector) | 기록 |
| 02 [한](../../src/content/docs/ingest/02-where-to-parse.md) · [영](../../src/content/docs/en/ingest/02-where-to-parse.md) | 불완전한 문서를 허용할까 격리할까 | 파싱 실패 후 원문만 저장되거나 문서 전체가 거부됨 | [자료](../../labs/ingest/failure-remediation) · [문서](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store) | [재현 33–49](../../labs/editorial-103/) |
| 03 [한](../../src/content/docs/ingest/03-no-gap-ingest.md) · [영](../../src/content/docs/en/ingest/03-no-gap-ingest.md) | 다음 수집기 교체를 언제 시작할까 | 새 연결이 살아나도 이전 버퍼는 미전송 | [자료](../../labs/ingest/no-gap) · [문서](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-deduplication) | 기록 |
| 04 [한](../../src/content/docs/ingest/04-syslog-udp.md) · [영](../../src/content/docs/en/ingest/04-syslog-udp.md) | 송신 원장이 없을 때 수집률을 보고할 수 있는가 | 수신 커널의 드롭이 0이어도 도착 전 유실 가능 | [자료](../../labs/ingest/syslog-udp) · [문서](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp) | 기록 |
| 05 [한](../../src/content/docs/ingest/05-count-reconciliation.md) · [영](../../src/content/docs/en/ingest/05-count-reconciliation.md) | 대사 완료를 선언할 수 있는가 | 중복 두 건이 누락 두 건을 상쇄 | [자료](../../labs/ingest/reconciliation) · [문서](https://www.elastic.co/docs/api/logstash/operation/operation-nodestats) | [재현 50–62](../../labs/editorial-103/) |
| 06 [한](../../src/content/docs/ingest/06-flow-dashboard.md) · [영](../../src/content/docs/en/ingest/06-flow-dashboard.md) | 어느 구간에 먼저 증설 비용을 쓸까 | 입력 0 구간의 비율을 정상으로 오인 | [자료](../../labs/ingest/flow-dashboard) · [문서](https://www.elastic.co/docs/reference/logstash/tuning-logstash) | 기록 |
| 07 [한](../../src/content/docs/ingest/07-collector-sizing.md) · [영](../../src/content/docs/en/ingest/07-collector-sizing.md) | 몇 시간의 전송 중단을 감당할까 | 같은 처리 건수에서 이벤트 크기만 증가 | [자료](../../labs/field-validation) · [문서](https://www.elastic.co/docs/reference/fleet/install-elastic-agents#elastic-agent-installation-resource-requirements) | 기록 |
| 08 [한](../../src/content/docs/ingest/08-fleet-at-scale.md) · [영](../../src/content/docs/en/ingest/08-fleet-at-scale.md) | 정책 확대를 중지할 시점은 언제인가 | 체크인은 정상이어도 최신 이벤트가 없음 | [자료](../../labs/field-validation) · [문서](https://www.elastic.co/docs/reference/fleet/agent-health-status) | 기록 |
### 이상 탐지

새 모델 학습, 실제 조사시간, 미탐·복구율과 생산 설비 자동 제어에 대한 확대 적용을 보류한다.

| 원고 | 책임자 질문 | 실무 반례와 수정 초점 | 대표 근거 | 판정 |
|---|---|---|---|---|
| 01 [한](../../src/content/docs/ml/anomaly-detection/01-job-design.md) · [영](../../src/content/docs/en/ml/anomaly-detection/01-job-design.md) | 누구의 기준에서 벗어나야 조사할까 | 집단의 정상 범위 안에서 개인 평소 값만 급증 | [자료](../../labs/repeat-96) · [문서](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started) | 기록 |
| 02 [한](../../src/content/docs/ml/anomaly-detection/02-bucket-span-and-data.md) · [영](../../src/content/docs/en/ml/anomaly-detection/02-bucket-span-and-data.md) | 탐지 지연을 얼마나 허용할까 | 짧은 구간에 늦게 온 이벤트가 빠짐 | [자료](../../labs/repeat-96) · [문서](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale) | 기록 |
| 03 [한](../../src/content/docs/ml/anomaly-detection/03-memory-and-scale.md) · [영](../../src/content/docs/en/ml/anomaly-detection/03-memory-and-scale.md) | 예산 안에서 어느 단위까지 분리할까 | 작업 수를 고정해도 고유값 수가 증가 | [자료](../../labs/repeat-96) · [문서](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats) | 기록 |
| 04 [한](../../src/content/docs/ml/anomaly-detection/04-reading-results.md) · [영](../../src/content/docs/en/ml/anomaly-detection/04-reading-results.md) | 어느 시점의 점수로 대응을 평가할까 | 사후 정규화로 과거 점수만 바뀜 | [자료](../../labs/repeat-96) · [문서](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records) | 기록 |
| 05 [한](../../src/content/docs/ml/anomaly-detection/05-noise-and-exceptions.md) · [영](../../src/content/docs/en/ml/anomaly-detection/05-noise-and-exceptions.md) | 점검 중 다른 장애를 놓쳐도 되는가 | 결과를 건너뛰는 동작과 모델 갱신을 분리 | [자료](../../labs/repeat-96) · [문서](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job) | 기록 |
| 06 [한](../../src/content/docs/ml/anomaly-detection/06-operations.md) · [영](../../src/content/docs/en/ml/anomaly-detection/06-operations.md) | 감시 공백을 언제부터 보고할까 | 데이터 공급이 중단된 동안 점수 없음 | [자료](../../labs/anomaly-detection/alert-ingested) · [문서](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts) | 기록 |
| 07 [한](../../src/content/docs/ml/anomaly-detection/07-scenarios.md) · [영](../../src/content/docs/en/ml/anomaly-detection/07-scenarios.md) | 기본 설정으로 감시를 시작할 수 있는가 | 전체 합계에서 개별 호스트 중단이 상쇄 | [자료](../../labs/replay) · [문서](https://www.elastic.co/docs/reference/machine-learning/supplied-anomaly-detection-configurations) | 기록 |
| 08 [한](../../src/content/docs/ml/anomaly-detection/08-hands-on-lab.md) · [영](../../src/content/docs/en/ml/anomaly-detection/08-hands-on-lab.md) | 어느 예외를 운영 후보로 남길까 | 다른 기간을 비교하면 예외 효과가 섞임 | [자료](../../labs/anomaly-detection/hands-on-lab.console) · [문서](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started) | 기록 |
| 09 [한](../../src/content/docs/ml/anomaly-detection/09-manufacturing-aiops.md) · [영](../../src/content/docs/en/ml/anomaly-detection/09-manufacturing-aiops.md) | 설비에 영향을 주는 조치를 누가 승인할까 | 축약 승인 흐름에서 실제 설비 동작은 제외 | [자료](../../labs/field-validation) · [문서](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-transform) | 기록 |
| 10 [한](../../src/content/docs/ml/anomaly-detection/10-operating-loop.md) · [영](../../src/content/docs/en/ml/anomaly-detection/10-operating-loop.md) | 줄어든 조사량만큼 미탐 위험도 낮아졌는가 | 이전 확인 장애가 새 임계값 아래로 이동 | [자료](../../labs/replay/results/verdict1.json) · [문서](https://www.elastic.co/docs/explore-analyze/alerting/alerts/view-alerts) | 기록 |
| 11 [한](../../src/content/docs/ml/anomaly-detection/11-many-jobs.md) · [영](../../src/content/docs/en/ml/anomaly-detection/11-many-jobs.md) | 증설과 순차 재개 중 무엇을 택할까 | 전체 메모리가 남아도 동시 기동 한도에 도달 | [자료](../../labs/anomaly-detection/many-jobs) · [문서](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats) | 기록 |
### 운영

운영 노드 장애 재주입, 실환경 복구 시간, 동시 부하 한계의 일반화를 보류한다.

| 원고 | 책임자 질문 | 실무 반례와 수정 초점 | 대표 근거 | 판정 |
|---|---|---|---|---|
| 01 [한](../../src/content/docs/operations/01-daily-checks.md) · [영](../../src/content/docs/en/operations/01-daily-checks.md) | 당직자를 호출할 만큼 영향이 있는가 | 일시적인 최고점만 보고 지속 압박으로 판단 | [자료](../../labs/operations/daily-checks.console) · [문서](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report) | 절차 |
| 02 [한](../../src/content/docs/operations/02-red-yellow.md) · [영](../../src/content/docs/en/operations/02-red-yellow.md) | 예비 사본 없이 정비를 계속할까 | 조회 성공을 복제 완료로 해석 | [자료](../../labs/operations/red-yellow.console) · [문서](https://www.elastic.co/docs/troubleshoot/elasticsearch/red-yellow-cluster-status) | [재현 63–70](../../labs/editorial-103/) |
| 03 [한](../../src/content/docs/operations/03-node-failure-triage.md) · [영](../../src/content/docs/en/operations/03-node-failure-triage.md) | 재시작 반복 전에 어떤 증거를 보존할까 | 종료 코드 하나로 메모리 부족을 단정 | [자료](../../labs/operations/node-triage.console) · [문서](https://www.elastic.co/docs/reference/elasticsearch/jvm-settings) | 기록 |
| 04 [한](../../src/content/docs/operations/04-disk-full.md) · [영](../../src/content/docs/en/operations/04-disk-full.md) | 언제부터 밀린 쓰기를 재개할까 | 여유 공간 확보 직후에도 차단이 유지 | [자료](../../labs/operations/disk-full.console) · [문서](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors) | 기록 |
| 05 [한](../../src/content/docs/operations/05-slow-cluster.md) · [영](../../src/content/docs/en/operations/05-slow-cluster.md) | 전체 노드를 늘릴 근거가 있는가 | 한 노드의 대기가 평균에 가려짐 | [자료](../../labs/operations/slow-cluster.console) · [문서](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-cpu-usage) | 기록 |
| 06 [한](../../src/content/docs/operations/06-expensive-queries.md) · [영](../../src/content/docs/en/operations/06-expensive-queries.md) | 정상 보고서까지 금지할 것인가 | 깊은 페이지와 큰 집계는 다른 한도에 걸림 | [자료](../../labs/operations/expensive-queries.console) · [문서](https://www.elastic.co/docs/reference/query-languages/querydsl#query-dsl-allow-expensive-queries) | [재현 63–70](../../labs/editorial-103/) |
| 07 [한](../../src/content/docs/operations/07-unstable-cluster.md) · [영](../../src/content/docs/en/operations/07-unstable-cluster.md) | 불안정한 노드의 복귀를 허용할까 | 연결 단절과 상태 반영 지연이 같은 증상 | [자료](../../labs/operations/unstable-cluster.console) · [문서](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster) | 기록 |
| 08 [한](../../src/content/docs/operations/08-recoverability.md) · [영](../../src/content/docs/en/operations/08-recoverability.md) | 목표 복구 시간 안에 업무 검증까지 가능한가 | 복제본에도 논리 삭제가 전파 | [자료](../../labs/operations/recoverability.console) · [문서](https://www.elastic.co/docs/deploy-manage/production-guidance/availability-and-resilience) | 기록 |
| 09 [한](../../src/content/docs/operations/09-offline-diagnostics.md) · [영](../../src/content/docs/en/operations/09-offline-diagnostics.md) | 누가 어떤 항목의 반출을 승인할까 | 필수 시각까지 지우면 장애 구간 대조 불가 | [자료](../../labs/operations/offline-collect.sh) · [문서](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnostic) | 절차 |
| 10 [한](../../src/content/docs/operations/10-incident-runbook.md) · [영](../../src/content/docs/en/operations/10-incident-runbook.md) | 증거 확보 때문에 복구가 늦어질까 | 재기동 뒤에는 실행 중이던 작업을 다시 볼 수 없음 | [자료](../../labs/operations/incident-first-30min.console) · [문서](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster) | 절차 |
### 검색과 AI

개별 검색 동작과 합성 질문 결과에 한정한다. 신규 유료 모델 호출, 모델 우열·청구액·운영 오탐률은 보류한다.

| 원고 | 책임자 질문 | 실무 반례와 수정 초점 | 대표 근거 | 판정 |
|---|---|---|---|---|
| 01 [한](../../src/content/docs/search/01-query-languages.md) · [영](../../src/content/docs/en/search/01-query-languages.md) | 화면의 조건을 그대로 운영에 쓸 수 있는가 | 분석한 문자열과 원문 일치 조건이 다름 | [자료](../../labs/search/query-languages) · [문서](https://www.elastic.co/docs/explore-analyze/query-filter/languages) | [재현 17–20](../../labs/editorial-103/) |
| 02 [한](../../src/content/docs/search/02-query-dsl.md) · [영](../../src/content/docs/en/search/02-query-dsl.md) | 추가 결과를 허용할 수 있는가 | 필터 추가로 최소 일치 기본값 변경 | [자료](../../labs/search/query-dsl) · [문서](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-filter-context) | [재현 17–19](../../labs/editorial-103/) |
| 03 [한](../../src/content/docs/search/03-esql.md) · [영](../../src/content/docs/en/search/03-esql.md) | 빠른 쿼리로 바꿀 조건은 무엇인가 | 계산 전후의 누락 값 처리가 다름 | [자료](../../labs/search/esql) · [문서](https://www.elastic.co/docs/reference/query-languages/esql/esql-commands) | 기록 |
| 04 [한](../../src/content/docs/search/04-korean-analysis.md) · [영](../../src/content/docs/en/search/04-korean-analysis.md) | 부분 일치가 구문 검색 손실을 감수할 만큼 중요한가 | 복합어 분리로 토큰 위치가 달라짐 | [자료](../../labs/search/korean-analysis) · [문서](https://www.elastic.co/docs/manage-data/data-store/text-analysis/anatomy-of-an-analyzer) | [재현 21–23](../../labs/editorial-103/) |
| 05 [한](../../src/content/docs/search/05-synonyms.md) · [영](../../src/content/docs/en/search/05-synonyms.md) | 기존 표현의 누락을 감수할 수 있는가 | 규칙을 교체하면서 이전 동의어가 사라짐 | [자료](../../labs/search/synonyms) · [문서](https://www.elastic.co/docs/solutions/search/full-text/search-with-synonyms#synonyms-index-search-time) | [재현 24–32](../../labs/editorial-103/) |
| 06 [한](../../src/content/docs/search/06-retrieval-layer.md) · [영](../../src/content/docs/en/search/06-retrieval-layer.md) | 재정렬에 비용을 더 써야 하는가 | 후보에 없는 절은 재정렬로 회복 불가 | [자료](../../labs/search/retrieval-layer) · [문서](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis#document-extraction-with-jina-reader-on-eis) | 기록 |
| 07 [한](../../src/content/docs/search/07-context-assembly.md) · [영](../../src/content/docs/en/search/07-context-assembly.md) | 민감 정보 없이 어떤 근거를 남길까 | 정답 문서를 찾고도 입력 길이 제한으로 해당 절 탈락 | [자료](../../labs/search/context-assembly) · [문서](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-search-retrieval#highlighting-fragments) | 기록 |
| 08 [한](../../src/content/docs/search/08-model-dependency.md) · [영](../../src/content/docs/en/search/08-model-dependency.md) | 재색인과 병행 운영 비용을 감수할까 | 차원만 같고 표현 공간이 다름 | [자료](../../labs/search/model-dependency) · [문서](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-setup-configuration#default-endpoints) | 기록 |
| 09 [한](../../src/content/docs/search/09-agents-in-production.md) · [영](../../src/content/docs/en/search/09-agents-in-production.md) | 운영 인수 전에 무엇을 직접 실행할까 | 관리자 시험이 서비스 계정 권한을 가림 | [자료](../../labs/search/agents-in-production) · [문서](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/permissions) | 기록 |
| 10 [한](../../src/content/docs/search/10-rag-evaluation.md) · [영](../../src/content/docs/en/search/10-rag-evaluation.md) | 몇 건의 변화로 배포를 멈출까 | 채점만 반복해도 최저와 최고가 두 문항 차이 | [자료](../../labs/search/rag-eval/results/ech-9.6.0.json) · [문서](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/get-started) | 기록 |
| 11 [한](../../src/content/docs/search/11-agent-traces.md) · [영](../../src/content/docs/en/search/11-agent-traces.md) | 어떤 실패를 당직자에게 알릴까 | 도구 호출 전 오류가 도구 구간에 남지 않음 | [자료](../../labs/search/agent-traces/results/ech-9.6.0.json) · [문서](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/collect-traces) | 기록 |
| 12 [한](../../src/content/docs/search/12-context-metrics.md) · [영](../../src/content/docs/en/search/12-context-metrics.md) | 어느 단계의 점수로 배포를 결정할까 | 첫 순위와 승인 시간 전달 여부가 다름 | [자료](../../labs/search/context-metrics) · [문서](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/search-rank-eval) | 기록 |

## 보류 사항과 검증 한계

- 직접 요청에서 403 또는 503이었던 9개 주소는 운영 03의 Red Hat, 검색 12의 Stanford, 보안 01의 Google·MITRE·No Starch·ASD·O’Reilly·ScienceDirect·Packt다. 별도 공개 페이지와 초록을 대조하고 RHEL 전반에 대한 확언을 덜었다. Stanford는 해당 [순위 평가 절](https://nlp.stanford.edu/IR-book/html/htmledition/evaluation-of-ranked-retrieval-results-1.html)로, Packt는 [서문](https://subscription.packtpub.com/book/security/9781837636419/pref/preflvl1sec01/preface)으로 연결했다. 모든 독자의 접근, 유료 자료의 전문 및 동적으로 표시되는 모든 절의 일치는 미확인이다.
- 이전 [실측 구분](../measurement-review-2026-12-18.md)을 유지한다. [기존 25편 수치](../../labs/replay/), [대조 6편](../../labs/controlled/), [반복 실행 기록](../../labs/repeat-96/)은 일부 겹친다. 해당 검사 수를 더해 재실행한 편수로 쓰지 않는다.
- 이 기록은 103편의 결정, 반례와 수정한 주장에 대한 자체 검토다. 전체 사실 문장 하나하나의 최신 원전 재검증, 본문에서 전제한 배포 형태·기능 단계·라이선스별 대조와 독자 관점의 최종 점검이 남았다. 전 기준 무조건 통과와 공개 승인은 보류한다. HTML 검사와 자동화된 화면 조작은 독자 평가를 대체하지 않는다.

## 로컬 확인 결과

- Node 24.24.0에서 빌드와 내부 링크 251페이지, SEO·사이트맵 각 250개, 한영 기술 글 206개의 핵심 판단·인용·권리 표시, 관련 링크 618개, 번역 상태와 저장 실험 검사를 확인했다.
- Chromium에서 보안 핵심 판단 216건, 보안 03~36의 4개 화면 폭과 두 언어 272건, 추가 대조 104건, 보안 01·02의 별도 시나리오를 확인했다. 검색 12는 320·390·768·1280px에서 두 언어 각각 오답 예상과 실제 입력, K만 변경, 입력 범위 변경, 초기화, 원문 복귀를 확인했다.
- Elastic 67편의 한영 도입 링크와 인용·권리 영역은 320·1280px에서 검사했다. 첫 병렬 실행에서 브라우저 탭 하나가 종료돼 34건을 확인하지 못했다. 최종 빌드에서 다른 검사와 분리해 268건 모두 다시 실행했고 실패는 없었다. 실사이트는 확인하지 않았다.
