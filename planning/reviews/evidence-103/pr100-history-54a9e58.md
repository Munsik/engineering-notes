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

## 최신 검토 · [54a9e58](https://github.com/Munsik/engineering-notes/commit/54a9e58395b16bcbead91c6e3bc64bdb725d21b4) · Draft 유지

- 보안 36편을 포함한 한영 103편 중 41편에 [54개 기준](https://github.com/Munsik/engineering-notes/blob/54a9e58395b16bcbead91c6e3bc64bdb725d21b4/planning/reviews/evidence-103/matrix.tsv) 미결 **289→287건**이 남았다. 근거 4,121건, 적용 밖 1,154건이다. 수집 05와 데이터 설계 06의 기능 지원 범위(C06)를 확인했다. `check_matrix.py --require-complete`는 미결로 종료 코드 1이다.
- [v1.0 기록](https://github.com/Munsik/engineering-notes/blob/54a9e58395b16bcbead91c6e3bc64bdb725d21b4/planning/reviews/evidence-103/project-v1.tsv)은 44편에 근거 277건, 미확인 208→207건이다. 59편은 미등록이고 103편 모두 최종 승인 전이다. 데이터 설계 06의 한영 화면과 판단 조건을 확인했다. 두 편 모두 한국어 모델 단답과 설명형 답변이 엇갈려 C26·V09를 보류했다. 실제 독자 시험은 미확인이다.
- [수정·재심 근거](https://github.com/Munsik/engineering-notes/blob/54a9e58395b16bcbead91c6e3bc64bdb725d21b4/planning/reviews/evidence-103/batch87-review.md) · [출처별 해시](https://github.com/Munsik/engineering-notes/blob/54a9e58395b16bcbead91c6e3bc64bdb725d21b4/planning/reviews/evidence-103/batch87-sources.tsv) · [9.6.0 Trial 두 회차 원본](https://github.com/Munsik/engineering-notes/tree/54a9e58395b16bcbead91c6e3bc64bdb725d21b4/labs/editorial-103/sequence-and-subfields). 순번 배열 `[7,7]`에서 `MV_COUNT`는 long 2개, keyword 1개를 반환했다. 새 하위 필드를 추가한 뒤에는 무시된 문서가 없어도 기존 문서가 검색에서 빠졌다. 해당 문서를 다시 색인해 두 ID를 모두 확인했다.
- [14편 인계](https://github.com/Munsik/engineering-notes/blob/54a9e58395b16bcbead91c6e3bc64bdb725d21b4/planning/reviews/evidence-103/handoff-7f1a678.md)는 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 이 14편의 미결 94→93건은 전체에 포함한다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/54a9e58395b16bcbead91c6e3bc64bdb725d21b4/planning/reviews/evidence-103/pr100-history-2fc5dea.md)

2026-12-24 한국 시각 22:28:36 시작. 두 담당자의 계획·근거 작성이 겹친 구간은 22:31:16~22:32:41이다. 요점 보완 뒤 22:39:40~22:42:02 최종 합본에서 빌드, 링크 251쪽, SEO 250쪽, 번역, 보관 원본 한영 각 25편을 확인했다. 두 언어 320·1280px에서 일반 진입과 요점 직행 각 8건, 언어 전환과 표·도식을 확인했다. 22:43:43 정상 푸시 후 원격 트리와 한영 네 파일의 해시, 번역 기준을 대조했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51597334019)는 22:43:50 생성됐다. build는 22:43:57~22:48:35(4분 38초)에 실행돼 검토표 정합성, 원본 대조, 탐지 실습과 화면 검사를 포함해 성공했다. 최종 승인·Ready 전환·병합·배포는 하지 않았다.
