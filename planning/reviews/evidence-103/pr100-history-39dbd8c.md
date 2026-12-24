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

## 최신 검토 · [39dbd8c](https://github.com/Munsik/engineering-notes/commit/39dbd8c28ad30ebca40344c9716e7abbc295606e) · Draft 유지

수집 08과 이상 탐지 03의 한영 원고를 개정했다. [편별 근거와 반론](https://github.com/Munsik/engineering-notes/blob/39dbd8c28ad30ebca40344c9716e7abbc295606e/planning/reviews/evidence-103/batch96-review.md) · [출처 대조표](https://github.com/Munsik/engineering-notes/blob/39dbd8c28ad30ebca40344c9716e7abbc295606e/planning/reviews/evidence-103/batch96-sources.tsv) · [실험 계획·코드·원본](https://github.com/Munsik/engineering-notes/tree/582aa64c1163a9871eed52af7c76461bee4e7560/labs/editorial-103/collector-and-cardinality).

- 수집 08은 정책 수신만 확인했을 때 다음 그룹 배포를 보류한다. 합성 문서 두 건을 모두 찾았어도 등록 ID가 바뀌거나 사라지면 새 등록에 맡긴 순번 중 한 건만 확인된다. 실제 Agent 교체와 구분했다.
- 이상 탐지 03은 15분당 최대 500과 전체 호스트 수를 구분한다. 호스트별 분할 요청에서 전체 고유값 수를 생략하자 두 회차 모두 HTTP 400이었고 500으로 복원하자 추정값이 26mb로 돌아왔다. 학습 중 최고치는 별도로 확인한다.
- [54개 기준](https://github.com/Munsik/engineering-notes/blob/39dbd8c28ad30ebca40344c9716e7abbc295606e/planning/reviews/evidence-103/matrix.tsv)에서 두 편의 C06을 확인했다. 보안 36편 포함 103편 중 미결은 41편 272→270건이다. 근거 기록 4,138건, 적용 밖 1,154건이다. `--require-complete`는 미결로 종료 코드 1이다.
- [추가 검토](https://github.com/Munsik/engineering-notes/blob/39dbd8c28ad30ebca40344c9716e7abbc295606e/planning/reviews/evidence-103/project-v1.tsv)에서 수집 08 V11을 확인했다. 44편에서 확인 289건, 미확인 195건이며 별도 미기록은 59편이다. [모델 대리 시험](https://github.com/Munsik/engineering-notes/tree/39dbd8c28ad30ebca40344c9716e7abbc295606e/labs/editorial-103/reader/retest96)의 수집 단답과 설명형이 달라 C26을 보류한다. 두 편의 V09와 실제 독자 검증도 남았다.
- [인계 14편과 편별 커밋](https://github.com/Munsik/engineering-notes/blob/39dbd8c28ad30ebca40344c9716e7abbc295606e/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 인계 87건은 전체 미결에 포함된다. 이번 두 편은 인계 밖이다. [직전 PR 본문](https://github.com/Munsik/engineering-notes/blob/39dbd8c28ad30ebca40344c9716e7abbc295606e/planning/reviews/evidence-103/pr100-history-ece0a7c.md)

2026-12-25 한국 시각 07:33:32 시작. 한영 두 쌍의 개별 검토는 07:38:02~07:40:26에 겹쳤다. [한국어](https://github.com/Munsik/engineering-notes/commit/e2412cbc756b07107e6114429d8865b528346202) · [영어](https://github.com/Munsik/engineering-notes/commit/fc664f70a0b42f94abef55fcc5134bc73a145892). 07:42:06~07:44:38 빌드·링크 251쪽, SEO 250쪽, 번역, 320·1280px 일반 진입과 요점 직행 각 8건, 표·이미지·언어 전환, 한영 각 25편 원본 대조와 controlled 검증을 통과했다. 07:45:26 추가 검사를 마치고 103편 한영 해시와 번역 기준 원문을 대조했다. 07:46:02 정상 푸시 1회 후 원격과 일치를 확인했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51680776947)는 07:46:07 생성됐다. build는 07:46:15~07:51:01(4분 46초)에 실행돼 근거표와 탐지 실습·화면 검사까지 통과했다. 07:51:11 최신 SHA의 성공을 재확인했다. 미결이 남아 최종 승인·Ready 전환·병합·배포는 하지 않았다.
