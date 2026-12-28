# 검색 04 · 사전 변경 뒤 구문 검색을 허용할 조건

## 개정 전 계획 · 2026-12-22 15:37:43 KST 시작

- V01 search/04-korean-analysis.md a8207d9의 [직전 기록](batch-nori-review.md), [기획](../../collections/06-search.md), [한국어](../../../src/content/docs/search/index.md)와 [영어](../../../src/content/docs/en/search/index.md) 색인, 한영 원고의 사전 변경과 구문 검색 단락을 대조한다. main·권리·열린 PR 차이는 통합 기록을 따른다.
- V02 search/04-korean-analysis.md 상품 검색 운영자가 사용자 사전을 적용한 인덱스로 전환할지 결정한다. 건수만 같아도 되는가? 토큰을 확인한 시점은 언제인가? 다시 쓰지 못한 문서가 있는가? 02의 match 조건을 고정해도 색인 당시 토큰과 지금 질의의 위치가 다르면 구문 결과가 뒤집힐 수 있다. 실험 D의 누락과 별도 ID 기록을 비교한다. 실제 전환 시간과 검색 품질 개선률은 추정하지 않는다.
- V03 search/04-korean-analysis.md 검색 방법을 고르는 01에서 출발해 12에서 검색 순위와 필수 문맥을 따로 평가한다. 양쪽 색인의 분석기와 사용자 사전 FAQ에서 04로 연결된다. 직접 진입한 독자는 이전 문서와 새 문서별로 검색어·예상 ID·관측 ID를 남긴다. 05에서 같은 분석기로 처리한 동의어 규칙을 확인한다.

## 수치와 원본 대조 · 2026-12-22

- [기존 A~H](../../../labs/search/korean-analysis/results/)와 생성기를 읽었다. 9.5.7의 단일 노드, vCPU 1, 힙 1GB, Basic은 실험 README에서 확인했으나 Lucene 버전은 환경 기록에 없어 삭제했다. 실험 C의 10만 건에서 이어폰·무선 이어폰·청소기는 Nori 세 모드에서 각각 7,204·7,204·7,015건이다. 휴대폰의 discard는 match 14,304건, 구문 7,131건이다. [범주 검산](../../../labs/editorial-103/nori/verify.py)의 7,173+7,131과 같아도 ID 정답 여부는 미확인이다. title·description의 8개 바이트 수를 백만으로 나눠 표와 대조했다. 2,635,837/2,118,536−1은 약 24.42%다. G에서 폰은 두 조합 모두 14,304건, 휴대폰케이스 구문은 7,131→0건이다.
- D에서 1건, 열린 인덱스 변경 HTTP 400, 다시 연 뒤 0건, 갱신 1건과 검색 1건을 확인했다. E에서 전체 값 0건과 검색 7,015건, F에서 3200 두 건, H의 Hosted 9.5.5에서 각 50건씩 넣고 OR·AND·100%·구문 100·50·50·50건을 확인했다. [실습 요청](../../../labs/search/console/04-korean-analysis.console)의 별도 상품 네 건과 누리폰의 응답은 찾지 못했다. 4건→2건, 점수와 0건 단정을 삭제하고 확인할 대상으로 고쳤다.
- [9.6.0 보관 기록](../../../labs/replay/results/) 두 회차의 nori1·2에서 이어폰 7,204건, OR 100건과 AND 50건의 차이는 각각 0이다. title 역색인 discard·mixed·none의 2회차와 1회차 차이는 −321·−411·+499바이트다. 새 실행으로 세지 않았다.
- [Hosted 확장](https://www.elastic.co/docs/deploy-manage/plugins-and-custom-configuration-files/elastic-cloud/add-plugins-extensions)과 [파일 한도](https://www.elastic.co/docs/deploy-manage/plugins-and-custom-configuration-files/elastic-cloud/upload-custom-plugins-bundles)에서 사용자 플러그인 Gold·Platinum·Enterprise, 사전 번들 전 등급, Platinum·Enterprise 8GB와 나머지 20MB를 대조했다. [품사 필터](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori-speech)의 XPN과 문서 목록, [갱신 API](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-update-by-query)의 conflicts와 failures를 확인했다.

## 수정 뒤 반론

- V06 search/04-korean-analysis.md [저장한 토큰 실험](../../../labs/editorial-103/stored-terms/)의 두 원본에서 구문별 반환 ID는 매번 a·없음·없음·a다. 한 문서의 회복은 상품 전체의 회복을 입증하지 않는다. 누락된 ID와 갱신 실패를 따로 대조한다.
- V10 search/04-korean-analysis.md 운영 책임자는 부분어 건수가 같으니 전환하자고 할 수 있다. 구문을 빼면 G의 전량 누락을 놓친다. 시니어 엔지니어는 갱신 작업 종료로 충분하다고 볼 수 있다. 충돌을 허용하면 종료 시점에 일부 문서가 빠질 수 있다. 기존 ID를 다시 찾지 못하면 전환을 보류한다. 실제 전환·순위 개선·초독자 및 최종 승인은 미확인이다.
2026-12-22 15:41:16 KST 편별 검토 종료

## 통합 대조 · 2026-12-22

[출처별 확인 기록](batch-norirecheck-sources.tsv) · [계획과 원본](../../../labs/editorial-103/identity-check/) · [절별 응답](batch-norirecheck-reader.jsonl) · [전이 시험](../../../labs/editorial-103/reader/transfer/)

열린 PR #100·101·102와 공유 작업 트리를 확인했다. main 8261b4a와 시작점 a8207d9에서 출처·문체·용어·보안 지침은 같았다. PR의 추가 다섯 항목과 제3자 권리 고지를 적용했다. 이번 개정의 V01·02·03·06·10만 기록했다. 추가 문헌, 과거 실험의 설계, 공개 시점 권리, 전 문장 문체, 요점과 독자 검증은 보류한다.

실험 D의 1→0→1, G의 휴대폰케이스 구문 7,131→0, H의 100·50·50·50과 기존 저장 토큰 두 회차의 반환 ID를 다시 확인했다. G는 색인 mixed를 고정하고 검색 discard와 none을 비교했다. 누리폰의 실습 결과를 D로 대신하지 않았다. 예시와 관측을 분리해 C45를 확인하고 V03은 기존 범위를 재확인했다.

기본 Nori로 정상과 비정상을 분석하니 두 번 모두 정상 한 토큰이었다. match의 a,b가 keyword 하위 필드의 term에서 a만 남고 다시 match에서 a,b로 돌아왔다. 필드와 질의 방식을 함께 바꾼 비교다. 자유 문장 검색과 속도의 근거로 삼지 않는다.

절별 모델 응답은 6/6 일치했다. 요점과 모델 입력 해시가 같아 기존 대리 응답을 재사용했다. 새 상황 단답은 한영 N으로 기대 Y와 달랐고 한영 설명형은 Y였다. 이 네 응답은 새 실행에 포함하지 않았다.

실제 초독자 시험과 최종 승인은 미확인이다. C26을 유지한다.

Chrome에서 한영 각각 320px·1280px의 일반 진입, 표 마지막 열, 이미지, 언어 전환과 핵심 판단 직접 진입을 확인했다. 문서 가로 넘침이 없었다. 390px에서도 요점을 읽었다. 두 글에는 예측·초기화 버튼을 누르는 실습이 없다. 별도 실습 및 실제 초독자 확인으로 확대하지 않는다.
검색 04의 도식 두 개도 표시됐다.

## 2026-12-24 · 보관 자료와 개정본 재심

색인 성공만으로 별칭을 바꾸지 않는다. 도시교통을 분리하는 질의는 예전 색인에서만 a를 찾았고, 붙여서 검색하면 반대였다. 별칭을 통해 둘을 함께 조회하면 차이가 가려진다. 검색기만 바꿨다면 기존 검색기부터 대조한다. [대조 기록](batch65-review.md)에서 V02·03·06·10의 추가 근거와 나머지 검토 범위를 구분한다. C26 P · 두 언어 단답 모두 같은 복합명사의 색인·검색 토큰을 비교할지 묻는 질문에 N으로 답했다.

## 2026-12-24 · 전환 직전과 직후 재심

- V08 search/04-korean-analysis.md 검색어만 바꾼 상황과 재색인할 때의 선택으로 시작한다. 토큰의 순서와 Nori 설정을 나눠 읽고 품사 절과 판단 표의 해결책을 일치시켰다. 한영 제목과 절, 용어와 반복을 재독했다.
- V11 search/04-korean-analysis.md 폰과 휴대폰케이스, 비정상과 정상 종료, v1 제거와 v2·v3 동시 잔류를 대조했다. 검색 도식 둘과 그림 둘을 확인했다. 한영 320·1280px 일반 및 요점 직행, 표와 언어 전환을 확인했다. 독립 웹 실습 없음. [근거와 독해 미결](batch72-review.md).

## 2026-12-25 · 노드 배정과 구문 판정 재심

- search/04-korean-analysis.md 기존 V11 재확인. 사전 파일과 인라인 규칙, 200 MB 초과 API 조건, 50건씩 두 집단의 결과, 구문 위치와 ID를 대조했다. V09는 제한된 단답 N과 제한 해제 Y가 갈려 미결이다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch91-review.md).

## 2026-12-25 · 실험 기록 범위와 요점 판정 재심

- V04 search/04-korean-analysis.md · 정의·의무(공식 문서의 기본값·등급·한도), 구현 동작(9.5.7·9.6.0·ECH 실험)을 나눠 출처를 달았다. 순위 개선 같은 효과 주장이 없어 대조할 연구 주장이 없다. 효과 문장이 생기면 다시 심사한다. [111회차](batch111-review.md)
- V09 search/04-korean-analysis.md · 한영 요점의 결정·사례·첫 기록·전환 조건이 같다. 31b 진단이 한영 Y로 두 회차 같고 31b 설명형과 gemma4:latest 자유 단답도 한영 Y다. gemma4:latest 제한 응답의 한영 N은 불일치로 기록한다. 320·1280px 일반 진입과 직행을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다.

## 157회차 기존 관찰과 적용 범위

[재검산](batch157-review.md) · [출처](batch157-sources.tsv)

- V05 search/04-korean-analysis.md 111차의 [옛 A–H](../../../labs/search/korean-analysis/)는 각각 1회다. [로컬 9.6.0 첫째](../../../labs/replay/results/nori1.json)·[둘째](../../../labs/replay/results/nori2.json)는 A·B·C·H만 담으며 C의 역색인 바이트는 다르다. 사전 계획 없는 자료를 별칭 전환의 증거로 쓰지 않았다. [실행 전 대상과 철회 기준](../../../labs/editorial-103/stored-terms/plan.ko.md)에 따라 9.6.0 Basic 새 노드마다 합성 제목 도시교통 한 건을 색인한 [첫 회차](../../../labs/editorial-103/stored-terms/run1.json)·[둘째 회차](../../../labs/editorial-103/stored-terms/run2.json)를 대조했다. 분리와 결합 질의 순으로 before에서 a·없음, after에서 없음·a였다. 재색인 생성 1건·충돌 0건·실패 없음이어도 splitko를 계속 쓰면 새 인덱스에서 필수 ID를 놓친다. term_vector yes는 단어 집합, 질의 분석은 위치, 구문 실행은 ID의 근거다. [slop 복귀](../../../labs/editorial-103/page-and-position/plan.md)와 [별칭 대상](../../../labs/editorial-103/alias-and-version/plan.ko.md)도 각 두 번 대조했다. 복사 중 변경분 또는 필수 구문별 새 인덱스 결과가 미확인이면 전환을 보류한다. 성능·재현율·실서비스 전환 성공은 미확인이다.
- V07 search/04-korean-analysis.md [합성 상품 생성기](../../../labs/search/catalog.py), [문장·모드·사전·품사 목록](../../../labs/search/korean-analysis/run.py), [실험 A](../../../labs/search/korean-analysis/results/exp_a.json)의 전체 문장 토큰과 [실험 B](../../../labs/search/korean-analysis/results/exp_b.json)·[실험 H](../../../labs/search/korean-analysis/results/exp_h.json)의 접두사 결과를 대조했다. 화면 두 장 대신 요청에서 확인할 속성과 원문에 보존된 토큰을 구분했다. 상세 화면은 문장의 앞부분만 분석했고 실험 A에는 각 품사 값이 없다. 별도 합성 제목의 분석기와 저장 단어, 구문 검색 ID는 요청과 응답으로 확인했다. [기존 자산 이력](../asset-sources.md)은 보존하고 화면의 촬영 환경, 제삼자 자료의 공개·재허락 권리는 별도다.
- V09 search/04-korean-analysis.md 색인과 질의 양쪽을 분석하고 새 인덱스 단독으로 필수 구문마다 확인한다.
- V11 search/04-korean-analysis.md 한영 각 67회 인용을 대조했다. 원고별 세 경로가 같은 요점으로 연결된다.
