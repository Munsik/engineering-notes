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

## 최신 검토 · [07ccae8](https://github.com/Munsik/engineering-notes/commit/07ccae8fd38e2f35a62c61daac07f128d1a53808) · Draft 유지

- **보안 아키텍처 03** · 모의 보고서 서비스에서 권한을 순서대로 확인하자 12건의 판정은 모두 맞았다. 하지만 거절 뒤 이전 시도의 보고서가 도착했고, 다른 요청에서는 행 수가 같아도 지점이 달랐다.
- **보안 아키텍처 04** · 장애 중 잔액 조회와 지급을 구분했다. 14건의 판정은 맞았지만 지급 번호 하나가 다른 번호로 저장됐다. 승인 서버가 응답해도 판정 값이 비어 있으면 보류하도록 한영 도식을 보완했다.
- **검증 범위** · 의도적으로 오류를 넣은 합성 시험에서 회차별 판정 60개와 처리 결과 52개를 두 번 대조했다. 144개 모델 응답에 판단 보류와 오답도 남겼다. 실제 송금, 운영 환경의 오류율과 실제 독자의 이해도는 측정하지 않았다.

[검토 기록](https://github.com/Munsik/engineering-notes/blob/07ccae8fd38e2f35a62c61daac07f128d1a53808/planning/reviews/evidence-103/batch150-review.md) · [주장별 출처](https://github.com/Munsik/engineering-notes/blob/07ccae8fd38e2f35a62c61daac07f128d1a53808/planning/reviews/evidence-103/batch150-sources.tsv) · [직전 본문](https://github.com/Munsik/engineering-notes/blob/07ccae8fd38e2f35a62c61daac07f128d1a53808/planning/reviews/evidence-103/pr100-history-e7c24e9.md)

| 구분 | 최신 근거 | 남은 확인 |
| --- | --- | --- |
| [공통 54개 기준](https://github.com/Munsik/engineering-notes/blob/07ccae8fd38e2f35a62c61daac07f128d1a53808/planning/reviews/evidence-103/matrix.tsv) | 확인 4,352건, 적용 밖 1,154건 | 23편 56건 |
| [추가 11개 기준](https://github.com/Munsik/engineering-notes/blob/07ccae8fd38e2f35a62c61daac07f128d1a53808/planning/reviews/evidence-103/project-v1.tsv) | 전체 1,133건 중 확인 513건 | 등록 원고 81건과 미등록 49편 539건, 총 620건 |

전체 미결은 `python3 -B labs/editorial-103/check_matrix.py --show-pending`으로 확인할 수 있다. 미등록을 적용 제외로 처리하지 않는다. `--require-complete`는 미결 때문에 종료 코드 1이다. 모델 대리 시험과 실제 독자 검증, 편집 승인은 별개다.

2026-12-27 KST. 한영 빌드·링크·SEO·번역과 실험 기록 검산, 보안 실습, 320·1280px의 103쌍 일반 진입, 대상 두 편의 표·언어 전환과 요점 직행 검사를 통과했다. [GitHub Actions](https://github.com/Munsik/engineering-notes/actions/runs/52110442975)에서 이 커밋의 build 성공을 확인했다. Ready 전환·병합·배포는 하지 않았다.
