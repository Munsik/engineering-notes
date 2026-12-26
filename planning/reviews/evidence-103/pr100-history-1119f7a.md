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

## 최신 검토 · [1119f7a](https://github.com/Munsik/engineering-notes/commit/1119f7a6a411242768c9dd8b553c8fce131c728f) · Draft 유지

수집 05와 이상 탐지 01의 한영 원고를 개정했다. 서브에이전트 두 명이 한 쌍씩 출처·문장·수치 대조를 맡고 조정자가 다시 확인했다. [편별 근거](https://github.com/Munsik/engineering-notes/blob/1119f7a6a411242768c9dd8b553c8fce131c728f/planning/reviews/evidence-103/batch106-review.md) · [주장별 출처](https://github.com/Munsik/engineering-notes/blob/1119f7a6a411242768c9dd8b553c8fce131c728f/planning/reviews/evidence-103/batch106-sources.tsv) · [문장 대조](https://github.com/Munsik/engineering-notes/blob/1119f7a6a411242768c9dd8b553c8fce131c728f/planning/reviews/evidence-103/batch106-sentences.tsv) · [수치 재집계](https://github.com/Munsik/engineering-notes/blob/1119f7a6a411242768c9dd8b553c8fce131c728f/planning/reviews/evidence-103/batch106-records.tsv) · [독해 재시험](https://github.com/Munsik/engineering-notes/tree/1119f7a6a411242768c9dd8b553c8fce131c728f/labs/editorial-103/reader/retest106)

- 수집 05는 본문 수치 34건을 저장 원본에서 다시 집계해 모두 일치했다. ECH 기록이 요청 원문 없이 응답만 보관한다는 점과 버전 출처를 본문에 밝혔다. TSDS의 범위 밖 시각 거부는 기본 설정에 한정했다. 요점이 한영 일치하고 31b 진단이 기대값과 같아 C26을 확인했다. 실제 독자 시험은 아니다.
- 이상 탐지 01은 학습 기간 링크를 내용이 있는 문제 해결 문서로 바꾸고 집단 분석 문장을 공식 설명에 맞게 좁혔다. 외부 27개 URL과 링크 59건, 사실 문장 80묶음을 대조했다.
- [54개 기준](https://github.com/Munsik/engineering-notes/blob/1119f7a6a411242768c9dd8b553c8fce131c728f/planning/reviews/evidence-103/matrix.tsv)은 근거 4,169건·적용 밖 1,154건·미결 245→239건이다. `--require-complete`는 종료 코드 1이다. [추가 검토](https://github.com/Munsik/engineering-notes/blob/1119f7a6a411242768c9dd8b553c8fce131c728f/planning/reviews/evidence-103/project-v1.tsv)는 V07 한 편과 V09 두 편을 확인해 확인 295건·미확인 189건이다. V04·05는 두 글 모두 남았다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/1119f7a6a411242768c9dd8b553c8fce131c728f/planning/reviews/evidence-103/pr100-history-5bb661d.md)

2026-12-25 한국 시각 19:43:34 시작. 한국어 [4d78295](https://github.com/Munsik/engineering-notes/commit/4d78295064fbfc56112524bb2d1a07952e97f092), 영어 [19f2d0c](https://github.com/Munsik/engineering-notes/commit/19f2d0cb89c98e96950c984dce85f1e113347a55), 기록 [1119f7a](https://github.com/Munsik/engineering-notes/commit/1119f7a6a411242768c9dd8b553c8fce131c728f). 빌드와 링크·SEO·한영 번역, 기존 검사 묶음, 320·1280px 일반 진입과 요점 직행 각 8건을 확인했다. 정상 푸시 1회 후 원격과 일치했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51774518051)의 build는 20:01:20~20:05:08에 통과했다. Ready 전환·병합·배포는 하지 않았다.
