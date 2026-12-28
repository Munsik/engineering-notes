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

## 최신 검토 · [689611f](https://github.com/Munsik/engineering-notes/commit/689611f1b1ff7444eee07f83a32bdc83ba7acb68) · Draft 유지

- [54개 기준](https://github.com/Munsik/engineering-notes/blob/689611f1b1ff7444eee07f83a32bdc83ba7acb68/planning/reviews/evidence-103/matrix.tsv)에서 검색 06과 이상 탐지 07의 C08을 확인했다. 보안 36편 포함 103편 중 미결은 41편 308→306건이다. 근거 기록 4,102건, 적용 범위 밖 1,154건이다. `check_matrix.py --require-complete`는 종료 코드 1이다.
- [공통 지침 v1.0](https://github.com/Munsik/engineering-notes/blob/689611f1b1ff7444eee07f83a32bdc83ba7acb68/planning/reviews/evidence-103/project-v1.tsv)은 검색 V01과 이상 탐지 V11을 기록했다. 등록 44편에서 확인 260건, 미확인 226→224건이다. 미등록 59편을 포함해 103편 모두 추가 검토가 남았다.
- 검색 06에서 반환 수를 2로 고정했다. RRF 창을 2로 지정하면 2번 문서가, 생략하면 3번 문서가 1위였다. 문서가 5개라 창의 정확한 기본값은 확정할 수 없다. 이상 탐지 07에서 두 시간 모두 평균이 16%였지만 10분 평균이 25% 미만인 구간은 각각 6개와 5개였다. 9.6.0 Trial 두 회차의 순위·점수·평균은 일치했다. 예외 조건은 따로 계산했고 새 ML 작업은 실행하지 않았다. [격리 실험](https://github.com/Munsik/engineering-notes/tree/689611f1b1ff7444eee07f83a32bdc83ba7acb68/labs/editorial-103/windows-and-buckets) · [편별 판단과 남은 범위](https://github.com/Munsik/engineering-notes/blob/689611f1b1ff7444eee07f83a32bdc83ba7acb68/planning/reviews/evidence-103/batch76-review.md) · [출처 51행](https://github.com/Munsik/engineering-notes/blob/689611f1b1ff7444eee07f83a32bdc83ba7acb68/planning/reviews/evidence-103/batch76-sources.tsv)
- 한영 320·1280px 일반 진입과 핵심 판단 직행 각 8/8, 언어 전환·표·도식·이미지를 확인했다. 검색 06 첫 모델 대리 독해에서 생략 시 순위와 추론 한계에 오류·누락이 있었다. 문장을 고친 뒤 두 언어 모두 두 회차에 걸쳐 두 결과와 한계를 구별했다. 실제 독자와 C26은 두 편 모두 미결이다.
- [인계 14편](https://github.com/Munsik/engineering-notes/blob/689611f1b1ff7444eee07f83a32bdc83ba7acb68/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 해당 원고의 미결 101건은 전체 306건에 포함한다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/689611f1b1ff7444eee07f83a32bdc83ba7acb68/planning/reviews/evidence-103/pr100-history-e1e8634.md) · [기존 개정안 재심](https://github.com/Munsik/engineering-notes/blob/689611f1b1ff7444eee07f83a32bdc83ba7acb68/planning/reviews/evidence-103/batch65-review.md)

2026-12-24 한국 시각 11:33:45 시작, 병렬 편집 11:36:32~11:38:23. 빌드, 링크 251쪽, SEO 250쪽, 번역, 보관 원본과 검토표 정합성 검사를 통과했다. 11:47:52 정상 푸시 후 변경 파일 37개와 한영 원고 206개를 원격 Git 객체와 대조했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51494647867)는 11:47:57~11:52:02에 성공했다. build는 11:48:03~11:52:01에 실행됐고 11:52:19에 결과를 확인했다. 최종 승인·Ready 전환·병합·배포는 하지 않았다.
