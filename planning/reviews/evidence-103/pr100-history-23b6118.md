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

## 최신 검토 · [23b6118](https://github.com/Munsik/engineering-notes/commit/23b6118175c54483f285133ab37f588a1a690c85) · Draft 유지

운영 루프(이상 탐지 10)와 Universal Alerting(탐지 02)의 단일 실습을 사전 계획 뒤 서로 독립인 로컬 9.6.0 환경 두 곳에서 반복해 두 글의 C12를 확인했다. 실험·분석·커밋은 조정자가 했고 서브에이전트 두 명이 글마다 반복 가능한 주장과 좁힐 문장을 읽기 전용으로 분류했다. [편별 근거](https://github.com/Munsik/engineering-notes/blob/23b6118175c54483f285133ab37f588a1a690c85/planning/reviews/evidence-103/batch138-review.md) · [주장별 출처](https://github.com/Munsik/engineering-notes/blob/23b6118175c54483f285133ab37f588a1a690c85/planning/reviews/evidence-103/batch138-sources.tsv)

- 이상 탐지 10은 사전 등록 16개 판정 중 15개가 두 회차 모두 맞았다. 9.5.5에 없던 예외 없는 대조 작업에는 셋째 밤 h07 기록(30.7, 26.0)이 남아 예외의 효과를 학습과 분리했다. triage 구간 수 4(기대 5 이상)는 편차로 적었고, 판정 집계의 한 변수 비교 다섯 가지가 기대와 같았다. 9.5.5 단일 관측은 범위를 적었다. [lab](https://github.com/Munsik/engineering-notes/tree/23b6118175c54483f285133ab37f588a1a690c85/labs/anomaly-detection/operating-loop/rerun-local)
- 탐지 02는 ECH 첫 실험 반복, 설정 하나씩 바꾼 룰과 Classic delay 1·2, Workflow 준비 시각만 다른 정책, 정책 범위 다섯 가지를 실측했다. `workflow_not_found` 실패도 `.alert-actions`에 `fire`·`notified`로 남고, `resolve`는 recovering 1이어도 no_data 평가에서 닫혔다. signal 변형은 드라이버 결함으로 만들지 못했고 정책 생성 시각 때문에 생긴 `unmatched` 2건과 함께 기록했다. 두 번째 실험은 로컬 두 회 원본을 재집계했고 351행 계산을 스크립트로 재현했다. [lab](https://github.com/Munsik/engineering-notes/tree/23b6118175c54483f285133ab37f588a1a690c85/labs/detection/universal-alerting/rerun-local)
- 두 글의 C13은 ECH 원본이 없어 보류를 유지한다(새 실행으로 대체하지 않음). 핵심 판단 박스는 바꾸지 않아 독해 재시험은 하지 않았다.
- [54개 기준](https://github.com/Munsik/engineering-notes/blob/23b6118175c54483f285133ab37f588a1a690c85/planning/reviews/evidence-103/matrix.tsv)은 근거 4,342건·적용 밖 1,154건·미결 68→66건이다. `--require-complete`는 종료 코드 1이다. [추가 검토](https://github.com/Munsik/engineering-notes/blob/23b6118175c54483f285133ab37f588a1a690c85/planning/reviews/evidence-103/project-v1.tsv)는 V 변동 없음, 확인 396건·미확인 88건이다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/23b6118175c54483f285133ab37f588a1a690c85/planning/reviews/evidence-103/pr100-history-d545b6a.md)

2026-12-27 한국 시각 11:30:08 시작. 한국어 [e59d09c](https://github.com/Munsik/engineering-notes/commit/e59d09c5a9956cf2bb92f78a095e50fdd3918e1a), 영어 [ea9e82c](https://github.com/Munsik/engineering-notes/commit/ea9e82cfd5ca94a676d05b9109782687cc86d2ad), 기록 [23b6118](https://github.com/Munsik/engineering-notes/commit/23b6118175c54483f285133ab37f588a1a690c85). 빌드와 링크·SEO·한영 번역, 기존 검사 묶음, 320·1280px 일반 진입과 요점 직행 각 8건을 확인했다. 정상 푸시 1회 후 원격과 일치했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/52062595525)의 build는 14:25:44~14:29:39에 통과했다. Ready 전환·병합·배포는 하지 않았다.
