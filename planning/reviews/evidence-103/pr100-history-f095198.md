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

## 최신 검토 · [f095198](https://github.com/Munsik/engineering-notes/commit/f095198ae65cc3c8e47839e6285dbf919a6df1b6) · Draft 유지

- 보안 36편 포함 한영 103편 중 41편에 [공통 54개 기준](https://github.com/Munsik/engineering-notes/blob/f095198ae65cc3c8e47839e6285dbf919a6df1b6/planning/reviews/evidence-103/matrix.tsv) 미결 **293건**이 남았다. 근거 4,115건, 적용 밖 1,154건으로 이전과 같다. `check_matrix.py --require-complete`는 종료 코드 1이다.
- [추가 기준](https://github.com/Munsik/engineering-notes/blob/f095198ae65cc3c8e47839e6285dbf919a6df1b6/planning/reviews/evidence-103/project-v1.tsv)은 검색 12의 한영 대조와 화면 검증 V11을 기록해 44편의 근거 275건·미확인 209건이다. 59편은 미등록이다.
- [이상 탐지 04와 검색 12](https://github.com/Munsik/engineering-notes/blob/f095198ae65cc3c8e47839e6285dbf919a6df1b6/planning/reviews/evidence-103/batch84-review.md) · 경보를 재판정하기 전에 규칙 실행 당시의 점수와 대상을 확인하고, 검색 순위를 바꾸기 전에 모델에 실제로 전달한 문장을 확인하도록 한영 요점을 수정했다. [보관 원본 재계산과 세 판의 모델 대리 독해](https://github.com/Munsik/engineering-notes/tree/f095198ae65cc3c8e47839e6285dbf919a6df1b6/labs/editorial-103/reader/retest84)에서 최종 근거형 답은 일치했으나 한국어 이상 탐지와 영어 검색의 단답이 어긋났다. C26·V09 두 편 모두 보류한다. 실제 독자는 미확인이다.
- [14편 인계](https://github.com/Munsik/engineering-notes/blob/f095198ae65cc3c8e47839e6285dbf919a6df1b6/planning/reviews/evidence-103/handoff-7f1a678.md)는 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 해당 미결 98건은 전체에 포함한다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/f095198ae65cc3c8e47839e6285dbf919a6df1b6/planning/reviews/evidence-103/pr100-history-ea402a8.md)

2026-12-24 한국 시각 19:30:26 시작, 사전 메모와 근거 초안 작성이 겹친 구간 19:32:20~19:33:09. 19:40:07~19:42:19 최종 원고 빌드·링크 251쪽·SEO 250쪽·번역·원본 대조 한영 각 25편을 확인했다. 한영 320·1280px 일반 진입과 요점 직행 각 8건, 실습 링크와 직접 진입을 확인했다. 19:44:13 정상 푸시 후 원격 트리와 두 쌍의 해시·번역 기준을 재확인했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51568310710)는 19:44:18에 생성됐다. build는 19:44:26~19:48:56(4분 30초)에 실행돼 원본 대조·검토표 정합성·탐지 실습·화면 검사를 포함해 성공했다. 최종 승인·Ready 전환·병합·배포는 하지 않았다.
