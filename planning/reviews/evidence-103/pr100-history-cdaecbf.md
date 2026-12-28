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

## 최신 검토 · [cdaecbf](https://github.com/Munsik/engineering-notes/commit/cdaecbfdaf6ba485a8e9818e210b2f49bc356507) · Draft 유지

**공통 미결은 103편 중 41편에 319건이다.** [54개 기준](https://github.com/Munsik/engineering-notes/blob/cdaecbfdaf6ba485a8e9818e210b2f49bc356507/planning/reviews/evidence-103/matrix.tsv) 중 두 편의 기획상 사실 목록 C08을 확인해 미결 321→319건, 확인 4,089건, 비해당 1,154건이다. [추가 지침](https://github.com/Munsik/engineering-notes/blob/cdaecbfdaf6ba485a8e9818e210b2f49bc356507/planning/reviews/evidence-103/project-v1.tsv)은 이상 탐지 05의 V08을 확인해 등록 41편에서 확인 209→210건, 미확인 242→241건이다. 일부 확인 39편, 전부 미확인 2편, 보안 36편 포함 미등록 62편이다. 최종 승인 0편이며 `check_matrix.py --require-complete`는 미결로 종료 코드 1을 반환했다.

- [검색 03](https://github.com/Munsik/engineering-notes/blob/cdaecbfdaf6ba485a8e9818e210b2f49bc356507/planning/reviews/evidence-103/batch-search-review.md)에서 두 검색 모두 ID 42 한 건을 반환했지만 인덱스가 달랐다. 다른 서비스가 기록한 결제 오류가 필요하면 메시지 검색을 유지한다. ECH 9.5.5의 계산 열 검색이 0건인 원인은 미확인이다. [한국어](https://github.com/Munsik/engineering-notes/commit/85f15f5bb1579ef1e156bcd4b1f49ac6927b3682) · [영어](https://github.com/Munsik/engineering-notes/commit/1128371d5c016325279ee1bbe55f43ccb02ec974)
- [이상 탐지 05](https://github.com/Munsik/engineering-notes/blob/cdaecbfdaf6ba485a8e9818e210b2f49bc356507/planning/reviews/evidence-103/batch-scoped-review.md)에서는 공유 목록에 orders를 추가하자 기준 작업이 참조한 목록도 바뀌었다. 변경안의 필터를 분리하고 원래 항목을 확인할 수 없으면 비교를 보류한다. 닫힌 작업으로는 반영 시점과 점수·알림 변화를 알 수 없다. [한국어](https://github.com/Munsik/engineering-notes/commit/2630de8127157f945399d38b3e7d88e3f8140f89) · [영어](https://github.com/Munsik/engineering-notes/commit/679c3177cd0e11d826b3aa6dd8997492ecaa8813)
- [격리 실행 원본](https://github.com/Munsik/engineering-notes/tree/cdaecbfdaf6ba485a8e9818e210b2f49bc356507/labs/editorial-103/index-and-filter)은 9.6.0 Trial 단일 노드를 순차로 두 번 새로 만든 결과다. [모델 문단 시험](https://github.com/Munsik/engineering-notes/blob/cdaecbfdaf6ba485a8e9818e210b2f49bc356507/planning/reviews/evidence-103/section-questions.tsv)은 12/12 일치했지만 이상 탐지 영어 요점 단답과 설명형이 달랐다. 두 편의 C26은 미결이고 실제 독자는 미확인이다.
- [인계 14편과 편별 커밋](https://github.com/Munsik/engineering-notes/blob/cdaecbfdaf6ba485a8e9818e210b2f49bc356507/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 기준 파일 28개를 대조했다. 인계 원고의 공통 미결 100건도 포함한다.

2026년 12월 23일 한국 시각 13:30:51 시작, 13:32:19 예약, 두 편의 병렬 재검토 13:32:40~13:35:18. [검토 기록](https://github.com/Munsik/engineering-notes/blob/cdaecbfdaf6ba485a8e9818e210b2f49bc356507/planning/reviews/evidence-103/README.md) · [판정 근거](https://github.com/Munsik/engineering-notes/blob/cdaecbfdaf6ba485a8e9818e210b2f49bc356507/planning/reviews/evidence-103/decisions.tsv) · [직전 본문](https://github.com/Munsik/engineering-notes/blob/cdaecbfdaf6ba485a8e9818e210b2f49bc356507/planning/reviews/evidence-103/pr100-history-438d283.md)

최종본은 13:44:33~13:48:50에 빌드, 링크 251쪽, SEO 250쪽, 번역, 보관 원본, 독해 기록과 보안 실습 계산을 확인했다. 한영 320·1280px에서 일반 진입·언어 전환·표·이미지·요점 이동과 직행을 확인하고 390px에서 요점을 다시 읽었다. 두 비교는 본문과 코드로 제공한다. 공통 표 해시 206개와 추가 표 해시 82개가 일치했다.

13:49:12 정상 푸시, 13:49:17 원격 변경 파일 35개와 한영 원고·검토표 재확인. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51250395383)는 13:49:17~13:54:02 성공했고 build 작업은 13:49:25~13:54:02에 진행됐다. 13:54:16 최신 검사 결과를 확인하고 검증을 마쳤다. 병합·배포하지 않았다.
