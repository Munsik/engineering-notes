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

## 2026-12-22 · 변경 관리 08 재검토

[한국어 및 번역 기준](https://github.com/Munsik/engineering-notes/commit/a0630de0d24d3c713fb7eb4d32c6c3457c8fcafe) · [영어](https://github.com/Munsik/engineering-notes/commit/c4ef265d7449dacf0437edb778891cfc9735e48a) · [출처 ID와 해시](batch-upgrade-sources.tsv) · [비교 전 계획](../../../labs/editorial-103/routing-and-restore/plan.ko.md) · [새 실행과 원본](../../../labs/editorial-103/routing-and-restore/README.ko.md)

- V01 change/08-major-upgrade.md main 8261b4a와 착수본 1bcd54f의 기준, 열린 PR 100·101·102와 작업 경로, 한영 색인과 본문, 관련 실험을 확인했다. 08의 복원과 10의 재색인의 결정을 구분했다. [차이 기록](project-v1.md)대로 주 브랜치 49개와 PR의 추가 5개, 출처·문체·용어집과 권리 고지를 대조했다. 본문 CC BY 4.0, 코드 MIT와 상표·제3자 예외를 구분하며 공개 시점에 다시 본다. 보안 전용 시리즈의 경로는 변경하지 않았다.

새 실험은 368e4b1의 자체 관리형 Elasticsearch 9.6.0 Trial, 독립된 단일 노드 두 회차다. 데이터는 합성했고 각 단계에서 refresh 후 ID와 값을 확인했다. 시간과 노드 식별자는 일치 대상이 아니다. 인계 원안과 이후 개정은 7f1a678과 1bcd54f를 대조해 이미 고친 부분을 유지했다. 아래 검토는 기존 실험의 사전 설계가 아니다.

### 복구에 쓸 수 있는 기능과 마감 원장

C07 · 2026-12-22 기준 1380의 3·5·6·25·38쪽과 566의 개별 행에서 자체 관리형의 일반 snapshot/restore와 SLM, Upgrade Assistant는 Basic부터, 아카이브는 Enterprise임을 대조했다. 229의 지원 API에서 검색이 돼도 단건 조회와 쓰기는 제한된다. 218·266과 구독표에서 CCR은 Platinum·Enterprise, 기존 인증서의 원격 _search는 Basic부터, API 키 방식과 원격 ES|QL은 Enterprise다. Platinum은 기존 계약에 한한다. 9.x에서 8.19로 복제하는 경로는 follower 버전 조건에 맞지 않는다.

200·201·203·250을 대조했다. Kibana의 2GB 권고와 보고서 권한을 분리했다. PDF·PNG는 기존 Gold·Platinum·Enterprise다. 유지보수 시간대는 PDF와 현재 웹 표의 기존 Gold 표시가 달라 계약 확인을 남겼다. Platinum·Enterprise의 제공과 Kibana All 권한을 함께 확인한다. 1619·222·1035에서 클러스터 전역 상태까지 복원할 때 과거 라이선스가 돌아오는 조건과 monitor 권한을 대조했다. Hosted는 조직에서 확인한다. 기존 배포의 실구독과 만료 복원은 미측정이다.

변경 책임자는 스냅샷 성공이면 충분한지, 실무자는 주문 수가 같으면 읽기를 열 수 있는지 반문할 수 있다. 1622에서 생성·복원 모두 전역 상태를 제외했다. 905·906은 8.19.10의 복원에 각각 0.50·0.61초, 샤드 11/11, 9.6.0에서 순번 0~11과 Data View를 확인한 기록이다. 이 시간을 다운타임이나 새 시험의 복원 시간으로 쓰지 않았다.

1621의 run1·2는 모두 백업 완료 후 A를 삭제하고 C를 추가했다. 원장 B·C와 복원본 A·B는 모두 두 건이지만 각각 하나가 빠지거나 남았다. C만 재생하면 A·B·C, 삭제를 보완하면 정상 재생과 같은 B·C였다. 회차 간 ID 편차는 0이다. 취소가 상태 변경이면 ID만 대조해서는 부족하다. 전환 뒤 쓰기, 백업 중 동시 갱신, 버전 간 복귀와 실제 업무 요청은 시험하지 않았다.

[문항](section-questions.tsv)과 [모델 응답](coverage37-upgrade-reader.jsonl)은 복원 직후 ID 불일치, 삭제 보완, 복원 시간 정보 부족을 한영 6/6 정확히 설명했다. 실제 독자 미확인. C06·08·12·13·21·42·43·44·45는 배포별 상태와 기본값, 과거 요청 원본, 전체 경로의 실행과 수치·문장별 인용 대조가 남았다. V02·03·06·10의 기존 범위 외 추가 항목과 승인은 보류한다.

### 이번 개정의 화면과 재검산

한국 시각 21:40:19~21:43:31에 두 편의 최종 원고를 함께 빌드하고 내부 링크 251쪽, SEO 250쪽, 한영 번역과 저장된 원본 검사를 마쳤다. 이 글은 한영 각 320px와 1280px에서 일반 진입, 표 4개의 마지막 셀, 언어 전환, 요점 링크 두 곳과 직접 진입, 도식 1개 표시를 확인했다. 페이지 가로 넘침은 0px다. 390px로도 요점 문장과 수치를 확인했다. 별도 대화형 웹 실습이 없는 글이다. 코드 재현과 모델 시험을 실제 독자나 발행 사이트 확인으로 세지 않았다.

### 2026-12-23 · 복원 뒤 순번이 뒤바뀐 주문

[한국어와 번역 기준](https://github.com/Munsik/engineering-notes/commit/54b988ee81d68c9cc8fd12aea228c0331af9a709) · [영어](https://github.com/Munsik/engineering-notes/commit/87e0387ba7b929e5b748546ac3db80f48b539186) · [실행 전 계획](../../../labs/editorial-103/recovery-and-arrays/plan.ko.md) · [원본 1630](../../../labs/editorial-103/recovery-and-arrays/README.ko.md)

- C08 · [4-8](../../collections/04-change-management.md)에서 정한 재생 범위, 주문별 상태와 대표 조회를 [출처표](batch-upgrade-sources.tsv)에 대조했다. 1323의 Upgrade paths는 8.18.x에서 9.0.x, 8.19.x에서 9.1 이상이다. 대상 출시 순서와 232의 사전 점검, 7.x 이하 생성분의 읽기·쓰기 용도를 구분한다. 219의 Snapshot start and stop times에 따르면 샤드별 복사 시점이 다르므로 완료 시점부터만 재생하면 누락될 수 있다. 222의 다른 클러스터 복원 절에 따라 원래 클러스터가 쓸 수 있으면 복구 쪽에는 저장소를 읽기 전용으로 등록하도록 보완했다. 1380의 자체 관리형 구독표 3·5쪽에서 스냅샷·SLM과 CCR의 구독 조건을 분리했다. 새 Trial 실험은 구독 판단에 쓰지 않았다.
- 905·906의 기존 8.19.10 복원은 각각 0.50·0.61초에 11/11 샤드와 문서 12건, 9.6.0에서 순번 0~11이 남았다. 904의 미완료 실행은 분리했다. 1621의 삭제·추가 응답도 재검산했다. 과거 Hosted 토크나이저 개별 응답, 실제 업무 전환 뒤 쓰기와 복구 기한 충족은 확인 필요다.
- 128과 1630의 ordered·late·repair. 자체 관리형 9.6.0 Trial 새 노드 두 대를 차례로 사용했다. 각각 주문 A의 순번 1을 두 사본으로 복원했다. 원장은 3 취소다. 일반 PUT 순서 2→3에서 취소, 3→2에서 결제, 격리 후 3을 다시 적용하면 취소였다. 회차 간 순번·상태 차이는 0이다. 같은 버전 안에서 한 주문을 비교했다. 실제 버전 간 복귀나 두 클러스터의 동시 쓰기를 실험하지 않았다.
- 책임자가 주문 ID만 확인하면 늦은 결제를 놓친다. 시니어 운영자가 최신 변경만 다시 쓰자고 해도 쓰기 격리를 빼면 이후 도착하는 예전 변경까지 제어하지 못한다. 원장과 대표 조회를 기한 안에 확인해야 보류를 푼다.
- V08 change/08-major-upgrade.md · 두 시간치 주문을 어떻게 복구할지 묻는 도입부터 한영 원고를 재독했다. 복원과 재생을 별개로 설명하고 업그레이드 전용 snapshot과 취소 주문 절에서 저장소 권한과 업무 순번을 구별했다. 두 언어 모두 복구 클러스터만 읽기 전용으로 등록하며 revision을 업무 순번으로 한정한다.
- [모델 응답](section44-upgrade-reader.jsonl)과 [문항](section-questions.tsv) section44-upgrade에서 늦은 결제 차단 N, 취소 복구 Y, 복원 소요 시간 U의 선택과 근거가 한영 6/6 일치했다. 실제 독자 미확인. 배포별 기능 상태, 과거 원본과 실제 복구 범위, 문장·수치·링크 전수 대조가 남아 C06·12·13·21·42·43·44·45와 V04·05·07·11은 보류한다.
- V09 change/08-major-upgrade.md · 핵심 판단 부분의 SHA-256 앞 12자리는 한국어 d6b4541과 현행 모두 44a0af2b4949, 영어 dbee304와 현행 모두 c3bf896ce246이다. 위 C26의 재심 단답과 이유를 다시 열었다. 대표 업무 조회가 실패하면 전환할지에 한영 모두 N이었다. 자유 응답에서도 스냅샷 성공만으로는 불충분하다고 봤다. 변경 담당자가 복원 후 누락 변경을 재생해 기한 안에 주문별 원장 대조와 대표 조회를 모두 통과해야 전환을 재검토하는 조건이 남아 있다. 도입과 리허설 결과가 같은 요점으로 이동한다. 새 본문 시험과 기존 요점 대리 시험을 구분했다.

04:33:43~04:37:02 두 글의 최종 원고를 합쳐 빌드하고 링크 251쪽, SEO 250쪽, 번역과 저장 응답 검사를 마쳤다. 로컬에서 한영 각 320·1280px 일반 진입과 언어 전환, 요점 링크와 직접 진입, 도식 1개와 표 4개의 마지막 셀을 확인했다. 페이지 가로 넘침은 0px였다. 390px 요점 화면도 직접 읽었다. 별도 조작형 웹 실습은 없으며 실제 독자와 실사이트는 미확인이다.

## 2026-12-25 · 409와 재처리 결정 재심

- V11 change/08-major-upgrade.md 한영에서 8.19와 9.1의 화면 조건, 시스템 이전 GET과 POST, 12건 복원·11개 샤드, 주문 A의 결제 3과 취소 4, GET 대조와 전환 보류를 확인했다. 새 발췌 시험에서 영어 답변은 보류 결정을 생략했다. 기존 요점과 V09 범위는 그대로다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch89-review.md).

## 2026-12-26 · 출처·도식 재심

- V04 change/08-major-upgrade.md · 정의·의무(지원 경로, downgrade 불가), 구현 동작(실험 네 종), 효과 주장(없음)을 나눠 발행처·절·확인일·버전·배포·기능 단계·구독을 남겼다. [115회차](batch115-review.md)
- V07 change/08-major-upgrade.md · 입력은 합성 주문과 고정 정규식이고 그림은 자체 작성 도식 하나뿐이다. 고객·개인 자료가 없고 구독표 PDF는 링크만 한다.

## 151회차 재검증

- V05 change/08-major-upgrade.md 후속 비교는 계획 eb1ddc2과 결과 f929633를 구분한다. 필수 목록·합성 마감 원장·정규식별 기대값과 철회 조건을 미리 고정했다. 9.5.5와 9.6.0 각각 새 노드 두 곳에서 스냅샷의 선택 범위와 주문을 대조했다. 8건 모두 SUCCESS였지만 네 건은 필수 스트림이 빠졌다. 네 복원본 모두 B만 반영하면 건수가 맞아도 A가 결제로 남았다. 단독 두 식의 결과는 버전 내 같았고 버전 간 갈렸다. 이 확인은 기존 8.19.10 리허설의 소급 사전 등록이나 Hosted 실험의 반복으로 세지 않는다. [측정 범위와 원본](batch151-review.md)을 대조했다.
- V09 change/08-major-upgrade.md 한영 판단과 사례, 보류 조건, 실제로 확인할 기록을 다시 읽었다. 수정 전과 세 교정 단계의 오류와 서술형 답변을 보존했다.
- V11 change/08-major-upgrade.md 한영 제목, 앵커, 언어 전환, 표 마지막 열, 도식과 요점 이동을 320·1280px에서 확인했다. 실제 독자와 편집 승인은 따로 남았다.
