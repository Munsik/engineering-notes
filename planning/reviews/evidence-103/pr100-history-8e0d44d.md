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

## 최신 검토 · [8e0d44d](https://github.com/Munsik/engineering-notes/commit/8e0d44d63c32e1ba2040085e5dbd5cb3c0d3bdae) · Draft 유지

이상 탐지 09와 검색 01의 한영 원고를 개정했다. [근거와 반론](https://github.com/Munsik/engineering-notes/blob/8e0d44d63c32e1ba2040085e5dbd5cb3c0d3bdae/planning/reviews/evidence-103/batch100-review.md) · [출처 대조표](https://github.com/Munsik/engineering-notes/blob/8e0d44d63c32e1ba2040085e5dbd5cb3c0d3bdae/planning/reviews/evidence-103/batch100-sources.tsv) · [실험 계획·코드·응답](https://github.com/Munsik/engineering-notes/tree/1aaa3fcef55c5059624b7f1fbbebec734dd389d3/labs/editorial-103/targets-and-routing)

- 이상 탐지 09는 자동화할 조치와 설비를 현장 책임자가 정하고 승인 대상과 요청 대상을 실행별로 대조한다. 합성 기록에서 요청 대상만 맞바꾸자 두 승인 모두 대상이 달랐다. 실제 설비는 조작하지 않았다.
- 검색 01은 사용자 지정 라우팅을 쓰는 경우 원본 이벤트 키의 고유성을 확인한다. 두 샤드의 같은 문서 ID를 묶으면 1행, 이벤트 키로 묶으면 2행이었다. 두 비교 모두 격리한 Elasticsearch 9.6.0 Trial에서 두 번 확인했다.
- [54개 기준](https://github.com/Munsik/engineering-notes/blob/8e0d44d63c32e1ba2040085e5dbd5cb3c0d3bdae/planning/reviews/evidence-103/matrix.tsv)에서 이상 탐지 09의 기능 상태(C06)를 확인했다. 보안 36편 포함 103편에서 근거 4,146건, 적용 밖 1,154건, 미결 41편 263→262건이다. `--require-complete`는 미결로 종료 코드 1이다.
- [추가 검토](https://github.com/Munsik/engineering-notes/blob/8e0d44d63c32e1ba2040085e5dbd5cb3c0d3bdae/planning/reviews/evidence-103/project-v1.tsv)는 44편 확인 289건·미확인 195건이며 59편은 미기록이다. 두 편의 V11 근거를 갱신했다. [모델 대리 시험](https://github.com/Munsik/engineering-notes/tree/8e0d44d63c32e1ba2040085e5dbd5cb3c0d3bdae/labs/editorial-103/reader/retest100)에서 이상 탐지 09는 영어 설명과 최종 답이 달랐고 검색 01은 답변 형식에 따라 판단이 갈렸다. 두 편 모두 C26·V09를 보류했다. 실제 독자 검증과 최종 승인도 남았다.
- [인계 14편과 편별 커밋](https://github.com/Munsik/engineering-notes/blob/8e0d44d63c32e1ba2040085e5dbd5cb3c0d3bdae/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 인계 미결 87건은 전체에 포함된다. 이번 두 편은 인계 밖이다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/8e0d44d63c32e1ba2040085e5dbd5cb3c0d3bdae/planning/reviews/evidence-103/pr100-history-ee1cb50.md)

2026-12-25 한국 시각 11:32:39 시작. 개별 검토는 11:34:44~11:37:36에 겹쳤다. 한국어 [e06b425](https://github.com/Munsik/engineering-notes/commit/e06b425f3c782668a79112337b603cac26532812), 영어 [d123bd0](https://github.com/Munsik/engineering-notes/commit/d123bd0e8a67e7912781eb18d272799bc55e3e64). 11:39:01~11:41:38 빌드·링크 251쪽·SEO 250쪽·한영 번역과 320·1280px 일반 진입 및 요점 직행 각 8건, 표·도식·이미지와 언어 전환을 확인했다. 11:43:36 추가 근거 검사를 마쳤고 103편의 한영 해시와 번역 기준 원문이 일치했다. 11:44:17 정상 푸시 1회 후 원격과 일치했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51711555249)는 11:44:21 생성됐다. build는 11:44:36~11:48:11(3분 35초)에 실행돼 근거표·탐지 실습·화면 검사까지 통과했다. 11:48:16 최신 SHA의 성공을 재확인했다. Ready 전환·병합·배포는 하지 않았다.
