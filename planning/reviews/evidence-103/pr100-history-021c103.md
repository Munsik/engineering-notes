## 병합 조건 · 보류

**보안 36편을 포함한 103편 전체의 한영 원고가 모든 작성 지침을 충족할 때까지 Draft로 유지합니다.** 적용 대상인 기준이 하나라도 미충족·미확인이면 병합하지 않습니다. 점수나 평균으로 상쇄하지 않습니다. 해당하지 않는 항목은 대상과 이유를 기록해야 합니다. 비용이나 확인 곤란은 제외 사유가 아닙니다.

[공통 체크리스트 54개](https://github.com/Munsik/engineering-notes/blob/editorial/p1-reader-paths/planning/ARTICLE-CHECKLIST.md) · [출처](https://github.com/Munsik/engineering-notes/blob/editorial/p1-reader-paths/planning/SOURCES.md) · [한국어](https://github.com/Munsik/engineering-notes/blob/editorial/p1-reader-paths/planning/style-guide.md) · [영어](https://github.com/Munsik/engineering-notes/blob/editorial/p1-reader-paths/planning/en-style-guide.md) · [용어집](https://github.com/Munsik/engineering-notes/blob/editorial/p1-reader-paths/planning/en-glossary.md) · [보안](https://github.com/Munsik/engineering-notes/blob/editorial/p1-reader-paths/planning/SECURITY.md) · [보안 검증](https://github.com/Munsik/engineering-notes/blob/editorial/p1-reader-paths/planning/SECURITY-VALIDATION.md) · [편별 검토표](https://github.com/Munsik/engineering-notes/blob/editorial/p1-reader-paths/planning/reviews/review-103.md)

### 병합 전 확인

- [ ] 1차 · 모든 글의 독자·질문·결정·선행 조건·중복·다음 단계, 한영 문체와 용어를 확인했습니다.
- [ ] 2차 · 사실 문장과 수치마다 최신 원전의 해당 절이나 실험 원본을 대조했습니다. 버전, 배포 형태, 기능 단계, 라이선스, 인용과 공개 범위도 확인했습니다.
- [ ] 3차 · 책임자와 시니어 실무자의 반론, 대안 설명과 결론을 철회할 조건을 검토하고 결정적인 반론을 해소했습니다.
- [ ] 4차 · 모든 비교의 실행 조건·분모·독립 기대값·반복 결과를 확인했습니다. 필요한 재실측을 마쳤습니다. 검증할 수 없는 주장은 삭제하거나 근거가 있는 범위로 줄이고 양쪽 원고를 재심했습니다.
- [ ] 5차 · 한영 수치·단위·부정·시간 경계·판단 강도와 핵심 판단, 직행·일반 진입, 예측·결과·초기화, PC·모바일 동작과 독자 이해도를 확인했습니다.
- [ ] 6차 · 편별 증거·수정 사유·재심 결과를 모두 기록했습니다. 모든 적용 기준에 대한 미결 사항이 0건이며 최종 원고 기준으로 빌드·링크·SEO·번역·실험 검사가 통과했습니다.

판단이나 근거가 바뀌면 해당 검토를 다시 엽니다. GitHub Actions 성공, 실험 재현, 편집 승인, 병합 및 배포를 각각 구분합니다.

---

## 최신 검토 · [021c103](https://github.com/Munsik/engineering-notes/commit/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665) · Draft 유지

**103편 중 41편에 [공통 미결 319건](https://github.com/Munsik/engineering-notes/blob/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665/planning/reviews/evidence-103/matrix.tsv)이 남아 있다.** 이상 탐지 07의 문체 C47을 확인하고 독해 C26을 다시 열어 총 4,089건 확인, 1,154건 비해당, 319건 미결이다. 검색 05의 C26도 보류했다. [추가 기준](https://github.com/Munsik/engineering-notes/blob/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665/planning/reviews/evidence-103/project-v1.tsv)은 등록 41→42편, 확인 210→216건, 등록 행의 미확인 241→246건이다. 40편은 일부 확인, 2편은 전부 미확인이다. 보안 36편을 포함해 61편이 미등록이다. 최종 승인 0편이며 `check_matrix.py --require-complete`는 미결로 종료 코드 1을 반환했다.

- [이상 탐지 07](https://github.com/Munsik/engineering-notes/blob/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665/planning/reviews/evidence-103/batch-cases07-review.md)에서 호스트 iowait 16%를 조사한다면 25% 미만을 제외하는 규칙 적용을 미룬다. 같은 입력에서 88.24점이던 확정 기록이 사라졌다. 점수 기준을 낮춰도 기록을 되살릴 수 없다. [출처](https://github.com/Munsik/engineering-notes/blob/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665/planning/reviews/evidence-103/batch-cases07-sources.tsv)
- [검색 05](https://github.com/Munsik/engineering-notes/blob/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665/planning/reviews/evidence-103/batch-syn05-review.md)에서 직전판을 복구하면 기존 표현만, 두 규칙을 함께 넣으면 두 표현 모두 상품 a를 찾아야 한다. 복구 뒤 새 규칙 배포는 별도로 판단한다. 11개 ID가 같아도 r10 본문이 달라질 수 있다. [출처](https://github.com/Munsik/engineering-notes/blob/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665/planning/reviews/evidence-103/batch-syn05-sources.tsv)
- [검산 원본과 합성 반례](https://github.com/Munsik/engineering-notes/tree/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665/labs/editorial-103/scope-and-rules)는 저장된 결과를 분리한 사본에서 두 번 대조한 기록이다. 두 출력은 바이트 단위로 일치했다. 새 Elasticsearch 실측은 없었다. [추가 독해](https://github.com/Munsik/engineering-notes/blob/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665/planning/reviews/evidence-103/section-questions.tsv)의 모델 분류는 12/12 일치했지만 영문 1건의 이유가 불충분했다. 기존 시험에서는 호스트별 집계와 검색 회귀에 대한 단답과 설명형이 엇갈렸다. 실제 독자는 미확인이다.
- [인계 판정과 편별 커밋](https://github.com/Munsik/engineering-notes/blob/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 기준본 28개가 일치했다. 공통 미결 집계에는 인계 원고도 포함한다.

[한국어](https://github.com/Munsik/engineering-notes/commit/67a919e1329493fa60bb9a56b129022f27925348) · [영어](https://github.com/Munsik/engineering-notes/commit/7c1ed1f69dfa22c07e5459b19c97b1e978dbb6cf) · [기준란 및 원본 표](https://github.com/Munsik/engineering-notes/commit/5996aba9ffcb01f0307a039faf3c0ec4549f123b) · [번역 기준 갱신](https://github.com/Munsik/engineering-notes/commit/4ab38bed638b8257ef91fdb142e6c8efaf28528b) · [판정 사유](https://github.com/Munsik/engineering-notes/blob/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665/planning/reviews/evidence-103/decisions.tsv) · [직전 PR 본문](https://github.com/Munsik/engineering-notes/blob/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665/planning/reviews/evidence-103/pr100-history-cdaecbf.md)

2026년 12월 23일 한국 시각 17:36:20 시작. 두 편의 격리 기획·초안 작업은 17:38:26~17:41:15에 겹쳤다. 17:44:28에 공유 저장소를 예약하고 최신 원본 해시를 대조해 통합했다. 17:54:09 원고로 빌드, 링크 251쪽, SEO 250쪽, 한영 번역, 원본과 보안 실습 검사를 마쳤다. 17:56:13까지 320·1280px에서 두 언어의 일반 진입과 요점 직행, 언어 전환, 표·그림·도식을 확인하고 390px 요점을 다시 읽었다. 두 글은 본문과 코드로 비교한다. 별도 실습 전체는 미확인이다.

17:58:57 정상 푸시 후 17:59:32 원격 32개 파일을 대조했다. 공통 표 206개, 추가 표 84개 원고 해시가 일치했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51292401202)는 17:59:03~18:02:37에 성공했다. build 작업은 17:59:08~18:02:36에 진행됐다. 18:03:06 최종 검증을 마쳤다. 병합하거나 배포하지 않았다.
