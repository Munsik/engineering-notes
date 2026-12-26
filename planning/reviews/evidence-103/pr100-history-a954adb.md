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

## 최신 검토 · [a954adb](https://github.com/Munsik/engineering-notes/commit/a954adbfe877fd21c2e2a3dfd8b273e5dc630867) · Draft 유지

이상 탐지 04와 수집 04의 한영 원고를 개정했다. [편별 근거와 반론](https://github.com/Munsik/engineering-notes/blob/a954adbfe877fd21c2e2a3dfd8b273e5dc630867/planning/reviews/evidence-103/batch102-review.md) · [출처와 해시](https://github.com/Munsik/engineering-notes/blob/a954adbfe877fd21c2e2a3dfd8b273e5dc630867/planning/reviews/evidence-103/batch102-sources.tsv) · [실험 계획·코드·원응답](https://github.com/Munsik/engineering-notes/tree/a954adbfe877fd21c2e2a3dfd8b273e5dc630867/labs/editorial-103/window-and-restart)

- 이상 탐지 04는 통지 시점 점수로 규칙 평가 당시의 임계값 충족 여부를 단정하지 않도록 했다. 같은 10분 최고점 95점 아래에서 90점 이상 기록은 1건에서 2건으로 늘었다.
- 수집 04는 송신기가 재시작하면 실행 ID까지 대조하도록 했다. 순번별로 두 건씩이던 기록에서 누락 한 건과 추가 사본 한 건이 드러났다. 지연 도착 후 사본만 남았다. 두 비교는 격리한 Elasticsearch 9.6.0 Trial 일반 인덱스에서 동일 합성 입력으로 두 번 실행해 결과가 일치했다. ML 학습·경보 실행·UDP 전송은 새로 하지 않았다.
- [54개 기준](https://github.com/Munsik/engineering-notes/blob/a954adbfe877fd21c2e2a3dfd8b273e5dc630867/planning/reviews/evidence-103/matrix.tsv)은 보안 36편 포함 103편에서 이상 탐지 C21·42와 수집 C43을 확인했다. 근거 4,149건, 적용 밖 1,154건, 미결 41편 262→259건이다. `--require-complete`는 종료 코드 1이다. [추가 검토](https://github.com/Munsik/engineering-notes/blob/a954adbfe877fd21c2e2a3dfd8b273e5dc630867/planning/reviews/evidence-103/project-v1.tsv)는 44편 확인 289건·미확인 195건, 59편 미기록이다. 두 편의 V11 근거를 갱신했다.
- [모델 대리 시험](https://github.com/Munsik/engineering-notes/tree/a954adbfe877fd21c2e2a3dfd8b273e5dc630867/labs/editorial-103/reader/retest102)에서 이상 탐지의 한국어 단답과 설명이 달라 C26·V09를 보류했다. 수집의 기존 추가 문항에서 버퍼 변경 조건이 빠진 문제도 V09에 남겼다. 실제 독자 검증과 최종 승인은 미확인이다.
- [인계 14편과 편별 커밋](https://github.com/Munsik/engineering-notes/blob/a954adbfe877fd21c2e2a3dfd8b273e5dc630867/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 수집 04 재심으로 인계 범위 미결은 87→86건이며 전체에 포함된다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/a954adbfe877fd21c2e2a3dfd8b273e5dc630867/planning/reviews/evidence-103/pr100-history-a7b76b6.md)

2026-12-25 한국 시각 13:31:17 시작. 병렬 검토 13:33:40~13:37:03. 한국어 [8b8c508](https://github.com/Munsik/engineering-notes/commit/8b8c5085006653f03731c075aa99114681f1188b), 영어 [4a5c0ea](https://github.com/Munsik/engineering-notes/commit/4a5c0ead77f083f30d41ba96c08ea021e3a7c93a). 13:38:16~13:40:53 빌드와 링크 251쪽·SEO 250쪽·한영 번역, 320·1280px 일반 진입과 요점 직행 각 8건, 표·도식·그림·언어 전환을 확인했다. 13:43:14 근거 검사를 마쳤고 13:43:32에 103편의 한영 해시와 번역 기준 원문이 일치했다. 13:43:55 정상 푸시 1회 후 원격과 일치했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51726517187)는 13:44:00에 생성됐다. build는 13:44:07~13:49:02(4분 55초)에 실행돼 근거표·탐지 실습·화면 검사까지 통과했다. 13:49:17에 최신 SHA의 검사 결과를 확인했다. Ready 전환·병합·배포는 하지 않았다.
