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

## 최신 검토 · [af705ec](https://github.com/Munsik/engineering-notes/commit/af705ec1d0841f1e565015d153119c3571ae82c5) · Draft 유지

제조 AIOps(이상 탐지 09)와 ES|QL(검색 03)의 단일 기록을 사전 계획 뒤 서로 독립인 새 로컬 9.6.0 노드 두 곳에서 반복했다. 서브에이전트 두 명이 글마다 주장 목록과 계획 초안을 읽기 전용으로 만들었고 실험·분석·커밋은 조정자가 했다. [편별 근거](https://github.com/Munsik/engineering-notes/blob/af705ec1d0841f1e565015d153119c3571ae82c5/planning/reviews/evidence-103/batch140-review.md) · [주장별 출처](https://github.com/Munsik/engineering-notes/blob/af705ec1d0841f1e565015d153119c3571ae82c5/planning/reviews/evidence-103/batch140-sources.tsv)

- 이상 탐지 09는 ECH A2 시험의 ML 요청(`mes.mjs`)을 그대로 보내고 축약 없는 응답과 환경을 남겼다. 사전 기대값 1–4가 두 환경 모두 맞았고 점수 94.89는 ECH와 같았다(typical은 1e-13 수준 차이). 본문이 인용한 오프라인 검사 7개도 두 번씩 같은 출력이었다. ECH 시험은 배포 한 곳·같은 설정의 job 두 개였음을 밝히고 표의 "1회/2회"를 job 1/job 2로 고쳤다. workflow의 AI 단계는 유료 추론 커넥터라 반복하지 않았다. C13 근거, C12 보류. 본문 한국어 [00b3be3](https://github.com/Munsik/engineering-notes/commit/00b3be3f019f4c6abf7686b08cc5d0125ff5381b), 영어 [3b10c7f](https://github.com/Munsik/engineering-notes/commit/3b10c7fbe664d928aedc597c29ce69ebc3cb7ac9). [lab](https://github.com/Munsik/engineering-notes/tree/af705ec1d0841f1e565015d153119c3571ae82c5/labs/field-validation/rerun-local)
- 검색 03은 12월 14일 ECH 콘솔(주석만 있음) 요청을 두 노드에서 두 번씩 보내 17개 결과가 모두 주석과 같았다. 사전 등록한 `Pools` 대조는 english·standard 모두 0건으로 기대와 달라 관측만 적었다. A–G 두 회차는 같은 노드 연달아, `NOW()` 창 미기록, F·H 단일 실행으로 범위를 적었다. 9.5.7과 ECH 9.5.5는 로컬 이미지가 없어 C12·C13 보류. [lab](https://github.com/Munsik/engineering-notes/tree/af705ec1d0841f1e565015d153119c3571ae82c5/labs/search/esql/rerun-local)
- 네 글 모두 핵심 판단 박스를 바꾸지 않아 독해 재시험은 하지 않았다.
- [54개 기준](https://github.com/Munsik/engineering-notes/blob/af705ec1d0841f1e565015d153119c3571ae82c5/planning/reviews/evidence-103/matrix.tsv)은 근거 4,345건·적용 밖 1,154건·미결 64→63건이다. `--require-complete`는 종료 코드 1이다. [추가 검토](https://github.com/Munsik/engineering-notes/blob/af705ec1d0841f1e565015d153119c3571ae82c5/planning/reviews/evidence-103/project-v1.tsv)는 V 변동 없음, 확인 396건·미확인 88건이다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/af705ec1d0841f1e565015d153119c3571ae82c5/planning/reviews/evidence-103/pr100-history-fb6ab0c.md)

2026-12-27 한국 시각 16:27:40 시작. 한국어 [e32ec88](https://github.com/Munsik/engineering-notes/commit/e32ec88236295056a9981193d88172fc49b40b0b), 영어 [a5490a5](https://github.com/Munsik/engineering-notes/commit/a5490a54b30b1911a2df968a2705d9e39f19f672), 기록 [af705ec](https://github.com/Munsik/engineering-notes/commit/af705ec1d0841f1e565015d153119c3571ae82c5). 빌드와 링크·SEO·한영 번역, 기존 검사 묶음, 320·1280px 일반 진입과 요점 직행 각 8건을 확인했다. 정상 푸시 1회 후 원격과 일치했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/52076699821)의 build는 16:43:32~16:47:06에 통과했다. Ready 전환·병합·배포는 하지 않았다.
