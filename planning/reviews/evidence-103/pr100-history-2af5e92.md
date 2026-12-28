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

## 최신 검토 · [2af5e92](https://github.com/Munsik/engineering-notes/commit/2af5e929db3df5c04060998bf5fee3ce3c78d515) · Draft 유지

이상 탐지 01과 수집 01의 한영 원고를 개정했다. [편별 근거와 반론](https://github.com/Munsik/engineering-notes/blob/2af5e929db3df5c04060998bf5fee3ce3c78d515/planning/reviews/evidence-103/batch103-review.md) · [출처와 해시](https://github.com/Munsik/engineering-notes/blob/2af5e929db3df5c04060998bf5fee3ce3c78d515/planning/reviews/evidence-103/batch103-sources.tsv) · [실험 계획·코드·원응답](https://github.com/Munsik/engineering-notes/tree/2af5e929db3df5c04060998bf5fee3ce3c78d515/labs/editorial-103/rules-and-short-files)

- 이상 탐지 01은 첫 발생부터 대응해야 하는 사건과 희귀 값 학습을 구분했다. [함수 안내](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions)와 [생성 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)의 조건 설명이 달라 자체 구축 9.6.0 Trial에서 확인했다. rare·freq_rare는 actual 조건을 거절했고 time 조건은 추가 두 회차 모두 받아들였다. 작업 생성까지만 검증했다.
- 수집 01은 파일을 읽기 시작하는 크기와 최종 저장 시점을 구분했다. 독립 Filebeat 9.5.5에서 1,024바이트일 때 콘솔에 두 줄과 한 줄이 나타났다. 별도 두 회차 모두 세 번째 행을 쓴 뒤 약 6초에는 한 줄, 약 18초에는 세 줄이 보였다. 첫 두 회차의 늦은 결과는 미확인이다.
- [54개 기준](https://github.com/Munsik/engineering-notes/blob/2af5e929db3df5c04060998bf5fee3ce3c78d515/planning/reviews/evidence-103/matrix.tsv)은 두 편의 C43 확인으로 보안 36편 포함 103편에서 근거 4,151건·적용 밖 1,154건·미결 41편 259→257건이다. `--require-complete`는 종료 코드 1이다. [추가 검토](https://github.com/Munsik/engineering-notes/blob/2af5e929db3df5c04060998bf5fee3ce3c78d515/planning/reviews/evidence-103/project-v1.tsv)는 44편 확인 289건·미확인 195건, 59편 미기록이다. 두 편의 V11 근거를 갱신했다.
- 수집 01의 요점에 강조 문장이 두 개라 편집 검사가 중단됐다. 단일 결정을 강조하도록 고치고 [모델 대리 시험](https://github.com/Munsik/engineering-notes/tree/2af5e929db3df5c04060998bf5fee3ce3c78d515/labs/editorial-103/reader/retest103)을 다시 했다. 한국어 설명과 제한 단답이 달라 수집 C26을 보류했다. 두 편 V09와 실제 독자 검증, 최종 승인이 남았다.
- [인계 14편과 편별 커밋](https://github.com/Munsik/engineering-notes/blob/2af5e929db3df5c04060998bf5fee3ce3c78d515/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 이상 탐지 01 후속 재심으로 인계 범위 미결은 86→85건이며 전체에 포함된다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/2af5e929db3df5c04060998bf5fee3ce3c78d515/planning/reviews/evidence-103/pr100-history-a954adb.md)

2026-12-25 한국 시각 14:29:19 시작. 병렬 검토 14:31:43~14:34:50. 한국어 [9df04e2](https://github.com/Munsik/engineering-notes/commit/9df04e25e5e1394af7d0ccd03258a54654f88740), 영어 [57625fe](https://github.com/Munsik/engineering-notes/commit/57625fe765ba4f4a47952e7b2fc89a076edad91a). 수집 추가 교정 [fe7b8ee](https://github.com/Munsik/engineering-notes/commit/fe7b8eee45f416104c3bcd9226a7000e81f57cbd)·[89df0a9](https://github.com/Munsik/engineering-notes/commit/89df0a97fb8caaaf15dde4d9dab6e16c1003d273). 최종 14:41:16~14:43:44 빌드와 링크 251쪽·SEO 250쪽·한영 번역, 320·1280px 일반 진입과 요점 직행 각 8건, 표·도식·그림·언어 전환을 확인했다. 14:43:06 근거 검사를 마쳤으며 103편의 한영 해시와 번역 기준 원문이 일치했다. 14:44:07 정상 푸시 1회 후 원격과 일치했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51734041476)는 14:44:12에 생성됐다. build는 14:44:19~14:48:51(4분 32초)에 실행돼 근거표·탐지 실습·화면 검사까지 통과했다. 14:49:12에 최신 SHA의 검증을 마쳤다. Ready 전환·병합·배포는 하지 않았다.
