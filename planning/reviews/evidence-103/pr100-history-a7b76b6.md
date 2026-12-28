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

## 최신 검토 · [a7b76b6](https://github.com/Munsik/engineering-notes/commit/a7b76b6a44d3c7b1553a5407e32016f0a55af05f) · Draft 유지

데이터 설계 03과 수집 06의 한영 원고를 개정했다. [편별 근거와 반론](https://github.com/Munsik/engineering-notes/blob/a7b76b6a44d3c7b1553a5407e32016f0a55af05f/planning/reviews/evidence-103/batch101-review.md) · [출처 대조표](https://github.com/Munsik/engineering-notes/blob/a7b76b6a44d3c7b1553a5407e32016f0a55af05f/planning/reviews/evidence-103/batch101-sources.tsv) · [실험 계획·코드·원응답](https://github.com/Munsik/engineering-notes/tree/a7b76b6a44d3c7b1553a5407e32016f0a55af05f/labs/editorial-103/objects-and-receipts)

- 데이터 설계 03은 두 배 보관에 필요한 용량을 현재 코덱 기준으로 계산한다. 기존 두 회차에서 best_compression 대비 필요한 primary 용량은 base 약 110.5%, fields200 약 95.1%였다. 별도 시험에서 합성 원문이 이름과 시간의 짝을 잃었다. 앱이 읽은 결과까지 확인하도록 고쳤다.
- 수집 06은 송신 ID와 수신 시각을 따로 대조한다. 과거 두 시험 모두 출력 중복이 0인데도 1,600개 ID가 각각 두 번 저장됐다. 별도 시험에서 최신 수신 시각 하나를 비우자 1분 전 도착한 호스트가 16분 무수신으로 표시됐다. 새 비교 두 가지는 격리한 Elasticsearch 9.6.0 Trial에서 각각 두 번 실행했고 요약이 일치했다.
- [54개 기준](https://github.com/Munsik/engineering-notes/blob/a7b76b6a44d3c7b1553a5407e32016f0a55af05f/planning/reviews/evidence-103/matrix.tsv)은 보안 36편 포함 103편에서 근거 4,146건·적용 밖 1,154건·미결 41편 262건으로 변동 없다. `--require-complete`는 미결로 종료 코드 1이다. [추가 검토](https://github.com/Munsik/engineering-notes/blob/a7b76b6a44d3c7b1553a5407e32016f0a55af05f/planning/reviews/evidence-103/project-v1.tsv)는 44편 확인 289건·미확인 195건이며 59편은 미기록이다. 두 편 모두 V11의 근거를 갱신했다.
- [모델 대리 시험](https://github.com/Munsik/engineering-notes/tree/a7b76b6a44d3c7b1553a5407e32016f0a55af05f/labs/editorial-103/reader/retest101)에서 영어 제한 단답과 설명형 답이 달랐다. 추가 문항에서도 키 구조가 달라질 때의 보류 조건과 전송 경로의 원인 판단을 한국어에서 잘못 읽었다. C26·V09, 실제 독자 검증과 최종 승인을 보류했다.
- [인계 14편과 편별 커밋](https://github.com/Munsik/engineering-notes/blob/a7b76b6a44d3c7b1553a5407e32016f0a55af05f/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 이번 두 편은 후속 재심이다. 인계 14편의 미결 87건은 전체에 포함된다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/a7b76b6a44d3c7b1553a5407e32016f0a55af05f/planning/reviews/evidence-103/pr100-history-8e0d44d.md)

2026-12-25 한국 시각 12:31:22 시작. 개별 검토가 겹친 구간은 12:33:12~12:36:37이다. 한국어 [bee220c](https://github.com/Munsik/engineering-notes/commit/bee220cbcc6b3c45278707923baa654f52d84158), 영어 [0416670](https://github.com/Munsik/engineering-notes/commit/0416670018c1d06e3c8990d4ecf959222c3ecf33). 12:38:04~12:40:43 빌드와 링크 251쪽·SEO 250쪽·한영 번역, 320·1280px 일반 진입과 요점 직행 각 8건, 표·도식·이미지·언어 전환을 확인했다. 12:43:11 근거 검사를 마쳤고 103편의 한영 해시와 번역 기준 원문이 일치했다. 12:43:47 정상 푸시 1회 후 원격과 일치했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51719086715)는 12:43:53 생성됐다. build는 12:43:59~12:47:27(3분 28초)에 실행돼 근거표·탐지 실습·화면 검사까지 통과했다. 12:47:37에 최신 SHA의 검증을 마쳤다. Ready 전환·병합·배포는 하지 않았다.
