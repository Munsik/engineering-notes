# 검색 01 한영 개정 검토

2026-12-21 22:35:33 KST 착수. 기준 dd9c8519ba440b529516f33f3db9320c0ecc9b13.

## 이번 편집 전 계획

- V02 search/01-query-languages.md Discover에서 쓰던 결제 오류 조건을 서비스로 옮기는 개발자가 어떤 인터페이스와 조건식을 채택할지 정한다. 같은 건수라면 같은 로그인가? KQL을 그대로 넘길 수 있는가? 단어를 찾는 일과 값 전체를 비교하는 일이 어떻게 다른가? 이 글은 시리즈의 출발점이다. 검색 02의 필수 조건과 가점, 03의 분석·집계 순서, 04의 한국어 사전 변경은 별도 판단이다.

실행 위치와 필드 매핑, 기준 ID, 빠진 ID와 추가된 ID를 남긴다. 원본에 집계만 있으면 ID 일치는 보류한다. 검색 속도, 순위, 실제 결제 성공과 운영 알림의 전달 여부는 이 비교 범위에서 제외한다.

## 편집 후 대조

- V04 search/01-query-languages.md 2026-12-21 Elastic Query languages의 언어와 엔드포인트 표, EQL search의 timestamp_field, PROMQL의 시계열 인덱스, KQL query의 case_insensitive 및 default_field, ES|QL limitations의 text 비교와 KQL·MATCH 함수 인수를 대조했다. EQL은 @timestamp가 기본이며 다른 시간 필드를 지정할 수 있다. 기존 KQL 전체를 MATCH에 넣으라는 안내를 삭제했다. 기능별 도입 버전과 출시 단계는 이번에 전부 확정하지 못해 해당 단정을 걷었다.
- V05 search/01-query-languages.md labs/search/query-languages/run.py와 results/result.json에서 9.5.7의 일곱 건수 각 677, EQL 최대 3개 요청과 3개 반환, SQL translate의 단일 서비스 조건을 확인했다. labs/replay/language.py와 labs/_datagen/loggen.py에서 호스트 200대, 기본 seed 42, 원본 순번 seq와 SQL 커서 검사를 대조했다. language1.json과 language2.json 각각 일곱 배열은 길이와 고유 순번 수가 각 677이며 정렬한 목록도 첫 bool과 모두 일치했다. 같은 인덱스 두 조회의 저장 결과 검산이다.
- V08 search/01-query-languages.md 한국어와 영어 각각 결제 오류 검색으로 도입을 바꾸고 새 기능의 우선 출시, 고객 경험, 스크린샷의 건수로 양쪽 ID 일치를 추정하는 문장을 삭제했다. 서울 업무 시간 예제는 09시 포함, 18시 제외이며 15분 하한만 지정해 미래 시각도 들어올 수 있음을 덧붙였다. ES|QL in Kibana와 Elasticsearch query rule의 시간대 우선순위를 구분했다.
- V10 search/01-query-languages.md 운영 책임자는 알림이 같은 수만큼 오면 충분하다고 볼 수 있다. 잘못 추가된 로그가 누락 한 건과 상쇄되면 장애 조사를 놓친다. 실무자는 KQL을 재사용하면 결과도 같다고 볼 수 있다. 추가 필터와 시간 범위를 빼거나 반환 한도에 걸리면 다시 대조해야 한다. 저장된 순번 일치는 정렬 순서나 업무 기준 자체의 타당성까지 증명하지 않는다.

자체 관리형 구독표의 Elasticsearch SQL APIs & CLI와 JDBC Client, ODBC Client를 별도로 확인했다. SQL API가 Basic에 포함된다고 드라이버 이용 권한을 추정하지 않는다. SLO, Watcher와 ML 등은 입력 형식 안내만 유지했다. 응용 기능 전체 및 배포별 구독은 확인이 남았다. 모든 콘솔 요청의 ECH 실행을 입증할 항목별 기록은 이번에 확인하지 못했다. 화면과 신규 실험, 핵심 판단과 실제 독자 평가는 이 원고 편집과 구분한다. 한영 외부 URL은 절 위치를 포함해 각 38개로 일치했다.
2026-12-21 22:39:27 KST 검토 종료

## 조정자 재검토 · 2026-12-21

- V01 search/01-query-languages.md main 8261b4a와 열린 Draft #100 dd9c851 기준. 열린 #101·102의 경로와 분리했다. 한영 색인과 인접 글, 기획서, 출처·문체·용어 기준과 권리 고지를 대조했다. main의 49개에 PR의 다섯 항목을 더한 54개를 유지한다. [기준 차이](project-v1.md)를 따르고 실제 공개 시점의 제3자 권리는 재확인한다.
- [출처별 원문 지문](batch-lang-sources.tsv)은 본문 양쪽의 링크를 대조한 기록이다. 문장별 의미 확인과 구독 범위는 아래 판단에 한정한다. 동료 심사 연구에서 같은 설정의 일반적 효과를 뒷받침할 근거를 확보하지 못했다. 벤치마크나 고객의 결과로 해석하지 않는다.
- 한영 초안 b8dd6fe와 f2a536b의 [첫 모델 응답](batch-lang-first.jsonl)을 남겼다. 핵심 판단을 다시 쓴 한국어 7761fad와 영어 3b8dc0a에서 자유 응답과 전이 시험을 다시 했다. [절별 응답](batch-lang-reader.jsonl)은 발췌문과 질문 지문이 같아 재사용했다. 최종 [자유 응답](../../../labs/editorial-103/reader/after.jsonl), [단답](../../../labs/editorial-103/reader/transfer/responses.jsonl), [설명](../../../labs/editorial-103/reader/transfer/explain.jsonl)은 모델 대리 시험이다. 실제 독자 반응은 미확인이다.
- [실험 계획 및 원본](../../../labs/editorial-103/search-scope/) fb3b799. 첫 수집에서 다른 요청 순서를 실행한 두 결과는 요청 대조에서 탈락했다. 연결을 고친 뒤 네트워크가 격리된 새 노드 두 대를 차례로 실행했다. 같은 합성 입력에서 HTTP 상태와 ID 차이 0건이다. 응답 시간은 비교하지 않았다. 기존 결과는 historical.py로 별도 검산했다.
- V06 search/01-query-languages.md 조사 기준은 red가 하나 이상인 a와 b다. 네 문서 중 c는 blue, d는 값이 없다. term은 a,b를 찾았고 등식은 b에서 null이 되어 a만 남겼다. MV_EXPAND 뒤 등식은 a,b를 돌려주고 확장을 제거하면 다시 a만 남았다. 누락은 1→0→1건, 예상 밖 ID는 0건이다. 일치하는 값이 여럿이면 행 수가 늘 수 있어 고유 ID를 비교한다. 결제 결과와 실제 알림 여부는 모두 미확인이다.
- V10 search/01-query-languages.md 검토자가 값 개수 조건을 제거하자 단일값만으로는 차이가 사라진다. b 누락은 LIMIT 10이나 응답 일부 유실로 설명되지 않는다. 입력은 네 건이며 부분 응답 표시는 거짓이었다. 화면과 API의 대상을 일치시키지 않으면 두 쿼리의 차이로 단정할 수 없다.
- 자체 관리형 구독표의 Query DSL, EQL, ES|QL, SQL API와 JDBC·ODBC를 구분했다. Watcher 등 연계 기능과 배포별 적용 조건의 전수 대조는 남아 C07을 유지한다. 9.5.7 건수 원본에서 일곱 표현의 ID를 추정하지 않았다. 별도 9.6.0의 저장된 두 결과와 이번 네 문서의 새 실행을 구분했다.
- 절 시험 6/6. 전이 단답은 첫 한영 N/N에서 Y/N으로 바뀌었다. 두 차례 설명은 모두 N/N이다. 첫 영어 자유 응답은 질문에 없는 ID 변경을 단정했다. 건수만으로는 판단할 수 없도록 고친 뒤에도 한국어 자유 응답은 판단 근거가 부족하다고 답했다. C26을 재개했다. C05·47만 새로 확인했다. 기능별 상태와 구독, 전체 문장·수치 및 링크별 의미 확인은 남아 있다. V01·02·06·10 이외는 보류한다.
