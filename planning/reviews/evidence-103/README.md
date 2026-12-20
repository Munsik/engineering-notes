# 103편 한영 원고 심사 기록

2026년 12월 20일 · [원고 1495f4d](https://github.com/Munsik/engineering-notes/tree/1495f4d1048b678001ab8cf82fa421218309a9c3/src/content/docs) · [이전 원고와 비교](https://github.com/Munsik/engineering-notes/compare/96f7487...1495f4d) · [공통 기준](../../ARTICLE-CHECKLIST.md)

**병합 보류.** 103편 모두에 남은 항목이 있다. 기존 글 91편의 한영 원고와 접근 제어 목차를 개정했다. 나머지 12편도 동일한 목록에 포함했다. 이번 수정에는 실험 정정, 첫 판단과 반례, 조건 표기, 용어와 설명 수정이 포함된다. 보안 36편은 전체 103편에 포함한다.

| 한영 한 쌍을 한 단위로 집계 | 건수 | 판정의 의미 |
| --- | ---: | --- |
| E | 2,501 | 해당 범위에서 확인 근거가 있다. 과거 재현 기록과 이번에 직접 실행한 결과를 구분한다. |
| N | 1,146 | 대상이 아니다. 적용 범위는 아래에 기재했다. |
| P | 1,915 | 추가 확인이 필요하다. 모두 오류라는 뜻은 아니다. |
| 합계 | 5,562 | 103편 × 54개 항목. 승인률이나 독자 정답률은 계산하지 않는다. |

## 한 편을 추적하는 방법

[편별 판정](matrix.tsv)에서 파일명을 찾고 C01~C54를 [기준별 판단 근거](criteria.tsv)와 함께 읽는다. 각 행은 한영 파일 해시와 다음 자료의 행 번호를 가진다. 한쪽이라도 미결이면 두 언어를 묶어 보류한다.

- questions, sources, challenge, takeaways, security는 각각 [질문](../reader-decisions-103.md), [주요 사실과 원전](../sources-103.md), [반론](../review-103.md), [한영 판단](../site-editorial-103.md), [보안 재심](../security-editorial-01-36.md)의 행이다. 과거 기록에서 새 수정과 충돌하는 내용은 아래 정정과 현재 원고를 우선한다.
- ko_response_line과 en_response_line은 [최종 모델 응답](../../../labs/editorial-103/reader/after.jsonl)의 행이다. challenge_response_line은 [추가 응답](../../../labs/editorial-103/reader/challenge.jsonl)의 한국어 행이고 영어는 바로 다음 행이다.
- C18은 기존 원고 개정이라 해당하지 않는다. C23은 Mermaid 흐름도가 있는 69편에 적용했다. C30~41은 보안 36편에 적용했다. 첫 두 보안 실습의 서로 다른 입력 방식은 별도 시험했고 공통 예측 결과와 사례 표를 전제한 C36·37은 제외했다.
- 보안 탐지 첫 글은 제품 실험이 있다. 나머지 35편의 자체 정책 실습에는 제품의 출시 단계, 구독 등급과 기본값을 요구하는 C06·07·43을 적용하지 않았다. 표준이나 사례에 대한 출처 확인은 계속 적용한다. C17은 외부 표본·공개 예제의 사용 범위를 따져야 할 7편을 열어 두고, 별도의 외부 데이터셋을 사용하지 않은 경우에만 제외했다. [그림과 권리 확인](../asset-sources.md)은 외부 제품과 표본의 재배포 허가까지 포함하지 않는다.
- [원고별 확인 위치](locations.tsv)의 cited_ids는 [원전 목록](sources.tsv)과 연결된다. 행 번호와 해시는 이 원고에만 유효하다. 원고나 판단이 바뀌면 해당 행을 다시 연다.

## 원전과 관측이 달라 바꾼 부분

| 대상 | 반례와 수정 근거 |
| --- | --- |
| 접근 제어 01·02 | [두 번의 분리 실험](../../../labs/access/README.ko.md)에서 부서 제한과 급여 숨김을 함께 적용하면 1,000건, 평균은 null이었다. 제한 없는 읽기를 더하자 두 회차 모두 20,000건과 평균 6,349.5가 반환됐다. 역할별 설명만으로 합산 결과를 승인할 수 없다. [공식 권한 규칙](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level)과 대조했다. |
| 접근 제어 02 | 9.5.5 수집기는 12개 중 7번째 값만 보관했다. 6번째를 추정하지 않았다. [새 수집기 검증](../../../labs/access/check-perf.mjs)과 로컬 9.6.0 실측을 구분했다. 순서를 바꾸면 최초 요청 시간이 달라졌다. 두 회차 모두 5개 권한 조합에서 첫 요청과 반복 12회를 저장했다. |
| 검색 06 | [구 수집기와 검증 코드](../../../labs/search/retrieval-layer/README.md)는 시각별 정렬 순위 19/36과 중간 두 값의 평균을 구별한다. RRF와 v3의 창을 함께 넓힌 비교에서 서버 시간 차이는 74ms, 왕복 차이는 80ms였다. 질의별 순위, 네트워크 기여분과 재정렬 한 단계의 효과는 과거 집계로 구분할 수 없다. |
| 변경 07, ML 02 | [동적 설정](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-put-settings)의 권장 방식과 지원 중단을 구분했다. [Datafeed](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed)는 집계 사용 여부에 따라 권장하는 검색 구간 설정이 다르다. |
| 데이터 07, 수집 02 | 과거 시각이라도 [쓰기 가능한 이전 index](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-bound-tsds)가 받을 수 있다. 시험에서 201 중에는 [실패 저장소](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)로 간 문서도 있었다. [Beats 출력](https://www.elastic.co/docs/reference/beats/filebeat/elasticsearch-output)의 409 중복, 429 재시도와 나머지 4xx를 구분했다. |
| 운영 02·04·07 | 미할당 [샤드 종류](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-shards)를 먼저 본다. [JVM 설정](https://www.elastic.co/docs/reference/elasticsearch/jvm-settings)은 실제 덤프 경로를 확인한다. [master 부재 시 동작](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/discovery-cluster-formation-settings)은 읽기가 성공해도 최신성에 주의한다. |
| 보안 실습 | 첫 소제목 전에 입력 위치, 날짜, 고정한 조건을 확인할 수 있게 했다. 34개 판정 계획은 각 글이 가리키는 커밋에서 사례·입력·기대 답의 개수를 대조했다. 별도 반출 시험은 실제 HTTP 전송과 가정한 장애 시각을 구분했다. |
| 검색 및 보안 설명 11편 | 질문만 반복하던 설명에 확인할 기록과 조건을 넣었다. 95%는 확인된 20건에서 19건을 탐지한 수치다. [보안 실습](../../../src/content/docs/security/assurance/03-denominator.md)은 결과를 모르는 5건을 따로 표시한다. |

### 출처를 대조한 범위

원고의 프로젝트 외 주소 558개와 컬렉션에서 추가된 23개를 조사했다. 578개는 응답을 저장했고 세 주소는 별도 공개 경로에서 확인했다. [호주 정부](https://www.cyber.gov.au/publication/priority-logs-for-siem-ingestion-practitioner-guidance), [MITRE 자료](https://insiderthreat.mitre.org/wp-content/uploads/2024/06/MITREInTResearchSolutions-CyberUAM2023Analyses-24-1647_2024-05-24.pdf), [연구 초록](https://www.sciencedirect.com/science/article/abs/pii/S0167404826003561)이다. 초록 밖의 주장은 확인 범위에 넣지 않았다. 동적 페이지는 응답 본문이 짧거나 비어 있을 수 있다. Terraform 두 항목은 공급자 저장소의 [리소스 문서](https://github.com/elastic/terraform-provider-elasticstack/blob/main/docs/resources/kibana_dashboard.md)와 [공급자 문서](https://github.com/elastic/terraform-provider-elasticstack/blob/main/docs/index.md)를 사용했다.

저장소 링크는 기준 브랜치의 237개 경로와 커밋에 고정된 211개 경로에 대해 객체 종류를 확인했다. [검색 실험 실행 기록](https://github.com/Munsik/engineering-notes/actions/runs/50284754270)은 별도로 조회했다. sources.tsv에서 저장소 디렉터리는 읽을 수 있는 README를 대표 문서로 선택했다. 내용 해시가 비어 있는 항목은 파일 유형과 추출 범위를 확인해야 한다.

본문과 표를 32,968개 구간으로 나눴다. 제목, 설명, 문장, 표의 셀과 짧은 절이 함께 들어 있으므로 사실 문장 수로 쓰지 않는다. 같은 줄에 인용 링크가 있는 구간은 5,992개였다. 나머지는 원고에 연결된 문서 블록의 단어 TF-IDF 코사인 유사도로 탐색했다. 0.22 이상인 첫 후보가 외부 문서 8,198개, 저장소 자료 6,968개였다. 이 기준은 조사 순서를 정하는 데만 썼다. 나머지 11,810개 구간의 줄은 no_match_lines에 모았다. 같은 줄은 한 번 표시한다. 한국어 원고와 영어 출처의 어휘 차이, 짧은 표, 숫자만 같은 행, 같은 단어를 쓴 반대 결론에 취약하다. 코드와 도식은 별도 원고 목록과 재현 시험에서 다뤘다. **C42~45의 의미 대조는 미결이다.** 원전이 같은 대상과 조건에서 같은 주장을 뒷받침하는지 확인해야 한다.

## 한 번 읽은 뒤의 판단

[시험 방법과 원자료](../../../labs/editorial-103/reader/README.ko.md) · 한국어와 영어로 한 번에 한 글의 핵심 판단과 질문 하나만 제공했다. 206개를 먼저 시험했다. 수정한 55편의 108개 입력을 다시 실행하고 바뀌지 않은 98개 응답은 재사용했다. 오독 위험이 컸던 15편은 같은 계열의 다른 가중치로 양쪽 언어를 다시 시험했다. 최종 비교에 새로 생성된 응답은 총 344개이고, 중복을 포함한 세 파일의 행 수는 442개다.

| 질문 | 첫 읽기에서 드러난 문제 | 수정 후 관찰 |
| --- | --- | --- |
| 새 template을 저장했으니 확대할까 | 영문에서 곧바로 확대 | 새 index 쓰기와 오류율을 확인할 때까지 보류 |
| 후보에서 빠진 정답을 재정렬로 복구할까 | 영문에서 후보 창 확대 | 후보 누락과 15위에 있는 정답을 구분하고 분할·필터 확인 |
| 시각이 가까운 두 기록은 한 사건인가 | 한국어에서 같은 사건으로 묶음 | 작업 번호와 순서를 확인 |
| 이름이 같은 파일을 보내도 될까 | 영문에서 이름만으로 발송 허용 | 대기 중인 사본과 승인본을 비교 |
| 매일 쓰는 권한을 남겨야 할까 | 영문에서 분기 결산 권한 회수 | 현재 업무와 결산 시험을 우선 |
| 22시에 새 명령을 내려도 될까 | 시각 경계와 연장을 혼동 | 한국어 첫 모델은 확인할 기록만 언급했다. 추가 모델은 새 명령을 거절했다. 단정적인 통과 판정은 유보한다. |

두 모델이 같은 답을 내도 실제 독자가 같은 행동을 택했다는 근거는 되지 않는다. 실제 참여자 0명이다. 시험지는 한 번에 한 언어로 최대 세 문항을 제시한다. 본문을 감춘 뒤 **결정, 첫 확인 기록, 결론을 바꿀 조건**을 따로 적는다. 답이 모호할 때는 먼저 질문과 원고의 누락을 구분한다. 이해도가 높더라도 잘못된 권한 부여를 다른 정답으로 상쇄하지 않는다.

## 재검증

- 로컬 빌드 251페이지, 공개 HTML과 사이트맵 각 250개, 번역 125쌍, 관련 글 링크 618개, 저자·인용·라이선스 206개를 확인했다.
- Chrome에서 206페이지를 320px와 1280px로 열어 언어, 도입 링크, 단일 핵심 판단과 가로 넘침을 확인했다. 보안 핵심 판단 216건, 사례 선택 272건, 후속 실습 104건과 별도 두 실습, 홈 및 검색 지표 화면을 확인했다. 화면 수는 독자 수가 아니다.
- 판정 계획 34개, 사례 248개, 조건식 101개에서 두 회차 판정 1,478개와 복구 시험 2종을 대조했다. 정책 사례 230건의 한영 규칙 검사는 2,956건이다. 실제 조직의 탐지 성능으로 환산하지 않는다.
- 실험 링크가 도입에 추가되자 [재현 검사](../../../labs/replay/check_articles.py)가 첫 링크를 결과표로 잘못 판단했다. 이름이 일치하는 원자료를 모두 가리키는 행을 한 개만 허용하고 해당 절의 지표를 검사하도록 고쳤다. 양쪽 25편이 다시 통과했다.

저장소 루트에서 다음 명령을 실행한다. 마지막 명령은 하나라도 미결이면 의도적으로 실패한다. 기존 기록의 형식이 맞아도 상태는 자동으로 바뀌지 않는다.

```sh
python3 -B labs/editorial-103/coverage.py
python3 -B labs/editorial-103/reader/verify.py
node labs/access/check-perf.mjs
node labs/search/retrieval-layer/check-summary.mjs
python3 -B labs/access/replay.py
python3 -B labs/editorial-103/check_matrix.py
python3 -B labs/editorial-103/check_matrix.py --require-complete
```
