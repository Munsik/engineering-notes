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

## 최신 검토 · [1338a8e](https://github.com/Munsik/engineering-notes/commit/1338a8ec2d8f3527283f04ea74678b2ea063ff4a) · Draft 유지

- [54개 기준](https://github.com/Munsik/engineering-notes/blob/1338a8ec2d8f3527283f04ea74678b2ea063ff4a/planning/reviews/evidence-103/matrix.tsv)에서 검색 07과 이상 탐지 08의 C08을 확인했다. 보안 36편 포함 103편 중 41편에 미결 302→300건이 남았다. 근거 기록 4,108건, 적용 범위 밖 1,154건이다. `check_matrix.py --require-complete`는 종료 코드 1이다.
- [공통 지침 v1.0](https://github.com/Munsik/engineering-notes/blob/1338a8ec2d8f3527283f04ea74678b2ea063ff4a/planning/reviews/evidence-103/project-v1.tsv)은 두 편의 적용 범위를 대조하고 이상 탐지 08의 V01을 확인했다. 등록 44편의 확인은 272건, 미확인은 213→212건이다. 미등록 59편을 포함해 103편 모두 추가 검토가 남았다.
- 검색 07에서 전체 11건이 일치해도 기본 페이지에 예외가 빠지는 상황을 Elasticsearch 9.6.0에서 두 번 확인했다. 별도 문자열 비교에서는 78자를 47자로 줄이자 절 ID가 남아도 승인 조건과 월요일 기한이 사라졌다.
- 이상 탐지 08에서 기존 합성 실행 두 회분을 재집계했다. 50점 이상은 룰과 캘린더 모두 160시간째만 남았다. 전체 확정 레코드를 보면 룰에는 145·146시간, 캘린더에는 161·162시간이 더 있었다. 실제 사고와 통지 여부는 미확인이다. [편별 근거와 반례](https://github.com/Munsik/engineering-notes/blob/1338a8ec2d8f3527283f04ea74678b2ea063ff4a/planning/reviews/evidence-103/batch79-review.md) · [출처 51행](https://github.com/Munsik/engineering-notes/blob/1338a8ec2d8f3527283f04ea74678b2ea063ff4a/planning/reviews/evidence-103/batch79-sources.tsv)
- 한영 320·1280px 일반 진입과 핵심 판단 직행 각 8/8, 언어 전환·표·그림을 확인했다. 두 편 모두 모델 대리 독해의 단답과 설명이 엇갈려 C26과 V09를 보류했다. 실제 독자 시험은 미확인이다.
- [인계 14편](https://github.com/Munsik/engineering-notes/blob/1338a8ec2d8f3527283f04ea74678b2ea063ff4a/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 이들 원고의 미결 98건은 전체 300건에 포함한다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/1338a8ec2d8f3527283f04ea74678b2ea063ff4a/planning/reviews/evidence-103/pr100-history-c90476d.md)

2026-12-24 한국 시각 14:35:56 시작, 병렬 검토 약 14:37:45~14:39:58. 최종 빌드, 링크 251쪽, SEO 250쪽, 번역, 보관 원본과 검토표 정합성 검사를 통과했다. 14:49:45 정상 푸시 뒤 변경 파일 45개와 원고 206개를 원격 Git 객체와 대조했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51521059105)는 14:49:49에 시작했다. build는 14:49:57~14:54:29에 실행됐고 14:54:46에 성공을 확인했다. 최종 승인·Ready 전환·병합·배포는 하지 않았다.
