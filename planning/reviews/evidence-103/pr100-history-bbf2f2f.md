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

## 최신 검토 · [bbf2f2f](https://github.com/Munsik/engineering-notes/commit/bbf2f2fe9c75c57c161f3ca1ba3151156da058e8) · Draft 유지

변경 06과 07의 프로젝트 기준 V01~V11을 처음으로 전부 재심했다. 서브에이전트 두 명이 한 쌍씩 V 항목 초안을 내고 조정자가 근거와 수정을 다시 확인했다. [편별 근거](https://github.com/Munsik/engineering-notes/blob/bbf2f2fe9c75c57c161f3ca1ba3151156da058e8/planning/reviews/evidence-103/batch125-review.md) · [주장별 출처](https://github.com/Munsik/engineering-notes/blob/bbf2f2fe9c75c57c161f3ca1ba3151156da058e8/planning/reviews/evidence-103/batch125-sources.tsv) · [독해 재시험](https://github.com/Munsik/engineering-notes/tree/bbf2f2fe9c75c57c161f3ca1ba3151156da058e8/labs/editorial-103/reader/retest125)

- 변경 06은 반론 검토에서 요점이 본문 실험의 시간 범위 확인을 빠뜨린 것을 찾아, 두 언어 요점에 시간 필터·패널 범위 확인을 먼저 두고 data view 대조에 패널 안의 data_view_spec을 넣었다. 수정 뒤 31b 영어 단답이 U로 바뀌어 C26을 다시 열었다. 내용 수정이라 되돌리지 않았다.
- 변경 07은 문체 기준에 맞춰 질문형 절 제목을 서술형으로 바꿨다.
- 두 글 모두 V05(사전 계획 부재), V07(그림 기록 부재), V08(한국어 용어 혼용)은 미확인으로 남긴다.
- [54개 기준](https://github.com/Munsik/engineering-notes/blob/bbf2f2fe9c75c57c161f3ca1ba3151156da058e8/planning/reviews/evidence-103/matrix.tsv)은 근거 4,338건·적용 밖 1,154건·미결 69→70건이다. `--require-complete`는 종료 코드 1이다. [추가 검토](https://github.com/Munsik/engineering-notes/blob/bbf2f2fe9c75c57c161f3ca1ba3151156da058e8/planning/reviews/evidence-103/project-v1.tsv)는 V01·02·03·04·06·10·11을 두 글에서, V09를 변경 07에서 확인해 확인 369건·미확인 115건이다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/bbf2f2fe9c75c57c161f3ca1ba3151156da058e8/planning/reviews/evidence-103/pr100-history-e8304af.md)

2026-12-26 한국 시각 12:20:53 시작. 한국어 [a0426fb](https://github.com/Munsik/engineering-notes/commit/a0426fb42b4219593f3ab85671ca9c67e4728b52), 영어 [10c0f5b](https://github.com/Munsik/engineering-notes/commit/10c0f5bb85aa7f5a99bc947a1c8413db431ebc68), 기록 [bbf2f2f](https://github.com/Munsik/engineering-notes/commit/bbf2f2fe9c75c57c161f3ca1ba3151156da058e8). 빌드와 링크·SEO·한영 번역, 기존 검사 묶음, 320·1280px 일반 진입과 요점 직행 각 8건을 확인했다. 정상 푸시 1회 후 원격과 일치했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51891567590)의 build는 12:38:49~12:43:29에 통과했다. Ready 전환·병합·배포는 하지 않았다.
