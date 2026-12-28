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

## 최신 검토 · [6060c62](https://github.com/Munsik/engineering-notes/commit/6060c62e53b8cb8a80c4776f2811f93b48a8cdec) · Draft 유지

- [54개 기준](https://github.com/Munsik/engineering-notes/blob/6060c62e53b8cb8a80c4776f2811f93b48a8cdec/planning/reviews/evidence-103/matrix.tsv)의 미결은 298건에서 296건으로 줄었다. 보안 36편을 포함한 103편 중 41편에 미결이 있다. 근거 기록 4,112건, 적용 범위 밖 1,154건이다. `check_matrix.py --require-complete`는 종료 코드 1이다.
- [공통 지침 v1.0](https://github.com/Munsik/engineering-notes/blob/6060c62e53b8cb8a80c4776f2811f93b48a8cdec/planning/reviews/evidence-103/project-v1.tsv)은 두 편의 근거와 해시를 갱신했다. 등록 44편에서 확인 272건과 미확인 212건은 그대로다. 미등록 59편을 포함해 103편 모두 추가 검토가 남았다.
- 이상 탐지 07의 공식 출처(C05)를 대조했다. 호스트 하나의 중단을 놓쳤을 때 집계 범위부터 확인하도록 요점을 고쳤다. 제공 설정의 10분 구간과 기존 합성 실험의 1시간 구간을 구분했다.
- 검색 01의 기능별 구독(C07)을 대조했다. 같은 ID가 다른 날짜의 문서를 가리킬 수 있어 인덱스와 ID를 함께 확인하도록 바꿨다. 쿼리를 실행할 수 있어도 자동화와 알림에는 별도 조건이 따른다. [근거와 반례](https://github.com/Munsik/engineering-notes/blob/6060c62e53b8cb8a80c4776f2811f93b48a8cdec/planning/reviews/evidence-103/batch81-review.md) · [출처 71행](https://github.com/Munsik/engineering-notes/blob/6060c62e53b8cb8a80c4776f2811f93b48a8cdec/planning/reviews/evidence-103/batch81-sources.tsv)
- 수정 전후 각각 한영 네 입력을 세 방식으로 두 번씩 시험했다. [모델 대리 독해](https://github.com/Munsik/engineering-notes/tree/6060c62e53b8cb8a80c4776f2811f93b48a8cdec/labs/editorial-103/reader/retest81)에서 단답과 설명이 계속 엇갈려 두 편의 C26과 V09를 보류했다. 실제 독자 시험은 미확인이다. 320·1280px 일반 진입과 핵심 판단 직행 각 8/8, 언어 전환·표·그림을 확인했다.
- [인계 14편](https://github.com/Munsik/engineering-notes/blob/6060c62e53b8cb8a80c4776f2811f93b48a8cdec/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 이들 원고의 미결 98건은 전체 296건에 포함한다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/6060c62e53b8cb8a80c4776f2811f93b48a8cdec/planning/reviews/evidence-103/pr100-history-247ee6c.md)

2026-12-24 한국 시각 16:30:03 시작, 병렬 검토 16:34:17~16:35:39. 빌드·링크 251쪽·SEO 250쪽·번역·보관 원본·검토표 정합성 검사를 통과했다. 16:44:39 정상 푸시 후 원격 트리와 원고 4개의 해시, 번역 기준을 재확인했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51538706519)는 16:44:46에 생성됐다. build는 16:44:52~16:48:22에 실행됐고 16:48:32에 성공을 확인했다. 최종 승인·Ready 전환·병합·배포는 하지 않았다.
