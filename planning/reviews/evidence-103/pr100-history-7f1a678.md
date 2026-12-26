# PR 100 · 7f1a678 시점의 본문 이력

아래는 당시에 기록한 내용이다. 현재 판정은 [검토표](matrix.tsv)를 따른다.

## 최신 검토 · 7f1a678 · 병합 보류

2026년 12월 21일 · [54개 검토표](https://github.com/Munsik/engineering-notes/blob/7f1a678057224575c8d19ce1936b1246b50a519b/planning/reviews/evidence-103/matrix.tsv) · [공통 지침 보완](https://github.com/Munsik/engineering-notes/blob/7f1a678057224575c8d19ce1936b1246b50a519b/planning/reviews/evidence-103/project-v1.tsv) · [신규 실험 원본](https://github.com/Munsik/engineering-notes/tree/7f1a678057224575c8d19ce1936b1246b50a519b/labs/editorial-103/handoff)

- [알림 03](https://github.com/Munsik/engineering-notes/blob/7f1a678057224575c8d19ce1936b1246b50a519b/planning/reviews/evidence-103/batch-detection-review.md)은 점검 뒤 대상별 수신 여부를 확인하도록, [이상 탐지 04](https://github.com/Munsik/engineering-notes/blob/7f1a678057224575c8d19ce1936b1246b50a519b/planning/reviews/evidence-103/batch-ml-review.md)는 같은 시점의 점수와 반올림 전 임계값으로 판단하도록 한영 원고와 색인을 고쳤다. 두 편을 병렬로 검토한 구간은 10:38:14~10:43:16 KST다. 격리된 Elasticsearch 9.6.0 두 곳에서 같은 합성 입력으로 중복 수신과 점수 경계를 확인했다. 두 결과가 일치했다. 실제 통지나 모델 학습을 새로 실행하지 않았다.
- 103편 × 54개 중 E 3,954건, N 1,153건, P 455건이다. 알림 7건과 ML 4건에 근거를 추가했다. 41편에 미결이 남는다. 보안 36편 포함 62편은 기존 표에서 미결이 없다. 공통 지침은 7편에 부분 근거가 있고 96편은 미기록이다. 최종 승인 0편이다.
- 두 편의 한영 320px·1280px 8개 조합에서 표·링크·언어 전환을 확인했다. CI의 화면·탐색 검사는 103편 × 2개 언어 × 2개 너비로 통과했다. 모델 대리 단답 12개는 예상과 일치했고 실제 초독자는 미확인이다. 빌드·링크·SEO·번역과 [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/50710201547) 통과(생성부터 완료까지 236초, 실행 217초). `check_matrix.py --require-complete`는 미결로 종료 코드 1이다. Draft를 유지한다.

## 4279e59 당시 검토

2026년 12월 21일 · [검토표](https://github.com/Munsik/engineering-notes/blob/4279e5955c8f347ba66e97f0509dd4cb12e06c89/planning/reviews/evidence-103/matrix.tsv) · [판정과 보류 사유](https://github.com/Munsik/engineering-notes/blob/4279e5955c8f347ba66e97f0509dd4cb12e06c89/planning/reviews/evidence-103/decisions.tsv) · [공통 지침 11개 대조](https://github.com/Munsik/engineering-notes/blob/4279e5955c8f347ba66e97f0509dd4cb12e06c89/planning/reviews/evidence-103/project-v1.md) · [보완 기록](https://github.com/Munsik/engineering-notes/blob/4279e5955c8f347ba66e97f0509dd4cb12e06c89/planning/reviews/evidence-103/project-v1.tsv)

- [수집 05](https://github.com/Munsik/engineering-notes/blob/4279e5955c8f347ba66e97f0509dd4cb12e06c89/planning/reviews/evidence-103/batch-ingest-review.md)와 [검색 03](https://github.com/Munsik/engineering-notes/blob/4279e5955c8f347ba66e97f0509dd4cb12e06c89/planning/reviews/evidence-103/batch-search-review.md)을 분리해 편집하고 한영 원고·색인·근거를 함께 검증했다. 송신 성공 ID와 저장 건수, 검색 결과의 동등성과 처리 시간을 구분했다. 두 원본 검산기를 분리한 임시 경로에서 각각 두 번 실행해 기록과 바이트 단위로 일치했다. 새 제품 실행은 없다.
- 103편 × 54개 중 E 3,943건, N 1,153건, P 466건이다. 12건에 근거를 추가하고 수집 C12·26은 재심으로 돌렸다. 기존 표에서 보안 36편 포함 62편에 미결이 없고 41편에 미결이 남는다. 다른 18편은 색인 위치만 바뀌었다.
- [변경 관리 세 편](https://github.com/Munsik/engineering-notes/blob/4279e5955c8f347ba66e97f0509dd4cb12e06c89/planning/reviews/evidence-103/project-v1-sample.md)과 이번 두 편에 공통 지침의 일부 근거를 연결했다. 98편은 보완 기록이 없고 11개 범주를 모두 확인한 원고는 없다. 모델의 12개 단답은 예상과 일치했다. 한국어 설명의 바이트 토큰을 그대로 남겼고 실제 초독자 시험은 미확인이다.
- 320px와 1280px의 한영 8개 조합에서 표·핵심 판단 링크·언어 전환을 확인했다. 최신 [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/50706819311) 결과는 통과 (생성부터 완료까지 234초). 별도 `check_matrix.py --require-complete`는 미결로 종료 코드 1이다. Draft를 유지한다.

## 7e5f163 당시 검토

2026년 12월 21일 · [변경 관리 09 재심](https://github.com/Munsik/engineering-notes/blob/7e5f1635499ebe14d3c241d40497e5e8c2a252d2/planning/reviews/evidence-103/inventory-scope-review.md) · [원전과 실험 자료](https://github.com/Munsik/engineering-notes/blob/7e5f1635499ebe14d3c241d40497e5e8c2a252d2/planning/reviews/evidence-103/inventory-scope-sources.tsv) · [검토표](https://github.com/Munsik/engineering-notes/blob/7e5f1635499ebe14d3c241d40497e5e8c2a252d2/planning/reviews/evidence-103/matrix.tsv) · [결정 사유](https://github.com/Munsik/engineering-notes/blob/7e5f1635499ebe14d3c241d40497e5e8c2a252d2/planning/reviews/evidence-103/decisions.tsv) · [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/50702343468)

**변경 관리 09의 미결 9건을 해소해 41편 476건이 남았습니다.** 보안 36편과 운영 10편을 포함한 62편에 미결이 없습니다. 구독 조건을 명시하며 C07도 비해당에서 근거 확인으로 바꿨습니다. 전체 5,562건 중 근거 확인 3,933건, 비해당 1,153건입니다. `--require-complete`는 미결로 실패했습니다.

- 한국어 c16f78c, 영어 4d592ce. 과거 보고서와 별도로 [기존 셸에 합성 응답을 넣은 두 회차](https://github.com/Munsik/engineering-notes/tree/74836db21030ccda8065bc4d183815a6beee2f2c/labs/change/inventory-scope)에서 두 Agent의 버전을 서로 바꾸면 버전별 집계는 3/3으로 일치해도 ID와 버전이 함께 맞는 수는 1/3로 줄었습니다. 두 회차의 차이는 0대였습니다.
- 모델 대리 독해 12건의 답과 근거를 확인하고 기존 단답의 불일치도 기록했습니다. 실제 초독자 시험은 하지 않았습니다. 최신 GitHub 검사에서 빌드, 링크 251페이지, SEO 250페이지, 번역, 원본 검산과 한영 각 103편의 320·1280px 탐색이 통과했습니다. 편집 승인은 보류합니다.

## 7af77ed 당시 검토

2026년 12월 21일 · [변경 관리 07 재심](https://github.com/Munsik/engineering-notes/blob/7af77ed2ede40cbf9cdfa0f043086132dac0b735/planning/reviews/evidence-103/allocation-reset-review.md) · [원전과 실험 자료](https://github.com/Munsik/engineering-notes/blob/7af77ed2ede40cbf9cdfa0f043086132dac0b735/planning/reviews/evidence-103/allocation-reset-sources.tsv) · [검토표](https://github.com/Munsik/engineering-notes/blob/7af77ed2ede40cbf9cdfa0f043086132dac0b735/planning/reviews/evidence-103/matrix.tsv) · [결정 사유](https://github.com/Munsik/engineering-notes/blob/7af77ed2ede40cbf9cdfa0f043086132dac0b735/planning/reviews/evidence-103/decisions.tsv) · [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/50696674739)

**변경 관리 07의 미결 14건을 해소해 42편 485건이 남았습니다.** 보안 36편과 운영 10편을 포함한 61편에 미결이 없습니다. 전체 5,562건 중 근거 확인 3,923건, 비해당 1,154건입니다. `--require-complete`는 미결로 실패했습니다.

- 한국어 cdd0a8d, 영어 7b2a500. [자체 관리형 9.6.0 Basic 실험](https://github.com/Munsik/engineering-notes/tree/f917294a2260b665ca21bc7ca0129013ee0f20cf/labs/change/allocation-reset)에서 노드가 돌아오고 설정 해제가 성공해도 시작값 primaries 때문에 복제본이 미할당 상태였습니다. 원래 값 all을 복원하자 두 회차 모두 미할당 수가 1에서 0으로 줄었습니다. 단계별 문서 수와 미할당 수의 회차 간 차이는 0이었습니다. 과거 800건의 원본과 이번 합성 주문 1건을 구분했습니다.
- [모델 대리 시험](https://github.com/Munsik/engineering-notes/blob/7af77ed2ede40cbf9cdfa0f043086132dac0b735/planning/reviews/evidence-103/allocation-reset-reader-initial.jsonl)에서 두 언어 모두 복구 속도를 비교할 수 없다는 답을 놓쳤습니다. 문장을 고친 뒤 [같은 질문 8건](https://github.com/Munsik/engineering-notes/blob/7af77ed2ede40cbf9cdfa0f043086132dac0b735/planning/reviews/evidence-103/allocation-reset-reader.jsonl)의 답과 근거를 재검토했습니다. 실제 초독자는 참여하지 않았습니다.
- 원고의 GitHub 자료 9건을 원본과 대조했습니다. 최신 GitHub 검사에서 빌드, 링크 251페이지, SEO 250페이지, 번역, 원본 검산과 한영 각 103편의 320·1280px 탐색이 통과했습니다. 편집 승인은 보류합니다.

## a7b69f0 당시 검토

2026년 12월 21일 · [변경 관리 06 재심](https://github.com/Munsik/engineering-notes/blob/a7b69f0bfa47dbc9b7b56d2b09c7cc082e532247/planning/reviews/evidence-103/dashboard-time-review.md) · [원전과 실험 자료](https://github.com/Munsik/engineering-notes/blob/a7b69f0bfa47dbc9b7b56d2b09c7cc082e532247/planning/reviews/evidence-103/dashboard-time-sources.tsv) · [검토표](https://github.com/Munsik/engineering-notes/blob/a7b69f0bfa47dbc9b7b56d2b09c7cc082e532247/planning/reviews/evidence-103/matrix.tsv) · [결정 사유](https://github.com/Munsik/engineering-notes/blob/a7b69f0bfa47dbc9b7b56d2b09c7cc082e532247/planning/reviews/evidence-103/decisions.tsv) · [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/50690085918)

**변경 관리 06의 미결 11건을 해소해 43편 499건이 남았습니다.** 보안 36편과 운영 10편을 포함한 60편에 미결이 없습니다. 전체 5,562건 중 근거 확인 3,909건, 비해당 1,154건입니다. `--require-complete`는 미결로 실패했습니다.

- 한국어 5ff32e2, 영어 9c4046b. [9.6.0 Basic 격리 시험](https://github.com/Munsik/engineering-notes/tree/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboard-time) 두 회차에서 시간 범위를 지정하고 생략한 뒤 복원하면 timeRestore가 true → false → true로 바뀌었습니다. 별도 검색의 두 구간은 각각 1건과 0건으로 회차 간 편차가 없었습니다. 시간 생략 뒤 브라우저의 선택은 실측하지 않았습니다.
- [배포 예제](https://github.com/Munsik/engineering-notes/tree/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboards-as-code)는 GET 응답에 경고가 있으면 파일 교체를 막고, 쓰기 전에는 직전 운영본과, 쓰고 나서는 승인 후보와 비교합니다. 보관한 응답으로 실행한 셸 검사 18건이 예상과 일치했습니다. 예시 워크플로로 운영에 배포하지 않았습니다.
- [모델 대리 독해](https://github.com/Munsik/engineering-notes/blob/a7b69f0bfa47dbc9b7b56d2b09c7cc082e532247/planning/reviews/evidence-103/dashboard-time-reader.jsonl) 8건은 답과 근거를 검토했습니다. 실제 초독자는 참여하지 않았습니다. 한영 본문에서 연결한 GitHub 자료 20건을 원본과 대조했습니다. 빌드, 링크, SEO, 번역, 기존 원본 검산과 한영 103편씩 320·1280px 탐색을 포함한 최신 GitHub 검사가 통과했습니다. 편집 승인은 보류합니다.

## 9e85c1d 당시 검토

2026년 12월 21일 · [변경 관리 05 재심](https://github.com/Munsik/engineering-notes/blob/9e85c1d126475ffba0cc7c7e52c29c7b4d4eee7c/planning/reviews/evidence-103/import-identity-review.md) · [원전과 실험 자료](https://github.com/Munsik/engineering-notes/blob/9e85c1d126475ffba0cc7c7e52c29c7b4d4eee7c/planning/reviews/evidence-103/import-identity-sources.tsv) · [검토표](https://github.com/Munsik/engineering-notes/blob/9e85c1d126475ffba0cc7c7e52c29c7b4d4eee7c/planning/reviews/evidence-103/matrix.tsv) · [결정 사유](https://github.com/Munsik/engineering-notes/blob/9e85c1d126475ffba0cc7c7e52c29c7b4d4eee7c/planning/reviews/evidence-103/decisions.tsv) · [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/50684692631)

**변경 관리 05의 미결 11건을 해소해 44편 510건이 남았습니다.** 전체 5,562건 중 근거 확인 3,898건, 비해당 1,154건입니다. 보안 36편과 운영 10편을 포함해 59편에 미결이 없습니다. 완전성 검사 `--require-complete`는 실패했습니다.

- 한국어 629662b, 영어 465b0ed. [9.6.0 Basic 격리 실험](https://github.com/Munsik/engineering-notes/tree/63574a4edfe8f6c0699cd9761e4ad517510ca99c/labs/change/import-identity) 두 회차에서 같은 파일로 가져온 8건이 모두 성공했습니다. 덮어쓰기는 첫 대상 ID를 재사용했고 독립 복사는 두 번째에 2개가 남았습니다. 변경 없는 탐지 룰을 다시 가져와도 실행 키가 갱신되지 않는 조건과 구독별 웹훅 이용 범위를 정정했습니다. 외부 수신은 실측하지 않았습니다.
- [첫 독해](https://github.com/Munsik/engineering-notes/blob/9e85c1d126475ffba0cc7c7e52c29c7b4d4eee7c/planning/reviews/evidence-103/import-identity-first.jsonl)에서 모델이 영어 표의 개수를 ID로 읽어 양쪽에 단위를 붙였습니다. [재시험](https://github.com/Munsik/engineering-notes/blob/9e85c1d126475ffba0cc7c7e52c29c7b4d4eee7c/planning/reviews/evidence-103/import-identity-retest.jsonl) 8건에서 설명과 답이 기준에 맞았습니다. 실제 독자가 참여한 시험은 아닙니다.
- 로컬 빌드, 링크, SEO, 한영 번역, 원본 검산과 320·1280px 양 언어 화면 검사를 통과했습니다. 본문에서 연결한 GitHub 자료 13건을 해당 커밋과 대조했습니다. 최신 GitHub 검사에서도 한영 103편씩 320·1280px 탐색과 화면 검사가 모두 통과했습니다. 편집 승인은 보류합니다.

## bdd4b92 당시 검토

2026년 12월 21일 · [변경 관리 04 재심](https://github.com/Munsik/engineering-notes/blob/bdd4b92215f58f8fade34070e8e2e2beb9e0acb2/planning/reviews/evidence-103/write-generation-review.md) · [원전과 실험 자료](https://github.com/Munsik/engineering-notes/blob/bdd4b92215f58f8fade34070e8e2e2beb9e0acb2/planning/reviews/evidence-103/write-generation-sources.tsv) · [검토표](https://github.com/Munsik/engineering-notes/blob/bdd4b92215f58f8fade34070e8e2e2beb9e0acb2/planning/reviews/evidence-103/matrix.tsv) · [결정 사유](https://github.com/Munsik/engineering-notes/blob/bdd4b92215f58f8fade34070e8e2e2beb9e0acb2/planning/reviews/evidence-103/decisions.tsv) · [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/50677031682)

**변경 관리 04의 미결 11건을 해소해 45편 521건이 남았습니다.** 보안 36편과 운영 10편을 포함해 58편에 미결이 없습니다. 전체 5,562건 중 근거 확인 3,887건, 비해당 1,154건입니다. `--require-complete`는 미결로 실패했습니다.

- 한국어 6e0dce1, 영어 bf362ae. [9.6.0 Basic 격리 시험](https://github.com/Munsik/engineering-notes/tree/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation) 두 회차 모두 수집 시뮬레이션은 HTTP 200이었지만 롤오버 전에는 문서 오류가 있었습니다. 실제 쓰기는 400에서 201로 바뀌었습니다. 기존 Hosted 다중 필드 실험의 0/41 → 41/41은 별도로 검산했습니다.
- [본문 모델 독해](https://github.com/Munsik/engineering-notes/blob/bdd4b92215f58f8fade34070e8e2e2beb9e0acb2/planning/reviews/evidence-103/section-questions.tsv)는 한영 8건 모두 근거와 답이 일치했습니다. 이전 핵심 판단 단답의 양쪽 오답과 근거 제시형 정답을 구분해 보존했습니다. 실제 독자는 참여하지 않았습니다.
- bdd4b92의 빌드, 링크 251쪽, SEO 250쪽, 번역 및 인용·라이선스 206쪽과 원본 212건 검사가 통과했습니다. 한영 각각 103편에서 320px과 1280px 화면의 탐색과 배치를 확인했습니다. 원격 실험 자료 12개를 Git 객체와 대조했습니다.

## 3fe29c5 당시 검토

2026년 12월 21일 · [변경 관리 03 재심](https://github.com/Munsik/engineering-notes/blob/3fe29c562495ea792b0279f8cc2e7916ede86f0a/planning/reviews/evidence-103/custom-boundary-review.md) · [원전과 실험 자료](https://github.com/Munsik/engineering-notes/blob/3fe29c562495ea792b0279f8cc2e7916ede86f0a/planning/reviews/evidence-103/custom-boundary-sources.tsv) · [검토표](https://github.com/Munsik/engineering-notes/blob/3fe29c562495ea792b0279f8cc2e7916ede86f0a/planning/reviews/evidence-103/matrix.tsv) · [결정 사유](https://github.com/Munsik/engineering-notes/blob/3fe29c562495ea792b0279f8cc2e7916ede86f0a/planning/reviews/evidence-103/decisions.tsv) · [커밋](https://github.com/Munsik/engineering-notes/commit/3fe29c562495ea792b0279f8cc2e7916ede86f0a)

**변경 관리 03의 미결 11건을 해소해 46편 532건이 남았습니다.** 보안 36편과 운영 10편을 포함해 57편에 미결이 없습니다. 전체 5,562건 중 근거 확인 3,876건, 비해당 1,154건입니다. `--require-complete`는 미결로 실패했습니다.

- 한국어 7d54bb3, 영어 db52f79. [9.6.0 Basic 격리 시험](https://github.com/Munsik/engineering-notes/tree/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary)에서 사용자 파이프라인을 그대로 두고 호출만 빼자 두 번 모두 출력 필드가 사라졌습니다. 내장 설정 변경 전후 버전은 24로 같았습니다. 과거 원본으로 확인할 수 없는 자동 복구 안내를 철회했습니다.
- [모델 대리 독해](https://github.com/Munsik/engineering-notes/blob/3fe29c562495ea792b0279f8cc2e7916ede86f0a/planning/reviews/evidence-103/section-questions.tsv)는 첫 시험 7/8건, 저장 결과가 미확인임을 양쪽에 명시한 뒤 같은 문항 8/8건이 일치했습니다. 실제 독자는 참여하지 않았습니다. 패키지 교체와 유료 기능은 실측하지 않았습니다.
- 로컬 빌드, 링크 251쪽, SEO 250쪽, 번역과 인용·라이선스 206쪽, 원본 210건을 확인했습니다. 한영 두 표와 핵심 판단 이동을 Chrome 1280×900과 320×640 터치 에뮬레이션에서 확인했습니다. 실험 자료 링크 10개의 원격 객체를 대조했습니다.
- 첫 검사에서 누락된 홈 버전 표시를 복구하고 두 매핑 원본과 1/3 결과를 다시 대조했습니다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/50672272664)가 3fe29c5에서 통과했습니다. 한영 각 103편의 탐색과 화면 검사가 320px과 1280px에서 통과했습니다. 편집 승인과 병합은 보류합니다.

## a3a757a 당시 검토

2026년 12월 21일 · [변경 관리 02 재심](https://github.com/Munsik/engineering-notes/blob/a3a757a845a4ef35a20b71ac80127d0ccc59be05/planning/reviews/evidence-103/restore-gate-review.md) · [원전과 실험 자료](https://github.com/Munsik/engineering-notes/blob/a3a757a845a4ef35a20b71ac80127d0ccc59be05/planning/reviews/evidence-103/restore-gate-sources.tsv) · [검토표](https://github.com/Munsik/engineering-notes/blob/a3a757a845a4ef35a20b71ac80127d0ccc59be05/planning/reviews/evidence-103/matrix.tsv) · [결정 사유](https://github.com/Munsik/engineering-notes/blob/a3a757a845a4ef35a20b71ac80127d0ccc59be05/planning/reviews/evidence-103/decisions.tsv) · [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/50665013807)

**변경 관리 02의 미결 10건을 해소해 47편 543건이 남았습니다.** 보안 36편과 운영 10편을 포함해 56편에 미결이 없습니다. 전체 5,562건 중 근거 확인 3,865건, 비해당 1,154건입니다. `--require-complete`는 미결로 실패했습니다.

- 번역 기준 883ce85. [9.6.0 Basic 격리 시험](https://github.com/Munsik/engineering-notes/tree/078bb55e71a75a417b28eb4641aa7a134bdb3b22/labs/change/restore-gate) 두 회차 모두 이름을 바꿔 복원한 데이터 스트림이 green이고 주문이 검색됐지만 일치하는 템플릿이 없어 롤오버가 400이었습니다. 템플릿을 추가하자 같은 요청이 200, 새 인덱스에 쓴 요청이 201이었습니다.
- 기존 별칭·파이프라인 실험과 과거 Hosted 실행 요약을 분리했습니다. ILM 단계 적용 시점, 유지보수 기간의 통지 예외와 실패 저장소로 간 문서의 집계 기준을 수정했습니다.
- [두 절의 한영 모델 독해](https://github.com/Munsik/engineering-notes/blob/a3a757a845a4ef35a20b71ac80127d0ccc59be05/planning/reviews/evidence-103/section-questions.tsv) 16건에서 근거와 선택이 일치했습니다. 실제 독자는 참여하지 않았습니다.
- 빌드·링크·SEO·번역·원본 참조 및 한영 320·1280px 탐색과 화면 검사 412건을 통과했습니다. 영문 그림 경로를 수정하고 세 표의 마지막 셀까지 확인했습니다.

## 384c9ad 당시 검토

2026년 12월 21일 · [변경 관리 01 재심](https://github.com/Munsik/engineering-notes/blob/384c9adde09f1915e6b228dba9b16e8fcd607f91/planning/reviews/evidence-103/definition-drift-review.md) · [원전과 실험 자료](https://github.com/Munsik/engineering-notes/blob/384c9adde09f1915e6b228dba9b16e8fcd607f91/planning/reviews/evidence-103/definition-drift-sources.tsv) · [검토표](https://github.com/Munsik/engineering-notes/blob/384c9adde09f1915e6b228dba9b16e8fcd607f91/planning/reviews/evidence-103/matrix.tsv) · [결정 사유](https://github.com/Munsik/engineering-notes/blob/384c9adde09f1915e6b228dba9b16e8fcd607f91/planning/reviews/evidence-103/decisions.tsv) · [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/50657909441)

**변경 관리 01의 미결 16건을 해소해 48편 553건이 남았습니다.** 보안 36편과 운영 10편을 포함해 55편에 미결이 없습니다. 전체 5,562건 중 근거 확인 3,855건, 비해당 1,154건입니다. `--require-complete`는 미결로 실패했습니다.

- 번역 기준 2538d28. [9.6.0 Basic 격리 시험](https://github.com/Munsik/engineering-notes/tree/7e1aafe8c5001afbaaf66c930547f091596145d6/labs/change/definition-drift) 두 회차 모두 템플릿을 복원한 뒤에도 중간에 생성한 인덱스의 타입은 그대로였습니다. 버전과 소유자만 비교하면 변경을 놓쳤습니다.
- 대시보드를 빈 공간으로 가져올 때 HTTP 200이어도 참조를 빼면 성공 0건, 포함하면 2건이었습니다. 실제 패널 표시와 과거 Hosted 실행은 별도로 구분했습니다. Fleet 통합 롤백의 Enterprise 조건은 자체 관리형 9.6.0 소스에서 확인했습니다.
- [한영 실험 절 모델 독해](https://github.com/Munsik/engineering-notes/blob/384c9adde09f1915e6b228dba9b16e8fcd607f91/planning/reviews/evidence-103/section-questions.tsv)는 16건 모두 근거와 선택이 맞았습니다. 별도 핵심 판단 시험의 영어 단답 오답을 기록했습니다. 실제 독자는 참여하지 않았습니다.
- 빌드·링크·SEO·번역·원본 참조, 한영 320·1280px 탐색과 화면 검사 412건을 통과했습니다. 이 글의 표 네 개는 마지막 셀까지 확인했습니다.

## 2ff7df1 당시 검토

2026년 12월 21일 · [데이터 설계 02 재심](https://github.com/Munsik/engineering-notes/blob/2ff7df14d84892cbf2714122cc04971ad44b6a99/planning/reviews/evidence-103/merge-targets-review.md) · [원전과 실험 자료](https://github.com/Munsik/engineering-notes/blob/2ff7df14d84892cbf2714122cc04971ad44b6a99/planning/reviews/evidence-103/merge-targets-sources.tsv) · [검토표](https://github.com/Munsik/engineering-notes/blob/2ff7df14d84892cbf2714122cc04971ad44b6a99/planning/reviews/evidence-103/matrix.tsv) · [결정 사유](https://github.com/Munsik/engineering-notes/blob/2ff7df14d84892cbf2714122cc04971ad44b6a99/planning/reviews/evidence-103/decisions.tsv) · [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/50651949259)

**데이터 설계 02의 미결 11건을 해소해 49편 569건이 남았습니다.** 보안 36편과 운영 10편을 포함해 54편에 미결이 없습니다. 전체 5,562건 중 근거 확인 3,839건, 비해당 1,154건입니다. `--require-complete`는 미결로 실패했습니다.

- 번역 기준 aa01c4e. [9.6.0 Basic 격리 시험](https://github.com/Munsik/engineering-notes/tree/f3d493ffbde5358d9c443a9f93c416701268f93c/labs/data/merge-targets) 두 회차 모두 목표대로 세그먼트가 6개에서 2개 또는 1개로 줄었습니다. 파일 목록은 달라졌지만 직후 저장 통계는 24,964바이트로 같았습니다.
- 기존 Hosted 기록은 별도로 대조했습니다. kNN 평균은 0.3ms와 1.1ms 감소했지만 첫 회차 p99는 7ms에서 8ms로 늘었습니다. 질의별 원본이 없어 요약값으로 한정했습니다. 서로 다른 인덱스의 용량 표본은 반복 측정으로 세지 않았습니다.
- 실험 절 모델 독해는 한영 합계 6/8에서 목표별 문장을 분리한 뒤 같은 문항 8/8로 바뀌었습니다. [첫 답과 재시험](https://github.com/Munsik/engineering-notes/blob/2ff7df14d84892cbf2714122cc04971ad44b6a99/planning/reviews/evidence-103/section-questions.tsv)을 보존했습니다. 별도 핵심 판단 시험에서는 근거를 쓰는 모델이 한영 각각 103/103, 단답 모델이 한국어 53/103·영어 54/103이었습니다. 실제 독자는 참여하지 않았습니다.
- 빌드·링크·SEO·번역·원본 참조와 한영 320·1280px 탐색 및 화면 검사 412건을 통과했습니다. 이 글의 표 네 개는 마지막 셀까지 따로 확인했습니다.

## 6483013 당시 검토

2026년 12월 21일 · [데이터 설계 01 재심](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/planning/reviews/evidence-103/segment-order-review.md) · [원전과 실험 자료](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/planning/reviews/evidence-103/segment-order-sources.tsv) · [검토표](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/planning/reviews/evidence-103/matrix.tsv) · [결정 사유](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/planning/reviews/evidence-103/decisions.tsv) · [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/50645827111)

**데이터 설계 01의 미결 10건을 해소해 50편 580건이 남았습니다.** 보안 36편과 운영 10편을 포함해 53편에 미결이 없습니다. 전체 5,562건 중 근거 확인 3,828건, 비해당 1,154건입니다. `--require-complete`는 미결로 실패했습니다.

- 번역 기준 65d3e6b. 9.6.0 Basic 두 회차에서 flush만 실행하면 커밋된 세그먼트가 한 개여도 검색 결과는 0건이었습니다. refresh만 실행하면 커밋된 세그먼트 없이 2건이 검색됐습니다.
- 과거 Hosted 기록을 별도로 검산했습니다. 삭제 표시를 살아 있는 문서 수로 나눈 8%를 개별 세그먼트의 비율로 해석한 문장을 01·02 한영판에서 정정했습니다. 02의 미결 11건은 그대로 유지했습니다.
- 발췌문 모델 독해 8건에서 선택과 근거가 일치했습니다. 실제 독자는 참여하지 않았습니다. 빌드·링크·SEO·번역·원본 참조 및 한영 320·1280px 탐색과 화면 검사 412건을 통과했습니다.

## 94deedb 당시 검토

2026년 12월 20일 · [운영 03 재심](https://github.com/Munsik/engineering-notes/blob/94deedbe88477c17bc15c5050bdf01260fe024fa/planning/reviews/evidence-103/node-exit-review.md) · [원전과 실험 자료](https://github.com/Munsik/engineering-notes/blob/94deedbe88477c17bc15c5050bdf01260fe024fa/planning/reviews/evidence-103/node-exit-sources.tsv) · [검토표](https://github.com/Munsik/engineering-notes/blob/94deedbe88477c17bc15c5050bdf01260fe024fa/planning/reviews/evidence-103/matrix.tsv) · [결정 사유](https://github.com/Munsik/engineering-notes/blob/94deedbe88477c17bc15c5050bdf01260fe024fa/planning/reviews/evidence-103/decisions.tsv) · [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/50639631103)

**운영 03의 미결 11건을 해소해 51편 590건이 남았습니다.** 보안 36편과 운영 10편을 포함해 52편에 미결이 없습니다. Basic 구독 조건도 적용 대상으로 재심했습니다. 전체 5,562건 중 근거 확인 3,818건, 비해당 1,154건입니다. `--require-complete`는 미결로 실패했습니다.

- 번역 기준 a56d576. 9.6.0에서 두 번 모두 384 MiB로 기동하면 종료 코드 70과 OOMKilled=true를 기록했습니다. 과거 강제 종료와 구분했고 원본이 없는 Ubuntu 결과표를 삭제했습니다.
- 모델의 실험 절 독해 8건은 근거와 선택이 일치했습니다. 핵심 판단에서 종료 시각을 명시한 뒤 한영 서술형과 근거 설명은 이를 짚었지만 영어 단답은 틀렸습니다. 실제 독자는 참여하지 않았습니다.
- 깨진 링크 6개를 복구했습니다. 빌드·링크·SEO·번역·원본 참조와 한영 320·1280px 탐색 및 화면 검사 412건이 통과했습니다.

[105349b부터 b9c9e02까지 이전 검토 기록 9건](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/planning/reviews/evidence-103/pr100-history-105349b.md)

## 8158c02 당시 검토

2026년 12월 20일 · [이번 변경](https://github.com/Munsik/engineering-notes/compare/298c2df...8158c02) · [수집기 산정과 예제 검증](https://github.com/Munsik/engineering-notes/blob/8158c02659f0b7e44abf35b0aa1e5563a5ff17ec/planning/reviews/evidence-103/collector-review.md) · [전체 판정](https://github.com/Munsik/engineering-notes/blob/8158c02659f0b7e44abf35b0aa1e5563a5ff17ec/planning/reviews/evidence-103/matrix.tsv) · [변경 근거](https://github.com/Munsik/engineering-notes/blob/8158c02659f0b7e44abf35b0aa1e5563a5ff17ec/planning/reviews/evidence-103/decisions.tsv) · [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/50594278451)

**미결 항목이 714건에서 704건으로 줄었습니다.** 103편 × 54개 기준의 판정 5,562건 중 근거 확인 3,700건, 비해당 1,158건입니다. 41편에 미결이 없고 62편은 추가 검토가 필요합니다. 최근 두 회차에서 66건을 확인했습니다. 비해당으로 바꾼 항목은 없습니다. [완료 검사](https://github.com/Munsik/engineering-notes/blob/8158c02659f0b7e44abf35b0aa1e5563a5ff17ec/labs/editorial-103/check_matrix.py)에 `--require-complete`를 지정하면 미결 때문에 실패하므로 Draft를 유지합니다.

- 수집 07에서 공식 시험과 로컬 측정 조건, 구독 범위, Logstash 작업 스레드 기본값, Fleet Server 사양을 대조했습니다. 여섯 조건에서 두 차례씩 기록한 CPU 시간과 큐별 처리 시간을 재계산했습니다. 새 부하 시험으로 집계하지 않았습니다.
- 한영 네 편에서 재현에 필요한 파일 여섯 개를 확인한 커밋에 고정했습니다. 파일 여섯 개와 폴더 두 개를 GitHub 원본과 대조했습니다. 데이터 02, 운영 06, 검색 11은 해당 링크만 수정해 판정을 유지했습니다.
- [접근 제어 5편](https://github.com/Munsik/engineering-notes/blob/8158c02659f0b7e44abf35b0aa1e5563a5ff17ec/planning/reviews/evidence-103/access-review.md)의 독해 시험에서 모델은 처음 10건 중 9건을 맞혔습니다. 요청 두 건의 예시와 조사 대상을 구분해 수정한 뒤 같은 문항에서 10건이 일치했습니다. 별도로 네 편의 핵심 요약만 제시해 쓰기 재개 시 강제 병합 보류, 업무 지연 개선 여부의 판단 유보, 페이지 조회 변경 후 동등성 확인, 기록이 없는 도구 호출의 탐지 한계를 물었습니다. 한영 8건의 선택이 모두 예상과 일치했습니다. 실제 사람의 이해율은 측정하지 않았습니다.
- 로컬에서 251페이지 빌드, 내부 링크, SEO, 번역, 실험 원본과 자료 경로를 확인했습니다. GitHub 검사도 통과했습니다. 한영 원고를 320px와 1280px에서 각각 열어 탐색과 화면 너비를 검사한 412건을 포함합니다.

## 298c2df 당시 검토

2026년 12월 20일 · [이번 변경](https://github.com/Munsik/engineering-notes/compare/a84208a...298c2df) · [접근 제어 5편 재심](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/planning/reviews/evidence-103/access-review.md) · [전체 판정](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/planning/reviews/evidence-103/matrix.tsv) · [변경 근거](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/planning/reviews/evidence-103/decisions.tsv) · [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/50593487465)

**미결 770건에서 714건으로 감소했습니다.** 103편 × 54개 기준의 판정 5,562건 중 근거 확인 3,690건, 비해당 1,158건입니다. 미결이 남은 63편 때문에 엄격한 완료 검사는 실패합니다. 이번에 비해당으로 바꾼 항목은 없습니다.

- 접근 제어 5편과 한영 목차를 수정했습니다. [다시 확인한 원전 40개](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/planning/reviews/evidence-103/access-sources.tsv)를 바탕으로 공간과 데이터 접근, DLS·FLS의 제약, 감사 로그 기본값, 키 교체와 실행 주체, 외부 AI 처리 범위를 대조했습니다.
- 9.5.5의 요약으로 중앙값을 복원할 수 없어 9.6.0에서 기록한 응답 130건으로 표를 다시 계산했습니다. 새로 격리된 두 노드에서 [46건씩 실행한 결과](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/access/review/README.ko.md)도 남겼습니다. 키를 바꾼 모의 작업의 결과를 실제 예약 실행 성공으로 간주하지 않았습니다.
- 한영 본문을 발췌해 새로 만든 모델 독해 시험은 처음 9/10이었습니다. 예시와 조사 대상을 혼동한 영어 응답을 확인해 두 언어의 감사 설명을 고쳤습니다. 같은 문항 재검사에서는 10/10이었습니다. 실제 사람의 이해율은 측정하지 않았습니다.
- 로컬 빌드 251페이지, 링크, SEO, 번역, 원본 검산과 버전 필터 검사를 통과했습니다. GitHub 실행 결과는 위 검사 링크에서 확인할 수 있습니다.

## a84208a 당시 검토

2026년 12월 20일 · [이번 변경](https://github.com/Munsik/engineering-notes/compare/4c48bfe...a84208a) · [원전과 재계산](https://github.com/Munsik/engineering-notes/blob/a84208a3e70ad9b784e146179092456e927acad1/planning/reviews/evidence-103/primary-review.md) · [103편 × 54개 기준](https://github.com/Munsik/engineering-notes/blob/a84208a3e70ad9b784e146179092456e927acad1/planning/reviews/evidence-103/matrix.tsv) · [판정 변경 사유](https://github.com/Munsik/engineering-notes/blob/a84208a3e70ad9b784e146179092456e927acad1/planning/reviews/evidence-103/decisions.tsv) · [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/50588740577)

**한영 원고 103쌍 중 12쌍을 수정했습니다.** 5,562개 판정 가운데 근거 확인 3,634건, 적용 제외 1,158건, 확인이 남은 항목 770건입니다. 직전 미결 865건 중 87건에 근거를 추가했고, 8건은 유료 기능 사용을 전제하지 않는 절차임을 확인했습니다. 68편에 미결이 있습니다. 한쪽 언어의 근거만으로 승인하지 않았습니다.

- **원전 대조** 과정에서 Agent Builder의 대화 ID와 이름·내용 수집, 인증서 교체와 기존 연결, 라이선스 조회, 이상 탐지 작업의 변경 범위와 지연 검사 조건을 바로잡았습니다. RAG 평가의 수동 정답 기준을 고정하면 기본 구성의 일치 수가 GPT-5.2에서 30→29, Gemini에서 21→30이었습니다. 원문 제공과 채점 지시 변경이 겹쳐 효과를 분리할 수 없습니다. 요청한 커넥터와 실행 단계의 커넥터를 분리하는 재채점 템플릿을 추가했습니다. 이 템플릿으로 외부 모델을 다시 호출하지 않았습니다.
- **직접 참조한 고유 주소 1,014개**를 [출처 목록](https://github.com/Munsik/engineering-notes/blob/a84208a3e70ad9b784e146179092456e927acad1/planning/reviews/evidence-103/sources.tsv)과 대조했습니다. 저장한 외부 자료 554개와 Terraform 문서 2개, Git 파일 441개의 해시를 확인했습니다. Git 객체 11개와 [실험 워크플로](https://github.com/Munsik/engineering-notes/actions/runs/50284754270), Elastic API 문서 2개 및 외부 연구·지침 3개는 별도로 대조했습니다. 유료 논문은 공개된 초록과 요점까지만 확인했습니다. 출처를 찾았다는 사실만으로 개별 문장의 인용이 맞다고 판정하지 않았습니다.
- **과거 실험과 반복 조건**을 검토하며 [175개 경로](https://github.com/Munsik/engineering-notes/blob/a84208a3e70ad9b784e146179092456e927acad1/planning/reviews/evidence-103/records.tsv)의 Git 객체 173개를 확인했습니다. [검산 코드](https://github.com/Munsik/engineering-notes/blob/a84208a3e70ad9b784e146179092456e927acad1/labs/editorial-103/provenance/records.py)에서 같은 시각의 원본 값, 개별 판정 ID, 조회 및 경보 기록을 비교합니다. C12는 33편, C13은 49편이 미결이며 두 항목은 겹칩니다. [복원할 수 없는 값](https://github.com/Munsik/engineering-notes/blob/a84208a3e70ad9b784e146179092456e927acad1/labs/editorial-103/provenance/trials.md)에는 통지별 수신 시각, 검색 요청별 지연, 대화별 처리 시간이 있습니다. 로컬에서 9.6.0 Basic 노드를 매번 새로 띄워 [검색과 집계 비교](https://github.com/Munsik/engineering-notes/blob/a84208a3e70ad9b784e146179092456e927acad1/labs/editorial-103/observations/README.ko.md)를 두 번 실행했습니다. [1회차](https://github.com/Munsik/engineering-notes/blob/a84208a3e70ad9b784e146179092456e927acad1/labs/editorial-103/observations/run1.jsonl)와 [2회차](https://github.com/Munsik/engineering-notes/blob/a84208a3e70ad9b784e146179092456e927acad1/labs/editorial-103/observations/run2.jsonl)의 요청·응답 83건씩을 첨부했습니다. 이 비교로 이전 Hosted 실행을 복원할 수는 없습니다.
- **예제 이용 조건**은 [두 버전의 샘플·작업·고지](https://github.com/Munsik/engineering-notes/blob/a84208a3e70ad9b784e146179092456e927acad1/labs/editorial-103/provenance/README.ko.md)를 대조해 확인했습니다. Kibana 9.5.5와 9.6.0에서 [파일 78개의 해시](https://github.com/Munsik/engineering-notes/blob/a84208a3e70ad9b784e146179092456e927acad1/labs/editorial-103/provenance/upstream.tsv)를 원전과 다시 대조했습니다. 제품 안에서 설치하고 직접 작성한 설정과 결과를 전달하는 범위로 C17·C28 미결은 0건입니다. 샘플 압축 파일을 재배포하지 않습니다. 별도의 제품 구독 확인(C07)은 26편에 남았습니다.
- **초독자 이해도**를 간접 확인하기 위해 [모델을 이용한 기존 시험](https://github.com/Munsik/engineering-notes/blob/a84208a3e70ad9b784e146179092456e927acad1/labs/editorial-103/reader/transfer/README.ko.md)의 설명형 재검사 206건과 추가 문항 42건을 다시 검산했습니다. 실제 참여자는 0명이며 사람의 이해율을 추정할 수 없습니다. 이번 커밋에서 빌드, 링크, SEO, 번역과 실험 검사가 통과했습니다. Chrome에서 한국어와 영어 각 103편을 320px와 1280px로 열어 언어, 가로 넘침 및 핵심 판단 링크 이동을 412건 확인했습니다.

모든 적용 항목이 확인돼야 하는 조건을 유지합니다. `python3 -B labs/editorial-103/check_matrix.py --require-complete`는 미결이 남아 있는 동안 실패합니다.

---

## 4c48bfe 당시 검토

2026년 12월 20일 · [직전 심사 이후 변경](https://github.com/Munsik/engineering-notes/compare/7add809...4c48bfe) · [검토 근거](https://github.com/Munsik/engineering-notes/blob/4c48bfe47498a5c2ad25afca83e56d52322d1689/planning/reviews/evidence-103/README.md) · [103편 × 54항목](https://github.com/Munsik/engineering-notes/blob/4c48bfe47498a5c2ad25afca83e56d52322d1689/planning/reviews/evidence-103/matrix.tsv) · [GitHub 검사 통과](https://github.com/Munsik/engineering-notes/actions/runs/50582187827)

**미결 1,915건에서 865건으로 감소.** 한영 103쌍 중 24편의 양쪽 본문을 수정했습니다. 확인 근거 3,547건과 적용 제외 1,150건, 미결 865건을 합쳐 5,562건입니다. 68편에 검토가 남아 있습니다. 남은 셀 수는 원고 오류 수와 다릅니다.

- [두 회차의 추가 실측](https://github.com/Munsik/engineering-notes/blob/4c48bfe47498a5c2ad25afca83e56d52322d1689/labs/editorial-103/readiness/README.ko.md)에서 Elasticsearch 9.6.0 Basic의 요청과 응답 86쌍을 기록했습니다. 템플릿 복원 뒤 쓰기 오류가 계속되는 경우, 다른 인덱스에 같은 ID가 남는 경우, 검색 200 응답에 실패 샤드가 포함되는 경우를 한영 원고에 반영했습니다.
- [기술 검토 67편](https://github.com/Munsik/engineering-notes/blob/4c48bfe47498a5c2ad25afca83e56d52322d1689/planning/reviews/evidence-103/technical.tsv)과 [보안 36편의 흐름도](https://github.com/Munsik/engineering-notes/blob/4c48bfe47498a5c2ad25afca83e56d52322d1689/planning/reviews/evidence-103/paths.tsv)를 대조했습니다. 한영 분기 216개, 표시 입력값 2,020개와 정책 실습의 한영 규칙 출력 2,956개를 확인했습니다. 실험에 없는 가정은 해당 사례와 구분했습니다.
- [한영 독해 시험](https://github.com/Munsik/engineering-notes/blob/4c48bfe47498a5c2ad25afca83e56d52322d1689/labs/editorial-103/reader/transfer/README.ko.md)에서 한 글자만 요구한 시험은 106/206이었습니다. 근거를 먼저 설명한 모델의 첫 결과는 199/206, 새 문항은 41/42였습니다. 수정 후 같은 문항에서 206/206과 42/42를 확인했습니다. 실제 사람의 응답은 없습니다.
- [기능 상태 표기](https://github.com/Munsik/engineering-notes/blob/4c48bfe47498a5c2ad25afca83e56d52322d1689/planning/reviews/evidence-103/availability.tsv)와 [구독표](https://github.com/Munsik/engineering-notes/blob/4c48bfe47498a5c2ad25afca83e56d52322d1689/planning/reviews/evidence-103/subscriptions.tsv)를 정리했습니다. 남은 범위는 제품·연구 자료 68편의 개별 원전·한영 본문 대조, 일부 과거 실험의 원본과 반복 조건, Kibana 예제 3편의 이용 범위 등입니다. 전체 본문 구간을 자동으로 인용 승인하지 않습니다.
- 로컬 최종 빌드, 링크, SEO, 번역 검사 및 브라우저 검사 8개 묶음이 통과했습니다. 한영 원고를 320px와 1280px에서 412회 확인했습니다. `check_matrix.py --require-complete`는 미결 항목 때문에 실패합니다. 앞의 여섯 가지 병합 조건을 유지합니다.

---

## 7add809 당시 검토

2026년 12월 20일 · [이전 심사 이후 변경](https://github.com/Munsik/engineering-notes/compare/96f74870e018d9a5658c70aa3fb4a738cc7e42ce...7add8090f0c2a3c68840812962426c80c4937969) · [편별 근거와 정정](https://github.com/Munsik/engineering-notes/blob/7add8090f0c2a3c68840812962426c80c4937969/planning/reviews/evidence-103/README.md) · [103편 × 54개 판정](https://github.com/Munsik/engineering-notes/blob/7add8090f0c2a3c68840812962426c80c4937969/planning/reviews/evidence-103/matrix.tsv) · [기준별 사유](https://github.com/Munsik/engineering-notes/blob/7add8090f0c2a3c68840812962426c80c4937969/planning/reviews/evidence-103/criteria.tsv) · [최종 빌드 통과](https://github.com/Munsik/engineering-notes/actions/runs/50576039836)

한국어 103편과 영어 103편을 대조했다. 이 중 91편의 양쪽 원고와 접근 제어 목차를 개정했다. 두 언어를 묶어 판단한 5,562건 중 근거를 확인한 항목은 **2,501건**, 적용 대상이 아닌 항목은 **1,146건**, **미결은 1,915건**이다. 모든 원고에 미결이 남아 있다.

- **원전 대조** · [출처별 확인 기록](https://github.com/Munsik/engineering-notes/blob/7add8090f0c2a3c68840812962426c80c4937969/planning/reviews/evidence-103/sources.tsv)과 [한영 원고별 근거 위치](https://github.com/Munsik/engineering-notes/blob/7add8090f0c2a3c68840812962426c80c4937969/planning/reviews/evidence-103/locations.tsv)를 연결했다. TSDS 쓰기 가능 범위와 실패 저장소, 409·429 처리, 클러스터 설정, 집계 사용 여부에 따른 datafeed 권장 설정 등을 바로잡았다. 원고의 인용 링크와 유사한 문구만으로 사실 검증을 승인하지 않았다.
- **실측과 계산** · [접근 제어 시험](https://github.com/Munsik/engineering-notes/blob/7add8090f0c2a3c68840812962426c80c4937969/labs/access/README.ko.md)은 로컬 9.6.0에서 노드 두 개를 순차적으로 새로 만들고 권한 조합 순서를 바꿔 130회 조회했다. 이전 접근·검색 실험의 짝수 표본은 정렬한 12개 중 7번째와 36개 중 19번째로 명시했다. [검색 수집기](https://github.com/Munsik/engineering-notes/blob/7add8090f0c2a3c68840812962426c80c4937969/labs/search/retrieval-layer/README.md)는 앞으로 원자료를 남긴다. 과거 집계에서 복원할 수 없는 순위와 지연 원인은 단정하지 않는다.
- **독자 시험** · [원자료와 오프라인 시험지 생성 방법](https://github.com/Munsik/engineering-notes/blob/7add8090f0c2a3c68840812962426c80c4937969/labs/editorial-103/reader/README.ko.md)을 추가했다. 206개 입력을 시험하고 변경한 108개를 재실행했다. 같은 98개는 재사용했다. 15편은 두 언어를 다른 가중치로 추가 점검했다. 실제 독자 응답은 0명이다. 승인본과 파일명, 재정렬 후보 누락, 분기 권한 회수 등에서 오독을 확인하고 수정했다.
- **검사 결과** · 최종 원고에서 로컬 빌드, 내부 링크·자산, SEO, 번역 및 실험 재현 검사를 통과했다. 206페이지 × 2개 너비에서 핵심 판단과 화면 넘침을 확인했다. 보안 실습은 일반 진입과 직접 진입, 예측·결과·초기화를 추가 확인했다. [편별 심사 검사](https://github.com/Munsik/engineering-notes/blob/7add8090f0c2a3c68840812962426c80c4937969/labs/editorial-103/check_matrix.py)에 `--require-complete`를 붙이면 남은 미결로 실패한다.

문장별 원전과 수치의 범위, 양쪽 전체 본문의 독립적인 편집 재심, 실제 초독자의 결정은 계속 열어 둔다. 공개 권한은 이전에 확인했다. 병합과 배포는 하지 않았다.

---

## 96f7487 당시 검토

2026년 12월 20일 · [이번 변경](https://github.com/Munsik/engineering-notes/compare/2e5d92525e55e646b94136f862b22a1c83e11c79...96f74870e018d9a5658c70aa3fb4a738cc7e42ce) · [편별 재심과 근거](https://github.com/Munsik/engineering-notes/blob/96f74870e018d9a5658c70aa3fb4a738cc7e42ce/planning/reviews/review-103.md) · [Actions 통과](https://github.com/Munsik/engineering-notes/actions/runs/50570244329)

23편의 한영 원고를 변경했다. 본문을 고친 4편과 실험 링크를 고친 22편 중 3편은 겹친다.

- **탐지 02**　서비스별로 알림이 기록된 분의 합계 90과 통지 기록 97로는 08:54의 중복 횟수를 정할 수 없다. 초 단위 시각과 반복 전송, 특정 회복 묶음에 대한 단정을 제거했다. [동일 집계에 수신 건수가 달라지는 반례](https://github.com/Munsik/engineering-notes/blob/96f74870e018d9a5658c70aa3fb4a738cc7e42ce/labs/editorial-103/notifications.py)
- **수집 03**　송신 목록을 기준으로 누락과 반복을 구분했다. 원장 16쌍을 재대조한 결과 송신 64,000행, 저장 64,260행이다. 별도 응답 지연 대조군에서 자동 ID 두 회차에 각각 130건이 늘었다. 정상 종료 10회는 매번 4,000건이 저장됐다. 8회는 원장, 2회는 요약이 남았다. [조건과 원장](https://github.com/Munsik/engineering-notes/blob/96f74870e018d9a5658c70aa3fb4a738cc7e42ce/labs/editorial-103/delivery/README.ko.md)
- **검색 05**　기존 B·H 실험을 분리했다. 격리한 9.6.0 컨테이너 두 회차에서 기존 요청은 0건, 캐시를 우회한 같은 검색은 1건이었다. 캐시 삭제 뒤 원래 요청에서도 1건을 확인했다. [캐시 적중·실패와 건수](https://github.com/Munsik/engineering-notes/blob/96f74870e018d9a5658c70aa3fb4a738cc7e42ce/labs/editorial-103/synonym-cache/README.ko.md)
- **검색 11**　p95 8.05초는 [대시보드 집계](https://github.com/Munsik/engineering-notes/blob/96f74870e018d9a5658c70aa3fb4a738cc7e42ce/labs/search/agent-traces/results/ech-9.6.0.json)로 한정했다. 대화별 처리 시간이 없어 다시 계산할 수 없다.

**검사 결과**　병합 전 기준 브랜치에 없던 14개 경로를 실험 커밋에 고정했다. 206개 원고의 저장소 경로 444개와 발행일·수정일, 저자·권리 표시를 대조했다. 251페이지의 링크, 공개 페이지와 사이트맵 각 250개, 번역 기준 125쌍, 실험 검산이 통과했다. 320px와 1280px 각각 103쌍의 언어 전환과 표 1,196개의 끝 열, ES|QL 예제 8개의 표시·복사를 확인했다.

**남은 조건**　전 편의 사실 문장과 원전·실험의 일대일 대조, 편별 적용 기준과 한영 최종 편집 판정은 미결이다. [편별 질문과 예상 답변](https://github.com/Munsik/engineering-notes/blob/96f74870e018d9a5658c70aa3fb4a738cc7e42ce/planning/reviews/reader-decisions-103.md)은 실제 독자의 이해도 측정과 구분한다. 여섯 단계 모두 체크하지 않고 Draft를 유지한다. 아래 검토 내역은 당시의 기록이다.

## 2e5d925 당시 검토

2026년 12월 20일 · [이번 변경](https://github.com/Munsik/engineering-notes/compare/0c097da1835ce837bf35d067e357338d645ffa7f...2e5d92525e55e646b94136f862b22a1c83e11c79) · [54개 기준과 확인 범위](https://github.com/Munsik/engineering-notes/blob/2e5d92525e55e646b94136f862b22a1c83e11c79/planning/reviews/review-103.md) · [GitHub Actions 통과](https://github.com/Munsik/engineering-notes/actions/runs/50561726608)

**[공개 권한](https://github.com/Munsik/engineering-notes/blob/2e5d92525e55e646b94136f862b22a1c83e11c79/planning/reviews/asset-sources.md)은 저자 확인을 마쳤습니다.** Munsik Kim이 기존 글과 코드를 공개하고 현행 라이선스를 적용할 권한을 확인했습니다. 직접 실험해 기록한 35편의 그림 70개도 사이트에 게시할 수 있다고 확인했습니다. 화면에 포함된 제품 인터페이스와 상표에 대한 제3자의 재사용 권한은 별개입니다. 이 확인은 아래 과거 기록의 공개 권한 보류 항목을 대체합니다.

- **문장별 원전 대조 진행 중** · 한영 원고의 외부 주소 487개와 저장소 참조 439개를 다시 확인했습니다. 외부 주소 8개는 공개 범위에서만 대조했습니다. 데이터 01의 [ECH 세그먼트 원본](https://github.com/Munsik/engineering-notes/blob/2e5d92525e55e646b94136f862b22a1c83e11c79/labs/editorial-103/segments.py)을 다시 계산해 표본 최댓값과 적재 직후 수치를 구분했습니다. 커밋된 27개 모두가 검색 불가능했다는 해석을 철회했습니다. 검색 01·03과 운영 06은 [Elasticsearch 9.6.0에서 두 번 확인한 결과](https://github.com/Munsik/engineering-notes/blob/2e5d92525e55e646b94136f862b22a1c83e11c79/labs/editorial-103/esql-limits/README.ko.md)에 맞춰 한영 원고를 고쳤습니다. 같은 10,003건에서 LIMIT 5를 집계 앞에 두면 5건, 뒤에 두면 10,003건을 셌습니다. 성능 비교에는 기존 다중 노드 ECH 결과를 유지했습니다.
- **[데이터 02의 강제 병합 기록](https://github.com/Munsik/engineering-notes/blob/2e5d92525e55e646b94136f862b22a1c83e11c79/labs/data/segments-and-merge/README.ko.md)** · ECH 9.5.5의 63개 표본에서 실제 조회 간격은 278~315ms와 237~293ms였습니다. 150ms는 요청 사이의 대기입니다. 기존 코드가 완료 확인 후의 대기 5초까지 더하고 있었고 첫 기록은 그 코드만으로 설명할 수 없어, 두 실행의 소요 시간과 파일별 원인 추정을 본문에서 뺐습니다. 기존 원본은 그대로 두었습니다. [수정한 수집기](https://github.com/Munsik/engineering-notes/blob/2e5d92525e55e646b94136f862b22a1c83e11c79/labs/data/segments-and-merge/lab.js)는 모의 시계와 오류 7가지로 검사했습니다. 이어서 격리한 Rancher 9.6.0의 별도 인덱스 두 개에서 각각 문서 4건을 유지하며 세그먼트 4개가 1개로 합쳐지고 마지막 대기 시간이 분리되는지 확인했습니다. 이 검사는 성능 비교에서 제외했습니다.
- **편별 한영 최종 판정 진행 중** · 103쌍의 질문, 반론, 출처 및 [핵심 판단](https://github.com/Munsik/engineering-notes/blob/2e5d92525e55e646b94136f862b22a1c83e11c79/planning/reviews/site-editorial-103.md)을 연결하고 원고와 달랐던 검토표 8행을 수정했습니다. 320px와 1280px에서 한영 왕복 전환 103쌍과 폭별 표 1,196개를 확인했습니다. 링크 251페이지, 공개 페이지 SEO 250개, 번역 기준 125개도 통과했습니다.

최종 한영 본문·표에서 추린 29,321개 구절 중 숫자가 바로 대응되지 않은 구절은 782개, 검색어가 겹치지 않은 구절은 1,260개입니다. 질문·예시와 두 분류에 모두 해당하는 구절이 있어 합산하거나 오류 개수로 해석하지 않습니다. 출처 후보가 검색된 것만으로 모든 사실 문장을 입증할 수 없습니다. 한영 표현이 실제 판단과 예외 처리까지 일치하는지도 전편에 대해 최종 승인하지 않았습니다. 두 항목 모두 미결이므로 여섯 단계의 병합 기준을 유지합니다.

## 0c097da 당시 검토

2026년 12월 20일 · [변경 내역](https://github.com/Munsik/engineering-notes/compare/117de4222144bb2a40a43e7ab7f815f2cd7ee821...0c097da1835ce837bf35d067e357338d645ffa7f) · [편집 검토](https://github.com/Munsik/engineering-notes/blob/0c097da1835ce837bf35d067e357338d645ffa7f/planning/reviews/review-103.md) · [103편의 질문과 판단 기준](https://github.com/Munsik/engineering-notes/blob/0c097da1835ce837bf35d067e357338d645ffa7f/planning/reviews/reader-decisions-103.md) · [GitHub Actions](https://github.com/Munsik/engineering-notes/actions/runs/50558785978)

### 저자 표기

[GitHub 계정](https://github.com/Munsik)과 [프로필 README](https://github.com/Munsik/Munsik)를 대조하고 기존 두 작성자 표기가 같은 계정임을 저자에게 확인했습니다. 원고의 이름은 **Munsik Kim**, 계정 링크는 **[@Munsik](https://github.com/Munsik)**으로 통일했습니다. 한영 README, 홈과 소개, 글 하단의 고지와 인용문, Markdown, 구조화 데이터, 공유 이미지의 이름과 LICENSE의 표기를 맞췄습니다. 기존 라이선스 조건과 커밋 이력은 유지했습니다.

### 한영 9편 수정과 재검증

- [데이터 02](https://github.com/Munsik/engineering-notes/blob/0c097da1835ce837bf35d067e357338d645ffa7f/src/content/docs/data/02-merge-and-force-merge.md)에서 샤드별 동시 병합 수의 기본값을 릴리스 소스와 대조했습니다. 9.4.4와 9.4.5 사이, 9.5.0과 9.5.1 사이에 프로세서 수를 구하는 방식이 달라졌습니다. [데이터 04](https://github.com/Munsik/engineering-notes/blob/0c097da1835ce837bf35d067e357338d645ffa7f/src/content/docs/data/04-shards-and-bulk.md)에는 데이터 스트림 수명 주기의 롤오버 기본값을 확인할 수 있는 소스를 연결했습니다.
- [제조 AIOps](https://github.com/Munsik/engineering-notes/blob/0c097da1835ce837bf35d067e357338d645ffa7f/src/content/docs/ml/anomaly-detection/09-manufacturing-aiops.md)의 정수 변환 설명을 고쳤습니다. [Elasticsearch 9.6.0 시험 두 회](https://github.com/Munsik/engineering-notes/blob/0c097da1835ce837bf35d067e357338d645ffa7f/labs/editorial-103/rounding/README.ko.md)에서 0.8144와 0.8145를 백분율로 바꿔 바로 반올림하면 각각 81%, 81%였지만, 배율 1,000으로 저장한 뒤에는 81%, 82%였습니다. 분석 모델의 성능을 측정한 시험은 아닙니다.
- 이상 탐지 01·04·08은 영향 요인과 실제 원인을 구분했습니다. 접근 통제 01은 동일 권한의 시험 계정, 운영 03은 공개된 RHEL 7 사례의 조건, 보안 01은 같은 연구진의 관련 분석과 분모를 분명히 했습니다.
- [수집 원장과 대조 실험](https://github.com/Munsik/engineering-notes/blob/0c097da1835ce837bf35d067e357338d645ffa7f/labs/editorial-103/delivery/README.ko.md) 및 [다중 노드 ECH 성능 측정](https://github.com/Munsik/engineering-notes/blob/0c097da1835ce837bf35d067e357338d645ffa7f/labs/editorial-103/ech/README.ko.md)의 범위는 아래 117de42 검토에 기록했습니다. 확인 응답을 늦춘 두 회에서 어떤 순번이 다시 처리됐는지 확인했습니다. 당시 응답 기록이 없는 과거 실행은 운영 판단에서 제외했습니다.

### 검사와 미결 사항

로컬 빌드와 251페이지 링크, SEO, 번역 기준 125개, 한영 206개 원고의 핵심 판단과 저자·인용·라이선스 표시를 확인했습니다. 103편의 한영 전환과 표 접근성을 320px·1280px에서 검사하고 마지막 수정 두 편은 다시 검사했습니다. 수집·보안·ML 세 편은 두 언어와 두 화면 폭에서 인용문 및 Markdown 복사와 클립보드 거부 시 대체 표시도 확인했습니다.

글마다 독자가 결정을 바꿀 조건을 묻는 두 번째 질문과 예상 답변을 기록했습니다. 실제 독자 응답을 수집한 결과는 아닙니다. **모든 사실 문장과 원전의 일대일 대조, 편별 적용 기준과 이해도에 대한 최종 판정, [기존 자료 및 제품 화면의 공개 권한](https://github.com/Munsik/engineering-notes/blob/0c097da1835ce837bf35d067e357338d645ffa7f/planning/reviews/asset-sources.md)은 미결입니다.** 저자 확인으로 제삼자 자료의 이용 허락을 대신하지 않습니다. 여섯 단계의 병합 조건은 그대로 유지합니다.

## 117de42 당시 검토

2026년 12월 20일 배포가 끝난 뒤 ECH 9.6.0의 hot 노드 3대에서 다시 측정했습니다. 배포 중 오류가 난 예열 결과는 제외했습니다. [이전 검토 이후 변경](https://github.com/Munsik/engineering-notes/compare/6c882754919977afa50484459cdeda2b6ff2756b...117de4222144bb2a40a43e7ab7f815f2cd7ee821) · [공식 운영 지침 14개 대조](https://github.com/Munsik/engineering-notes/blob/117de4222144bb2a40a43e7ab7f815f2cd7ee821/planning/reviews/production-guidance-103.md) · [검사 실행](https://github.com/Munsik/engineering-notes/actions/runs/50556001414)

### 성능

[데이터 04](https://github.com/Munsik/engineering-notes/blob/117de4222144bb2a40a43e7ab7f815f2cd7ee821/src/content/docs/data/04-shards-and-bulk.md) · [EN](https://github.com/Munsik/engineering-notes/blob/117de4222144bb2a40a43e7ab7f815f2cd7ee821/src/content/docs/en/data/04-shards-and-bulk.md) · [실행 절차](https://github.com/Munsik/engineering-notes/blob/117de4222144bb2a40a43e7ab7f815f2cd7ee821/labs/editorial-103/ech/README.ko.md) · [검산 코드](https://github.com/Munsik/engineering-notes/blob/117de4222144bb2a40a43e7ab7f815f2cd7ee821/labs/editorial-103/ech/check.py)

| 비교 | 관측 | 운영 판단 |
| --- | --- | --- |
| [2만 건 재색인 4쌍](https://github.com/Munsik/engineering-notes/blob/117de4222144bb2a40a43e7ab7f815f2cd7ee821/labs/editorial-103/ech/observations.json) | 1개와 3개의 중앙값은 초당 97,898건과 104,815건. 4쌍 모두 먼저 실행한 쪽이 빨랐음 | 첫 순서와 단일 primary 위치가 겹쳐 노드와 순서를 바꿔 다시 측정 |
| [10만 건 재색인 6쌍](https://github.com/Munsik/engineering-notes/blob/117de4222144bb2a40a43e7ab7f815f2cd7ee821/labs/editorial-103/ech/crossover.json) | 노드마다 두 순서를 실행. 중앙값은 초당 111,984건과 110,134건. 각각 세 번씩 빨랐음 | 세 노드에 33,436건, 33,183건, 33,381건 분산. 원본 읽기를 포함한 1초 미만의 측정으로 지속 처리량을 추정하지 않음 |
| 검색 768건 | 2개 복제본이 384건 중 258건을 처리. 복제본 0개와 2개에서 개별 p95는 모두 4ms | 48건 묶음의 중앙값은 사본 교체 전 40 대 34ms, 교체 후 33.5 대 34ms. 분산 효과와 개별 응답 시간을 구분 |

직접 보낸 5,000건짜리 벌크 8회 중 7회에서 응답의 `took`이 0ms여서 속도 계산에서 제외했습니다. 두 시험의 전용 인덱스를 정리한 뒤 잔여 인덱스가 없고 클러스터가 green인 것을 확인했습니다.

### 수집 경로

[수집 03](https://github.com/Munsik/engineering-notes/blob/117de4222144bb2a40a43e7ab7f815f2cd7ee821/src/content/docs/ingest/03-no-gap-ingest.md) · [EN](https://github.com/Munsik/engineering-notes/blob/117de4222144bb2a40a43e7ab7f815f2cd7ee821/src/content/docs/en/ingest/03-no-gap-ingest.md) · [실험 조건과 기존 기록 대조](https://github.com/Munsik/engineering-notes/blob/117de4222144bb2a40a43e7ab7f815f2cd7ee821/labs/editorial-103/delivery/README.ko.md) · [원장 검산](https://github.com/Munsik/engineering-notes/blob/117de4222144bb2a40a43e7ab7f815f2cd7ee821/labs/editorial-103/delivery/ledgers.py)

- Rancher Desktop의 새 대조군 4회와 정상 종료 10회 모두 송신 4,000건, 저장 4,000건입니다. 정상 종료 시 Filebeat의 출력 total 4,130과 failed 130은 저장 문서 수와 구분합니다.
- 확인 응답을 3초 대기 시간보다 긴 5초 동안 지연했습니다. 첫 수신기가 처리한 0~129번을 두 번째 수신기가 다시 처리했습니다. 자동 ID 대조 2회 모두 최종 4,130건, 같은 인덱스에 고정 ID로 다시 쓴 2회 모두 4,000건입니다. 입력 시각, 본문, 경로, 작업 순번, 문서 ID를 대조했습니다.
- 과거 중지 2회차는 1,950~2,079번의 반복까지 확인했습니다. 원래 응답과 문서 ID가 남아 있지 않아 해당 결과를 전환 판단에서 제외했습니다. 아래 과거 검토 기록보다 새 통제 실험을 우선합니다.
- 원장을 남긴 16회의 송신 64,000행, 저장 64,260행을 PR에 보존했습니다. 최초 예비 시험 4회는 별도 요약입니다. 저장소에서 `python3 -B labs/editorial-103/delivery/check.py`로 다시 검산할 수 있습니다.

### 반영 범위와 미결 사항

보안 36편을 포함한 103쌍을 대상으로 운영 지침 관련 표현을 찾고, 적용 조건과 실측을 재검토해 한영 11쌍을 수정했습니다. [감사 이벤트와 요청 ID 실험](https://github.com/Munsik/engineering-notes/blob/117de4222144bb2a40a43e7ab7f815f2cd7ee821/labs/editorial-103/correlation/README.ko.md), 쓰기 중 강제 병합 권고 철회, kNN 평균과 p99 재계산, Kibana 운영·메모리·경보·보고서 설정의 적용 범위를 포함합니다.

빌드, 251개 페이지 링크, 공개 HTML 250개와 사이트맵, 번역 기준 125개, 한영 206개 원고의 핵심 판단과 언어 전환, 표 스크롤 및 수치 재계산을 확인했습니다. 추가 수정한 두 쌍은 다시 빌드하고 PC와 모바일에서 재검사했습니다.

[과거 캡처 문서](https://github.com/Munsik/engineering-notes/blob/117de4222144bb2a40a43e7ab7f815f2cd7ee821/planning/reviews/asset-sources.md)에서 파일명 37개를 찾았지만 외부 공개 허가를 확인할 수 없었습니다. 문장별 원전 확인과 독자 이해도 검증 등 미확인 항목이 남아 있습니다. 6개 조건은 모두 열어 두고 Draft를 유지합니다.

---

## 6c88275 당시 검토

[3c5392d 이후 변경](https://github.com/Munsik/engineering-notes/compare/3c5392dbab77b9f6f1803987d33b2fc595a58a67...6c882754919977afa50484459cdeda2b6ff2756b) · [수치 688줄 검토 기록](https://github.com/Munsik/engineering-notes/blob/6c882754919977afa50484459cdeda2b6ff2756b/planning/reviews/numeric-688.md) · [103편 원전 대조](https://github.com/Munsik/engineering-notes/blob/6c882754919977afa50484459cdeda2b6ff2756b/planning/reviews/sources-103.md) · [보안 36편](https://github.com/Munsik/engineering-notes/blob/6c882754919977afa50484459cdeda2b6ff2756b/planning/reviews/security-editorial-01-36.md) · [그림 70개](https://github.com/Munsik/engineering-notes/blob/6c882754919977afa50484459cdeda2b6ff2756b/planning/reviews/asset-sources.md) · [GitHub Actions](https://github.com/Munsik/engineering-notes/actions/runs/50512679660)

2026년 12월 20일 검토에서 **12편의 한영 본문 24개와 데이터·검색 목차 4개**를 더 고쳤습니다. 변경 05·06, 데이터 03·04, 탐지 02, 수집 03·06, ML 09·10, 검색 04·05·10입니다. 번역 기준 커밋만 바뀐 파일은 본문 변경 편수에서 뺐습니다. 아래 이전 기록과 중복 집계하지 않습니다.

| 확인한 문제 | 근거와 변경 |
| --- | --- |
| 저장량과 처리량 | [원본 80행과 35행](https://github.com/Munsik/engineering-notes/blob/6c882754919977afa50484459cdeda2b6ff2756b/labs/editorial-103/recompute.py)을 다시 계산했습니다. 9.5.5에서 5,000건씩 보낸 20개 primary의 처리량은 1개 대비 1회차에 12.0% 낮았고 2회차에는 2.0% 높았습니다. [Rancher Desktop의 9.6.0 Basic 두 회차](https://github.com/Munsik/engineering-notes/tree/6c882754919977afa50484459cdeda2b6ff2756b/labs/editorial-103/bulk)에서도 실행 순서를 뒤집자 순위가 바뀌었습니다. 요청 왕복 시간 합으로 계산한 값이며 단일 원인을 확정하지 않았습니다. |
| 수집과 알림 | [보관한 원본](https://github.com/Munsik/engineering-notes/blob/6c882754919977afa50484459cdeda2b6ff2756b/labs/editorial-103/outcomes.py)에서 집계한 500 EPS 중지 2회차는 위 재검토에서 전환 판단 근거로 사용하지 않기로 했습니다. 과거 처리량 표는 삭제했습니다. 경보 153건과 호출 150건의 차이를 전달 실패로 세지 않습니다. 근거가 없는 미일치 106건과 그 분해도 뺐습니다. |
| 검색과 변경 관리 | [ECH 9.6.0 응답 15건](https://github.com/Munsik/engineering-notes/tree/6c882754919977afa50484459cdeda2b6ff2756b/labs/editorial-103/nori)에서 네 분석기의 토큰과 세 모드의 위치를 순서를 바꿔 두 번 비교했습니다. 9.5.7의 ‘폰’ 단독 standard 문서 수는 원본에 없어 미확인으로 남겼습니다. 동의어 누락 시 배포 판단, 평가 대상 184건과 216건, 9.4의 실험 단계 API와 9.5 GA 전환을 구분했습니다. |
| ML 조사와 승인 | [ML 09](https://github.com/Munsik/engineering-notes/blob/6c882754919977afa50484459cdeda2b6ff2756b/src/content/docs/ml/anomaly-detection/09-manufacturing-aiops.md)에서 trace ID가 가리키는 요청과 장애 원인을 구분했습니다. [과거 작업 확인](https://github.com/Munsik/engineering-notes/blob/6c882754919977afa50484459cdeda2b6ff2756b/labs/anomaly-detection/operating-loop/results/agent-recheck.json)에서 남은 작업은 0건이었습니다. ML 10의 미복원 처리 건수·점수·대기 시간은 삭제하고 실시간 전환과 개별 작업 정리를 별도 승인으로 분리했습니다. |
| 원문 표시와 영문판 | 화면과 Markdown의 인용 정보, 한국 시간 기준 발행·수정일, 그림 별도 고지를 확인하도록 [검사](https://github.com/Munsik/engineering-notes/blob/6c882754919977afa50484459cdeda2b6ff2756b/scripts/check-seo.mjs)를 추가했습니다. 14개 커밋에서 한영 수정 이력을 대조해 61개 영어 페이지의 translatedFrom을 대응 원문 커밋으로 갱신했습니다. |

### 확인 범위

- [고정 원고 대조](https://github.com/Munsik/engineering-notes/blob/6c882754919977afa50484459cdeda2b6ff2756b/labs/editorial-103/review_lines.py)에서 수치 후보 57쌍 688줄 중 67줄이 바뀌거나 삭제됐고 621줄은 같았습니다. 변경 줄 수는 사실 검증 통과 건수가 아닙니다.
- 한영 코드 블록은 각 392개입니다. 217개는 동일했고 48개는 주석·공백을 정리하면 같았습니다. 흐름도 85개와 나머지 42개는 번역된 설명·문구·예시·프롬프트 등이 포함되어 있어 실행 동등성의 일괄 판정을 보류합니다.
- GitHub 외 기본 URL 470개 중 464개에서 HTTP 200을 확인했습니다. 403인 여섯 곳은 공개 원문·초록·미리보기 범위를 명시했습니다. 저장소 링크 428개는 PR 트리 또는 지정한 Git 객체에 대조했습니다.
- Chromium에서 103편의 한국어 → 영어 → 한국어 이동을 320px와 1280px에서 확인했습니다. 보안 핵심 판단 216건, Elastic 진입 268건을 확인했고, 가로로 긴 표는 마지막 열까지 스크롤했습니다. 수정이 이어진 글은 별도로 재검사했습니다.
- 최종 6c88275에서 빌드, 251페이지 링크, 250개 공개 HTML·사이트맵, 원고 206개의 핵심 판단·인용·날짜, 618개 관련 링크, 저장한 실험 결과 검산을 통과했습니다. 영어 125개가 각각 참조하는 한국어 Git 파일이 현재 원고와 일치하고 오래된 번역 경고가 없습니다. 언어 전환과 원고 진입을 변경한 12쌍에서 다시 확인했습니다. [GitHub Actions](https://github.com/Munsik/engineering-notes/actions/runs/50512679660) 통과했습니다. 빌드에는 ES|QL 일부 코드 블록의 일반 텍스트 표시, 500 kB 초과 번들, 기본 404 페이지 경고가 남습니다. 404 HTML의 제목과 본문은 생성됐습니다.

### 남아 있는 병합 조건

1. 대표 근거 외의 사실 문장·예제·기능 상태와 구독 조건, 제한된 원문에 의존하는 설명을 편별로 검토해야 합니다.
2. 접근 03의 과거 감사 이벤트 전체와 검색 11의 조회 구간별 대응 ID가 없어 당시 사건을 복원하지 못했습니다. 새 시험을 과거의 증거로 쓰지 않았습니다. 남아 있는 비교는 입증 범위와 재실행 조건을 계속 대조해야 합니다.
3. 보안 36편을 포함한 전체의 한영 권고 강도, 반례 및 초독자 실습 이해도와 글별 적용 기준을 최종 판정해야 합니다.
4. 이미지 이력과 권리 고지는 확인했지만 직무저작물·공동 기여·제품 화면의 공개 권한은 Git 기록만으로 확인할 수 없습니다.

모든 항목이 충족되기 전에는 위 여섯 칸을 체크하지 않습니다. 병합·배포하지 않았습니다. 이후 병합할 때는 번역이 참조하는 커밋을 보존하기 위해 merge commit 방식을 권합니다.

---

<details>
<summary>3c5392d 및 이전 검토 이력</summary>

## 3c5392d 당시 검토

[이번 변경 전체](https://github.com/Munsik/engineering-notes/compare/618ed682fe6ad17e6d4b86b30d09a2e465df379e...3c5392dbab77b9f6f1803987d33b2fc595a58a67) · [103쌍별 원전 및 수치 검토 위치](https://github.com/Munsik/engineering-notes/blob/3c5392dbab77b9f6f1803987d33b2fc595a58a67/planning/reviews/evidence-recheck.md) · [보안 재심](https://github.com/Munsik/engineering-notes/blob/3c5392dbab77b9f6f1803987d33b2fc595a58a67/planning/reviews/security-editorial-01-36.md) · [GitHub Actions](https://github.com/Munsik/engineering-notes/actions/runs/50505383578)

618ed68 이후 7개 커밋으로 **39편의 한국어와 영어 원고 78개**를 추가로 고쳤습니다. 보안 34편, 데이터 설계 3편, 검색 1편, 이상 탐지 1편입니다. 455292c 이후 누적 수정은 중복을 빼면 71편입니다. 아래 이전 검토의 수치와 합산하지 않습니다.

| 영역 | 확인한 결과와 반영한 판단 |
| --- | --- |
| [보안 36편](https://github.com/Munsik/engineering-notes/blob/3c5392dbab77b9f6f1803987d33b2fc595a58a67/labs/editorial-103/policy.py) | 실습과 후속 사례를 재실행해 저장된 답을 대조했습니다. 03~36의 NIST 통제 요구와 사례별 가정을 구분하고 04·05·12·21·22의 판단 흐름을 고쳤습니다. 합성 사례로 실제 사고에서의 탐지 성능을 추정하지 않습니다. |
| [데이터 01·04·07](https://github.com/Munsik/engineering-notes/blob/3c5392dbab77b9f6f1803987d33b2fc595a58a67/labs/editorial-103/tsds/README.md) | Rancher Desktop에서 격리한 Elasticsearch 9.6.0 Basic 노드 두 대를 순차 실행했습니다. 두 회차 모두 Bulk HTTP 200 안에 201·409·409·201·201·400이 섞였습니다. 같은 시계열과 시각에서 값을 10에서 25로 바꿔 다시 보내도 충돌했습니다. 저장량과 처리량은 [기존 자료](https://github.com/Munsik/engineering-notes/blob/3c5392dbab77b9f6f1803987d33b2fc595a58a67/labs/editorial-103/storage.py)에서 회차별로 검산했습니다. |
| [검색 11](https://github.com/Munsik/engineering-notes/blob/3c5392dbab77b9f6f1803987d33b2fc595a58a67/labs/editorial-103/trace-thresholds/README.md) | 별도의 9.6.0 Basic 노드 두 대에서 ES\|QL 조건 14개를 두 번 확인했습니다. 오류 두 건은 공식 예제의 `> 5`를 통과하지 않습니다. [ECH에 적용한 조건](https://github.com/Munsik/engineering-notes/blob/3c5392dbab77b9f6f1803987d33b2fc595a58a67/labs/search/agent-traces/rules.console)은 `> 0`이었습니다. 필터 재실행, 경보 생성, 실제 통지는 별도입니다. |
| [ML 11](https://github.com/Munsik/engineering-notes/blob/3c5392dbab77b9f6f1803987d33b2fc595a58a67/labs/anomaly-detection/many-jobs/README.md) | 9.5.5에서 494개 중 480개를 재할당한 관측과 첫 시도의 도구 시간 초과를 복원했습니다. 96초와 124초는 탐지 중단 시간이 아닙니다. ECH와 로컬 9.6.0의 분리·통합 메모리 배율도 각각 두 회차씩 다시 계산했습니다. 공유 ECH의 ML 서비스를 중단하지 않았습니다. |

**검사 결과** · 103쌍과 목차 14쌍, 관련 글 링크 618개, 기존 제목 앵커 2,140개를 확인했습니다. 각 글에는 핵심 판단이 한 번씩 있습니다. 320px와 1,280px에서 전편 언어 전환을 양방향으로 완료했습니다. 초기 로딩에서 보이는 한영 표 1,190개(Elastic 1,006개, 보안 184개)를 각 폭에서 확인했습니다. 가로 스크롤이 필요한 표는 각각 396개와 2개였고, 끝까지 이동할 수 없는 표는 없었습니다. [화면·예제 대조](https://github.com/Munsik/engineering-notes/blob/3c5392dbab77b9f6f1803987d33b2fc595a58a67/labs/editorial-103/check_pairs.py)는 이미지 70개의 양쪽 참조와 언어별 코드 블록 392개의 종류와 순서를 확인합니다. [3c5392d의 CI](https://github.com/Munsik/engineering-notes/actions/runs/50505383578)와 로컬 빌드·SEO·내부 링크·번역·보관 결과 검사가 통과했습니다. 공개 HTML 250개와 사이트맵 URL 250개가 일치했습니다. 글 206개에서 JSON-LD의 발행일과 수정일을 Git 최초 추가·최종 변경 이력과 대조했고 저자와 본문 라이선스도 확인했습니다.

**남아 있는 확인** · [원전 대조표](https://github.com/Munsik/engineering-notes/blob/3c5392dbab77b9f6f1803987d33b2fc595a58a67/planning/reviews/sources-103.md)와 편별 기록은 모든 사실 문장의 검증을 보증하지 않습니다. 57편의 688줄은 숫자 표기가 연결 자료와 다른 후보입니다. 계산·반올림·예시도 포함하므로 오류 건수로 해석하지 않습니다. 과거 ECH 감사 원문과 일부 호출 ID를 복원하지 못해 결론을 좁힌 부분, 제3자 자료의 사용 조건, 한영 권고 강도와 독자의 반례 이해 여부는 최종 심사를 남겼습니다. 54개 기준의 편별 판정이 모두 끝나기 전까지 여섯 단계에 완료 표시를 하지 않습니다.

## 수집 01·07·08 이전 검토 · 618ed68

[변경 내역](https://github.com/Munsik/engineering-notes/commit/618ed682fe6ad17e6d4b86b30d09a2e465df379e) · [보관 자료 검산](https://github.com/Munsik/engineering-notes/blob/618ed682fe6ad17e6d4b86b30d09a2e465df379e/labs/field-validation/report.py) · [편별 근거와 미결 범위](https://github.com/Munsik/engineering-notes/blob/618ed682fe6ad17e6d4b86b30d09a2e465df379e/planning/reviews/evidence-recheck.md) · [CI](https://github.com/Munsik/engineering-notes/actions/runs/50500737598)

455292c 이후 누적 **38편의 한영 원고 76개**를 수정했습니다. 이번 세 편은 기존 Rancher 원본을 다시 계산했습니다. 새 클러스터 실험은 없었습니다.

- **수집 01** · 2회차 Kafka와 메모리 큐의 마지막 두 조회 구간이 겹칩니다. 전량 확인 순서만으로 실제 완료 순위를 정할 수 없습니다.
- **수집 07** · 16,000건당 CPU 시간은 두 회차 모두 throughput이 balanced보다 짧았습니다. 평균 사용률, 총 CPU 시간과 업무 지연을 분리했습니다. 큐 용량 예시의 바이트 단위와 직렬화 배수도 명시했습니다.
- **수집 08** · 교체 조건을 처음 충족한 시점에 기록과 검색 건수는 19·20·16·15건 차이가 났습니다. 최종 순번 1,044개를 대조했을 때 누락과 중복은 없었습니다.

618ed68에서 양쪽 언어별 표 10행을 원본과 대조했습니다. 전체 103쌍의 핵심 판단·링크·번역 및 빌드·SEO 검사와 GitHub Actions가 통과했습니다. 수집 8쌍의 언어 전환과 표 104개를 320px와 1,280px에서 확인했습니다. 한영 외부 링크는 GitHub 외 기본 URL 466개 중 460개가 HTTP 200이었고 6개는 기존 403 기록과 같습니다.

숫자 문자열 비교 대상은 57편 698줄입니다. 새 환산값과 소수 자릿수 차이도 포함하므로 오류 수나 미완료 건수로 쓰지 않습니다. [수집 01의 조회 구간](https://github.com/Munsik/engineering-notes/blob/618ed682fe6ad17e6d4b86b30d09a2e465df379e/src/content/docs/ingest/01-choose-collector.md#L114), [07의 CPU 시간](https://github.com/Munsik/engineering-notes/blob/618ed682fe6ad17e6d4b86b30d09a2e465df379e/src/content/docs/ingest/07-collector-sizing.md#L148), [08의 관측 차이](https://github.com/Munsik/engineering-notes/blob/618ed682fe6ad17e6d4b86b30d09a2e465df379e/src/content/docs/ingest/08-fleet-at-scale.md#L104)는 보관 원본으로 확인했습니다. 전체 원고의 문장별 근거, 필요한 재실측, 독자 관점과 한영 의미 일치에 대한 최종 판정은 아직 남아 있습니다.

## 12월 19일 이전 검토 · 713c579

[원고·근거 대조표](https://github.com/Munsik/engineering-notes/blob/713c579f49a51d5c860642f64f2ac768b1d07770/planning/reviews/evidence-recheck.md) · [원전 확인 범위](https://github.com/Munsik/engineering-notes/blob/713c579f49a51d5c860642f64f2ac768b1d07770/planning/reviews/sources-103.md) · [변경 내역](https://github.com/Munsik/engineering-notes/compare/455292c...713c579f49a51d5c860642f64f2ac768b1d07770) · [CI](https://github.com/Munsik/engineering-notes/actions/runs/50497581079)

455292c 이후 보안 36편을 포함한 한영 103쌍을 점검하고 **35편의 한영 원고 70개**를 수정했습니다. 아래 2차 재심의 30편이 포함됩니다. 713c579에서 GitHub Actions, 로컬 빌드·SEO·링크·번역·실험 검사가 통과했습니다. 7dc514f에서 전체 103쌍의 모바일과 데스크톱 언어 전환을 확인하고, 마지막 수정 후 접근 제어 컬렉션을 다시 확인했습니다. 편집 승인은 보류합니다.

- **접근 제어 03** · [검사 코드](https://github.com/Munsik/engineering-notes/blob/713c579f49a51d5c860642f64f2ac768b1d07770/labs/editorial-103/audit/verify.py)에서 두 회차의 20번째 검색을 다시 확인했습니다. 동일 요청 ID에 허용 이벤트 두 건이 남았고 응답에는 문서 한 건이 있었습니다. 권한 허용, 문서 반환, 실제 열람을 구분하도록 도입과 핵심 판단을 맞췄습니다.
- **검색 11** · ECH 9.6.0에서 [기존 기록을 재집계](https://github.com/Munsik/engineering-notes/blob/713c579f49a51d5c860642f64f2ac768b1d07770/labs/search/agent-traces/results/recheck-9.6.0.json)했습니다. 두 규칙은 처음 5회에 각각 1회 새 경보를 만들었습니다. 활성 53회와 54회, 복구 각 1회를 확인했습니다. 경보 문서 시각과 이벤트 기록 시각을 구분했습니다. 통지 동작은 없었습니다. 기존 trace 스트림은 조회되지 않았습니다. 남은 로그 20건으로 대시보드와 3일 집계의 25건 차이를 설명할 수 없습니다. 모델 호출을 새로 실행하지 않았습니다.
- **운영 03·05·06** · [두 셸의 종료 코드](https://github.com/Munsik/engineering-notes/blob/713c579f49a51d5c860642f64f2ac768b1d07770/labs/operations/exit-status.sh)가 두 번 모두 같았습니다. keepalive 설정으로 연결이 보장된다는 표현을 수정했습니다. Kibana 9.6의 search:timeout 1,200,000ms는 공식 문서와 ECH 설정 화면에서 확인했습니다. 실제 요청의 종료 시간을 재지는 않았습니다.
- **검색 02** · 캐시 누적 추가와 현재 보유 건수를 바로잡았습니다. 조건별 시간 순서가 회차에 따라 뒤집혔습니다. [실험 6종 검산](https://github.com/Munsik/engineering-notes/blob/713c579f49a51d5c860642f64f2ac768b1d07770/labs/search/query-dsl/verify_saved.py)과 원래 코드를 바탕으로 300회 조회와 101회 프로파일 측정을 분리했습니다.
- **출처** · 저장소 경로 415개를 대조했습니다. 직접 HTTP 403으로 응답한 6개 자료도 공개 범위에서 다시 읽었습니다. Red Hat 해결 본문과 유료 논문 전문은 검증 근거에 포함하지 않았습니다.

**최신 수치 표기 대조** · 이전 고정 원고 31b7b03의 57편 702줄에서 713c579의 57편 694줄로 바뀌었습니다. 원문에 같은 숫자 문자열이 없는 후보로, 검산한 환산값도 포함합니다. 남은 오류 건수로 쓸 수 없습니다. 위치가 달라진 세 쌍은 다음과 같습니다.

| 글 | 한글 줄 | 영문 줄 |
| --- | --- | --- |
| 운영 03 | [16, 42, 111, 114, 123, 173](https://github.com/Munsik/engineering-notes/blob/713c579f49a51d5c860642f64f2ac768b1d07770/src/content/docs/operations/03-node-failure-triage.md#L16) | [13, 39, 108, 111, 120, 170](https://github.com/Munsik/engineering-notes/blob/713c579f49a51d5c860642f64f2ac768b1d07770/src/content/docs/en/operations/03-node-failure-triage.md#L13) |
| 검색 02 | [54, 269, 275, 276, 277, 278, 280](https://github.com/Munsik/engineering-notes/blob/713c579f49a51d5c860642f64f2ac768b1d07770/src/content/docs/search/02-query-dsl.md#L54) | [51, 266, 272, 273, 274, 275, 277](https://github.com/Munsik/engineering-notes/blob/713c579f49a51d5c860642f64f2ac768b1d07770/src/content/docs/en/search/02-query-dsl.md#L51) |
| 검색 11 | [178](https://github.com/Munsik/engineering-notes/blob/713c579f49a51d5c860642f64f2ac768b1d07770/src/content/docs/search/11-agent-traces.md#L178) | [171](https://github.com/Munsik/engineering-notes/blob/713c579f49a51d5c860642f64f2ac768b1d07770/src/content/docs/en/search/11-agent-traces.md#L171) |

**미결** · 모든 사실의 원전과 적용 조건, 과거 원본이 없는 범위, 한영 글별 판단·반례·독자 이해도 재심을 종결하지 않았습니다. 자동 검사 통과를 편집 승인으로 간주하지 않습니다.

## 12월 19일 2차 재심 당시 기록 · 4e65fce

[편별 원전·수치 대조 위치와 미결 조건](https://github.com/Munsik/engineering-notes/blob/4e65fce685680e0c771e79a3a4373c7e81feda47/planning/reviews/evidence-recheck.md) · [실험과 재현 절차](https://github.com/Munsik/engineering-notes/tree/4e65fce685680e0c771e79a3a4373c7e81feda47/labs/editorial-103) · [455292c 이후 변경](https://github.com/Munsik/engineering-notes/compare/455292c...4e65fce685680e0c771e79a3a4373c7e81feda47) · [GitHub Actions](https://github.com/Munsik/engineering-notes/actions/runs/50495272899)

이번에 103편의 한영 짝과 근거 위치를 재점검하고 30편의 두 언어 원고를 추가로 수정했습니다. 새로 확인한 범위는 다음과 같습니다.

- 접근 제어 03에서 계정과 인덱스 조건만으로 조회의 감사 기록도 빠지는 경우를 재현했습니다. 쓰기 동작까지 제한해도 인덱스 정보가 없는 bulk 이벤트가 남았습니다. 요청 본문을 수집할 때 필요한 인증 이벤트도 바로잡았습니다.
- 수집 05에서 20,000건 예제를 다시 만들고 7,000건 반례를 추가했습니다. 검색 03에서 입력이 없을 때 조건부 건수 0과 합계 null이 갈리는 경우를 확인했습니다. 데이터 03과 수집 02는 8,191자와 8,192자의 검색 결과를 비교했습니다.
- 데이터 01·02·05·06·07은 원본 바이트, 매퍼 추정치, 병합 분모와 캐시 통계를 검산했습니다. 로컬 왕복 시간과 ECH 서버 시간을 직접 비교한 해석을 철회했습니다. 변경·수집 등의 원고에서 출처를 제시할 수 없는 현장 수치를 삭제했습니다.
- ML의 구독과 작업별 예외 조건, 검색 06·09의 요청·토큰 한도와 권한별 비교를 수정했습니다. 보안 10·28은 두 회차에서 라벨 하나를 바꿨을 때 달라지는 오탐과 누락을 계산했습니다. 제공된 합성 라벨 18건이 실제 사건과 일치한다는 검증은 아닙니다.

**실행 범위** · Rancher Desktop의 격리된 Elasticsearch 9.6.0 trial 단일 노드에서 세 시험을 각각 두 번 실행했습니다. 준비 요청을 포함해 응답 188건과 별도 감사 이벤트 68건을 확인했습니다. 이 시점의 ECH 인증 문제는 이후 해소됐습니다. 재조회 결과는 위에 기록했습니다. 과거 원시 감사 이벤트와 호출 ID가 없는 집계는 복원으로 표시하지 않았습니다.

**남은 확인** · 숫자 표기 대조에서 한영 57편 702줄을 찾았습니다. 여기에는 단위 환산과 반올림으로 검산을 마친 줄도 포함됩니다. 이 숫자는 오류나 남은 사실 문장의 개수가 아닙니다. 전체 원고의 개별 사실·원전 절·적용 버전·구독과 배포 조건, 재실측이 필요한 ECH 기록, 독자 관점의 한영 재심을 모두 종결할 때까지 위 여섯 항목을 열어 둡니다.

**기술 검사** · 빌드, SEO, 내부 링크, 번역, 기존 실험 재생과 새 판정식이 통과했습니다. 한영 103쌍을 폭 320px와 1,280px에서 전환했고, 마지막 수치 수정 뒤 데이터 7쌍을 다시 검사했습니다. GitHub Actions는 4e65fce에서 통과했습니다.

## 12월 19일 이전 검토 · 455292c

[최신 103편 원전 대조표](https://github.com/Munsik/engineering-notes/blob/455292cf695bc8c3b4d030451de93aec558c8a00/planning/reviews/sources-103.md) · [실측 원본과 재현 절차](https://github.com/Munsik/engineering-notes/tree/455292cf695bc8c3b4d030451de93aec558c8a00/labs/editorial-103) · [d4a5611 이후 변경](https://github.com/Munsik/engineering-notes/compare/d4a5611...455292cf695bc8c3b4d030451de93aec558c8a00)

한국어 103편과 영어 103편에서 주요 판단과 원전을 대조하고 그중 31편의 두 언어 원고를 추가로 고쳤습니다. 대조표에는 편별로 확인한 범위를 표시했습니다. 모든 문장을 검증했다는 판정은 보류합니다.

- **새 실행** · 격리한 Elasticsearch 9.6.0 trial 단일 노드에서 7개 실험을 새 환경으로 두 번씩 실행했습니다. 준비와 진단을 포함한 392개 HTTP 응답의 판정식을 재검사했습니다. 이전 두 회차 140개는 이 수에 포함하지 않았습니다.
- **UDP 수집** · 원본을 재확인할 수 없는 두 경로의 예전 손실률과 손실 위치 추정을 삭제했습니다. 새 Linux 루프백 시험에서 버퍼별로 64건을 두 번씩 보냈습니다. 기존 Filebeat 중단 시험에서는 초과 사본 1,600건이 누락을 가린다는 점을 순번으로 대조했습니다.
- **감사와 집계** · 요청 ID가 없는 두 이벤트가 잘못 연결되는 경우, 주소별로 분산된 실패 집계, 인덱스 이름을 펼친 뒤의 행 수, 판정 중복으로 바뀐 경보 분모를 재현했습니다. 한영 예제와 Console 쿼리를 맞췄습니다.
- **운영과 데이터** · PIT 정렬값 일부를 누락했을 때 HTTP 200과 빈 페이지가 함께 나온 사례, ML 작업이 할당되지 않은 상태, 삭제 요청 수와 내부 삭제 표시의 차이, 반복 병합 후 추가 스냅샷 전송량이 0인 조건을 반영했습니다.
- **보안** · 36편의 합성 실습과 13개 추가 대조를 재실행했습니다. 03~36의 첫 실습 중 230건은 별도 판정식으로 확인했습니다. 10·28의 18건은 제공된 정답의 전사만 대조했습니다. NIST 통제 식별자·제목 대조가 실제 통제의 효과를 보장하지는 않습니다.
- **검색과 AI** · NIST trec_eval로 검색 12의 두 회차 순위를 다시 채점해 평균 128개를 대조했습니다. 검색 10·11의 저장된 집계를 검산하고, 근거 없는 모델별 차이 설명을 삭제했습니다. 새 ECH 배포와 유료 모델 호출은 수행하지 않았습니다.

**남은 판정** · 두 언어의 모든 사실 문장과 수치에 대한 원전 절·버전·기능 단계·배포 형태·구독 조건별 대조, 기존 기록으로 재구성할 수 없는 비교의 추가 실측 또는 삭제, 모든 작성 지침별 적용 여부와 독자 관점의 재심이 남았습니다. 과거 ECH 감사 원문이나 대화별 호출 ID가 없는 경우 해당 관측을 복원했다고 보지 않습니다. 미확인 항목이 있어 여섯 단계를 열어 둡니다.

**455292c 기술 검사** · [GitHub Actions](https://github.com/Munsik/engineering-notes/actions/runs/50490629171)와 같은 리비전의 로컬 빌드, 내부 링크 251페이지, SEO·사이트맵 250개, 한국어·영어 206개 페이지의 핵심 판단·인용·권리 표시가 통과했습니다. 앞서 빌드 중 커밋이 바뀌어 수정 시각이 달랐던 검사는 단일 커밋으로 다시 실행했습니다. 추가 수정한 영문 31편의 `translatedFrom`이 가리키는 한국어 원고를 현재 파일과 직접 비교했고 모두 같았습니다. 기존 절 주소 2,140개와 이전 제목 82개를 확인했습니다. Chromium에서 Elastic 도입 링크 268건, 보안 핵심 판단 216건, 검색 12 실습 8건과 인용·권리 영역 4건을 재확인했습니다. 이 검사로 사실 문장이나 초독자 이해도까지 승인한 것은 아닙니다.

## d4a5611 시점의 검토 기록

[추가 변경 내역](https://github.com/Munsik/engineering-notes/compare/5f8b4aa...d4a5611)에서 데이터 02, 운영 03, 검색 06·10·11에 한영 정정 안내를 넣었습니다. 한국어 제품 용어와 한영 소제목 82곳을 정리하고 기존 절 주소를 보존했습니다. 103편의 검토표에서 두 언어 원고 206개가 각각 한 번씩 연결되고, 각 쌍의 외부 Markdown 링크 대상 집합이 일치함을 확인했습니다.

d4a5611 로컬 빌드에서 링크 251페이지, SEO·사이트맵 250개, 핵심 판단·인용·권리 표시 206개와 번역 상태를 검사했습니다. 변경 전 2,140개 절 주소가 각각 한 번씩 남아 있으며, 제목이 바뀐 82곳의 이전 주소를 320px와 1280px에서 열어 모두 해당 절로 연결되는지 확인했습니다. Elastic 도입 링크 268건, 보안 핵심 판단 216건, 검색 12 실습 8건과 저장된 실험 결과 검사가 통과했습니다. [d4a5611 GitHub Actions 검사](https://github.com/Munsik/engineering-notes/actions/runs/50485913653)는 기술 검사 결과만 보여 줍니다.

**보류 중인 항목**은 원고의 사실 문장·수치와 원전의 해당 절 대조, 본문에서 전제한 기능 단계·배포 형태·라이선스 확인, 기존 실험의 근거가 부족한 경우 재실측 및 수정, 한영판의 판단과 독자 이해도 재심입니다. 적용 항목의 미결이 0건이라는 증거가 갖춰질 때까지 위 여섯 단계를 완료로 표시하지 않습니다.

## 병합 전 검토 범위

보안 36편과 Elastic 67편의 한국어·영어 원고를 모두 수정했습니다. [103편 검토표](https://github.com/Munsik/engineering-notes/blob/d4a5611d24bde0abe644b54b3dad0de0b97e119c/planning/reviews/review-103.md)에 편별 반론, 근거, 새 실행 범위와 보류한 해석을 기록했습니다. [이전 PR 상태와의 차이](https://github.com/Munsik/engineering-notes/compare/7e52ab2...5f8b4aa)를 따로 볼 수 있습니다.

- 홈의 보안·Elastic 진입점, 경보 공백을 추적하는 6단계 경로, 저자와 언어별 최초 발행일, 인용 복사, HTML·Markdown·JSON-LD의 CC BY 4.0 표시를 유지했습니다. 코드와 실험의 MIT 고지는 그대로입니다.
- 일반화한 도입을 구체적인 결정으로 바꾸고 보안 글에는 어떤 기록이 결론을 바꾸는지 보완했습니다. 핵심 판단은 언어별 한 번씩 둡니다. 검색 12 실습은 예상한 뒤 결과를 보고 입력 범위를 바꾸거나 초기화할 수 있습니다.
- 데이터 02의 디스크 사용률 방향과 운영 03의 배포판별 적용 조건을 바로잡았습니다. 검색 10의 반복 채점 범위와 모델별 토큰·청구비 구분, 검색 11의 경보 유지와 발송 횟수를 수정했습니다.

## 5f8b4aa 시점의 실측과 기존 자료 대조

- [실험 코드와 두 회차 원본](https://github.com/Munsik/engineering-notes/tree/5f8b4aa9a051e1370a62b827e271741c8156d511/labs/editorial-103)에 Rancher Desktop의 Elasticsearch 9.6.0 trial 단일 노드 시험을 남겼습니다. 새 컨테이너마다 70개 요청을 실행해 **14편에 관련된 일부 동작**을 확인했습니다. 각 회차에 예상된 HTTP 400 세 건을 포함합니다.
- 보안 36편의 합성 실습과 추가 반례 13편을 각각 두 번 실행했습니다. 21·28의 업무 기준과 규칙 판정이 다른 사례도 보존했습니다. 실제 운영 보안 통제나 예약 SIEM 룰을 새로 실행한 결과로 해석하지 않습니다.
- 나머지 Elastic 53편은 기존 실험과 문서를 근거로 검토했습니다. 기존 25편 수치와 대조 실험 6편, 저장된 검색·AI 결과 검사는 일부 겹칩니다. 새 ECH 실험, 유료 모델 호출, 운영 부하·장애 재현은 포함하지 않았습니다.

## 직전 검토본의 확인 범위

로컬 빌드, 251페이지 링크, SEO·사이트맵, 한영 원고 206개 핵심 판단과 인용·권리 표시, 번역 상태, 실험 검사를 통과했습니다. Chromium에서 보안 요점 216건, 기본 실습 03~36의 272건과 추가 대조 104건, 탐지·통제 위치 실습, Elastic 도입 링크 268건과 검색 지표 실습 8건을 확인했습니다. 한 탭이 종료된 Elastic 검사는 분리 재실행해 268건을 모두 확인했습니다.

직전 검토본 5f8b4aa의 [GitHub Actions 검사](https://github.com/Munsik/engineering-notes/actions/runs/50484714185)가 통과했습니다. 추가로 103편 모두에서 320·1280px의 한국어 → 영어 → 한국어 전환을 확인했습니다. 언어 전환 중 탭이 종료된 구간은 새 탭으로 나누어 다시 실행했습니다. Elastic 한영 표 1,006개 중 가로 스크롤이 필요한 표는 320px에서 397개, 1280px에서 2개였고 마지막 열까지 접근했습니다.

병합과 배포는 보류했습니다. 영문 `translatedFrom`이 한국어 커밋을 가리키므로 병합 시 기존 커밋을 유지하는 merge commit을 권합니다.

</details>
