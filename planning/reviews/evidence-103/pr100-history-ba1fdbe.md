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

## 최신 검토 · [ba1fdbe](https://github.com/Munsik/engineering-notes/commit/ba1fdbe21e9fc9c85f6274684ca01436c3ba461c) · Draft 유지

탐지 03과 검색 03의 한영 원고를 개정했다. 서브에이전트 두 명이 한 쌍씩 원본·출처·기본값·문장·수치 대조를 맡고 조정자가 다시 확인했다. [편별 근거](https://github.com/Munsik/engineering-notes/blob/ba1fdbe21e9fc9c85f6274684ca01436c3ba461c/planning/reviews/evidence-103/batch114-review.md) · [주장별 출처](https://github.com/Munsik/engineering-notes/blob/ba1fdbe21e9fc9c85f6274684ca01436c3ba461c/planning/reviews/evidence-103/batch114-sources.tsv) · [독해 재시험](https://github.com/Munsik/engineering-notes/tree/ba1fdbe21e9fc9c85f6274684ca01436c3ba461c/labs/editorial-103/reader/retest114)

- 탐지 03은 ECH 실험이 한 번씩이고 로컬 비교가 한 실행 안의 두 구간임을 밝히고 suppress 시각을 바로잡았다. 관측한 `reason` 문구는 바뀔 수 있다는 Kibana 9.6.0 소스 주석을 더했다. 반복·원본이 부족해 C12·C13은 미결로 둔다.
- 검색 03은 COUNT_DISTINCT 근사 출처, 근사 STATS의 Enterprise 요건, query logging 기록 위치, 그림 설명 값, 복구 전 오류율의 조건을 고쳤다. 31b 설명형이 영어에서 U라 C26은 미결로 둔다.
- 설명형 재시험이 gemma4:31b로 실행된다는 점을 확인해 110~113회차 기록의 모델 표기를 바로잡았다. 판정 결과는 바뀌지 않는다.
- [54개 기준](https://github.com/Munsik/engineering-notes/blob/ba1fdbe21e9fc9c85f6274684ca01436c3ba461c/planning/reviews/evidence-103/matrix.tsv)은 근거 4,239건·적용 밖 1,154건·미결 176→169건이다. `--require-complete`는 종료 코드 1이다. [추가 검토](https://github.com/Munsik/engineering-notes/blob/ba1fdbe21e9fc9c85f6274684ca01436c3ba461c/planning/reviews/evidence-103/project-v1.tsv)는 V04·V09·V11을 탐지 03에서, V11을 검색 03에서 확인해 확인 324건·미확인 160건이다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/ba1fdbe21e9fc9c85f6274684ca01436c3ba461c/planning/reviews/evidence-103/pr100-history-6ff1cb0.md)

2026-12-26 한국 시각 01:48:54 시작. 한국어 [b714129](https://github.com/Munsik/engineering-notes/commit/b71412930fc11eca90f5c0240525723d3256fc2b), 영어 [1f0acfe](https://github.com/Munsik/engineering-notes/commit/1f0acfe538017f3b47518a81d98ca80ebfb8f186), 기록 [ba1fdbe](https://github.com/Munsik/engineering-notes/commit/ba1fdbe21e9fc9c85f6274684ca01436c3ba461c). 빌드와 링크·SEO·한영 번역, 기존 검사 묶음, 320·1280px 일반 진입과 요점 직행 각 8건을 확인했다. 정상 푸시 1회 후 원격과 일치했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51819743427)의 build는 02:10:31~02:13:38에 통과했다. Ready 전환·병합·배포는 하지 않았다.
