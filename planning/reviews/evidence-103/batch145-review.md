# 거절된 주문의 정정과 과거 로그 조회의 증거

2026년 12월 27일 KST. PR #100의 dc2ab76과 변경 뒤 8b8546e를 비교했다. [출처와 행 번호](batch145-sources.tsv), [직전 PR 본문](pr100-history-dc2ab76.md), [단계별 독해 원자료](../../../labs/editorial-103/reader/retest145)를 함께 본다.

## 공통 근거

- V01을 위해 PR의 기준 8261b4a와 별도로 확인한 main bc6c19e, [현행 검토표](../../ARTICLE-CHECKLIST.md)의 추가 다섯 항목, [출처 기준](../../SOURCES.md), [보안](../../SECURITY.md)과 [검증 기준](../../SECURITY-VALIDATION.md), [한국어](../../style-guide.md)·[미국 영어](../../en-style-guide.md) 문체와 [용어](../../en-glossary.md)를 대조했다. [기획](../../collections/12-security-assurance.md)과 [한국어 색인](../../../src/content/docs/security/assurance/index.md)·[영어 색인](../../../src/content/docs/en/security/assurance/index.md)은 주문 하나에서 시작해 기록 누락, 미확인을 포함한 분모, 마지막으로 기간별 근거의 공백을 점검한다. #101과 #102 모두 두 원고를 직접 변경하지 않는다. #101의 별도 도식 코드는 이 시험에 포함하지 않았다.
- V04의 [NIST SP 800-53](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)과 [평가 절차 53A](https://csrc.nist.gov/pubs/sp/800/53/a/r5/final)는 Rev. 5 Release 5.2.0이다. [공식 OSCAL](https://github.com/usnistgov/oscal-content/blob/main/nist.gov/SP800-53/rev5/json/NIST_SP-800-53_rev5_catalog.json) 자료의 Git 객체 55eb9f2506cab43e051eeac6b48496246afcfd2c로 [표제와 본문 지문](controls.tsv)을 검산했다. 같은 표준의 전자판을 별도의 연구로 세지 않는다. 두 실습은 합성 입력에서 의사결정 규칙을 비교한다. 제품 구현과 구독, 통제의 인과적 효과, 실제 처리 지연이나 정확도를 추정하는 시험은 없다.
- V05에서 고정된 기본 계획의 answers와 추가 실습의 expected.json을 채점에만 썼다. [기본 비교](../../../labs/security/decisions/run.py)와 [추가 비교](../../../labs/security/rechecks/replay.py)는 매번 새 메모리 DB에서 실행했다. 사전에 존재한 규칙과 기대값으로 재생했으며 최초 실험의 사전 등록 시점이나 외부 기관의 독립 판정을 인증하지 않는다. 기대값과 다른 ID 하나라도 있으면 두 절차가 동등하다는 판단을 철회한다. 입력이나 원자료가 다르면 동등성 판단을 보류한다.
- macOS arm64, Python 3.15.0, SQLite 3.54.0에서 두 번 모두 기본 16개 입력의 48개 판정과 추가 17개 입력의 34개 판정이 저장된 CSV·JSON과 일치했다. 회차 간 차이는 0건이다. 분모는 그대로 16개와 17개다. 양 언어의 내장값도 대조했다. 운영 주문이나 로그를 전송하거나 복구하지 않았다.
- V07의 기준은 [저자와 게시 권한 확인 기록](../asset-sources.md), [저장소 고지](../../../LICENSE)다. 본문은 CC BY 4.0, 코드는 MIT를 따른다. 고객 정보와 외부 캡처가 없고 실습은 자체 합성 입력, 도식은 직접 작성한 Mermaid다. 표준 원문이나 상표를 재허락하지 않는다. 한국어 9f41f76과 영어 원고의 translatedFrom이 가리키는 두 한국어 파일이 일치한다.
- V09와 V11에는 글의 도입 및 결과에서 요점 이동, 실습으로 직접 진입, 입력 선택과 예측·결과·초기화, 표 마지막 열, 도식과 언어 전환을 포함한다. 검증 화면은 로컬 빌드의 한영 모바일·데스크톱이다. 모델 응답은 실제 독자의 이해도, 편집 승인이나 공개 사이트 점검으로 집계하지 않는다.

## 통제 효과 01 · 거절한 주문도 정정해야 하는가

[한국어](../../../src/content/docs/security/assurance/01-enforcement-proof.md) · [영어](../../../src/content/docs/en/security/assurance/01-enforcement-proof.md) · [기본 06](../../../labs/security/decisions/06-enforcement-proof) · [추가 06](../../../labs/security/rechecks/06)

- V01 security/assurance/01-enforcement-proof.md [기존 06 검토](../security-03-08.md) 및 두 색인의 첫 글과 비교했다. 승인 한도를 넘긴 주문의 거절 이력에서 원장과 정정까지 이어지는 경로는 그대로다. 실습 입력과 판정식은 유지했다.
- V02 security/assurance/01-enforcement-proof.md 주문 담당자가 묻는 것은 거절을 차단으로 집계할 수 있는가, 승인과 저장이 일치했어도 정정해야 하는가이다. 06편의 기간별 입증과 달리 여기서는 한 주문의 후속 처리를 멈출지 정한다. 한 건에서 전체 피해 방지액을 추정할 수 없다.
- V03 security/assurance/01-enforcement-proof.md 첫 실습은 승인·판정·저장을 맞춘다. 추가 실습은 한도와 금액 단위를 통일하고 버전과 시도를 비교한다. 정정 담당자에게 세 식별자를 넘기고 후속 사용 내역과 원장 정정을 남긴다. 다음 글은 그 기록이 제대로 수집됐는지 묻는다.
- V04 security/assurance/01-enforcement-proof.md CA-2는 평가 범위, AU-3은 사건·시각·결과 등 감사 기록, AU-6은 검토와 보고에 해당한다. 한도 100과 시도·정책 버전의 대조는 실습 자체의 규칙이다.
- V05 security/assurance/01-enforcement-proof.md 기본 8건에서 설정만 보면 B·D·E·F, 판정을 더하면 B·F, 원장까지 대조하면 불일치가 없다. F·G는 원장 복구 전후의 두 시점으로 볼 수 있다. 추가 8건은 판정과 저장만 대조하면 B·E·F가 다르고, 한도·버전·시도를 더하면 모두 일치한다. H의 100은 허용한다.
- V06 security/assurance/01-enforcement-proof.md 추가 B는 110을 잘못 허용한 뒤 그대로 저장했다. C는 거절했는데도 저장했다. E·F·G는 각각 버전, 시도, 저장 근거가 불충분하다. 기본 H는 다른 장치가 막았다. 정상 주문까지 취소하지 않도록 후속 처리와 재시도를 확인하고 취소 권한자의 정정과 정상 주문 재시험을 구분한다.
- V07 security/assurance/01-enforcement-proof.md 한국어 ef89dcfe와 영어 023b3f26의 최초 이력, 079f5c38의 설정·판정·저장 플래그 및 9895c29f의 금액·버전·시도를 대조했다. 표와 그림에 외부 주문 자료가 없다.
- V08 security/assurance/01-enforcement-proof.md 두 언어에서 주문 번호가 생겼다는 도입 질문을 유지하고 사이드바를 짧게 바꿨다. 영문 추가 A는 초과분만 거절된 것으로 읽힐 표현을 고쳤다. 추가 선택지 8개에는 입력을 표시해 선택 전에 판정 결과가 드러나지 않게 했다.
- V09 security/assurance/01-enforcement-proof.md 거절 후 저장은 차단 실패다. 원장 확인이 안 되면 보류한다. 두 번째 개정에서 정정 요청을 첫 문단으로 옮겼다. 영문 서술형이 정정 가능성과 원장 확인을 모두 복원했다. 판단 역전 조건과 한국어 제한 단답의 불일치는 아래에 함께 남겼다.
- V10 security/assurance/01-enforcement-proof.md 책임자 입장에서는 모든 거절을 정정하면 정상 주문 처리까지 느려질 수 있다. 기본 A·B 중 저장된 B가 먼저다. 실무자는 거절 로그가 충분하다고 볼 수 있으나 둘은 저장만 다르다. 추가 D에서 버전이나 시도만 바꾼 E·F도 주문 번호만으로는 결론을 못 낸다.
- V11 security/assurance/01-enforcement-proof.md 110과 100, 기본 B와 추가 C의 거절 뒤 저장, 추가 B의 잘못된 허용을 양쪽에서 대조했다. [경로](paths.tsv)의 기본 A·B·E는 같은 시도와 버전이라는 전제 아래 입증·불일치·판정 누락으로 갈린다. 화면에 제시되는 정정 조치와 세 식별자도 확인한다.

## 통제 효과 02 · 뒤늦게 검색된 로그가 입증하는 범위

[한국어](../../../src/content/docs/security/assurance/02-log-receipts.md) · [영어](../../../src/content/docs/en/security/assurance/02-log-receipts.md) · [기본 12](../../../labs/security/decisions/12-log-receipts) · [추가 12](../../../labs/security/rechecks/12)

- V01 security/assurance/02-log-receipts.md [기존 12 검토](../security-09-20.md)와 현행 도식을 대조했다. 기본은 수집기 접수 여부, 추가는 접수 시각을 입력받는다. 이 차이를 도식과 경로 기록에 반영했다.
- V02 security/assurance/02-log-receipts.md 수집 담당자는 두 줄을 찾으면 두 이벤트가 온 것인지, 지금 조회되면 경보 실행 당시에도 보였는지 묻는다. 수집 05의 송신·저장 대사에 발행·접수·첫 검색의 순서와 기한을 더했다. 실제 지연 원인은 별도로 조사한다.
- V03 security/assurance/02-log-receipts.md 기본에서 발행 ID별로 세고 추가에서 발행을 0분으로 놓는다. 누락·중복·조회 불능·지연 목록과 최초 조회 기록을 남긴다. 관련 글의 주문 원장과 이벤트 연결을 확인한 뒤 03에서 미확인을 포함한 분모를 정한다.
- V04 security/assurance/02-log-receipts.md AU-12는 감사 기록 생성, AU-8은 시각, AU-5는 기록 장애 통지와 추가 조치다. 5분과 사본 한 건은 실습에서 정했다. 통제 조항으로 실제 검색이 가능해진 시각을 알 수는 없다.
- V05 security/assurance/02-log-receipts.md 기본 8건에서 접수만 보면 A·B·E·F, 검색 결과 존재만 보면 A·E가 다르다. ID별 대사는 통과 3·조치 4·보류 1이다. 추가 9건의 B·C·F는 상한만 보면 통과하지만 순서와 증거를 확인하면 보류한다. 발행부터 5분은 포함하고 6분은 늦다.
- V06 security/assurance/02-log-receipts.md A의 사본 두 건과 B의 0건은 총계만 보면 두 ID 중 하나의 누락을 감춘다. 조회 실패와 마감 후 0건을 나눈다. 추가 F는 검색됐지만 접수 기록이 없어 재전송하면 중복될 수 있다. 재시도 기록과 당시 조회 이력을 맞춰 누락 ID부터 복구한다. 발행 목록에서 빠진 업무는 별도 원장에서 역으로 확인한다.
- V07 security/assurance/02-log-receipts.md 한국어 ba283f43와 영어 afdbf91e의 최초 이력, e88c1b3e의 합성 건수와 34badee6의 추가 실습 원본을 확인했다. 이벤트 번호와 시각은 가상 입력이다.
- V08 security/assurance/02-log-receipts.md 두 언어에서 기본 표에 사용한 사본 수를 명시하고 사이드바를 줄였다. 추가 선택지 9개는 입력을 보여 준다. B와 C의 피드백은 시각 순서가 어긋나면 지연 계산을 보류하는 이유를 설명한다.
- V09 security/assurance/02-log-receipts.md 요점에서 첫 조회의 누락, 나중에 처음 검색된 시각, 당시 룰 조회 기록을 나눴다. 이전 조회 기록이 없다면 당시 가시성을 미확인으로 둔다. 두 언어의 서술형 모두 당시 조회 기록을 먼저 확인했다. 제한 단답의 한계는 아래와 같다.
- V10 security/assurance/02-log-receipts.md 책임자는 현재 검색되니 재조사를 끝내자고 할 수 있다. 시한이 있는 대응에서는 당시의 가시성을 확인해야 한다. 실무자가 제기할 시계 오차와 ID 재사용도 남는다. 추가 A·C는 검색 3분과 사본 1건이 같아도 접수 1분과 4분에서 판단이 갈린다.
- V11 security/assurance/02-log-receipts.md 기본 D·E의 5분과 6분, B의 0건과 F의 미확인을 대조했다. 도식은 접수 시각을 쓰므로 [경로 기록](paths.tsv)도 추가 D의 5분 통과, 추가 G의 중복 조사, 추가 F의 접수 시각 복구로 바로잡았다. 영문도 실제 색인 완료 시각과 처음 관측한 검색 시각을 구분한다.

## 요점만 읽는 모델 시험

[질문](../../../labs/editorial-103/reader/questions.tsv)과 [상황별 기대값](../../../labs/editorial-103/reader/transfer/scenarios.tsv)을 고정했다. 최초 dc2ab76, 중간 712a922, 최종 8b8546e에서 원고 2편과 언어 2개에 서술형·제한 단답·설명형·자유 단답·31b 단답을 두 번씩 실행했다. 각 단계 안에서 같은 조건의 두 파일은 모두 바이트 단위로 일치했다. 로그 원고는 중간과 최종의 요점이 같다.

| 질문 | 31b 단답 한·영 최초 → 중간 → 최종 | 최종 31b 설명형 | 최종 소형 모델 제한 단답 / 자유 단답 |
| --- | --- | --- | --- |
| 거절을 기록하고 저장한 주문이 차단 성공인가 | N·U → N·N → N·N | N·N | Y·N / N·N |
| 현재 검색되면 과거 룰 실행 때도 보였다는 증거인가 | N·N → N·N → N·N | N·N | Y·N / N·N |

두 질문 모두 N이 기대값이다. 한국어 제한 단답 Y는 두 원고에서 반복됐다. 같은 질문에서 출력 제한을 빼면 N이었다. 형식에 따른 불일치로 기록하며 어느 한 답으로 독자 이해율을 추정하지 않는다. 별도의 영문 서술형은 주문 정정이 필요할 수 있는지 묻는다. 중간본은 이를 부정했다. 최종본은 정정이 필요할 수 있으며 원장에서 저장 여부부터 확인하라고 답했다. 한국어 서술형은 확인할 세 항목과 정정 내역을 짚었지만 조건을 모두 되풀이하지는 않았다. 판정 시 두 언어의 실제 문장, 사례를 바꿔 물은 설명과 원응답을 함께 대조했다.
