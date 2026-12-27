# 기존 자료로 보완한 19편의 추가 검토

[기준별 질문](project-v1.md)과 [머지 전 대조](issue105-review.md)를 함께 본다. 이 문서는 빈칸에 대한 판정 근거이며 이전 회차에서 확인한 결과, 이번에 읽은 원고, 이번에 실행한 화면 검사 범위를 구분한다. 본문의 시점과 원고 해시는 검토표에서 확인할 수 있다. 아래 각 절에서 새 검사를 하지 않았다는 설명은 해당 절의 자료 검토 방법에 한정한다. 공통 항목과 추가 항목은 서로 대체하지 않는다.

## 계정과 권한 5편 및 안정성 운영 06의 기존 기록 대조

기준은 `5cb1982`다. E는 기존 자료로 해당 범위의 검토를 확인한 경우, P는 판단에 필요한 기록이 부족한 경우다. 공통 검토표의 상태를 그대로 옮기지 않았다. 새 제품 시험, 독해 시험, 웹 원전 확인과 화면 검사는 하지 않았다. 아래 파일명은 `planning/reviews/` 기준이며 `evidence-103/`은 그 아래에 있다. 실습 경로 `labs/`는 저장소 기준이다.

계정과 권한의 01·02·03·04·05는 `planning/SECURITY.md`의 보안 04·15·23·24·25에 해당한다. 보안 검토의 표준 근거는 각 `security-*.md`의 2026-12-19 검토 방법과 해당 절에 있다. NIST SP 800-53 Rev. 5와 5.2.0 OSCAL은 같은 표준이다. 각 실습의 정책·시각·수치는 합성 조건이다. 기술 구현이나 운영 효과, 상용 제품 구독에 관한 주장을 뒷받침하는 자료로 쓰지 않는다.

보안 화면 근거는 `review-103.md`의 로컬 확인 결과와 각 `readability-*.md`의 Chromium 기록이다. `labs/security/decisions/browser.cjs`는 일반 진입·실습 링크·표·도식·언어 전환과 320·390·768·1280px 조건을 설명한다. 확인 범위는 당시 로컬 빌드다. 독해 근거는 `labs/editorial-103/reader/transfer/`의 `scenarios.tsv`, `responses.jsonl`과 `explain.jsonl`이다. 응답은 한국어·영어 순서로 적었다. Y는 예, N은 아니요, U는 근거 부족이다. 모델 답변, 실제 독자의 이해, 편집 승인과 공개 여부를 별개로 둔다.

### security/identity/01-account-cutoff.md

- V01 security/identity/01-account-cutoff.md P. `planning/SECURITY.md` 04와 `planning/collections/10-security-identity.md` 10-1은 원고와 실습을 연결한다. 이 글을 시작할 때 열려 있던 PR과 주 브랜치, 당시 문체·권리 기준의 차이를 함께 확인한 이력은 부족하다.
- V02 security/identity/01-account-cutoff.md E. `security-03-08.md` 04와 `reader-decisions-103.md` 27행은 계정 담당자의 중지 시각과 결산 이관을 묻는다. 임시 승인 연장을 다루는 25편과 달리 전임자 요청은 막되 실제 후임자를 확인한 결산은 계속한다.
- V03 security/identity/01-account-cutoff.md P. 한영 `security/identity/index.md`와 `planning/SECURITY.md` 04에 중지 뒤 예약 결산과 `#decision-04`가 연결된다. 경로별 마지막 허용·첫 거절 기록을 다음 글과 시리즈 종료 과제까지 이어 확인한 기록은 없다.
- V04 security/identity/01-account-cutoff.md E. `security-03-08.md` 04와 `sources-103.md` 180행은 AC-2.3·AC-12·AC-3.8의 계정 중지·세션 종료·권한 회수를 나눴다. 09:06의 H는 마지막 허용 관측이다. 실제 전파 시간은 알 수 없다.
- V05 security/identity/01-account-cutoff.md P. `security-03-08.md` 04의 기본 8건과 `countercheck-03-08.md` 04의 추가 7건은 별개다. 추가 계획·기대값과 두 회차는 있지만 기본 사례의 동일 작성자 기대값과 복구 파생 행으로 독립 반복 및 사전 철회 조건을 입증하지 못한다.
- V06 security/identity/01-account-cutoff.md P. `countercheck-03-08.md` 04에서 이관 결재가 같은 C·D도 전임자와 후임자 판정이 갈리며 E는 보류다. 실제 예약 실행·재시도 완료와 회수 전파, 별도 서비스 계정의 유효 기간을 확인한 자료는 없다.
- V07 security/identity/01-account-cutoff.md P. `labs/security/decisions/04-account-cutoff/`와 `labs/security/rechecks/04/`의 입력·관측은 구분된다. `asset-sources.md`의 기존 저작물 확인만으로 두 자료의 파생 기록과 이력별 공개 범위를 확정하지 않는다.
- V08 security/identity/01-account-cutoff.md E. `security-editorial-01-36.md` 22행과 `site-editorial-103.md` 196행은 중지 시각과 차단 확인 시각을 구분하고 한영 판단을 전임자 세션 거부와 후임자 실행 시험으로 좁혔다. `readability-03-08.md` 16행도 기존 세션을 예로 들었다.
- V09 security/identity/01-account-cutoff.md P. `takeaways-01-36.md` 18행과 `readability-03-08.md` 40행은 이관 후 실행자 확인을 요구한다. 전이 응답 197~198행에서 전임자 세션 사용의 기대값은 N, 단답은 Y/N, 설명 후 선택은 N/N이다. 한국어 단답 불일치를 남긴다.
- V10 security/identity/01-account-cutoff.md E. `countercheck-03-08.md` 04는 일괄 차단으로 결산까지 막힌다는 책임자 반론과 경계의 캐시 B·G, 실행자가 다른 C·D를 따로 검토했다. 이관 예외는 후임자를 확인한 D에만 적용하며 E는 보류했다.
- V11 security/identity/01-account-cutoff.md E. `security-editorial-01-36.md` 22행, `readability-03-08.md` 16·40행과 `review-103.md` 로컬 검사에서 한영 기존 세션과 추가 C·D·E의 거절·허용·보류, 도식·실습·언어 전환을 확인했다. H 이후 차단 시점은 미확인이다.

### security/identity/02-needed-rights.md

- V01 security/identity/02-needed-rights.md P. `planning/collections/10-security-identity.md` 10-2와 `planning/SECURITY.md` 15가 일치한다. 착수 당시 주 브랜치와 병행 PR, 양 언어 기준 변경을 이 편에 연결한 기록은 부족하다.
- V02 security/identity/02-needed-rights.md E. `security-09-20.md` 15와 `reader-decisions-103.md` 38행은 업무 책임자가 결산과 비상 복구 권한을 어떻게 줄일지 묻는다. 24편의 담당자 교체와 구별해 권한 하나를 뺀 결과와 담당 업무를 비교하며 E는 재시험까지 보류한다.
- V03 security/identity/02-needed-rights.md P. 한영 `security/identity/index.md`의 `#decision-15`와 `site-editorial-103.md`의 최소 권한·위임·반출 비교는 있다. 필수 업무 목록과 제거 시험표를 다음 판단과 종료 과제까지 연결해 검토한 기록은 부족하다.
- V04 security/identity/02-needed-rights.md E. `security-09-20.md` 15와 `sources-103.md` 191행은 AC-6과 AC-6.7을 나눴다. 미사용 분기 결산 A와 매일 쓰는 이전 부서 보고서 B가 반대로 갈리는 조건은 실습 정책이다. 실제 권한 제거 효과를 측정하지 않았다.
- V05 security/identity/02-needed-rights.md P. `security-09-20.md` 15의 일곱 행과 `labs/security/decisions/15-needed-rights/` 두 회차는 판정식을 비교했다. 제거 후 업무 성공·실패 자체가 입력이다. 권한만 복원한 새 업무 실행과 독립 기대 기준은 확인되지 않는다.
- V06 security/identity/02-needed-rights.md P. `takeaways-01-36.md` 29행과 `security-09-20.md` 15는 비상 훈련 D와 의존 서비스 장애 가능성을 구분했다. 잘못 회수한 뒤 결산이 실제로 중단됐는지, 대체 경로로 복구됐는지 확인할 기록은 없다.
- V07 security/identity/02-needed-rights.md P. `labs/security/decisions/15-needed-rights/plan.json`은 합성 업무와 판정의 근거다. `asset-sources.md`의 저자 확인과 별도로 훈련 결과 입력과 파생 CSV의 출처·공개 이력을 항목별로 확인한 기록은 없다.
- V08 security/identity/02-needed-rights.md E. `readability-09-20.md` 21행과 `security-editorial-01-36.md` 33행에서 한영 첫 사례를 분기 결산 A로 두고 사용 빈도와 권한 제거 결과를 구분했다. `site-editorial-103.md` 197행은 현재 업무 확인을 행동으로 제시한다.
- V09 security/identity/02-needed-rights.md P. 전이 응답 199~200행에서 분기 결산 필수 권한 유지의 기대값은 Y, 단답은 Y/U, 설명 후 선택은 Y/Y다. `labs/editorial-103/reader/challenge.jsonl` 27~28행과 문항이 달라 영어 U를 상쇄하지 않는다.
- V10 security/identity/02-needed-rights.md E. `review-103.md` 160행과 `security-09-20.md` 15는 결산 중단 위험과 의존 서비스 장애를 따로 검토했다. `security-editorial-01-36.md` 33행에서 D·F의 비상 훈련 여부를 대조했고 C의 권한 하나를 뺀 결과로 여러 역할의 동시 회수를 권하지 않았다.
- V11 security/identity/02-needed-rights.md E. `security-editorial-01-36.md` 33행, `readability-09-20.md` 21행과 `review-103.md` 로컬 검사에서 한영 A의 회수 검토와 유지, D·F의 조건 차이, 실습 표와 도식 및 언어 전환을 대조했다. 외부 독자 평가는 별도다.

### security/identity/03-combined-roles.md

- V01 security/identity/03-combined-roles.md P. `planning/SECURITY.md` 23과 `planning/collections/10-security-identity.md` 10-3이 대응한다. 당시 두 언어 색인·원고와 진행 중인 PR, 출처·권리 규정의 차이를 함께 검토한 이력은 없다.
- V02 security/identity/03-combined-roles.md E. `security-21-30.md` 23과 `reader-decisions-103.md` 46행에서 결재 담당자는 실제 사용자와 대결 기간을 확인한다. 15편의 개별 권한 제거와 달리 두 계정의 동일인·대상·기간을 맞춘다. 실제 행사 여부는 결재 이력이 필요하다.
- V03 security/identity/03-combined-roles.md P. 한영 `security/identity/index.md`는 개인별 조합 판단을 `#decision-23`으로 연결한다. 사용자·위임 이력 대조표가 다음 글과 종료 과제에 어떻게 쓰이는지 확인한 기록은 부족하다.
- V04 security/identity/03-combined-roles.md E. `security-21-30.md` 23과 `sources-103.md` 199행에서 AC-5와 AC-6을 대조했다. 같은 구매 건에 두 권한을 동시에 행사할 수 있을 때만 충돌로 잡는 범위는 실습 선택이며 직무 조합 자체를 금지하면 D의 결론이 바뀐다.
- V05 security/identity/03-combined-roles.md P. `labs/security/decisions/23-combined-roles/`와 `security-21-30.md` 23에는 7건의 사전 판정과 두 CSV가 있다. 동일 작성자의 고정 입력을 넘어 위임 만료·복구와 독립 검증 및 철회 기준을 기록한 근거는 없다.
- V06 security/identity/03-combined-roles.md P. `takeaways-01-36.md` 37행과 `readability-21-30.md` 23편은 충돌 가능성과 실제 자기 결재를 구분했다. 위임·재위임 이후 잘못 승인돼 실행된 거래와 같은 합계 속 다른 내역의 대조는 입증되지 않는다.
- V07 security/identity/03-combined-roles.md P. `labs/security/decisions/23-combined-roles/plan.json`은 가상 기안·대결 관계를 제시한다. `asset-sources.md`는 개인별 연결값·판정 산출물 및 이력의 독립 출처와 공개 권한을 따로 다루지 않는다.
- V08 security/identity/03-combined-roles.md E. `security-editorial-01-36.md` 41행과 `readability-21-30.md` 17행은 대결 계정 B에서 겸직 가능성과 실제 자기 결재를 나눴다. `site-editorial-103.md` 198행의 한영 판단은 계정 수를 실제 사람 수로 단정하지 않는다.
- V09 security/identity/03-combined-roles.md P. 전이 응답 201~202행은 두 계정으로 두 사람의 승인을 확정할지 묻는다. 기대값 N에 단답 Y/N, 설명 후 N/N이다. `labs/editorial-103/reader/after.jsonl` 201~202행의 서술형과 단답 결과를 구별한다.
- V10 security/identity/03-combined-roles.md E. `review-103.md` 168행과 `security-21-30.md` 23은 독립 승인자 확보와 다른 사업장까지 충돌로 표시하는 문제를 함께 검토했다. `security-editorial-01-36.md` 41행의 B·D는 대상, B·E는 기간만 다르다. 역할 자체를 금지하면 사업장 예외를 적용할 수 없다.
- V11 security/identity/03-combined-roles.md E. `readability-21-30.md` 17행과 23편 재검토, `security-editorial-01-36.md` 41행, `review-103.md` 로컬 검사에서 한영 대결 계정 B와 D·E의 범위, F의 보류, 도식·표·언어 전환을 확인했다. 실제 결재가 있었다고 해석하지 않았다.

### security/identity/04-service-owner.md

- V01 security/identity/04-service-owner.md P. `planning/collections/10-security-identity.md` 10-4와 `planning/SECURITY.md` 24는 같은 인계 글을 지정한다. 당시 주 브랜치와 진행 PR, 문체·출처·권리 변경에 대한 착수 기록은 부족하다.
- V02 security/identity/04-service-owner.md E. `security-21-30.md` 24와 `reader-decisions-103.md` 47행은 새 책임자가 인수를 승인할 시점과 이전 인증 정보 거부를 묻는다. `site-editorial-103.md`는 접근 제어 04의 실제 키 교체와 담당자 인계를 구분했다. 단순 사용 이력으로 갱신하지 않는다.
- V03 security/identity/04-service-owner.md P. 한영 `security/identity/index.md`는 인수 판단을 `#decision-24`로 연결한다. 이전 증명 거부 시각과 새 증명 작업 기록을 다음 글과 시리즈 최종 과제에 넘기는 경로 검토는 확인되지 않는다.
- V04 security/identity/04-service-owner.md E. `security-21-30.md` 24와 `sources-103.md` 200행은 AC-2·IA-5·PS-5를 계정 관리·인증 정보 관리·인사 이동으로 구별했다. 두 증명의 동시 사용을 허용하는 전환 기간에는 교체 완료 시점의 판정을 앞당기지 않는다.
- V05 security/identity/04-service-owner.md P. `labs/security/decisions/24-service-owner/`의 일곱 사례에는 교체 실패 E와 확인 불가 F, 복구 G가 있다. `security-21-30.md`의 두 회차는 정해진 시험 결과를 입력으로 삼아 실제 교체·복구 반복을 입증하지 못한다.
- V06 security/identity/04-service-owner.md P. `readability-21-30.md` 24편에서 새 인증 정보의 성공과 이전 정보의 거부를 나눴다. 예약 작업·재시도에서 어느 증명을 실제 사용했는지, 인수 이후 남은 권한과 실패 복구까지 확인한 원장은 없다.
- V07 security/identity/04-service-owner.md P. `labs/security/decisions/24-service-owner/plan.json`에 합성 인수·교체 입력이 있다. `asset-sources.md`는 기존 저작물에 관한 확인이며 파생된 교체 판정과 이력별 공개 범위의 별도 검토는 확인되지 않는다.
- V08 security/identity/04-service-owner.md E. `readability-21-30.md` 18행과 `security-editorial-01-36.md` 42행은 담당자 이동 A의 최근 사용과 실제 인수를 구분했다. `site-editorial-103.md` 199행은 두 언어 모두 새 담당자가 이전 인증 정보의 거부를 확인하도록 썼다.
- V09 security/identity/04-service-owner.md P. 전이 응답 203~204행에서 이전 인증 정보 거부 확인의 기대값은 Y다. 단답 N/N과 설명 후 Y/Y가 양쪽에서 갈렸다. `labs/editorial-103/reader/after.jsonl`의 서술형 답변과 합산하지 않는다.
- V10 security/identity/04-service-owner.md E. `review-103.md` 169행과 `security-21-30.md` 24는 인계 중 업무 중단 비용과 이전 증명으로 성공한 재시도를 구분한다. `security-editorial-01-36.md` 42행의 C·G는 이전 증명 거부만 달랐다. 병행 사용 예외가 끝나면 다시 확인한다.
- V11 security/identity/04-service-owner.md E. `readability-21-30.md` 18행과 24편 재검토, `security-editorial-01-36.md` 42행, `review-103.md` 로컬 검사에서 한영 A의 시정 필요, F의 미확인과 G의 복구, 실습과 도식·언어 전환을 대조했다. 운영 계정 전환까지 확인한 결과는 아니다.

### security/identity/05-temporary-admin.md

- V01 security/identity/05-temporary-admin.md P. `planning/SECURITY.md` 25와 `planning/collections/10-security-identity.md` 10-5는 만료·연장 문제를 지정한다. 착수 당시 병행 PR과 주 브랜치 및 한영 편집 기준을 대조한 기록이 부족하다.
- V02 security/identity/05-temporary-admin.md E. `security-21-30.md` 25와 `reader-decisions-103.md` 48행은 복구 담당자의 새 변경과 재시도 시점을 묻는다. 04의 자격 종료, 32의 정책 예외와 구분해 진행 중인 복구와 새 명령의 판단을 나눴다.
- V03 security/identity/05-temporary-admin.md P. 한영 `security/identity/index.md`의 `#decision-25`는 기존 세션과 만료 예외를 안내한다. 마지막 글의 서버별 승인 내역과 진행 중인 복구 인계가 시리즈의 종료 과제를 충족하는지 검토한 기록은 부족하다.
- V04 security/identity/05-temporary-admin.md E. `security-21-30.md` 25와 `sources-103.md` 201행은 AC-2.2·AC-2.7·AC-12를 대조했다. 22:00부터의 거절, 22:10까지의 연장 및 비상 결재는 실습에서 정한 조건이다. 표준이 특정 시간을 정했다고 해석하지 않는다.
- V05 security/identity/05-temporary-admin.md P. `security-editorial-01-36.md` 43행과 `labs/security/decisions/25-temporary-admin/`에는 8건과 만료 경계가 있다. D·E는 서버와 기존 세션이 함께 바뀌고 시간과 잔여 기한도 연동된다. 변수별 독립 효과와 실제 중단·복구 반복은 미확인이다.
- V06 security/identity/05-temporary-admin.md P. `takeaways-01-36.md` 39행과 `security-21-30.md` 25는 새 명령 B·재시도 C·연장 D를 구분했다. 잘못 허용한 저장의 실제 반영, 진행 중인 복구의 안전한 중지와 남은 위험은 관측하지 않았다.
- V07 security/identity/05-temporary-admin.md P. `labs/security/decisions/25-temporary-admin/plan.json`은 시각·세션·비상 결재의 합성 조건이다. `asset-sources.md`의 저자 확인 외에 파생 시각·판정과 이력의 독립 출처 및 공개 권한을 따로 확인한 자료가 부족하다.
- V08 security/identity/05-temporary-admin.md E. `readability-21-30.md` 19행과 `security-editorial-01-36.md` 43행은 만료 시각의 저장 B를 예로 잡았다. `site-editorial-103.md` 200행은 두 언어 모두 21:59에 열린 세션과 22:00에 내린 명령을 구분하고 연장 예외를 밝혔다.
- V09 security/identity/05-temporary-admin.md P. 전이 응답 205~206행에서 연장 없이 정각에 새 변경을 시작할지 묻는 기대값은 N이다. 단답 Y/N, 설명 후 N/N이며 `labs/editorial-103/reader/challenge.jsonl` 29~30행은 다른 조건의 답변이다. 한국어 단답 오류를 유지한다.
- V10 security/identity/05-temporary-admin.md E. `review-103.md` 170행과 `security-21-30.md` 25는 복구 강제 중단에 따른 불완전한 데이터와 만료 뒤 새 명령을 따로 다룬다. 연장 기한만 보면 다른 서버 E와 비상 결재가 없는 F까지 허용한다. 진행 중인 작업은 안전한 중지 시점을 별도로 판단한다.
- V11 security/identity/05-temporary-admin.md E. `readability-21-30.md` 19행과 25편 재검토, `security-editorial-01-36.md` 43행, `review-103.md` 로컬 검사에서 한영 22:00 경계 B·연장 D·기록 누락 G의 거절·실행·보류와 표·도식·언어 전환을 확인했다.

### operations/06-expensive-queries.md

- V01 operations/06-expensive-queries.md P. `evidence-103/query-guard-review.md`는 `80d4ac5`와 한영 개정본을 기록했다. `4a79b7d`·`5cb1982`의 용어와 번역 기준 수정까지 포함한 착수 시점의 주 브랜치·병행 PR 및 출처·권리 규정 대조 기록이 부족하다.
- V02 operations/06-expensive-queries.md E. `reader-decisions-103.md` 145행과 `evidence-103/query-guard-review.md` C05·C08은 운영 05에서 느린 요청을 찾은 운영자가 깊은 페이지와 큰 집계 중 무엇을 제한할지 묻는다. 접미사 일치가 필요한 보고서는 정확한 이름으로 바꾸면 대상이 빠진다. 제한 후 속도 우위는 판단하지 않는다.
- V03 operations/06-expensive-queries.md P. `planning/collections/03-cluster-stability.md` 3-6과 한영 `operations/index.md`는 느린 요청 진단과 제한 선택을 연결한다. 보존할 결과 ID와 취소 확인 기록을 경로의 마지막 장애 대응 과제까지 넘기는 검토는 확인되지 않는다.
- V04 operations/06-expensive-queries.md E. `evidence-103/query-guard-review.md`와 `evidence-103/query-guard-sources.tsv`는 2026-12-20 기준 566의 Basic Query DSL·Wildcard, 495의 Serverless 제약, 190의 Query activity 9.4+ preview, 1075·1086의 실험 단계 API를 대조했다. 화면의 별도 구독과 최소 취소 권한은 확정하지 않았다.
- V05 operations/06-expensive-queries.md P. `labs/operations/query-guard/README.ko.md`와 `evidence-103/query-guard-review.md`에 두 새 Basic 노드의 회차별 요청 40건, 검색 4종과 설정 3종, 복원이 있다. 검산기와 별도로 실행 전 독립 기대값과 철회 조건을 고정했다는 기록은 부족하다.
- V06 operations/06-expensive-queries.md E. `evidence-103/query-guard-review.md` 원본 대조에서 같은 접미사의 두 ID를 유지할 때 정확한 이름은 1건, wildcard 필드의 패턴은 2건이다. PIT도 시각만 넘기면 HTTP 200에 빈 목록, 전체 정렬값을 넘기면 세 ID를 회수했다. 성능·힙 절감과 실제 작업 종료는 이 기록으로 입증하지 않는다.
- V07 operations/06-expensive-queries.md P. `evidence-103/query-guard-sources.tsv`의 1102·1105와 1107·1108·1110은 새 자료와 과거 기록을 분리한다. `asset-sources.md`의 기존 원고·코드 확인을 개별 Hosted 파생값과 이력 전체의 공개 권한으로 확대할 근거가 부족하다.
- V08 operations/06-expensive-queries.md P. `evidence-103/query-guard-review.md`에 두 언어 첫 문단의 `api-1`과 측정하지 않은 성능 문장 재검토가 있다. 이후 `4a79b7d`에서 제목과 query·shard·heap 등 표현을 바꿨고 `5cb1982`에서 번역 기준을 갱신했다. 변경 뒤 두 언어 문체·제목을 다시 검토한 기록은 부족하다.
- V09 operations/06-expensive-queries.md P. 전이 응답 101~102행의 기대값은 N, 단답은 Y/N, 설명 후 N/N이다. `evidence-103/query-guard-review.md`의 절 재시험은 한국어 3/4·영어 4/4로 한국어 속도 답변의 설명과 선택지가 달랐다. 별도 전이 질문의 U/U로 상쇄하지 않는다.
- V10 operations/06-expensive-queries.md E. `review-103.md` 281행과 `evidence-103/query-guard-review.md`의 반론은 정상 보고서 중단과 매핑별 거절을 구분했다. 과거 자료에서 두 검색이 각각 100건이던 조건을 바꿔 같은 접미사의 두 번째 이름을 넣자 정확한 이름으로 하나가 누락됐다. 필요한 이름이 하나라면 권고가 달라진다.
- V11 operations/06-expensive-queries.md P. `evidence-103/query-guard-review.md` C44·C47에 한영 27개 주소, PIT ID와 정렬값이 있다. `evidence-103/pr100-history-ab8479f.md`의 320·1280px 검사는 이후 변경된 제목·표 문구와 번역 기준의 최종 화면 확인을 대신할 수 없다.

## 내부 정보 유출 6편의 기존 검토 기록

기준은 5cb1982다. 검토 문서는 planning/reviews/에서 확인했다. project-v1.md, paths.tsv, controls.tsv는 그 아래 evidence-103/에 있다. labs/security/decisions/README.md에는 기준 규칙과 반례 하나로 동등성을 기각하는 절차가 적혀 있다. 전이 문항은 labs/editorial-103/reader/transfer/의 scenarios.tsv, responses.jsonl, explain.jsonl에서 한국어·영어 순으로 대조했다. 기존 화면 검사 범위는 security-editorial-01-36.md의 실행 기록과 labs/security/decisions/browser.cjs의 사례 선택, 기준 변경, 결과·판정·초기화, 실습 위치를 유지한 언어 전환 검사에서 확인했다. 실제 독자 시험, 이번 회차의 새 실행, 편집 승인 및 배포는 포함하지 않는다.

### security/data-loss/01-read-vs-send.md

- V01 security/data-loss/01-read-vs-send.md P. site-editorial-103.md의 main 8261b4a와 project-v1.md의 지침 대조는 남아 있다. 착수 당시 열린 PR과 이 한영 원고의 경로를 비교한 기록은 확인하지 못했다.
- V02 security/data-loss/01-read-vs-send.md E. security-03-08.md 05편의 두 질문과 reader-decisions-103.md를 대조했다. 정산 담당자가 조회만 할지, 사내 파일을 만들지, 감사인에게 보낼지에 따라 필요한 승인이 다르다.
- V03 security/data-loss/01-read-vs-send.md E. 한영 security/data-loss/index.md의 #decision-05과 paths.tsv의 기준·반례·미확인 경로를 확인했다. 화면 조회에서 임시 저장 경로와 수신처별 승인서 확인으로 이어진다.
- V04 security/data-loss/01-read-vs-send.md E. sources-103.md 05편과 controls.tsv의 NIST SP 800-53 Rev. 5 카탈로그 5.2.0에서 AC-3·AC-4·AC-21의 범위를 대조한 기록이다. 전송 직전 버전 재대조는 예시 정책이다. 운영 효과는 판정에서 뺐다.
- V05 security/data-loss/01-read-vs-send.md P. labs/security/decisions/05-read-vs-send/plan.json과 run1·run2의 observations.csv가 079f5c38에 함께 들어갔다. 회차당 8개 사례와 3개 규칙의 출력은 일치하나 사전 고정 시점은 파일 이력만으로 분리되지 않는다. 모든 사례가 조회 가능해 조회권 자체의 효과는 확인하지 않았다.
- V06 security/data-loss/01-read-vs-send.md P. paths.tsv 05편과 labs/security/decisions/05-read-vs-send/run1/observations.csv의 한계다. B·C의 작업 종류와 D·H의 임시 저장을 분리했다. F는 승인 기록이 없어 보류, 복구 상태 G는 허용이다. 실제 발송 결과는 측정하지 않았다.
- V07 security/data-loss/01-read-vs-send.md E. 079f5c38의 labs/security/decisions/05-read-vs-send/plan.json과 두 회차 CSV를 공통 실습 설명에 기록된 합성 입력과 대조했다. 도식은 paths.tsv에 한영 해시가 있는 본문 도식이며 외부 이미지가 없다. asset-sources.md의 저자 게시 확인 범위다.
- V08 security/data-loss/01-read-vs-send.md E. security-editorial-01-36.md 05편과 readability-03-08.md의 한영 편집 기록을 따랐다. 작업 번호를 사내 저장과 외부 전달로 풀고 조회와 임시 사본 권한을 분리했다.
- V09 security/data-loss/01-read-vs-send.md P. 전이 문항은 감사인에게 보내기 전 수신처와 버전을 대조할지 물었다. 기대값은 Y이며 모델 단답은 Y·N, 설명형은 Y·Y였다. 한영 단답이 갈려 보류한다. 실제 독자 시험은 없다.
- V10 security/data-loss/01-read-vs-send.md E. review-103.md와 security-editorial-01-36.md 05편의 책임자·실무자 관점 반론이다. 내부 저장을 허용해도 외부 전달 승인은 따로 필요하다. D는 직접 전송을 허용하지만 임시 사본을 남기는 H는 저장 승인이 없어 거절한다.
- V11 security/data-loss/01-read-vs-send.md E. security-03-08.md의 한영 320·390·768·1280px 실습과 언어 전환, security-editorial-01-36.md의 도식·요점 및 기존 링크 검사 범위다. F의 수신처 미확인을 거절 확정과 구별했다. 현행 배포 승인은 별개다.

### security/data-loss/02-small-exports.md

- V01 security/data-loss/02-small-exports.md P. site-editorial-103.md의 main 8261b4a와 project-v1.md의 지침 대조는 남아 있다. 착수 당시 열린 PR과 이 한영 원고의 경로를 비교한 기록은 확인하지 못했다.
- V02 security/data-loss/02-small-exports.md E. security-09-20.md 11편의 두 질문과 reader-decisions-103.md를 대조했다. 분석가는 조회 허용과 별개로 어느 수신처의 전송을 먼저 조사할지, 같은 자료를 몇 번 셀지 정한다.
- V03 security/data-loss/02-small-exports.md E. 한영 security/data-loss/index.md의 #decision-11과 paths.tsv의 기준·반례·미확인 경로를 확인했다. 발신자·수신처·하루 단위의 자료 ID 목록에서 승인 범위와 고유 건수를 대조한다.
- V04 security/data-loss/02-small-exports.md E. sources-103.md 11편과 controls.tsv의 NIST SP 800-53 Rev. 5 카탈로그 5.2.0에서 SI-4·AU-6.3의 범위를 대조한 기록이다. 하루와 고유 자료 100건은 실습 기준이다. 운영 효과는 판정에서 뺐다.
- V05 security/data-loss/02-small-exports.md P. labs/security/decisions/11-small-exports/plan.json과 run1·run2의 observations.csv가 e88c1b3e에 함께 들어갔다. 회차당 7개 사례와 3개 규칙의 출력은 일치하나 사전 고정 시점은 파일 이력만으로 분리되지 않는다. 중복을 제거한 값은 주어진 입력이다. 자정 양쪽의 전송을 잇는 비교는 없다.
- V06 security/data-loss/02-small-exports.md P. paths.tsv 11편과 labs/security/decisions/11-small-exports/run1/observations.csv의 한계다. B와 C는 합계 120건이지만 고유 120건과 30건으로 갈린다. E의 번호 누락은 보류, 복구 후 F는 80건으로 일반 검토다. 실제 수신처의 잔존 사본은 미확인이다.
- V07 security/data-loss/02-small-exports.md E. e88c1b3e의 labs/security/decisions/11-small-exports/plan.json과 두 회차 CSV를 공통 실습 설명에 기록된 합성 입력과 대조했다. 도식은 paths.tsv에 한영 해시가 있는 본문 도식이며 외부 이미지가 없다. asset-sources.md의 저자 게시 확인 범위다.
- V08 security/data-loss/02-small-exports.md E. security-editorial-01-36.md 11편과 readability-09-20.md의 한영 편집 기록을 따랐다. 반복한 전송량과 서로 다른 자료 수를 분리하고 승인된 A의 500건을 일반 검토로 설명했다.
- V09 security/data-loss/02-small-exports.md E. 전이 문항은 같은 30건을 네 번 보내면 고유 자료가 120건인지 물었다. 기대값은 N이며 모델 단답과 설명형 모두 N·N이었다. security-editorial-01-36.md의 요점 이동과 security-09-20.md의 조건 변경·결과·초기화 기록 범위다. 실제 독자 시험은 없다.
- V10 security/data-loss/02-small-exports.md E. review-103.md와 security-editorial-01-36.md 11편의 책임자·실무자 관점 반론이다. 건수만 보면 승인된 A도 우선 조사한다. B·C가 모두 120건일 때도 재전송 여부에 따라 판단이 바뀐다.
- V11 security/data-loss/02-small-exports.md E. security-09-20.md의 한영 320·390·768·1280px 실습과 언어 전환, security-editorial-01-36.md의 도식·요점 및 기존 링크 검사 범위다. E의 자료 번호 누락을 0건으로 처리하지 않았다. 현행 배포 승인은 별개다.

### security/data-loss/03-changed-file.md

- V01 security/data-loss/03-changed-file.md P. site-editorial-103.md의 main 8261b4a와 project-v1.md의 지침 대조는 남아 있다. 착수 당시 열린 PR과 이 한영 원고의 경로를 비교한 기록은 확인하지 못했다.
- V02 security/data-loss/03-changed-file.md E. security-09-20.md 14편의 두 질문과 reader-decisions-103.md를 대조했다. 전송 담당자는 파일 이름이 같아도 내용과 수신처가 유지됐는지, 기존 승인으로 재시도해도 되는지 결정한다.
- V03 security/data-loss/03-changed-file.md E. 한영 security/data-loss/index.md의 #decision-14과 paths.tsv의 기준·반례·미확인 경로를 확인했다. 승인본과 대기열에 남은 사본을 비교해 재승인 여부를 정하고 실제 수신본 대조로 이어진다.
- V04 security/data-loss/03-changed-file.md E. sources-103.md 14편과 controls.tsv의 NIST SP 800-53 Rev. 5 카탈로그 5.2.0에서 AC-4·SI-10의 범위를 대조한 기록이다. 파일명 고정은 개별 승인서의 범위에 따른다. 운영 효과는 판정에서 뺐다.
- V05 security/data-loss/03-changed-file.md P. labs/security/decisions/14-changed-file/plan.json과 run1·run2의 observations.csv가 e88c1b3e에 함께 들어갔다. 회차당 7개 사례와 3개 규칙의 출력은 일치하나 사전 고정 시점은 파일 이력만으로 분리되지 않는다. 기한 경계와 누락 입력은 있으나 검증 뒤 변경된 사본의 전송·복구 실행 근거는 없다.
- V06 security/data-loss/03-changed-file.md P. paths.tsv 14편과 labs/security/decisions/14-changed-file/run1/observations.csv의 한계다. B는 변경 확인으로 재승인, F는 비교 근거 복구가 먼저다. E의 기한 만료 재시도와 실제 수신본의 일치는 별도 문제다.
- V07 security/data-loss/03-changed-file.md E. e88c1b3e의 labs/security/decisions/14-changed-file/plan.json과 두 회차 CSV를 공통 실습 설명에 기록된 합성 입력과 대조했다. 도식은 paths.tsv에 한영 해시가 있는 본문 도식이며 외부 이미지가 없다. asset-sources.md의 저자 게시 확인 범위다.
- V08 security/data-loss/03-changed-file.md E. security-editorial-01-36.md 14편과 readability-09-20.md의 한영 편집 기록을 따랐다. 같은 이름의 수정본 B와 이름만 바뀐 C를 구별했다. 승인 만료와 비교값 누락의 조치도 다르다.
- V09 security/data-loss/03-changed-file.md P. 전이 문항은 내용이 달라진 파일을 종전 승인으로 보낼지 물었다. 기대값은 N이며 모델 단답은 Y·N, 설명형은 N·N이었다. 한영 단답이 갈려 보류한다. 실제 독자 시험은 없다.
- V10 security/data-loss/03-changed-file.md E. review-103.md와 security-editorial-01-36.md 14편의 책임자·실무자 관점 반론이다. A에서 내용·수신처·기한만 바꾼 B·D·E를 각각 대조했다. 파일명도 고정하는 계약이면 C의 결론이 달라진다.
- V11 security/data-loss/03-changed-file.md E. security-09-20.md의 한영 320·390·768·1280px 실습과 언어 전환, security-editorial-01-36.md의 도식·요점 및 기존 링크 검사 범위다. 이름만 달라진 C와 발송 시점에 만료된 E의 판단을 나눴다. 현행 배포 승인은 별개다.

### security/data-loss/04-receipt-evidence.md

- V01 security/data-loss/04-receipt-evidence.md P. site-editorial-103.md의 main 8261b4a와 project-v1.md의 지침 대조는 남아 있다. 착수 당시 열린 PR과 이 한영 원고의 경로를 비교한 기록은 확인하지 못했다.
- V02 security/data-loss/04-receipt-evidence.md E. security-21-30.md 26편의 두 질문과 reader-decisions-103.md를 대조했다. 조사자는 중계 접수로 외부 저장까지 보고할 수 있는지, 열람과 재공유에도 같은 증거가 통하는지 판단한다.
- V03 security/data-loss/04-receipt-evidence.md E. 한영 security/data-loss/index.md의 #decision-26과 paths.tsv의 기준·반례·미확인 경로를 확인했다. 전송 ID와 버전으로 수신 원장을 대조하고 열람과 재공유는 별도 기록으로 남긴다.
- V04 security/data-loss/04-receipt-evidence.md E. sources-103.md 26편과 controls.tsv의 NIST SP 800-53 Rev. 5 카탈로그 5.2.0에서 AU-3·IR-4·AC-21의 범위를 대조한 기록이다. 수신 원장은 해당 버전의 저장 판단에만 쓴다. 운영 효과는 판정에서 뺐다.
- V05 security/data-loss/04-receipt-evidence.md P. labs/security/decisions/26-receipt-evidence/plan.json과 run1·run2의 observations.csv가 6adb3510에 함께 들어갔다. 회차당 7개 사례와 3개 규칙의 출력은 일치하나 사전 고정 시점은 파일 이력만으로 분리되지 않는다. 추가 시험의 labs/security/rechecks/26/expected.json과 run1.json·run2.json도 c9890f37에 함께 남았다.
- V06 security/data-loss/04-receipt-evidence.md P. paths.tsv 26편과 labs/security/decisions/26-receipt-evidence/run1/observations.csv의 한계다. 기본 B는 중계 접수 뒤 저장 거절, G는 응답 유실 뒤 저장 확인이다. 추가 시험 C·D는 수신 기록이 있어도 같은 전송인지 미확인이다. 실제 외부 저장을 재현하지 않았다.
- V07 security/data-loss/04-receipt-evidence.md E. 6adb3510의 labs/security/decisions/26-receipt-evidence/plan.json과 두 회차 CSV를 공통 실습 설명에 기록된 합성 입력과 대조했다. 추가 실습은 c9890f37의 labs/security/rechecks/26/에 별도로 있다. 도식은 paths.tsv에 한영 해시가 있는 본문 도식이며 외부 이미지가 없다. asset-sources.md의 저자 게시 확인 범위다.
- V08 security/data-loss/04-receipt-evidence.md E. security-editorial-01-36.md 26편과 readability-21-30.md의 한영 편집 기록을 따랐다. 발송 성공과 수신처 저장, 열람을 나눴다. 승인된 A의 저장을 범위 밖 저장에서 제외했다.
- V09 security/data-loss/04-receipt-evidence.md P. 전이 문항은 전송과 버전이 맞는 수신 원장으로 외부 저장을 확인할 수 있는지 물었다. 기대값은 Y이며 모델 단답은 Y·N, 설명형은 Y·Y였다. 한영 단답이 갈려 보류한다. 실제 독자 시험은 없다.
- V10 security/data-loss/04-receipt-evidence.md E. review-103.md와 security-editorial-01-36.md 26편의 책임자·실무자 관점 반론이다. 기본 B·G는 송신 성공 표시에 의존한 보고의 반례다. countercheck-21-30.md 26편의 추가 C·D는 일치 조건이 빠지면 보류한다.
- V11 security/data-loss/04-receipt-evidence.md E. security-21-30.md의 한영 320·390·768·1280px 실습과 언어 전환, security-editorial-01-36.md의 도식·요점 및 기존 링크 검사 범위다. 기본 C·D·E의 저장 3건, 열람 근거 2건, 재공유 근거 1건을 추가 실습 7건과 분리했다. 현행 배포 승인은 별개다.

### security/data-loss/05-handover.md

- V01 security/data-loss/05-handover.md P. site-editorial-103.md의 main 8261b4a와 project-v1.md의 지침 대조는 남아 있다. 착수 당시 열린 PR과 이 한영 원고의 경로를 비교한 기록은 확인하지 못했다.
- V02 security/data-loss/05-handover.md E. security-21-30.md 27편의 두 질문과 reader-decisions-103.md를 대조했다. 조사자는 인수 자료와 수신처가 모두 허용됐는지, 퇴직 일정만으로 동일한 전송을 다르게 볼지 묻는다.
- V03 security/data-loss/05-handover.md E. 한영 security/data-loss/index.md의 #decision-27과 paths.tsv의 기준·반례·미확인 경로를 확인했다. 인수 목록과 실제 전송의 자료 번호·목적지를 대조하고 일치하지 않는 항목의 조사로 이어진다.
- V04 security/data-loss/05-handover.md E. sources-103.md 27편과 controls.tsv의 NIST SP 800-53 Rev. 5 카탈로그 5.2.0에서 AC-21·PS-4·IR-4의 범위를 대조한 기록이다. 자료와 수신처가 모두 승인돼야 정상 인계로 분류하는 것은 예시 정책이다. 운영 효과는 판정에서 뺐다.
- V05 security/data-loss/05-handover.md P. labs/security/decisions/27-handover/plan.json과 run1·run2의 observations.csv가 6adb3510에 함께 들어갔다. 회차당 7개 사례와 3개 규칙의 출력은 일치하나 사전 고정 시점은 파일 이력만으로 분리되지 않는다. F와 G는 인수 목록 누락과 복구를 가정한 입력이다. 실제 목록 복구 과정과 소요 시간은 측정하지 않았다.
- V06 security/data-loss/05-handover.md P. paths.tsv 27편과 labs/security/decisions/27-handover/run1/observations.csv의 한계다. B·C는 퇴직 예정 여부만 다르고 동일하게 조사한다. F의 인수 목록 누락은 보류, 복구 상태 G는 범위 안이다. 개인 주소로 전송된 자료의 후속 처리는 미확인이다.
- V07 security/data-loss/05-handover.md E. 6adb3510의 labs/security/decisions/27-handover/plan.json과 두 회차 CSV를 공통 실습 설명에 기록된 합성 입력과 대조했다. 도식은 paths.tsv에 한영 해시가 있는 본문 도식이며 외부 이미지가 없다. asset-sources.md의 저자 게시 확인 범위다.
- V08 security/data-loss/05-handover.md E. security-editorial-01-36.md 27편과 readability-21-30.md의 한영 편집 기록을 따랐다. 승인 인계 A와 개인 수신처의 전송을 구별하고 퇴직 여부에 따른 동기 추정을 제외했다.
- V09 security/data-loss/05-handover.md E. 전이 문항은 재직 중이면 동일한 전송의 조사 대상에서 뺄지 물었다. 기대값은 N이며 모델 단답과 설명형 모두 N·N이었다. security-editorial-01-36.md의 요점 이동과 security-21-30.md의 조건 변경·결과·초기화 기록 범위다. 실제 독자 시험은 없다.
- V10 security/data-loss/05-handover.md E. review-103.md와 security-editorial-01-36.md 27편의 책임자·실무자 관점 반론이다. 퇴직 예정자만 조사하면 재직자의 개인 주소 전송 B를 놓친다. 자료와 수신처가 확인된 A까지 일괄 중단할 근거도 없다.
- V11 security/data-loss/05-handover.md E. security-21-30.md의 한영 320·390·768·1280px 실습과 언어 전환, security-editorial-01-36.md의 도식·요점 및 기존 링크 검사 범위다. A의 승인된 인계와 F의 목록 미확인을 구분했다. 현행 배포 승인은 별개다.

### security/data-loss/06-existing-copies.md

- V01 security/data-loss/06-existing-copies.md P. site-editorial-103.md의 main 8261b4a와 project-v1.md의 지침 대조는 남아 있다. 착수 당시 열린 PR과 이 한영 원고의 경로를 비교한 기록은 확인하지 못했다.
- V02 security/data-loss/06-existing-copies.md E. security-31-36.md 33편의 두 질문과 reader-decisions-103.md를 대조했다. 대응 담당자는 링크를 닫아도 어떤 사본이 남는지, 후속 수신처를 모르면 어디까지 종결할지 정한다.
- V03 security/data-loss/06-existing-copies.md E. 한영 security/data-loss/index.md의 #decision-33과 paths.tsv의 기준·반례·미확인 경로를 확인했다. 다운로드 기록과 재공유 경로에서 사본별 처리 결과와 잔여 위험의 책임자를 남긴다.
- V04 security/data-loss/06-existing-copies.md E. sources-103.md 33편과 controls.tsv의 NIST SP 800-53 Rev. 5 카탈로그 5.2.0에서 AC-3.8·AC-21·IR-4의 범위를 대조한 기록이다. 링크 회수와 이미 받은 자료의 처리는 따로 판단한다. 운영 효과는 판정에서 뺐다.
- V05 security/data-loss/06-existing-copies.md P. labs/security/decisions/33-existing-copies/plan.json과 run1·run2의 observations.csv가 e307738b에 함께 들어갔다. 회차당 7개 사례와 3개 규칙의 출력은 일치하나 사전 고정 시점은 파일 이력만으로 분리되지 않는다. 종결 조건은 합성 상태로 비교했다. 추가 수신자 발견 뒤 재개와 재종결을 독립 반복한 기록은 없다.
- V06 security/data-loss/06-existing-copies.md P. paths.tsv 33편과 labs/security/decisions/33-existing-copies/run1/observations.csv의 한계다. 닫힌 링크 여섯 건 중 A·E만 범위 내 종결이다. B의 사본과 D·G의 기록 공백을 구분했으나 삭제 실행과 후속 경로는 검증하지 않았다.
- V07 security/data-loss/06-existing-copies.md E. e307738b의 labs/security/decisions/33-existing-copies/plan.json과 두 회차 CSV를 공통 실습 설명에 기록된 합성 입력과 대조했다. 도식은 paths.tsv에 한영 해시가 있는 본문 도식이며 외부 이미지가 없다. asset-sources.md의 저자 게시 확인 범위다.
- V08 security/data-loss/06-existing-copies.md E. security-editorial-01-36.md 33편과 readability-31-36.md의 한영 편집 기록을 따랐다. 사본 처리와 사건 종결 권한을 분리하고 자료가 없는 경우와 기록이 없는 경우의 차이를 밝혔다.
- V09 security/data-loss/06-existing-copies.md P. 전이 문항은 링크를 닫은 뒤에도 다운로드한 사본을 추적할지 물었다. 기대값은 Y이며 모델 단답은 Y·N, 설명형은 Y·Y였다. 한영 단답이 갈려 보류한다. 실제 독자 시험은 없다.
- V10 security/data-loss/06-existing-copies.md E. review-103.md와 security-editorial-01-36.md 33편의 책임자·실무자 관점 반론이다. 위험 수용이 사본 삭제의 증거가 될 수 없다. A·E에서도 추가 전달이 드러나면 다시 조사한다.
- V11 security/data-loss/06-existing-copies.md E. security-31-36.md의 한영 320·390·768·1280px 실습과 언어 전환, security-editorial-01-36.md의 도식·요점 및 기존 링크 검사 범위다. 종결 2건·계속 3건·미확인 2건의 분모와 추가 전달 조건을 구분했다. 현행 배포 승인은 별개다.

## 보안 탐지 설계 7편의 기존 근거

검토 기준은 `5cb1982`다. 문서명은 `planning/reviews/` 아래를 가리킨다. `paths.tsv`, `controls.tsv`, `detection-review.md`는 그 안의 `evidence-103/`에 있다. 발행 순번은 `planning/SECURITY.md`를 따른다. 실습 비교는 합성 사례의 판단에 한정한다. 편별 근거와 함께 다음 공통 기록을 사용했다.

- V03은 `planning/collections/08-security-detection.md`, 한영 `security-detection/index.md`와 원고의 관련 글을 대조했다. 승인 범위와 자료를 밝히는 첫 질문에서 정상과 위반을 다시 구별할 수 있는지 확인하는 마지막 과제까지 기존 경로를 사용한다.
- V04는 `sources-103.md` 보안 절과 `security-editorial-01-36.md`의 원문 검토가 근거다. 02~07의 통제명은 2026년 12월 19일 검토한 NIST SP 800-53 Rev. 5의 OSCAL 5.2.0과 `controls.tsv`에 연결된다. 이 여섯 편은 제품별 기능·구독이나 운영 효과를 주장하지 않는다.
- V07은 `asset-sources.md`의 저자 확인을 인정한다. 개별 자료의 제작·변환 이력 전체로 넓히지 않았다. V09는 `labs/editorial-103/reader/transfer/`의 `scenarios.tsv`, `responses.jsonl`, `explain.jsonl`에서 같은 원고를 찾아 한국어/영어 순으로 표기했다. Y는 예, N은 아니요다. 두 방식은 모델이 다르고 실제 독자는 참여하지 않았다.
- V11은 `security-editorial-01-36.md`의 실습 직행·요점·화면 검사와 `review-103.md`의 320px·1280px 언어 전환 및 표 확인, `paths.tsv`의 판정 경로를 근거로 삼았다. 기존 로컬 빌드의 검사 범위다. 이번에 새 실행, 실제 독자 시험, 편집 승인이나 공개를 기록하지 않는다.

### security-detection/01-what-to-detect.md

- V01 security-detection/01-what-to-detect.md P. project-v1.md의 공통 리비전 비교와 detection-review.md의 기존 검토는 있다. 착수 당시 동시 PR과 이 원고·색인의 변경 경로를 함께 비교한 기록은 부족하다.
- V02 security-detection/01-what-to-detect.md E. reader-decisions-103.md 24행과 detection-review.md. 관제팀은 열람 조건으로 줄어든 조사와 놓친 피해를 비교한다. 05의 경보 예외 검토에 앞서 전송 승인과 금지 경로를 가른다.
- V03 security-detection/01-what-to-detect.md E. 한영 색인 8-1과 related. 외부 전송을 승인·불일치·미확인으로 분류해 시나리오를 남긴다. 연결된 access/03에서 감사 기록, detection/01에서 경보 신뢰성을 확인한다.
- V04 security-detection/01-what-to-detect.md E. detection-sources.tsv와 detection-review.md의 원전 36건·저장소 자료 7건 대조에서 Yang 표 4의 원인 미상 비율과 실습 오탐을 구분했다. 예약 룰 9.6.0 Trial의 설정·구독 제한과 경보 억제 예시도 분리했다.
- V05 security-detection/01-what-to-detect.md P. detection-review.md에서 검색과 예약 룰 두 회차가 같은 20건을 쓴다. 기존 판정 재검산과 별개로 독립 업무 기대값과 사전 철회 조건의 기록이 부족하다.
- V06 security-detection/01-what-to-detect.md P. paths.tsv 탐지 01의 분기와 detection-review.md. detection-review.md에서 I5의 금지 경로는 분리했지만 E5와 E7은 송신 기록이 같다. 수신 계정의 실제 상태와 차단 뒤 재시도 결과를 검증하지 않았다.
- V07 security-detection/01-what-to-detect.md P. detection-review.md. 합성 20건과 경보 ID의 출처는 detection-review.md에 있다. 네 룰 자료의 가공·이력 전체와 공개 범위를 함께 점검한 기록은 부족하다.
- V08 security-detection/01-what-to-detect.md E. security-editorial-01-36.md 01과 site-editorial-103.md 206행. 추상적 정의 대신 두 반출 사례로 시작한다. 열람 15분과 룰의 검색 기간 15분, 실험 심각도와 운영 제안을 나눴다.
- V09 security-detection/01-what-to-detect.md P. scenarios.tsv 69행 ‘최근 열람을 요구하면 오탐이 줄었는가’의 모델 단답은 Y/N, 근거 설명 뒤 선택은 N/N이다. 단답 불일치와 실습 결과에서 요점으로 돌아가는 동선은 미결이다.
- V10 security-detection/01-what-to-detect.md E. review-103.md 146행과 detection-review.md. 조사량을 줄일 때 피해 10건 중 포착은 7건에서 3건으로 줄고 오탐은 1건 그대로다. 열람 기록을 필수로 묶는 결정을 재검토했다.
- V11 security-detection/01-what-to-detect.md P. paths.tsv 및 site-editorial-103.md 206행. 경보 9건 중 피해 8건과 전체 피해 10건 중 포착 8건을 구분했다. index 용어를 바꾼 뒤 두 실습 직행과 한영 화면을 함께 재확인한 기록이 부족하다.

### security-detection/02-path-length.md

- V01 security-detection/02-path-length.md P. project-v1.md의 공통 리비전 비교와 security-03-08.md 03의 기존 검토는 있다. 착수 당시 동시 PR과 이 원고·색인의 변경 경로를 함께 비교한 기록은 부족하다.
- V02 security-detection/02-path-length.md E. reader-decisions-103.md 26행과 security-03-08.md 03. 관제 분석가는 이미 읽은 자료와 추가 권한만 받은 상태를 구분한다. 01에서 정한 조사 기준을 경유지 수와 원장 조회에 적용하며 침해 확률은 추정하지 않는다.
- V03 security-detection/02-path-length.md E. 한영 색인 8-2과 related. 지원 계정의 작업 번호와 열람 필드를 남긴다. 01의 조사 기준에서 출발해 security/architecture/01에서 차단 위치를 정한다.
- V04 security-detection/02-path-length.md E. security-03-08.md 03 및 sources-103.md의 발행 순번 03. RA-3·AU-6은 위험과 감사 기록의 검토 근거다. 세 곳 이상 경유라는 비교값과 즉시 조사 3·별도 분류 4·미확인 1은 가상 정책이다.
- V05 security-detection/02-path-length.md P. security-03-08.md 03. 8건의 사전 판정과 두 CSV는 있다. E와 H는 별도 상황으로 입력해 조회 기록 누락·복구를 실제로 반복한 근거가 없다.
- V06 security-detection/02-path-length.md P. paths.tsv 발행 순번 03의 분기와 security-03-08.md 03. C와 D는 조회 결과만 다르다. 권한 회수 뒤 재요청 거부와 남은 사본까지 확인한 실행 자료는 없다.
- V07 security-detection/02-path-length.md P. security-03-08.md 03. 합성 경로 8건과 paths.tsv의 도식 해시는 있다. 가상 원장 입력과 도식 생성 이력을 공개 범위와 함께 검토한 기록이 부족하다.
- V08 security-detection/02-path-length.md E. security-editorial-01-36.md 03과 site-editorial-103.md 207행. 정기 보고와 급여 원장을 도입에서 대비한다. 조회를 조사하는 경우와 첫 조회를 예방하는 경우를 나눴다.
- V09 security-detection/02-path-length.md P. scenarios.tsv 70행 ‘승인된 정기 보고보다 범위 밖 원장 열람이 먼저인가’의 모델 단답은 N/N, 근거 설명 뒤 선택은 Y/Y이다. 단답 불일치와 실습 결과에서 요점으로 돌아가는 동선은 미결이다.
- V10 security-detection/02-path-length.md E. review-103.md 148행과 security-03-08.md 03. 예방이 목표라면 추가 권한 C가 더 급할 수 있다. 노출을 조사할 때는 네 곳을 거친 A보다 기존 권한으로 읽은 B를 우선하며 E의 기록은 보류한다.
- V11 security-detection/02-path-length.md P. paths.tsv 및 site-editorial-103.md 207행. 한영 요점에서 지원 계정의 실제 조회를 우선한다. 사본 관련 표현이 바뀐 뒤 이 글의 한영 실습과 화면 전환까지 다시 본 기록이 부족하다.

### security-detection/03-after-sign-in.md

- V01 security-detection/03-after-sign-in.md P. project-v1.md의 공통 리비전 비교와 security-09-20.md 09의 기존 검토는 있다. 착수 당시 동시 PR과 이 원고·색인의 변경 경로를 함께 비교한 기록은 부족하다.
- V02 security-detection/03-after-sign-in.md E. reader-decisions-103.md 32행과 security-09-20.md 09. 로그인 뒤 다른 지점의 조회를 조사하는 관제 담당자가 정상 출장자와 미승인 사용을 가른다. 04의 연결 조건을 적용해도 행위자 신원은 확정하지 않는다.
- V03 security-detection/03-after-sign-in.md E. 한영 색인 8-3과 related. 변경 승인, 세션과 조회 결과를 남긴다. 04의 연결 기준과 security/identity/01의 계정 차단 시점 판단을 구분한다.
- V04 security-detection/03-after-sign-in.md E. security-09-20.md 09 및 sources-103.md의 발행 순번 09. AC-2.12·AU-6.3의 비정상 사용 감시와 감사 기록 연계가 근거다. 기본 7건의 우선 1·일반 5·보류 1, 추가 8건의 시간 조건은 실습 설정이다.
- V05 security-detection/03-after-sign-in.md P. security-09-20.md 09. 기본 7건과 countercheck-09-20.md의 추가 8건은 분모가 다르다. 세션 변경·연결 실패를 입력으로 지정해 실제 손실과 복구 반복은 확인할 수 없다.
- V06 security-detection/03-after-sign-in.md P. paths.tsv 발행 순번 09의 분기와 security-09-20.md 09. 추가 B에서는 세션이 다르고 F는 연결할 수 없다. 무관한 조회에 대한 조치나 차단 후 진행 중 세션의 실제 종료 기록은 없다.
- V07 security-detection/03-after-sign-in.md P. security-09-20.md 09. 두 실습의 가상 세션과 추가 기대값은 분리했다. 파생 자료와 도식·메타데이터 이력까지 묶은 권리 확인은 남는다.
- V08 security-detection/03-after-sign-in.md E. security-editorial-01-36.md 09과 site-editorial-103.md 208행. 새 기기와 승인 밖 지점 조회를 나눴다. 2분 차이라도 세션이 다르면 분리하고 연결 실패와 별개인 위반은 조사한다.
- V09 security-detection/03-after-sign-in.md P. scenarios.tsv 71행 ‘익숙한 기기면 승인 밖 조회를 제외하는가’의 모델 단답은 Y/N, 근거 설명 뒤 선택은 N/N이다. 단답 불일치와 실습 결과에서 요점으로 돌아가는 동선은 미결이다.
- V10 security-detection/03-after-sign-in.md E. review-103.md 154행과 security-09-20.md 09. countercheck-09-20.md 09에서 정상 출장자 차단 비용과 다른 세션의 고위험 조회 누락을 검토했다. 추가 A·B는 세션만 다르며 D·E는 10분과 11분이라 다른 키와 경계 검토를 남겼다.
- V11 security-detection/03-after-sign-in.md E. paths.tsv 및 site-editorial-103.md 208행. 한영 모두 2분 차이만으로 세션을 묶지 않는다. 기본 A·F의 승인 차이와 추가 B의 세션 차이를 구분했다.

### security-detection/04-event-link.md

- V01 security-detection/04-event-link.md P. project-v1.md의 공통 리비전 비교와 security-03-08.md 08의 기존 검토는 있다. 착수 당시 동시 PR과 이 원고·색인의 변경 경로를 함께 비교한 기록은 부족하다.
- V02 security-detection/04-event-link.md E. reader-decisions-103.md 31행과 security-03-08.md 08. 관제 담당자는 기록 하나로 위반이 입증되는지, 서로 다른 작업을 묶었는지 묻는다. 01의 위반 기준을 정한 뒤 사건 중복과 순서 문제를 검토한다.
- V03 security-detection/04-event-link.md E. 한영 색인 8-4과 related. 권한 변경과 전송의 작업 번호·선후·간격을 남긴다. 관련 01의 직접 위반과 02의 원장 조회 조사를 구분한다.
- V04 security-detection/04-event-link.md E. security-03-08.md 08 및 sources-103.md의 발행 순번 08. AU-6·AU-8·SI-4는 기록 대조·시각·감시 근거다. 10분과 조사 5·제외 3·보류 1은 가상 정책이다.
- V05 security-detection/04-event-link.md P. security-03-08.md 08. 9건에 10분·11분 경계와 F·G를 넣었지만 I의 같은 분 내 순서는 가정이다. 실제 순번 유실과 복원 후 독립 반복은 확인되지 않는다.
- V06 security-detection/04-event-link.md P. paths.tsv 발행 순번 08의 분기와 security-03-08.md 08. 직접 위반 H와 연결 불가 F의 조치를 나눴다. 늦은 수집과 재시도가 실제 대기열에서 중복 조치를 만들었는지는 확인하지 않았다.
- V07 security-detection/04-event-link.md P. security-03-08.md 08. 기본 입력과 사례 표시 I의 선후 가정은 구분된다. 실습과 도식으로 가공한 전체 이력·권리 확인은 남는다.
- V08 security-detection/04-event-link.md E. security-editorial-01-36.md 08과 site-editorial-103.md 209행. 도입의 조회를 실제 입력인 권한 변경으로 고쳤다. 같은 작업이라도 전송 뒤에 생긴 변경과 선행 변경을 구별한다.
- V09 security-detection/04-event-link.md P. scenarios.tsv 72행 ‘시각이 가깝고 작업 번호가 다르면 같은 사건인가’의 모델 단답은 Y/N, 근거 설명 뒤 선택은 N/N이다. 단답 불일치와 실습 결과에서 요점으로 돌아가는 동선은 미결이다.
- V10 security-detection/04-event-link.md E. review-103.md 153행과 security-03-08.md 08. 중복 조사와 단독 위반 누락을 대조했다. 연결만 요구하면 A가 빠지고 H는 보류된다. 작업이 다른 D는 2분이어도 제외하고 I의 순번이 없으면 선후를 보류한다.
- V11 security-detection/04-event-link.md E. paths.tsv 및 site-editorial-103.md 209행. 한영에서 B의 10분 포함과 C의 11분 제외, F의 연결 보류 및 H의 직접 조사를 나눴다.

### security-detection/05-alert-exceptions.md

- V01 security-detection/05-alert-exceptions.md P. project-v1.md의 공통 리비전 비교와 security-09-20.md 10의 기존 검토는 있다. 착수 당시 동시 PR과 이 원고·색인의 변경 경로를 함께 비교한 기록은 부족하다.
- V02 security-detection/05-alert-exceptions.md E. reader-decisions-103.md 33행과 security-09-20.md 10. 야간 정산 당직자는 경보량과 함께 빠진 위반을 묻는다. 발행 순번 17의 탐지율 분모와 달리 여기서는 예외 조건에 따라 바뀌는 조사 대상을 정한다.
- V03 security-detection/05-alert-exceptions.md E. 한영 색인 8-5과 related. 작업 번호·수신처·승인과 적용 전후 누락 ID를 남긴다. 01의 조사 기준과 04의 사건 연결을 먼저 확인한다.
- V04 security-detection/05-alert-exceptions.md E. security-09-20.md 10 및 sources-103.md의 발행 순번 10. SI-4.5·AU-6의 경보와 감사 기록을 대조했다. 위반 5건과 비위반 5건의 기준값은 정답 전사로 분류했으며 별도 판정식으로 산출하지 않았다.
- V05 security-detection/05-alert-exceptions.md P. security-09-20.md 10. 10개 사례의 조사 분류는 원전의 정답을 옮긴 것이다. 두 CSV의 일치로 독립적인 업무 기준 재구성이나 예외 철회 시험을 확인할 수 없다.
- V06 security-detection/05-alert-exceptions.md P. paths.tsv 발행 순번 10의 분기와 security-09-20.md 10. B·D는 각각 수신처와 작업 승인 문제이고 I는 처음부터 무경보다. 실제 대응 시간과 억제한 경보 복구·재조사 결과는 없다.
- V07 security-detection/05-alert-exceptions.md P. security-09-20.md 10. 기준 라벨의 전사와 조건별 파생 수치는 구분했다. 원자료와 예외 규칙·표에 대한 이력과 공개 권한의 일괄 대조가 부족하다.
- V08 security-detection/05-alert-exceptions.md E. security-editorial-01-36.md 10과 site-editorial-103.md 210행. 도입에서 결과를 미리 밝히지 않고 경보 수와 탐지한 위반 수를 비교했다. 예외 적용이 위반 자체를 없앴다는 인상을 바로잡았다.
- V09 security-detection/05-alert-exceptions.md P. scenarios.tsv 73행 ‘작업 번호가 맞아도 수신처가 다르면 경보를 유지하는가’의 모델 단답은 N/N, 근거 설명 뒤 선택은 Y/Y이다. 단답 불일치와 실습 결과에서 요점으로 돌아가는 동선은 미결이다.
- V10 security-detection/05-alert-exceptions.md E. review-103.md 155행과 security-09-20.md 10. 야간 계정 전체를 빼면 경보 8→4건, 포착 위반 4→2건이다. 정밀도는 50% 그대로지만 재현율은 80%에서 40%가 된다. B와 D를 남기고 I의 기존 미탐을 구분했다.
- V11 security-detection/05-alert-exceptions.md E. paths.tsv 및 site-editorial-103.md 210행. 양쪽 모두 작업과 수신처가 함께 승인 범위에 들 때만 예외 처리한다. 위반 5건을 분모로 하고 I는 예외 전부터 놓친 건으로 구분한다.

### security-detection/06-technique-evidence.md

- V01 security-detection/06-technique-evidence.md P. project-v1.md의 공통 리비전 비교와 security-09-20.md 16의 기존 검토는 있다. 착수 당시 동시 PR과 이 원고·색인의 변경 경로를 함께 비교한 기록은 부족하다.
- V02 security-detection/06-technique-evidence.md E. reader-decisions-103.md 39행과 security-09-20.md 16. 관제 보고 담당자는 기법 연결과 수신 증거를 구분한다. 발행 순번 12의 로그 수집 확인을 넘어 행위별 시험 결과를 보고하며 기법 전체의 완전성은 평가하지 않는다.
- V03 security-detection/06-technique-evidence.md E. 한영 색인 8-6과 related. 시험 번호별 실행·룰 판정·수신 내역을 남긴다. 04의 사건 연결과 05의 경보 예외 중 어느 단계에서 빠졌는지 구분한다.
- V04 security-detection/06-technique-evidence.md E. security-09-20.md 16 및 sources-103.md의 발행 순번 16. CA-2·SI-4를 평가와 감시의 근거로, ATT&CK를 기법 식별에 쓴다. 대상 6개와 검증 2·실패 2·보류 2는 가상 정책의 결과다.
- V05 security-detection/06-technique-evidence.md P. security-09-20.md 16. 대상 6개에 실행 표시가 5개다. SQL 두 회차는 입력의 판정 비교만 반복해 실제 전달 장애와 재시도 접수증의 복구까지 검증하지 않았다.
- V06 security-detection/06-technique-evidence.md P. paths.tsv 발행 순번 16의 분기와 security-09-20.md 16. B는 룰 불일치, E는 전달 실패, D는 미실시, F는 접수증 미확인이다. 수신값은 입력이어서 잘못 판정한 작업이 그대로 실행됐는지는 알 수 없다.
- V07 security-detection/06-technique-evidence.md P. security-09-20.md 16. 기법 명칭과 합성 판정값은 별개다. 외부 기법 자료의 사용 범위와 도식·메타데이터 이력까지 이어지는 점검 기록은 부족하다.
- V08 security-detection/06-technique-evidence.md E. security-editorial-01-36.md 16과 site-editorial-103.md 211행. 영어의 여섯 행위 모두를 시험했다는 표현을 대상 6개·실행 표시 5개로 바로잡았다. 수신 확인 2개와 기법 연결 8개를 구분한다.
- V09 security-detection/06-technique-evidence.md P. scenarios.tsv 74행 ‘기법을 연결하면 통지 성공으로 세는가’의 모델 단답은 Y/N, 근거 설명 뒤 선택은 N/N이다. 단답 불일치와 실습 결과에서 요점으로 돌아가는 동선은 미결이다.
- V10 security-detection/06-technique-evidence.md E. review-103.md 161행과 security-09-20.md 16. 설계의 빈칸을 찾을 때는 연결이 없는 C, 수신 검증이 목적이면 미탐 B와 전달 실패 E부터 본다. 기법 연결 8건을 전달 실적으로 쓰지 않는다.
- V11 security-detection/06-technique-evidence.md E. paths.tsv 및 site-editorial-103.md 211행. 대상 6개·실행 표시 5개·수신 확인 2개로 쌍을 맞췄고 D와 F 모두 미확인이지만 미실시와 접수증 누락의 후속 조치는 다르다.

### security-detection/07-rule-lifetime.md

- V01 security-detection/07-rule-lifetime.md P. project-v1.md의 공통 리비전 비교와 security-31-36.md 31의 기존 검토는 있다. 착수 당시 동시 PR과 이 원고·색인의 변경 경로를 함께 비교한 기록은 부족하다.
- V02 security-detection/07-rule-lifetime.md E. reader-decisions-103.md 54행과 security-31-36.md 31. 관제 책임자는 조용한 기간에 룰을 폐기할지, 필드가 깨졌는지 묻는다. 05의 예외 범위 판단 이후 업무 변경과 이전 감시 공백을 검토한다.
- V03 security-detection/07-rule-lifetime.md E. 한영 색인 8-7과 related. 정상·위반 ID와 필드 변경 전후의 판정을 남긴다. 05의 예외 승인과 security/assurance/02의 로그 수신 검증으로 이어진다.
- V04 security-detection/07-rule-lifetime.md E. security-31-36.md 31 및 sources-103.md의 발행 순번 31. CA-7·SI-4·CM-3을 감시와 변경 관리의 근거로 쓴다. 기본 7건의 유지 2·재시험 4·보류 1과 추가 3건은 별도 실습이다.
- V05 security-detection/07-rule-lifetime.md P. security-31-36.md 31. countercheck-31-36.md에서 필드 변경과 복원을 두 번 비교했다. 예외 승인 누락과 실제 전달 경로 복구까지 같은 기준으로 반복한 자료는 없다.
- V06 security-detection/07-rule-lifetime.md P. paths.tsv 발행 순번 31의 분기와 security-31-36.md 31. 추가 B는 정상과 위반 모두 무경보이고 C에서 위반만 돌아온다. 필드 복원 뒤 실제 수신과 과거 감시 공백 중 놓친 건의 처리 결과는 없다.
- V07 security-detection/07-rule-lifetime.md P. security-31-36.md 31. 두 JSON의 변환과 정상·위반 결과를 구분했다. 변경한 실습 데이터·도식과 이력의 공개 범위를 일괄 대조한 기록은 부족하다.
- V08 security-detection/07-rule-lifetime.md E. security-editorial-01-36.md 31과 site-editorial-103.md 212행. 정상에도 경보가 났던 것처럼 읽히던 영어 표현을 바로잡았다. dest와 recipient를 바꾼 효과를 SQL 조건에 한정했다.
- V09 security-detection/07-rule-lifetime.md P. scenarios.tsv 75행 ‘알려진 위반이 무경보면 감시 공백을 확인하는가’의 모델 단답은 N/N, 근거 설명 뒤 선택은 Y/Y이다. 단답 불일치와 실습 결과에서 요점으로 돌아가는 동선은 미결이다.
- V10 security-detection/07-rule-lifetime.md E. review-103.md 176행과 security-31-36.md 31. countercheck-31-36.md 31에서 정상 무경보만으로 승인하면 B까지 통과하는 문제를 검토했다. 추출 키만 바꾼 3건에서 위반도 대조하면 111에서 101로 바뀐다. 업무가 폐지됐다면 대체 경로부터 확인한다.
- V11 security-detection/07-rule-lifetime.md P. paths.tsv 및 site-editorial-103.md 212행. 한영 근거에서는 정상 N의 무경보와 위반 V의 복구를 구분한다. 추가 실습의 필드 연결 표기 변경 뒤 화면과 언어 전환을 함께 재확인한 기록이 부족하다.
