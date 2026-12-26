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

## 최신 검토 · [fccce48](https://github.com/Munsik/engineering-notes/commit/fccce480ba59ac7a8904ea7db9c79c3d09f962fe) · Draft 유지

**보안 36편을 포함한 103편 중 41편에 [공통 미결 322건](https://github.com/Munsik/engineering-notes/blob/fccce480ba59ac7a8904ea7db9c79c3d09f962fe/planning/reviews/evidence-103/matrix.tsv)이 남았습니다.** 4,086건 확인, 1,154건 비해당입니다. 검색 06·11과 이상 탐지 08의 핵심 판단 독해를 재심 대상으로 돌려 319건에서 3건 늘었습니다. [추가 기준](https://github.com/Munsik/engineering-notes/blob/fccce480ba59ac7a8904ea7db9c79c3d09f962fe/planning/reviews/evidence-103/project-v1.tsv)은 44편에 확인 225건, 미확인 259건을 기록했습니다. 미등록 59편을 포함해 최종 승인 전입니다. `--require-complete`는 미결로 종료 코드 1입니다.

- [오프라인 작업 10편의 변경 이유와 반례](https://github.com/Munsik/engineering-notes/blob/fccce480ba59ac7a8904ea7db9c79c3d09f962fe/planning/reviews/evidence-103/batch65-review.md) · [한국어](https://github.com/Munsik/engineering-notes/commit/210861f9cb5f90f9c44278d512d9f2bda2c55391) · [영어](https://github.com/Munsik/engineering-notes/commit/4bae7bd8f87c6361d23843ba1c2ae4b3fe3fe087) · [영문 순위 표기](https://github.com/Munsik/engineering-notes/commit/b69b1057ecc91458e72aa71bb4dfd650c77b7dac) · [실습 Console](https://github.com/Munsik/engineering-notes/commit/7e891b7f7c49af5a90a7c1d4f83722a606544981) · [출처](https://github.com/Munsik/engineering-notes/blob/fccce480ba59ac7a8904ea7db9c79c3d09f962fe/planning/reviews/evidence-103/batch65-sources.tsv)
- 검색 01·04·06·10·11, 이상 탐지 06·08·11, 탐지 02, 변경 11과 한영 검색 목차를 갱신했습니다. [저장 자료 검산](https://github.com/Munsik/engineering-notes/tree/fccce480ba59ac7a8904ea7db9c79c3d09f962fe/labs/editorial-103/decision-units) 두 번의 출력은 일치했습니다. [검색 오류·알림 수신](https://github.com/Munsik/engineering-notes/tree/fccce480ba59ac7a8904ea7db9c79c3d09f962fe/labs/editorial-103/span-and-receipt)의 기존 합성 시험 두 회차도 요청과 응답을 재검증했습니다. 이번 회차에 제품을 새로 실행하지 않았습니다.
- PC·모바일과 한영 조합 40건씩 일반 진입과 핵심 판단 직행을 확인했습니다. 자유 응답·단답·설명과 추가 질문은 모델 대리 시험입니다. 실제 독자 이해도는 미확인입니다.
- [인계 14편](https://github.com/Munsik/engineering-notes/blob/fccce480ba59ac7a8904ea7db9c79c3d09f962fe/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편입니다. 기준본 한영 28개와 순차 교체 결과를 대조했습니다. 이들 원고의 공통 미결 101건은 전체에 포함됩니다. [직전 PR 본문](https://github.com/Munsik/engineering-notes/blob/fccce480ba59ac7a8904ea7db9c79c3d09f962fe/planning/reviews/evidence-103/pr100-history-f0bd64b.md)

2026-12-24 한국 시각 01:00:18 시작. 검색 11과 탐지 02의 독립 재심은 01:02:03~01:04:32에 겹쳤습니다. 로컬 빌드, 링크 251쪽, SEO 250쪽, 한영 번역, 원본과 검토표 정합성 검사를 통과했습니다. 01:20:08 정상 푸시 후 원격 변경 파일 57개와 공통 206개·추가 88개 원고 해시를 확인했습니다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51380155125)는 01:20:16~01:24:57에 성공했습니다. build 작업은 01:20:24~01:24:57에 진행됐습니다. 01:25:10까지 원격 확인을 마쳤습니다. Ready 전환·병합·배포는 하지 않았습니다.
