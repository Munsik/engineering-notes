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

## 최신 검토 · [d545b6a](https://github.com/Munsik/engineering-notes/commit/d545b6a7aa969d51d8098c433d401a06e4c6c5be) · Draft 유지

경보 억제(탐지 03)와 ML 경보 규칙(이상 탐지 06)의 ECH 9.6.0 단일 실습을 사전 계획 뒤 서로 독립인 로컬 9.6.0 환경 두 곳에서 반복해 두 글의 C12를 확인했다. 실험·분석·커밋은 조정자가 했고 서브에이전트 한 명이 남은 C12 글의 반복 가능성을 읽기 전용으로 분류했다. [편별 근거](https://github.com/Munsik/engineering-notes/blob/d545b6a7aa969d51d8098c433d401a06e4c6c5be/planning/reviews/evidence-103/batch137-review.md) · [주장별 출처](https://github.com/Munsik/engineering-notes/blob/d545b6a7aa969d51d8098c433d401a06e4c6c5be/planning/reviews/evidence-103/batch137-sources.tsv)

- 탐지 03은 실험 1~4의 동작 판정이 두 회차와 ECH에서 같았다. 서비스와 필터를 함께 바꿨던 mw1·mw2 비교를 같은 서비스의 window 조건만 바꾼 실험 5로 다시 재서, 여덟 주기 모두 이름 조건은 회복 통지가 나가고 `group_hash`를 더하면 없었다. scope 비교는 구간 길이와 평가 시점을 맞춰 생략 4/0, V2 0/4였다. [lab](https://github.com/Munsik/engineering-notes/tree/d545b6a7aa969d51d8098c433d401a06e4c6c5be/labs/detection/silencing/rerun-local)
- 이상 탐지 06은 ECH 실습 기대값 1~5와 replay가 두 회차 모두 같았다. 임시 결과는 확정 전 매분 `event.ingested`를 다시 쓰고, 임시 점수가 기준을 넘어도 임시 결과를 뺀 규칙은 확정 뒤에 경보를 열었다. ECH의 1분 규칙 이른 경보는 재현되지 않아 본문에 적었다. [lab](https://github.com/Munsik/engineering-notes/tree/d545b6a7aa969d51d8098c433d401a06e4c6c5be/labs/anomaly-detection/alert-ingested/rerun-local)
- 두 글의 C13은 ECH 원본이 없어 보류를 유지한다(새 실행으로 대체하지 않음). 요점은 바꾸지 않아 독해 재시험은 하지 않았다.
- [54개 기준](https://github.com/Munsik/engineering-notes/blob/d545b6a7aa969d51d8098c433d401a06e4c6c5be/planning/reviews/evidence-103/matrix.tsv)은 근거 4,340건·적용 밖 1,154건·미결 70→68건이다. `--require-complete`는 종료 코드 1이다. [추가 검토](https://github.com/Munsik/engineering-notes/blob/d545b6a7aa969d51d8098c433d401a06e4c6c5be/planning/reviews/evidence-103/project-v1.tsv)는 변경 없이 확인 396건·미확인 88건이다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/d545b6a7aa969d51d8098c433d401a06e4c6c5be/planning/reviews/evidence-103/pr100-history-24e8809.md)

2026-12-26 한국 시각 23:18:50 시작. 한국어 [0409055](https://github.com/Munsik/engineering-notes/commit/0409055529504f57aa193a03385c4b2e7cc8cef0), 영어 [eb59bdd](https://github.com/Munsik/engineering-notes/commit/eb59bdd610a261486c7179de37aa642764f3c1b5), 기록 [d545b6a](https://github.com/Munsik/engineering-notes/commit/d545b6a7aa969d51d8098c433d401a06e4c6c5be). 빌드와 링크·SEO·한영 번역, 기존 검사 묶음, 320·1280px 일반 진입과 요점 직행 각 8건을 확인했다. 정상 푸시 1회 후 원격과 일치했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/52044117107)의 build는 11:25:14~11:28:54에 통과했다. Ready 전환·병합·배포는 하지 않았다.
