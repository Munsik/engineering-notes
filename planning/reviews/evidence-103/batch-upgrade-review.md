# 변경 관리 08 · 복원한 뒤에도 빠질 수 있는 주문

2026년 12월 21일 · 0d6d025 · [한국어](../../../src/content/docs/change/08-major-upgrade.md) · [영어](../../../src/content/docs/en/change/08-major-upgrade.md)

- V02 change/08-major-upgrade.md 변경 담당자는 새 쓰기를 언제 멈출까? 스냅샷을 만들던 중 받은 주문도 되살릴 수 있을까? 7.x에서 만든 인덱스는 어떻게 준비할까? 두 날짜 패턴을 분석할 수 있으면 기존 인덱스도 열릴까? 변경 02의 점검 절차에 전환 중 쓰기 보존이라는 조건을 더했다. 개별 주문 대사 방법은 10을 참고한다. 복구 목표 달성과 전체 앱 호환성은 남는다.
- V03 change/08-major-upgrade.md [한국어 색인](../../../src/content/docs/change/index.md)과 [영어 색인](../../../src/content/docs/en/change/index.md)은 관리 대상과 원본을 구별하고 복구 방법을 고르는 경로다. 플랫폼 전환의 대표 글은 양쪽 모두 08이다. 직접 진입한 담당자도 이전 클러스터의 제약을 확인하고 재생 위치와 보관 기한, 주문 ID별 상태 차이, 재승인 조건을 남긴다. 09에서 패치 선택을, 10에서 이관 대사를 검토한다.
- V06 change/08-major-upgrade.md 주문 원장의 최신 상태를 기준으로 삼는다. 스냅샷 성공과 복원한 샤드 수가 맞아도 복사 이후 변경이 적용됐는지 알 수 없다. 수정 이력이 오래된 순서대로 반영되지 않으면 건수가 그대로여도 취소가 풀릴 수 있다. 실주문, 전환 후 재생 결과, 업무 재개 시각은 미확인이다.
- V10 change/08-major-upgrade.md 변경 책임자가 비용 때문에 병행 환경을 생략하려면 미리 대기 쓰기를 비우고 복구 가능 기간에 재입력할 수 없는 주문은 받지 않아야 한다. 실무자가 완료 시점부터 재생하자고 해도 먼저 복사된 샤드의 주문 하나가 빠지는 반례가 남는다. 시작 전 파티션별 위치와 이전 쓰기 반영 여부를 함께 확인하도록 수정했다. 쓰기 정지도 재생도 입증할 수 없으면 보류한다. 이 반례는 논리 검토이며 외부 심사와 실제 초독자 검사는 미확인이다.

## 원본 재대조

[실행 코드](../../../labs/replay/major.py), [1회](../../../labs/replay/results/major1.json)와 [2회](../../../labs/replay/results/major2.json)를 대조했다. Docker 단일 노드에서 8.19.10으로 복원한 두 세트 모두 스냅샷과 복원의 성공 샤드가 각각 11/11이고 복원 직후 12건이었다. 같은 볼륨으로 9.6.0을 시작하니 UUID, 순번 0~11과 Data View 이름이 보존됐다. 두 회차의 복원 요청 시간 차이는 0.11초, Elasticsearch와 Kibana의 시작 후 준비 시간 차이는 각각 1.39초, 3.20초다. 보안을 끈 과거 기록이다. 9.x에서 8.x로 복귀하거나 운영 중단 시간을 새로 측정하지 않았다.

[예비 기록](../../../labs/replay/results/major-timeout.json)에는 시작 정보만 있다. 45초와 120초는 [실험 설명](../../../labs/replay/README.md)에 근거한다. [Hosted 9.5.5 요약](../../../labs/change/README.md)에는 개별 응답이 없어 본문에서 응답 구조 검증을 철회했다. [9.6.0 점검 명령](../../../labs/change/simple-pattern-96.console)에서 두 패턴의 단독 분석은 성공 주석이 있다. 인덱스 생성과 열린 상태의 주석은 ab와 ac를 구분하는 식에만 있다. 날짜식도 생성됐다는 표현을 삭제했다. 당시 Hosted 응답 원본과 정확한 빌드, 기존 인덱스의 업그레이드 후 호환성은 확인되지 않았다.

## 기획 출처 대조 · C05

[컬렉션 4-8](../../collections/04-change-management.md)의 출처 기준에 따라 양쪽 참고 문서 8개를 대조했다.

- [Plan your upgrade](https://www.elastic.co/docs/deploy-manage/upgrade)의 순서와 [Prepare to upgrade](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade)의 8.19 패치 및 호환되지 않는 인덱스 절. 7.x 생성분을 포함했다. 9.1 이상으로 갈 때는 8.19.x가 필요하다. 8.18.x에서 9.0.x로 가는 예외와 출시 순서를 구분했다.
- [Elasticsearch](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/elasticsearch)의 노드 순서와 green 대기, [Kibana](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/kibana)의 전체 종료, [수집 구성 요소](https://www.elastic.co/docs/deploy-manage/upgrade/ingest-components)의 Fleet Server 선행 조건을 대조했다.
- [Kibana 복귀](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/kibana-roll-back)의 호환성 및 기능 복원, [스냅샷](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)의 시작·종료와 Kibana 호환성, [9.6.0 알려진 문제](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues)의 저장소와 tokenizer 제약을 확인했다.
- [자체 관리형 구독표](https://www.elastic.co/pdf/subscriptions-2026-12-07.pdf) 3쪽 Snapshot as simple archives의 Enterprise 표시와 [CCR 호환성](https://www.elastic.co/docs/deploy-manage/tools/cross-cluster-replication)의 패치 조건을 확인했다. 실제 Hosted 구독, 모든 플러그인 조건, 예전 API 응답과 링크별 인용 전수, 업무 복구 검증은 보류한다.

## 통합 재심 · 2026-12-21

[격리 시험과 원본](../../../labs/editorial-103/receipt-and-analysis/README.ko.md) · [출처 ID와 조회 당시 해시](batch-upgrade-sources.tsv) · [검토표](matrix.tsv)

독립된 두 노드에서 ab와 ac를 가르는 식과 날짜식을 각각 단독 호출하고 새 인덱스에 설정했다. 두 번 모두 같은 토큰을 반환하고 두 인덱스 모두 green이었다. Hosted에서 빠진 기록이나 예전 인덱스의 개방 가능성을 보완하는 자료로 쓰지 않았다.

C47 · 업그레이드와 복귀를 누가 언제 결정할지 두 언어에서 명시했다. 복사 시점과 재생 범위, 전환 뒤 받은 주문의 상태, 대표 조회에 관한 표현을 다시 읽었다. 두 본문에 em dash가 없다.

C26 · 대표 조회가 실패한 뒤 전환할지 묻자 첫 단답에서 한국어만 Y였다. 이전 버전에서 주문을 복구하고 대표 조회가 성공할 때까지 전환을 미룬다는 조건을 첫 문장에 넣었다. 재심에서 단답과 이유를 붙인 답은 두 언어 모두 N이었다. 자유 응답 두 건도 스냅샷 성공만으로 복귀를 보장할 수 없다고 설명했다. 이 결정과 사례를 확인한 범위에서 기존 판단을 유지한다.

[첫 응답](batch-upgrade-first.jsonl)은 한국어 [17205c4](https://github.com/Munsik/engineering-notes/commit/17205c4929b0d09fabde969fdbccf9bfc224d0d2), 영어 [9765056](https://github.com/Munsik/engineering-notes/commit/9765056c80e086b6269264da38776a5b5831620c) 기준이다. 재심은 한국어 [d6b4541](https://github.com/Munsik/engineering-notes/commit/d6b45417aa16473e80d58237b7b74af1ead38fab), 영어 [dbee304](https://github.com/Munsik/engineering-notes/commit/dbee3041df65ffc8371ace9cf3de0c7e5e0b1164)에서 [자유 응답](../../../labs/editorial-103/reader/after.jsonl), [단답](../../../labs/editorial-103/reader/transfer/responses.jsonl), [이유](../../../labs/editorial-103/reader/transfer/explain.jsonl)를 대조했다. [발췌 질문](section-questions.tsv)과 [재시험 원본](batch-upgrade-reader.jsonl)에서 판정 기호는 6/6 일치했다.

두 언어의 일반 진입과 언어 전환, 표와 링크를 로컬 빌드에서 320px와 1,280px로 확인했다. 원고 내부의 대화형 실습은 없다. 외부 실습 환경, 실제 독자의 이해도와 실사이트 동작은 미확인이다. 위의 독해 검사는 모델 대리 시험이다. 추가 지침은 V02·03·06·10의 기재 범위만 확인했다. 다른 항목과 최종 승인은 보류한다.
