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

## 최신 검토 · [f691cc2](https://github.com/Munsik/engineering-notes/commit/f691cc28fc327e190f59c0f3e63797b96b1af0a0) · Draft 유지

- 보안 36편 포함 한영 103편 중 41편에 [54개 기준](https://github.com/Munsik/engineering-notes/blob/f691cc28fc327e190f59c0f3e63797b96b1af0a0/planning/reviews/evidence-103/matrix.tsv) 미결 **293→291건**이 남았다. 두 편의 C06 지원 범위를 확인했다. 근거 4,117건, 적용 밖 1,154건이다. `check_matrix.py --require-complete`는 종료 코드 1이다.
- [v1.0 별도 기록](https://github.com/Munsik/engineering-notes/blob/f691cc28fc327e190f59c0f3e63797b96b1af0a0/planning/reviews/evidence-103/project-v1.tsv)은 44편의 근거 275건, 미확인 209건이다. 59편은 미등록이고 103편 모두 최종 승인 전이다.
- [수집 04와 이상 탐지 01](https://github.com/Munsik/engineering-notes/blob/f691cc28fc327e190f59c0f3e63797b96b1af0a0/planning/reviews/evidence-103/batch85-review.md) · 표본 시각에 따라 같은 누적값의 증가량이 8에서 약 6.00002로 달라졌다. 다운로드 80건을 집계한 두 작업 중 사용자별 분할 작업에만 A의 급증이 기록됐다. [9.6.0 Trial의 최초 두 실행과 후속 두 실행](https://github.com/Munsik/engineering-notes/tree/ec7ed0cbb70c20b4269c04e19328614ac64eb23f/labs/editorial-103/counters-and-partitions)을 분리해 보존했다. 모델 대리 독해의 영어 답변에 누락과 모순이 남아 두 편의 V09를 보류했다. 실제 초독자 시험은 미확인이다.
- [14편 인계](https://github.com/Munsik/engineering-notes/blob/f691cc28fc327e190f59c0f3e63797b96b1af0a0/planning/reviews/evidence-103/handoff-7f1a678.md)는 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 이 14편의 미결 98→96건은 전체에 포함한다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/f691cc28fc327e190f59c0f3e63797b96b1af0a0/planning/reviews/evidence-103/pr100-history-f095198.md)

2026-12-24 한국 시각 20:34:17 시작, 두 담당자의 계획·근거 작성이 겹친 구간은 20:37:46~20:39:26이다. 20:47:25~20:49:57 빌드, 링크 251쪽, SEO 250쪽, 번역, 보관 원본 한영 각 25편, 두 언어 320·1280px 일반 진입과 요점 직행 각 8건, 08 실습 링크와 직접 진입을 확인했다. 20:52:17 정상 푸시 후 원격 트리와 원고 네 파일의 해시, 영어 번역 기준을 재확인했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51579261327)는 20:52:21 생성됐다. build는 20:52:30~20:57:06(4분 36초)에 실행돼 검토표 정합성, 원본 대조, 탐지 실습과 화면 검사를 포함해 성공했다. 최종 승인·Ready 전환·병합·배포는 하지 않았다.
