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

## 최신 검토 · [f0bd64b](https://github.com/Munsik/engineering-notes/commit/f0bd64b81e13492ee85cc7877e2e350f75d85752) · Draft 유지

**보안 36편 포함 103편 중 41편에 [공통 미결 319건](https://github.com/Munsik/engineering-notes/blob/f0bd64b81e13492ee85cc7877e2e350f75d85752/planning/reviews/evidence-103/matrix.tsv)이 남아 있습니다.** 4,089건 확인, 1,154건 비해당으로 공통 판정은 그대로입니다. [추가 기준](https://github.com/Munsik/engineering-notes/blob/f0bd64b81e13492ee85cc7877e2e350f75d85752/planning/reviews/evidence-103/project-v1.tsv)은 이상 탐지 04의 한영·화면 V11을 확인해 등록 42편 중 확인 216→217건, 미확인 246→245건입니다. 미등록 61편을 포함해 103편 모두 최종 승인 전입니다. `--require-complete`는 미결로 종료 코드 1입니다.

- [한영 8편의 변경 이유와 반례](https://github.com/Munsik/engineering-notes/blob/f0bd64b81e13492ee85cc7877e2e350f75d85752/planning/reviews/evidence-103/batch64-review.md) · [한국어 원본](https://github.com/Munsik/engineering-notes/commit/70bd1ff3864b4bbccf2dc059c199bca2014a5946) · [영어](https://github.com/Munsik/engineering-notes/commit/a684a76462c667cd7ee6f5b3aad416a5f226a81d) · [출처](https://github.com/Munsik/engineering-notes/blob/f0bd64b81e13492ee85cc7877e2e350f75d85752/planning/reviews/evidence-103/batch64-sources.tsv) · [검산](https://github.com/Munsik/engineering-notes/tree/f0bd64b81e13492ee85cc7877e2e350f75d85752/labs/editorial-103/decision-inputs)
- 수집 03·05·06은 송신 목록, 저장 사본과 ACK의 분모를 구분했습니다. 데이터 설계 03·06은 보관 예산과 값별 복구 조건을, 이상 탐지 04는 규칙 실행 시각과 통지 수신 증거를 보완했습니다. 검색 03·12는 같은 건수나 같은 순위 점수에서 빠진 로그와 전달 문장을 대조합니다.
- 기존 합성 자료를 분리된 사본에서 두 번 재검산했습니다. PC·모바일 두 언어에서 일반 진입과 요점 직행을 각각 32회 확인했습니다. 검색 12 실습에서는 예측·채점 범위·전달 한도·초기화와 언어 전환을 확인했습니다. 모델 대리 시험에서 단답과 근거형, 출력 형식에 따라 판단이 엇갈려 8편 모두 C26을 보류했습니다. 실제 독자 검증은 미확인입니다.
- [인계 14편](https://github.com/Munsik/engineering-notes/blob/f0bd64b81e13492ee85cc7877e2e350f75d85752/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편입니다. 기준 원고 28개와 순차 교체 결과가 일치했습니다. 해당 원고의 공통 미결 100건은 전체에 포함합니다. [직전 PR 본문](https://github.com/Munsik/engineering-notes/blob/f0bd64b81e13492ee85cc7877e2e350f75d85752/planning/reviews/evidence-103/pr100-history-021c103.md)

2026-12-24 한국 시각 00:32:14 시작. 기존 교정안 6편을 재심했고 신규 2편의 격리 작업은 00:36:42~00:39:36에 겹쳤습니다. 로컬 빌드, 링크 251쪽, SEO 250쪽, 한영 번역, 원본·실습과 검토표 정합성 검사를 통과했습니다. 00:49:49 정상 푸시 후 00:50:29에 원격 변경 48개 파일과 공통 206개·추가 84개 원고 해시를 대조했습니다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51373629719)는 00:49:54~00:54:03에 성공했습니다. build 작업은 00:50:02~00:54:02에 진행됐습니다. 00:55:02 최종 작업 트리 확인을 마쳤습니다. Ready 전환·병합·배포는 하지 않았습니다.
