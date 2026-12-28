# 수집 05와 데이터 설계 07 · 복구할 항목을 세는 기준

2026-12-24 한국 시각 06:34:59 시작. 기준 [0acc83e](pr100-history-0acc83e.md), main 8261b4a, 열린 PR 100·101·102를 확인했다. 두 편의 독립 작업이 겹친 시간은 06:37:04~06:38:43이다. [한국어](https://github.com/Munsik/engineering-notes/commit/511bc5e600613e5f4d5ce1da24c8e38d8c803a1e) 뒤에 [영어](https://github.com/Munsik/engineering-notes/commit/87558f57c6fdb4cffbfaded9b1c53c628328fa13) 번역 기준을 갱신했다. 공통 지침과 보안 지침, main과 PR의 체크리스트·문체·출처·권리 표시를 대조했다. 보안 원고를 변경하지 않았다. [인계](handoff-7f1a678.md) 리뷰의 ID, 제목과 기준, 한영 28개 원본과 교체 구간 해시를 확인했다. 수집 05의 송신 성공 목록 조건은 유지했다.

[시험 계획과 응답](../../../labs/editorial-103/sequence-shape/) · [양쪽 원고의 인용 90행](batch71-sources.tsv). 출처 해시를 확인해도 개별 문장의 근거가 충분하다는 뜻은 아니다. 12월 24일 [자체 관리형](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud)에서 ES|QL과 Downsampling lifecycle은 두 표 모두 네 열에 표시됐다. [9.6.0 릴리스 노트](https://www.elastic.co/docs/release-notes/elasticsearch)와 함께 보되 교차 클러스터 조회나 모든 저장 방식에 같은 조건을 적용하지 않는다.

## 수집 05

일일 마감 담당자가 04에서 송신 경로를 확인했다. 순번별로 한 건씩 보이면 마감해도 될까? 문서 하나에 순번이 둘이면 무엇을 복구할까? 송신 성공 원장과 같은 실행의 저장 내역을 대조한 뒤 지연 도착을 06에서 추적한다.

- 책임자는 보낸 두 건과 문서 두 건이 맞는다고 본다. [STATS의 Multivalued inputs](https://www.elastic.co/docs/reference/query-languages/esql/commands/stats-by)와 [MV_COUNT](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/mv-functions/mv_count)를 확인했다. 순번 범위를 먼저 좁히던 절차에 문서별 값 개수 확인을 추가했다. 새 9.6.0 Trial 노드 두 회차 모두 batch 0과 1에서 1·2번은 각각 한 건으로 보였다. batch 1은 null 그룹도 한 건이다. 값 개수가 2이거나 null인 문서가 하나씩 나왔다. batch 2는 개수가 모두 1이어도 1번이 두 번이므로 원장 대조가 필요하다. batch 3의 null 한 건도 찾았다. 회차 간 그룹과 예외 목록 차이는 0건이다.
- 실무자가 순번이 없는 문서만 버리면 첫 문서가 두 그룹에 남는다. 의도적으로 여러 이벤트를 묶는다면 문서별 기준을 철회한다. 별도 합성 계산 7가지 두 회차에서 정상과 지연 도착 후에만 마감했다. [set의 copy_from](https://www.elastic.co/docs/reference/ingest-processor/set-processor)과 수집 03의 Kafka 예제에서 키 존재 조건도 확인했다. 메시지에 키가 남았는지와 실제 송신 실패·재시도 비용은 미확인이다.

## 데이터 설계 07

기기별 측정을 복구하는 담당자가 06의 필드 설계에 시계열 차원을 더한다. 충돌 수가 누락 수일까? 같은 시각에 값만 바뀌면 재전송일까? 기기별 누락과 정정 대기 목록을 남기고 05의 보관 기한과 쓰기 범위를 확인한다.

- 책임자는 충돌한 두 건을 모두 복구하려 한다. [TSDS 중복](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-series-data-stream-tsds), [Bulk items 순서](https://www.elastic.co/docs/api/elasticsearch/operation/operation-bulk), [시작 포함과 끝 제외](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-bound-tsds)를 대조했다. [기존 두 회차](../../../labs/editorial-103/series-and-filters/)를 check.py로 다시 읽었다. host만 차원이면 201·409·409와 a의 10, device를 추가하면 201·201·409와 a의 10, b의 25다. 각 스트림 안에서 회차 간 차이가 없었다. 충돌 두 건이 b의 한 측정이라는 조건을 명시했다.
- 실무자가 저장 건수로만 복구 목록을 고르면 b만 있는 경우 a가 빠진 사실을 놓친다. 합성 원장 5가지의 모의 계산 두 회차가 같았다. a의 값이 11이면 정정 여부를 확인하고 원장이 없으면 판단을 보류한다. 실제 복구 성공, 장기 용량과 counter 초기화는 미확인이다.

## 독해와 화면

[자유 응답](../../../labs/editorial-103/reader/after.jsonl)과 [단답·설명형](../../../labs/editorial-103/reader/transfer/)은 요점이 바뀐 네 입력을 새로 시험했다. 질문은 그대로다. 수집 한국어 자유 응답은 성공 순번별 대조를 언급한 뒤 기준이 없다고 했다. 데이터 한국어는 차원과 시각을 빠뜨렸고 영어는 재처리를 일괄 금지했다. 단답은 수집 한영 N·N과 데이터 Y·N으로 기대 Y와 1/4 일치했다. 이유를 먼저 쓴 경우 4/4였다. 모델 응답의 형식별 차이를 실제 독자의 오독률로 해석하지 않는다. 실제 독자 시험과 C26은 두 편 모두 보류한다.

빌드와 링크·SEO·번역, Chrome 320·1280px에서 한영 일반 진입과 요점 직행 각 8/8, 언어 전환과 링크, 수집 표 8개·도식 1개와 데이터 표 10개를 확인했다. 페이지 가로 넘침은 없었다. 내장 조작 실습은 없다. 양 언어 데이터 색인에서 06·07, 07에서 05로 연결되며 각 대표 주소는 하나다. V11 두 건과 데이터 V03을 확인했다. 양쪽 V04·05·07·09, 공통 C06·13·21·26·42·43·44와 수집 C12는 유지했다. 과거 원본·공개 권리와 독해가 모두 확인될 때까지 최종 승인을 보류한다.
