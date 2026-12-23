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

## 최신 검토 · [4a3d271](https://github.com/Munsik/engineering-notes/commit/4a3d271e7e3ef41b0fda146511ce3de3153a07bd) · Draft 유지

보안 36편을 포함한 103편 중 41편에 [공통 미결 320건](https://github.com/Munsik/engineering-notes/blob/4a3d271e7e3ef41b0fda146511ce3de3153a07bd/planning/reviews/evidence-103/matrix.tsv)이 남았다. 검색 06과 이상 탐지 08의 C47을 재심해 322건에서 2건 줄었다. 확인 4,088건, 비해당 1,154건이다. [추가 검토](https://github.com/Munsik/engineering-notes/blob/4a3d271e7e3ef41b0fda146511ce3de3153a07bd/planning/reviews/evidence-103/project-v1.tsv)는 44편에 확인 229건, 미확인 255건을 기록했다. 59편은 미등록이다. `--require-complete`는 미결로 종료 코드 1이다.

- **검색 06** · 재정렬 대상과 반환 결과를 나눴다. 9.6.0 단일 샤드에서 처음 15위였던 문서는 같은 창 30에서도 가점 50이면 1위, 가점 1이면 상위 10개 밖이었다. 모델 추론·비용은 재지 않았다.
- **이상 탐지 08** · 규칙만 쓴 작업과 일정만 쓴 작업 모두 확정 레코드 3건을 남겼지만 공통 시각은 하나였다. 수신 기록이 없으면 통지 효과는 미확인이다.
- [격리 실행 2회의 코드·입력·원본](https://github.com/Munsik/engineering-notes/tree/4a3d271e7e3ef41b0fda146511ce3de3153a07bd/labs/editorial-103/rank-and-calendar) · [한국어](https://github.com/Munsik/engineering-notes/commit/672f0d5062b89505adcca6e5ebad39aa5f86d502) · [영어](https://github.com/Munsik/engineering-notes/commit/003877c20e58a6d14e9892f4bfe6eea40a4dada3) · [근거와 반론](https://github.com/Munsik/engineering-notes/blob/4a3d271e7e3ef41b0fda146511ce3de3153a07bd/planning/reviews/evidence-103/batch66-review.md) · [출처](https://github.com/Munsik/engineering-notes/blob/4a3d271e7e3ef41b0fda146511ce3de3153a07bd/planning/reviews/evidence-103/batch66-sources.tsv)
- 두 편 모두 모델 대리 시험에서 설명형과 단답형이 엇갈려 C26을 보류했다. 실제 독자 시험은 미확인이다. PC와 모바일의 한영 일반 진입 8건, 요점 직행 8건, Lab 5 직행 4건을 확인했다.
- [인계 14편](https://github.com/Munsik/engineering-notes/blob/4a3d271e7e3ef41b0fda146511ce3de3153a07bd/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 공통 미결 101건은 전체에 포함했다. [직전 PR 본문과 오프라인 작업 이력](https://github.com/Munsik/engineering-notes/blob/4a3d271e7e3ef41b0fda146511ce3de3153a07bd/planning/reviews/evidence-103/pr100-history-fccce48.md)

2026-12-24 한국 시각 01:33:24 시작, 독립 편집이 겹친 시간은 01:35:04~01:38:35다. 로컬 빌드, 링크 251쪽, SEO 250쪽, 번역과 원본·검토표 정합성 검사를 통과했다. 01:48:29 정상 푸시 후 변경 파일 27개와 원격 원고 해시 206개, 추가 검토표 해시 88개를 대조했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51386220799)는 01:48:36~01:53:16에 성공했다. build 작업은 01:48:44~01:53:15에 실행됐다. 01:53:23에 원격 결과 확인을 마쳤다. 최종 승인은 보류하며 Ready 전환·병합·배포는 하지 않았다.
