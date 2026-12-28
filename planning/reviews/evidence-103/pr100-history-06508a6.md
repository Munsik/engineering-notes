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

## 최신 검토 · [06508a6](https://github.com/Munsik/engineering-notes/commit/06508a64274254ed63f40b2cbdeff737a1413fa0) · Draft 유지

- **에이전트의 발송 권한** · 직원에게 발송 권한이 있어도 에이전트에게 요약만 맡겼다면 발송은 거절한다. 위임 범위까지 확인한 모의 사례에서 허용은 3건, 로컬 접수는 2건이었다. 수신처를 사용할 수 없었던 H는 허용됐지만 접수되지 않았다.
- **계약서 속 발송 요청** · 출처와 허용 도구를 각각 따로 확인한 두 규칙이 모두 6건을 허용했지만 거절한 요청은 달랐다. 작업 지시를 확인할 수 없는 경우와 발송 권한이 없다고 확인한 경우를 나눴다.
- **검증 범위** · 12월 27일의 합성 기록 두 벌에서 요청과 접수 내역을 대조했다. 새 실험이나 실제 메일 발송은 없었다. 96개 모델 응답에 단답 오답과 판단을 명시하지 않은 답도 남겼다. 한영 모바일·PC에서 180개 선택 결과를 확인했다.

[일부 항목이 남았던 36편의 판정](https://github.com/Munsik/engineering-notes/blob/10431b25b54744b9906ab83d9f9238742c71571e/planning/reviews/evidence-103/batch159-scope.md)에서 13편을 보완했다. 23편은 원본 확인 또는 재실험을 기다린다. 이후 [지급과 복원](https://github.com/Munsik/engineering-notes/blob/f4fc7b129968438076bc88998f762979357ca2aa/planning/reviews/evidence-103/batch160-review.md)과 에이전트 2편씩을 별도로 검토했다. 전체 103편 중 두 표에 미결이 없는 원고는 35편이다.

[검토 기록](https://github.com/Munsik/engineering-notes/blob/06508a64274254ed63f40b2cbdeff737a1413fa0/planning/reviews/evidence-103/batch161-review.md) · [주장별 출처](https://github.com/Munsik/engineering-notes/blob/06508a64274254ed63f40b2cbdeff737a1413fa0/planning/reviews/evidence-103/batch161-sources.tsv) · [직전 본문](https://github.com/Munsik/engineering-notes/blob/06508a64274254ed63f40b2cbdeff737a1413fa0/planning/reviews/evidence-103/pr100-history-f4fc7b1.md)

| 구분 | 최신 근거 | 남은 확인 |
| --- | --- | --- |
| [공통 54개 기준](https://github.com/Munsik/engineering-notes/blob/06508a64274254ed63f40b2cbdeff737a1413fa0/planning/reviews/evidence-103/matrix.tsv) | 확인 4,370건, 적용 밖 1,154건 | 14편 38건 |
| [추가 11개 기준](https://github.com/Munsik/engineering-notes/blob/06508a64274254ed63f40b2cbdeff737a1413fa0/planning/reviews/evidence-103/project-v1.tsv) | 전체 1,133건 중 확인 588건 | 등록 원고 50건과 미등록 45편 495건, 총 545건 |

전체 미결은 `python3 -B labs/editorial-103/check_matrix.py --show-pending`으로 확인할 수 있다. 미등록을 적용 제외로 처리하지 않는다. `--require-complete`는 미결 때문에 종료 코드 1이다. 모델 대리 시험과 실제 독자 검증, 편집 승인은 별개다.

2026-12-28 KST. 한영 빌드·링크·SEO·번역과 실험 기록 검산, 보안 실습, 320·1280px의 103쌍 일반 진입, 대상 두 편의 표·언어 전환과 요점 직행 검사를 통과했다. [GitHub Actions](https://github.com/Munsik/engineering-notes/actions/runs/52138216004)에서 이 커밋의 build 성공을 확인했다. Ready 전환·병합·배포는 하지 않았다.
