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

## 최신 검토 · [be90f3a](https://github.com/Munsik/engineering-notes/commit/be90f3a126b481710a0eaabdab351b58a0f2116e) · Draft 유지

보안 36편을 포함한 103편 중 41편에 [공통 미결 316건](https://github.com/Munsik/engineering-notes/blob/be90f3a126b481710a0eaabdab351b58a0f2116e/planning/reviews/evidence-103/matrix.tsv)이 남았다. 확인 4,092건, 비해당 1,154건으로 변동이 없다. [추가 기준](https://github.com/Munsik/engineering-notes/blob/be90f3a126b481710a0eaabdab351b58a0f2116e/planning/reviews/evidence-103/project-v1.tsv)은 두 편의 V11과 데이터 설계 07의 V03을 확인해 등록 44편의 확인이 239→242건, 미확인이 245→242건으로 바뀌었다. 미등록 59편도 검토 대상이다. `--require-complete`는 미결로 종료 코드 1이다.

- **수집 05** · 한 문서에 순번이 두 개, 다른 문서에는 순번이 없으면 전체 문서 수와 비어 있지 않은 순번별 건수가 모두 맞을 수 있다. 9.6.0 Trial의 새 노드 두 회차 모두 범위를 좁히기 전에 값 개수를 검사해 두 문서를 찾았다. 이벤트마다 한 문서를 저장하는 경로에서 송신 성공 목록과 함께 확인한다.
- **데이터 설계 07** · 기기 b의 첫 요청과 재시도가 모두 409여도 빠진 측정값은 하나였다. 과거 두 회차의 응답을 재검산하고 별도 합성 원장 5가지로 복구 판단을 두 번 비교했다. 기기별 원본과 저장값을 확인할 수 없다면 폐기와 재전송을 보류한다.
- [한국어](https://github.com/Munsik/engineering-notes/commit/511bc5e600613e5f4d5ce1da24c8e38d8c803a1e) · [영어](https://github.com/Munsik/engineering-notes/commit/87558f57c6fdb4cffbfaded9b1c53c628328fa13) · [시험 코드와 응답](https://github.com/Munsik/engineering-notes/tree/be90f3a126b481710a0eaabdab351b58a0f2116e/labs/editorial-103/sequence-shape) · [반론과 재심](https://github.com/Munsik/engineering-notes/blob/be90f3a126b481710a0eaabdab351b58a0f2116e/planning/reviews/evidence-103/batch71-review.md) · [출처 90행](https://github.com/Munsik/engineering-notes/blob/be90f3a126b481710a0eaabdab351b58a0f2116e/planning/reviews/evidence-103/batch71-sources.tsv)
- 한영 320·1280px 일반 진입과 핵심 판단 직행 각 8/8, 언어 전환과 표·도식·링크를 확인했다. 변경한 요점 네 개를 모델로 다시 시험했다. 단답은 1/4, 설명형은 4/4가 기대와 일치해 C26을 두 편 모두 보류했다. 실제 독자는 미확인이다.
- [인계 14편](https://github.com/Munsik/engineering-notes/blob/be90f3a126b481710a0eaabdab351b58a0f2116e/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 이들 원고의 미결 101건은 전체 316건에 포함한다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/be90f3a126b481710a0eaabdab351b58a0f2116e/planning/reviews/evidence-103/pr100-history-0acc83e.md) · [오프라인 작업 대조](https://github.com/Munsik/engineering-notes/blob/be90f3a126b481710a0eaabdab351b58a0f2116e/planning/reviews/evidence-103/batch65-review.md)

2026-12-24 한국 시각 06:34:59 시작, 두 편의 독립 편집이 겹친 시간은 06:37:04~06:38:43이다. 빌드, 링크, SEO 250쪽, 번역, 보관 원본과 검토표 정합성 검사를 통과했다. 06:45:37 정상 푸시 후 변경 파일 36개와 원고 해시 206개, 추가 검토표 해시 88개를 원격과 대조했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51445522396)는 06:45:44~06:49:42에 성공했다. build는 06:45:55~06:49:41에 실행됐다. 06:49:58에 최신 SHA의 검사 결과를 확인했다. 최종 승인·Ready 전환·병합·배포는 하지 않았다.
