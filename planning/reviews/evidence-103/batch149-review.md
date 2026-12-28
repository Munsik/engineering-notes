# 보안 아키텍처 01·02 한영 원고 재검토

2026년 12월 27일 KST. 직전 [검토 기록](pr100-history-9a44963.md)에서 두 편을 골라 [01 한국어](../../../src/content/docs/security/architecture/01-control-placement.md)·[영어](../../../src/content/docs/en/security/architecture/01-control-placement.md), [02 한국어](../../../src/content/docs/security/architecture/02-second-control.md)·[영어](../../../src/content/docs/en/security/architecture/02-second-control.md)를 대조했다. [주장별 근거](batch149-sources.tsv)와 [추가 기준](project-v1.md)을 연결한다. 01은 한글 dd1a04e11226965395b0623a9a4711cfad619638와 영문 374e2bfdcd919859dc45cd1e50987639cb070c4d를 기준으로 판정했다. 02와 목차는 4bd06ed와 4bd2c1e에서 수정했다. 출처 목록 대조에서 02가 해당 언어의 계획서만 가리키는 차이를 발견해 양쪽에 두 언어의 계획서를 연결했다. 최종 02의 기준은 한글 ef02ea99cd8733f636299c4ee2397a2359a836c8와 영문 f80634481abe799665c7365ae1e3105e403dd286다. 독해에 쓴 요점은 바뀌지 않았다.

## 공통 대조 범위

- [보안 집필 순서](../../SECURITY.md) 02·21, [컬렉션 09](../../collections/09-security-architecture.md) 01·02, [질문과 판단](../reader-decisions-103.md), [기존 한영 검토](../security-editorial-01-36.md), [경로별 반례](paths.tsv), [보안 검증](../../SECURITY-VALIDATION.md)을 대조했다. [한국어 보안 허브](../../../src/content/docs/security/index.md)·[영문 허브](../../../src/content/docs/en/security/index.md)와 [한국어 목차](../../../src/content/docs/security/architecture/index.md)·[영문 목차](../../../src/content/docs/en/security/architecture/index.md)의 실습 경로를 확인했다.
- 143회차에 대조한 main `bc6c19e`와 PR 기준 `8261b4a`에서 확인한 [출처](../../SOURCES.md)·[용어](../../en-glossary.md)·[한국어](../../style-guide.md)·[영어](../../en-style-guide.md)·보안 기준과 [독자 검토 항목](../../ARTICLE-CHECKLIST.md) 및 [권리 고지](../../../LICENSE)의 변경 범위를 참조했다. [저자 확인](../asset-sources.md)과 [기존 표](matrix.tsv)의 네 원고 해시를 대조했다. [#101](https://github.com/Munsik/engineering-notes/pull/101)의 보안 실습 표시와 공용 도식 및 [#102](https://github.com/Munsik/engineering-notes/pull/102)의 공통 연결부 변경은 별도 화면 확인 대상이다. 이번 두 원고와 해당 목차·실습 검사 경로는 착수 때 두 PR의 변경 파일과 겹치지 않았다.
- 01의 입력·계획·두 회차별 송수신 원본 및 공개 재생 값, 02의 고정 입력과 각 회차에 기록한 입력 해시, 기본 관측 CSV와 추가 관측 JSON, 원고 안의 입력·판정·근거를 비교했다. 원래 제목·절·명시 앵커·도식과 실습 입력을 유지했다. 01의 이동하는 링크는 자료가 같은 8fb71d5에 고정했다. 02의 재현 안내는 전체 실습 방법이 실린 2c5b7fb을 사용했다. 기존 링크 각 16개에서 중복을 제외한 15개를 Git 객체 및 공개 원본과 바이트 단위로 대조했다. 새 실험 링크는 아래 결과 커밋의 파일과 대조했다.
- 두 편 모두 실제 기업 로그나 제품 비교가 없다. 합성 업무의 판단과 실행을 구분하므로 Elastic 구독·제품 릴리스별 동작·처리량·실제 피해 감소율을 뒷받침하는 자료로 주장하지 않는다. 검토자가 제기한 책임자와 실무자의 반론은 별도 전문가 인터뷰가 아니다.

## 01 · 재검사 위치에 따른 도착 내역

[계획](../../../labs/security/architecture/01-control-placement/PLAN.md)과 [입력](../../../labs/security/architecture/01-control-placement/cases.csv), [실행기](../../../labs/security/architecture/01-control-placement/run.py), [1회 송신](../../../labs/security/architecture/01-control-placement/run1/sender.csv)·[수신](../../../labs/security/architecture/01-control-placement/run1/receiver.csv), [2회 송신](../../../labs/security/architecture/01-control-placement/run2/sender.csv)·[수신](../../../labs/security/architecture/01-control-placement/run2/receiver.csv)을 대조했다. 한 호스트에서 Python 3.12.16, SQLite 3.55.0을 사용해 합성 작업 정보만 HTTP로 전송했다. 승인 시각·장애·응답 유실은 정해진 입력이고 송신 뒤 저장은 별도 프로세스에서 실행한 결과다. 원본 송신 CSV의 SHA-256은 `a188548b1ad32f7f6ed81e4a8f5ec3a4ec5753ca259cd5d0c90f16b23240fb86`, 수신은 `cb8891cfcbf1153edf615d4eabb1cc6aa58a81c2667b21fde3f032893372625c`다. 각 파일은 회차 간 바이트가 같았다. 143회차의 다른 환경에서 두 번 더 확인한 기록도 이 해시 두 개와 일치했다.

| 재검사 위치 | 정상 도착 / 3 | 만료 후 도착 / 4 | 조회 불가 상태의 도착 / 2 | 허용 범위 밖인데 저장된 작업 |
| --- | ---: | ---: | ---: | --- |
| 접수 때만 확인 | 3 | 3 | 2 | D2·B2·P2·B3·P3 |
| 원장 추출 때 | 3 | 3 | 2 | D2·B2·P2·B3·P3 |
| 화면 전송만 | 3 | 2 | 2 | B2·P2·B3·P3 |
| 공통 서비스만 | 3 | 1 | 1 | P2·P3 |
| 직접 연동만 | 3 | 2 | 1 | D2·B2·B3 |
| 공통 서비스와 직접 연동 모두 | 3 | 0 | 0 | 없음 |

- 송신 77행은 9건 × 6개 구성에 만료·버전·연장 6행, 보류 후 복구 8행, 응답 유실 및 재전송 4행, 공통 서비스 장애 5행을 더한 값이다. 수신 48행은 37+4+3+3+1이다. 두 회차를 더해 새로운 모집단으로 세지 않았다. 설정·작업·경로·전송 분·버전으로 대응시킨 뒤 새 수신 번호와 기존 번호 응답을 구분하고 [재생 파일](../../../public/labs/control-placement/replay.json)의 15개 구성과 전체 행을 대조했다.
- D3는 09:10 접수 때부터 만료다. 09:02 추출 뒤 만료되는 D2·B2·P2는 추출 시점 재검사로 막을 수 없다. 공통 서비스 단독 검사에서는 B2가 거절됐고 P2는 27번, P3는 28번으로 저장됐다. P3은 조회 실패여서 보류할 대상이다. 이력 복구 없이 실제 취소라고 볼 수 없다. 두 전송 주체가 모두 검사하면 B3과 P3가 보류된다. 만료만 세면 추가 예방 2건과 1건, 보류 대상까지 포함하면 3건과 2건이다.
- 경계 시험 E와 V는 조기 확인에서 각각 38·39번, 발송 직전 확인에서 거절됐다. 연장 X는 40·41번으로 저장됐다. H를 09:09에 복구하면 승인 재사용 42번, 재검사 43번이다. 09:10 복구 시 재사용만 44번으로 저장됐다. R의 첫 응답은 두 경우 모두 유실됐다. 경로별로 구분하면 45·46번 두 건이다. 같은 수신 DB에서 공통 작업 ID로 비교하면 첫 저장 47번 뒤 재시도에 200과 같은 47번이 돌아왔다. 새 수신은 한 건이다. 별도 장애 시험에서 정상 P1만 48번으로 저장됐고 D1과 B1은 보류 뒤 09:11에 거절됐다.
- [첫 검토](../09-01.md)와 [실험 기록](../../../labs/security/architecture/01-control-placement/README.md)에 따르면 계획 `a68e9a6`은 실험 전, 회귀 검산기는 실행 뒤에 작성했다. D3의 순서를 고쳤고 원본 관측과 업무 기준은 바뀌지 않았다. 수신 번호는 실행 순서에 따른 모형 식별자다. 업무상 전송 승인의 근거도, 실제 수신자 열람·재위임·사본 회수의 증거도 아니다.

### 01 항목별 판단

- V01 security/architecture/01-control-placement.md E. 한영 허브·목차가 `#placement-lab`을 가리킨다. [기존 근거](../09-01.md)와 초기 검토부터 본 회차까지의 양쪽 원고·입력·권리 범위를 대조했다. 공용 표시 코드가 바뀌면 새 화면을 다시 검사한다.
- V02 security/architecture/01-control-placement.md E. 예산 담당자는 어느 시점까지 승인돼야 하는지, 공통 서비스가 모든 발송을 막는지, P2 한 건도 감수하지 못하면 순위가 달라지는지 묻는다. 02는 장치의 중복과 오차단 비용을 묻는다. 여기서는 예약 작업이 거치는 최종 발송 지점과 남은 경로를 고른다. 승인 시점을 바꾸면 분모도 다시 정한다.
- V03 security/architecture/01-control-placement.md E. 직접 진입자가 보는 접수 시각·전송 시각·기한 정각 거절·조회 불가 보류 조건을 확인했다. 작업 ID·승인 버전·접수 번호·잔여 경로를 남겨 02의 중복 판단으로 이어간다. 관련 글 탐지 설계 01과 접근 03은 수신 증거와 감사 기록으로 연결된다.
- V04 security/architecture/01-control-placement.md E. 검토일에 [NIST IR 8286D 2025 개정판](https://nvlpubs.nist.gov/nistpubs/ir/2025/NIST.IR.8286D-upd1.pdf#page=11) 1절 본문 4쪽의 업무 중요도와 민감도, [OWASP 거래 승인](https://cheatsheetseries.owasp.org/cheatsheets/Transaction_Authorization_Cheat_Sheet.html) 2.6·2.8절의 변경 보호와 최종 확인, [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2) 9.2.2절의 클라이언트 재시도 조건을 대조했다. 요청 효과가 반복해도 같거나 최초 처리가 없었다는 근거가 필요하다. P2 우선순위와 09:10 경계는 실습 정책이다.
- V05 security/architecture/01-control-placement.md E. 사전 계획에서 정상 3건 유지와 만료 4건·조회 불가 2건의 수신 0건을 요구했다. 회차별 77행과 48행을 독립 대조한 결과 공통 단독의 3·1·1은 충분하다는 가설을 기각한다. 두 곳 검사만 3·0·0이다. 위치와 시점이 함께 바뀐 영향은 E·V·X의 별도 시점 대조 범위로 한정한다.
- V06 security/architecture/01-control-placement.md E. 업무 정책, 송신 결정, 실제 수신 저장을 분리했다. 잘못 실행된 P2와 P3, 정상 작업이 중단된 D1·B1, 재시도 45~47번을 대조했다. 별도 수신처·동일 버전의 내용 변경·마지막 확인 이후 변경은 미시험이다. 후속 전송을 멈춘 뒤 수신처의 열람·공유·회수 이력과 업무 책임자의 재개 권한이 남는다.
- V07 security/architecture/01-control-placement.md E. 모의 작업·버전 표식, 수신 번호, 표 4개와 직접 작성한 Mermaid 2개를 원본에 연결했다. 이전 9건 사례를 재사용한 범위는 독립 연구로 세지 않는다. 실제 고객 자료와 외부 이미지가 없다.
- V08 security/architecture/01-control-placement.md E. 본문에서 공용·공통을 공통 서비스로 통일했다. 영어도 shared service와 direct sender를 나눴다. 두 언어에서 B3만 멈춘 경우는 공통 서비스 단독이고 두 곳 재검사 시 둘 다 멈춘다. 발송 시점 확인이 필요한 업무로 범위를 한정한다.
- V09 security/architecture/01-control-placement.md E. 공통 거절만으로 직접 연동 차단을 확정할 수 없다는 요점, 27번의 반례와 재개 전 3·0·0을 보강했다. 처음에는 경로가 불명확하다는 서술형 답이 나왔다. 어느 경로가 공통 서비스를 거치는지 요점 첫머리에 밝힌 뒤 직접 연동이 남는다는 판단과 첫 점검을 두 언어로 확인했다.
- V10 security/architecture/01-control-placement.md E. 책임자가 건수보다 P2 한 건의 피해를 중시하면 직접 연동을 먼저 멈춘다. 실무자의 ‘발송 직전이면 항상 충분하다’는 주장에는 추출 자체가 금지된 경우와 V의 동일 버전 덮어쓰기가 남는다. 재개 전 변경된 버전·경로·정상 작업을 다시 시험한다.
- V11 security/architecture/01-control-placement.md E. 09:10 정각의 D2와 D3, 09:11 B2와 P2, E·V·X·H·R 번호와 수신 건수를 대조했다. 첫 도식은 D·B의 공통 경로와 P의 별도 경로다. 둘째는 추출 금지, 접수만 확인, 정책 미확인, 무관용 경로를 구분한다. 두 언어의 표와 직접 진입을 확인했다. 수신 번호는 이 실습 안에서 대조할 값이다.

## 02 · 중복 차단과 정상 전송 중단

[기본 계획](../../../labs/security/decisions/21-second-control/plan.json), [1회 원본](../../../labs/security/decisions/21-second-control/run1/observations.csv), [2회 원본](../../../labs/security/decisions/21-second-control/run2/observations.csv)과 [추가 계획](../../../labs/security/rechecks/21/plan.json)·[정답](../../../labs/security/rechecks/21/expected.json)·[1회](../../../labs/security/rechecks/21/run1.json)·[2회](../../../labs/security/rechecks/21/run2.json)를 따로 대조했다. 입력 열은 첫 장치 일치, 둘째 장치 일치, 공통 장애 순이다. 결과에서 1은 차단, 0은 통과, ?는 미확인이다. **두 실습은 다른 여덟 건을 각각 A부터 붙였다.**

| 첫 실습 | 입력 | 첫 장치 | 둘째 장치 | 병행 | 업무 기준과 대조 |
| --- | --- | --- | --- | --- | --- |
| A | 110 | 1 | 1 | 1 | 중복 차단 |
| B | 110 | 1 | 1 | 1 | 중복 차단 |
| C | 100 | 1 | 0 | 1 | 첫 장치만 |
| D | 010 | 0 | 1 | 1 | 둘째 장치만 |
| E | 111 | 0 | 0 | 0 | 공통 장애로 실패 |
| F | 000 | 0 | 0 | 0 | 형식 미지원 |
| G | 0?0 | 0 | ? | ? | 둘째 기록 필요 |
| H | 000 | 0 | 0 | 0 | 복구한 사례에서 공동 실패 |

- 기본 입력은 모두 차단할 전송이다. 첫 장치 `11100000`, 둘째 `110100?0`, 병행 `111100?0`이다. 차단·통과·미확인이 각각 3·5·0, 3·4·1, 4·3·1이다. 합쳐서 6건으로 세면 A와 B가 중복된다. 첫 장치의 D·G와 둘째 장치의 C가 병행 예상과 다르다. G는 미확인이라 추가 차단으로 셀 수 없다. H는 G를 시간 순으로 복구한 같은 요청이라는 증거가 없다.
- 첫 실습의 `answers`는 병행 예상이다. 병행과 다른 사례가 0건이어도 E·F·H는 모두 놓쳤다. 선택한 규칙을 정확히 예측해도 그 판정이 업무 기준과 반대일 수 있다. 회차당 8건 × 3규칙의 CSV 해시는 두 번 모두 `50abaade681de551eaa25d6c6267b0c9ddd7c4e67df44236541618600eaf8005`였다.

| 추가 실습 | 입력 | 업무 기준 | 첫 장치 | 병행 | 판정 |
| --- | --- | --- | --- | --- | --- |
| A | 110 | 1 | 1 | 1 | 중복 차단 |
| B | 100 | 1 | 1 | 1 | 첫 장치만 |
| C | 010 | 1 | 0 | 1 | 추가로 막은 위반 |
| D | 000 | 1 | 0 | 0 | 공동 실패 |
| E | 111 | 1 | 0 | 0 | 장애 중 공동 실패 |
| F | 010 | 0 | 0 | 1 | 오차단 |
| G | 000 | 0 | 0 | 0 | 정상 통과 |
| H | 0?0 | 1 | 0 | ? | 업무 기준은 확정, 병행 동작은 미확인 |

- 추가 기준 `11111001`에 대해 첫 장치 `11000000`, 병행 `1110010?`였다. 업무상 막아야 할 6건 중 A·B·C는 차단, D·E는 통과, H는 미확인이다. 정상 2건 중 F만 오차단이다. H에서 둘째 일치가 확인되면 차단 4건·통과 2건, 불일치가 확인되면 차단 3건·통과 3건이 된다. 두 조건의 가정은 아래 수신 실험에서 따로 실행했다. H의 실제 신호는 여전히 알 수 없다. 두 JSON의 SHA-256은 `7ff763bc87c87acc6e5ff06f7039a3e2583392f1d0d2d414534f2968cb65c202`로 같았다.
- 두 기존 실습의 관측은 규칙의 판정까지다. 이후 모의 수신기와 빈 데이터베이스로 보완했다. [기존 비용 예시](../countercheck-21-30.md)는 가정으로 남겼다.

### 별도 실험에서 확인한 수신 내역

[실행 전 계획](https://github.com/Munsik/engineering-notes/tree/3d85135bafe99d669526aa344ee2f03d8fde3955/labs/security/architecture/02-second-control)과 [실행 결과](https://github.com/Munsik/engineering-notes/tree/a9594f0de5adac56e8ca4e6be4a29e6ea0f89925/labs/security/architecture/02-second-control)를 별도 커밋으로 보관했다. 기존 8건씩의 관측을 확인한 뒤 세운 재현 계획이다.

두 가정에서 모두 저장된 ID는 두 집합의 교집합이다. 대칭차는 원래 기록으로 결정할 수 없는 ID다. 둘 다 저장하지 않은 항목은 별도 판정과 제출 파일에서 차단을 확인한다. 두 가정의 합이나 두 회차의 합을 분모로 쓰지 않는다.

| 실습과 구성 | 둘째 신호 누락을 0으로 가정 | 1로 가정 | 위반 저장 확정 | 정상 저장 | 미확인 |
| --- | --- | --- | --- | --- | --- |
| 첫 실습 첫 장치 | DEFGH | DEFGH | DEFGH | 없음 | 없음 |
| 첫 실습 둘째 장치 | CEFGH | CEFH | CEFH | 없음 | G |
| 첫 실습 병행 | EFGH | EFH | EFH | 없음 | G |
| 추가 실습 첫 장치 | CDEFGH | CDEFGH | CDEH | FG | 없음 |
| 추가 실습 병행 | DEGH | DEG | DE | G | H |

### 02 항목별 판단

- V01 security/architecture/02-second-control.md E. 한영 목차와 `#decision-21`, 별도 `#recheck-21`의 대상 및 [기존 검토](../security-21-30.md)와 추가 심사를 대조했다. 두 언어 목차에서도 새로 막은 위반·공동 누락·정상 중단으로 요약을 맞췄다.
- V02 security/architecture/02-second-control.md E. 설계 담당자는 두 장비의 3건씩을 더할지, 둘째만 막은 위반이 몇 건인지, 정상 업무 중단 비용을 감수할지 묻는다. 01은 재검사 위치를, 통제 효과 04는 두 경보의 공동 미탐을 다룬다. 여기서는 장치를 늘릴 때 추가로 막는 위반과 정상 전송을 구분한다.
- V03 security/architecture/02-second-control.md E. 첫 실습은 전송 8건 모두 차단 대상이다. 추가 실습으로 바로 들어온 경우도 그 자리에서 위반 6건·정상 2건과 장애 가정을 읽는다. 예산 검토서에 요청별 중복·공동 실패·정상 업무 중단·미확인과 비용을 남긴다. 관련 글 01은 경로, 04는 장애 시 정책으로 이어진다.
- V04 security/architecture/02-second-control.md E. [NIST 발행처](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)에서 2025년 8월 27일 발표한 5.2.0과 [Rev. 5 원문](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-53r5.pdf)의 SC-7 경계 보호·CA-2 통제 평가를 확인했다. [SQLite의 NULL 연산](https://sqlite.org/lang_expr.html#operators_and_parse_affecting_attributes)으로 미확인 출력을 검산했다. 장비 구매·비용 역전 조건은 실습의 판단이며 표준의 의무가 아니다.
- V05 security/architecture/02-second-control.md E. [사전 계획](../../../labs/security/architecture/02-second-control/PLAN.ko.md)에서 [기본 8건](../../../labs/security/decisions/21-second-control/plan.json)과 [추가 8건](../../../labs/security/rechecks/21/plan.json), [업무상 차단 기준](../../../labs/security/rechecks/21/expected.json)을 분리했다. 추가 실험 [입력](../../../labs/security/architecture/02-second-control/inputs.json)이 이전 두 실습의 신호와 같고 [기대표](../../../labs/security/architecture/02-second-control/expected.json)는 판정과 저장을 따로 명시한다. 첫 장치만 적용할 때를 기준으로 기본은 첫째·둘째·병행 세 구성, 추가는 첫째·병행 두 구성이다. 같은 작업 ID·버전·내용에서 누락된 둘째 신호만 0과 1로 바꿨다. 한 회차의 5개 구성 × 2개 가정 × 8건과 별도 복구 6번은 86번의 판정이다. 업무상 분모는 실습마다 8건이다. 2026년 12월 27일 Darwin arm64, Python 3.15.0, SQLite 3.54.0에서 빈 DB와 새 수신 프로세스로 각각 실행한 [1회 원본](../../../labs/security/architecture/02-second-control/run1/)과 [2회 원본](../../../labs/security/architecture/02-second-control/run2/)을 확인했다. 각 회차 37건 차단·49건 제출·48건 회신·48건 신규 저장, 네 원시 로그의 바이트 차이 0건, DB 무결성 결과 모두 ok다. 시작과 종료 시각은 회차별로 다르다. 제어 신호와 장애는 합성 입력이며 저장은 실제 로컬 수신기가 처리했다. 실행기와 수신기는 기대표를 읽지 않았다. 기존 관측을 알고 만든 가정이므로 독립 기관의 검증, 제품의 성능·확률·비용 추정에 쓰지 않는다. 60초 수신 제한 초과, 해시·환경·상태 불일치, 예정한 회신 누락 외의 차이 또는 시도와 저장 행의 불일치가 하나라도 있으면 관련 결론을 철회한다.
- V06 security/architecture/02-second-control.md E. [송신기](../../../labs/security/architecture/02-second-control/run.py)는 판정 뒤 통과한 요청만 보내며 [수신기](../../../labs/security/architecture/02-second-control/receiver.py)는 업무 기준과 장치 신호를 받지 않는다. 두 회차 모두 비교 조건·작업 ID·버전·내용을 맞춰 판정→제출→회신→저장을 대조했다. 추가 위반 6건에서 첫 장치만 쓰면 C·D·E·H가 저장되고 병행하면 D·E가 두 가정에서 모두 저장된다. H는 둘째가 불일치할 때만 저장되므로 2건 또는 3건이다. 확정된 추가 차단은 C 한 건이다. 정상 2건 중 G는 두 구성 모두 저장되며 F는 C와 신호가 같아 병행할 때 잘못 차단된다. 별도 복구 대조에서 81번 시도의 E가 접수 46번으로 남고 82번이 차단됐다. F는 83번에서 잘못 막힌 뒤 둘째 신호만 정정한 84번에서 접수 47번으로 저장됐다. G는 85번에서 접수 48번으로 저장됐으나 회신이 없었다. 86번의 회신은 같은 48번을 가리켰고 추가 저장은 없었다. 합계 일치만으로 전송을 판정할 수 없다. C의 손실 방지 가치가 F 재처리 비용과 운영비를 초과한다는 근거가 없으면 도입을 보류한다. E의 기존 사본에 대한 접근, F의 승인과 정상 처리, G의 기존 접수 기록을 확인한다. 원래의 H 기록 복구나 전송 경로 변경 시 재판정한다. 실제 상대방의 열람·재공유, 장비 탐지, 권한 위임·재위임, 자동 재시도와 다중 수신처 중복 억제는 관측하지 않았다.
- V07 security/architecture/02-second-control.md E. 기본 합성 사례 `6adb351`과 추가 업무 기준 `c9890f3`에서 내장 입력, 번호, 선택지, 판정표와 직접 작성한 도식까지 추적했다. 실제 장비·거래 로그 또는 외부 이미지가 없다. 업무 대상과 비용은 가정이다.
- V08 security/architecture/02-second-control.md E. 영어 설명을 둘째 장치가 추가로 막는 위반으로 좁혔다. 한영 사이드바를 추가 차단과 오차단으로 맞췄다. 업무 요구와 선택 규칙 결과를 구분하고 두 실습의 번호를 합산하지 않도록 안내한다.
- V09 security/architecture/02-second-control.md E. 예산 책임자가 중복 2건, 추가 C, 정상 F, 미확인 H와 운영비를 대조하고 근거 부족 시 구매를 보류하는 기준을 제시했다. 31b 서술형과 설명형에서 두 측면을 확인했다. 작은 모델의 일부 단답은 여전히 일치하지 않았다.
- V10 security/architecture/02-second-control.md E. 책임자는 기본 D의 경로가 폐지되면 추가 차단의 가치가 줄고 한 건의 피해가 크면 반대로 커진다고 반박할 수 있다. 실무자는 A와 E를 비교해 공통 장애의 영향을 확인한다. 추가 C와 F의 신호만으로 업무 적합성을 판정할 수 없어 원장 확인이 필요하다.
- V11 security/architecture/02-second-control.md E. 두 언어의 기본 중복 2건·고유 차단 4건, 추가 위반 분모 6건·정상 분모 2건과 미확인 H를 대조했다. [경로표](paths.tsv)에서 추가 C는 A→D→D1, F는 A→A2, H는 A→D→D3이다. 기본 실습은 상황명과 사례 ID를, 추가 실습은 ID와 전송 구분을 유지한다. 두 표와 요점 진입, 언어 전환을 확인했다.

## 독해와 화면 검증


[수정 전](../../../labs/editorial-103/reader/retest149/first/)·[첫 수정](../../../labs/editorial-103/reader/retest149/intermediate/)·[경로 명시 후](../../../labs/editorial-103/reader/retest149/revision/)에 같은 질문과 설정을 유지했다. 두 글, 두 언어, 두 번의 반복과 다섯 가지 질문 형식을 세 판본에서 확인했다. 두 수정본에 31b 서술형 16개를 더해 모델 응답은 136개다. 같은 판본·같은 형식에서 두 번의 결과는 일치했다. 02는 마지막에 다시 측정한 같은 문구다.

| 판본 | 01의 서술형 | 02의 비용 판단 | 단답과 설명형 |
| --- | --- | --- | --- |
| 최초 9a44963 | 작은 모델의 한국어 답은 B2와 P2 경로를 가를 정보가 부족하다고 했다. | 작은 모델의 한영 단답은 Y·N으로 갈렸다. | 31b 단답과 설명형은 양쪽 모두 01 N, 02 Y였다. |
| 첫 수정 4bd2c1e | 31b가 한영 모두 예약 발송이 공통 서비스를 지나는지 알 수 없다고 했다. 영어에서 batch job을 썼지만 예약 발송과의 관계가 명시되지 않았다. | 31b 영어 답은 C의 차단, F의 재처리와 운영비를 구분했다. | 31b 단답과 설명형은 유지됐다. 작은 모델의 선택 제한 없는 단답은 02 한영 모두 N으로 틀렸다. |
| 마지막 374e2bf | 공통 서비스를 지나는 예약 발송과 수신처로 바로 가는 직접 연동을 구별했다. 두 모델의 한영 서술형 모두 직접 경로가 남는다고 답했다. | 31b는 추가 차단과 정상 중단을 모두 설명했다. 작은 모델의 영어 서술형도 C와 F를 구분했다. | 31b 단답과 설명형은 양쪽 모두 01 N, 02 Y다. 작은 모델은 02 제한 단답 Y·N, 자유 단답 N·N으로 오답이 남았다. |

01의 마지막 31b 한국어 서술형은 변경 우선순위를 정할 피해와 비용을 들었다. 직접 연동이 남는다는 판단은 맞았고 접수 번호 자체는 답하지 않았다. 같은 판본의 작은 모델은 작업 ID와 접수 번호의 대조를 첫 조치로 들었다. 02는 두 장치의 합을 성과로 더하지 않고 C의 효과와 F의 중단을 함께 설명하는지 중점적으로 읽었다. 오류가 있던 단답과 다른 형식의 정답을 모두 남겼다. C26과 V09의 판단은 양 언어 본문, 실습 입력·경로·원장, 독해 답변을 함께 검토한 결과다. 모델을 실제 독자로 집계하거나 모든 질문이 맞았다고 해석하지 않는다.

두 수정본 모두 320·1,280px에서 한국어와 영어를 확인했다. 01의 표 4개, 02의 표 3개는 마지막 셀까지 이동했고 화면 가로 넘침이 없었다. 도식과 실습을 열고 요점으로 이동한 뒤 언어를 바꿨다. 요점 링크로 바로 진입해 이미지·스크립트·화면 오류도 확인했다. [01 재생 검사](../../../labs/security/architecture/01-control-placement/browser.cjs), [기본 실습](../../../labs/security/decisions/browser.cjs), [추가 실습](../../../labs/security/rechecks-browser.cjs), [요점 이동](../../../labs/security/takeaways-browser.cjs)으로 초기화·예측·결과와 입력의 대응을 확인한다. 02는 선택지의 이름으로 판단을 미리 알려 주지 않도록 바꾸고 표·선택지·원본의 사례 순서와 값을 맞췄다. 브라우저 검사는 실제 기기나 독자 관찰을 대신하지 않는다. 최종 검증과 편집 승인, 배포 여부는 PR에서 별도로 관리한다.
