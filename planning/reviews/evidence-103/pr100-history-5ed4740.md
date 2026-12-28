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

## 최신 검토 · [5ed4740](https://github.com/Munsik/engineering-notes/commit/5ed47408e4e1d74cf407abd0744e7ad09005becb) · Draft 유지

보안 36편을 포함한 103편 중 41편에 [공통 미결 312건](https://github.com/Munsik/engineering-notes/blob/5ed47408e4e1d74cf407abd0744e7ad09005becb/planning/reviews/evidence-103/matrix.tsv)이 남았다. 검색 08과 이상 탐지 10의 기획에 검증 범위와 ‘확인 필요’ 항목을 나눠 C08을 각각 확인했다. 확인 4,096건, 비해당 1,154건, 미결 314→312건이다. [추가 기준](https://github.com/Munsik/engineering-notes/blob/5ed47408e4e1d74cf407abd0744e7ad09005becb/planning/reviews/evidence-103/project-v1.tsv)은 두 편의 V08·V11을 재심해 등록 44편의 확인이 246→250건, 미확인이 238→234건이다. 미등록 59편도 검토 대상이다. `--require-complete`는 미결로 종료 코드 1이다.

- **검색 08** · 모델을 바꿀 때 필수 질문별로 정답 절이 화면에 남는지 확인한다. 보관된 두 회차 모두 정답 절이 상위 세 건에 든 질문은 36개에서 32개로 줄었다. 새 9.6.0 Trial의 두 회차에서 단위 벡터를 두 배로 키우면 cosine만 색인에 성공했다. 새 모델 추론은 수행하지 않았다.
- **이상 탐지 10** · 당직자 응답과 저장 단계의 시각을 구별한다. 1,000ms까지 인정할 때 합성 경보 다섯 건 중 기한 내 응답은 세 건이다. 초 아래를 버리자 두 회차 모두 1,001ms 응답까지 포함해 네 건으로 보였다. 누락 한 건은 따로 셌다. 실제 Workflow 지연은 측정하지 않았다.
- [한국어](https://github.com/Munsik/engineering-notes/commit/ae759788d115c62acf664208619cec02d2a9f359) · [영어](https://github.com/Munsik/engineering-notes/commit/b823883ebc0f6205792ef2cc0b9410a357d7ed7e) · [실험 코드와 응답](https://github.com/Munsik/engineering-notes/tree/5ed47408e4e1d74cf407abd0744e7ad09005becb/labs/editorial-103/vector-and-deadline) · [반론과 재심](https://github.com/Munsik/engineering-notes/blob/5ed47408e4e1d74cf407abd0744e7ad09005becb/planning/reviews/evidence-103/batch73-review.md) · [출처 46행](https://github.com/Munsik/engineering-notes/blob/5ed47408e4e1d74cf407abd0744e7ad09005becb/planning/reviews/evidence-103/batch73-sources.tsv)
- 한영 320·1280px 일반 진입과 핵심 판단 직행 각 8/8, 언어 전환·표·그림·링크를 확인했다. 요점 네 블록은 동일해 기존 모델 시험을 재사용했다. 두 편 모두 한국어 단답이 기대와 달라 C26을 보류했다. 실제 독자는 미확인이다.
- [인계 14편](https://github.com/Munsik/engineering-notes/blob/5ed47408e4e1d74cf407abd0744e7ad09005becb/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 이들 원고의 미결 101건은 전체 312건에 포함한다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/5ed47408e4e1d74cf407abd0744e7ad09005becb/planning/reviews/evidence-103/pr100-history-9b143d4.md) · [기존 개정안 재심](https://github.com/Munsik/engineering-notes/blob/5ed47408e4e1d74cf407abd0744e7ad09005becb/planning/reviews/evidence-103/batch65-review.md)

2026-12-24 한국 시각 08:26:44 시작, 병렬 편집 08:29:24~08:31:06. 빌드, 링크, SEO 250쪽, 번역, 보관 원본과 검토표 정합성 검사를 통과했다. 08:37:16 정상 푸시 후 변경 파일 30개, 원고 해시 206개와 추가 검토표 해시 88개를 원격과 대조했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51465130047)는 08:37:21~08:41:53에 성공했다. build는 08:37:29~08:41:52에 실행됐고 08:41:59에 결과를 확인했다. 최종 승인·Ready 전환·병합·배포는 하지 않았다.
