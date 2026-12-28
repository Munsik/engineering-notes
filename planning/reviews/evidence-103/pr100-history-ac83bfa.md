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

## 최신 검토 · [ac83bfa](https://github.com/Munsik/engineering-notes/commit/ac83bfa770d747e9d510d3cc81a7216d834e983d) · Draft 유지

**다음 합본의 첫 조치** · [GitHub 검사 실패](https://github.com/Munsik/engineering-notes/actions/runs/51548137862/job/159313251655). 이상 탐지 08의 영어 날짜와 정오 표기를 맞춘 수정안은 아직 브랜치에 없다. `ac83bfa` 기준 후속 패치 `PR100-ac83bfa-dates.patch`(SHA-256 `8ce2367ea6cd2d50f3dc6cbdba3ceb43e9b44e74f474a29a7e4248b8f8a5302d`)를 재대조한다. 영어 스냅샷 날짜는 `2026-12-18`, 버킷은 `12 noon UTC on January 16, 2027`로 적는다. 이전 두 판의 독해 응답을 보존하고 날짜 수정본의 독해와 원고 해시 두 표를 함께 확인한다. 빌드 후 labs/replay에서 verify.py, check_articles.py, ../controlled/verify.py를 모두 실행한다.

- 보안 36편 포함 한영 103편 중 41편에 [54개 기준](https://github.com/Munsik/engineering-notes/blob/ac83bfa770d747e9d510d3cc81a7216d834e983d/planning/reviews/evidence-103/matrix.tsv) 미결 **296 → 294건**이 남았다. 근거 기록 4,114건, 적용 범위 밖 1,154건이다. `check_matrix.py --require-complete`는 종료 코드 1이다.
- [추가 지침](https://github.com/Munsik/engineering-notes/blob/ac83bfa770d747e9d510d3cc81a7216d834e983d/planning/reviews/evidence-103/project-v1.tsv)은 44편에 근거 272건·미확인 212건을 기록했다. 59편은 미등록으로 103편 모두 최종 승인을 보류한다.
- [이상 탐지 08과 검색 07](https://github.com/Munsik/engineering-notes/blob/ac83bfa770d747e9d510d3cc81a7216d834e983d/planning/reviews/evidence-103/batch82-review.md)의 [한글](https://github.com/Munsik/engineering-notes/commit/d67b50cd2729b5b0a589c7002b61a8fe3a7be23f)과 [영문](https://github.com/Munsik/engineering-notes/commit/dc0253e946467e32750b1125ea53c61036863b1f)을 수정했다. [원문과 원본](https://github.com/Munsik/engineering-notes/blob/ac83bfa770d747e9d510d3cc81a7216d834e983d/planning/reviews/evidence-103/batch82-sources.tsv)을 대조해 이상 탐지 C05와 검색 C07만 근거 기록으로 바꿨다.
- [별도 실험](https://github.com/Munsik/engineering-notes/tree/ac83bfa770d747e9d510d3cc81a7216d834e983d/labs/editorial-103/revert-and-context)에서 9.6.0 Trial 두 회차의 확정 레코드는 복원 전 4건, 삭제 복원 직후 0건, 재처리 후 4건, 초기화 뒤 0건이었다. 기존 Web logs의 복원 직후 수는 미확인이다. 로컬 검색 답변은 근거 절을 제공하고 기본 시간까지 명시적으로 물은 경우에만 두 번 모두 4시간이었다. 영어 대리 독해에서 나온 오해와 수정 후 응답을 함께 보존했다. 실제 독자와 요점 전이 시험 판정은 남아 있다.
- [인계 14편](https://github.com/Munsik/engineering-notes/blob/ac83bfa770d747e9d510d3cc81a7216d834e983d/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 이들 원고의 미결 98건은 전체 294건에 포함한다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/ac83bfa770d747e9d510d3cc81a7216d834e983d/planning/reviews/evidence-103/pr100-history-6060c62.md)

2026-12-24 한국 시각 17:27:40 시작, 병렬 검토 17:30:12~17:31:22. 빌드·링크 251쪽·SEO 250쪽·번역·보관 원본·검토표 정합성을 확인했다. 한영 320·1280px에서 일반 진입, 요점 직행, 실습 및 비교 절 직행 각 8/8을 확인했다. 17:43:11 정상 푸시 후 원격 트리와 원고 4개의 해시·번역 기준을 재확인했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51548137862)는 17:43:16에 생성됐다. build는 17:43:34~17:45:03에 실행됐고 한영 원본 수치 검사에서 영어 00과 한국어 12가 불일치했다. 17:53:37 별도 사본에서 원본 대조 검사 코드를 바꾸지 않고 빌드·링크·SEO·번역·원본 대조(한영 각 25편)·화면·모델 독해 재검증을 마쳤다. 회차당 한 번만 통합하므로 원격 검사는 실패 상태다. 최종 승인·Ready 전환·병합·배포는 하지 않았다.
