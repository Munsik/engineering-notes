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

## 최신 검토 · [dbc8659](https://github.com/Munsik/engineering-notes/commit/dbc865969c24b0be9d625c40fea9255f0ff5a4df) · Draft 유지

이상 탐지 06과 검색 07의 한영 원고를 고쳤다. [판정과 반론](https://github.com/Munsik/engineering-notes/blob/dbc865969c24b0be9d625c40fea9255f0ff5a4df/planning/reviews/evidence-103/batch97-review.md) · [출처 대조표](https://github.com/Munsik/engineering-notes/blob/dbc865969c24b0be9d625c40fea9255f0ff5a4df/planning/reviews/evidence-103/batch97-sources.tsv) · [실험 계획·코드·원본](https://github.com/Munsik/engineering-notes/tree/ee45ee6eb223811174e7309b184627f8afebb492/labs/editorial-103/bucket-and-source)

- 이상 탐지 06은 조회에서 빠진 구간을 0건으로 판단하지 않는다. 확정 버킷 12개 중 최신 8개만 받으면 00:15의 0건을 볼 수 없었다. 12개로 되돌리자 다시 나타났다.
- 검색 07은 예외 절 ID가 있어도 실제로 전달된 문장을 확인한다. 본문을 제외하고 검색하면 같은 ID 두 개가 남아도 월요일 연장 조건이 빠졌다. 반환 필드를 복원하면 문장도 돌아왔다. 두 비교 모두 격리한 9.6.0에서 두 번 확인했다.
- [54개 기준](https://github.com/Munsik/engineering-notes/blob/dbc865969c24b0be9d625c40fea9255f0ff5a4df/planning/reviews/evidence-103/matrix.tsv) 중 두 편의 C06만 확인했다. 보안 36편 포함 103편에서 근거 4,140건, 적용 밖 1,154건, 미결 41편 270→268건이다. `--require-complete`는 미결로 종료 코드 1이다.
- [추가 검토](https://github.com/Munsik/engineering-notes/blob/dbc865969c24b0be9d625c40fea9255f0ff5a4df/planning/reviews/evidence-103/project-v1.tsv)는 44편 확인 289건·미확인 195건, 별도 미기록 59편이다. 두 편의 V11 근거를 갱신했다. [모델 대리 시험](https://github.com/Munsik/engineering-notes/tree/dbc865969c24b0be9d625c40fea9255f0ff5a4df/labs/editorial-103/reader/retest97)에서 단답과 설명형이 갈려 두 편 모두 C26·V09를 보류했다. 실제 독자 검증과 최종 승인은 남았다.
- [인계 14편과 편별 커밋](https://github.com/Munsik/engineering-notes/blob/dbc865969c24b0be9d625c40fea9255f0ff5a4df/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 인계 미결 87건은 전체에 포함된다. 이번 두 편은 인계 밖이다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/dbc865969c24b0be9d625c40fea9255f0ff5a4df/planning/reviews/evidence-103/pr100-history-39dbd8c.md)

2026-12-25 한국 시각 08:33:51 시작. 개별 검토는 08:35~08:38에 겹쳤다(분 단위). 한국어 [2da427d](https://github.com/Munsik/engineering-notes/commit/2da427dcb54dddf9c1f7f747f0daa692ca60dd60)·[590c68b](https://github.com/Munsik/engineering-notes/commit/590c68b433b43c2d71a4a010bb2b2955f7d61530)·[a93c402](https://github.com/Munsik/engineering-notes/commit/a93c4022876ded2a8d8c5fc801a147b61caa8903), 영어 [f925bd0](https://github.com/Munsik/engineering-notes/commit/f925bd0ae266fe7657a85dbd859a6e9f1ece782e)·[784c279](https://github.com/Munsik/engineering-notes/commit/784c279054d6693d21314e540630233f2cc3ef7f)·[5161d94](https://github.com/Munsik/engineering-notes/commit/5161d94fceaf725fcfbf15c55ce27dbd32cac20b). 08:47:56 근거·실험·독해 자료 대조를 마쳤다. 103편의 한영 해시와 번역 기준 원문이 일치했다. 08:47:19~08:49:41 최종본 빌드·링크 251쪽·SEO 250쪽·번역, 320·1280px 일반 진입과 요점 직행 각 8건, 표·이미지·언어 전환을 확인했다. 08:49:57 정상 푸시 1회 후 원격과 일치했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51689156018)는 08:50:01 생성됐다. build는 08:50:09~08:54:36(4분 27초)에 실행돼 근거표·탐지 실습·화면 검사까지 통과했다. 08:54:45 최신 SHA의 성공을 재확인했다. Ready 전환·병합·배포는 하지 않았다.
