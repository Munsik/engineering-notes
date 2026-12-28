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

## 최신 검토 · [068e015](https://github.com/Munsik/engineering-notes/commit/068e015d611ea41bc713a64b850ebd5ab79621e3) · Draft 유지

- **변경 관리 08** · 9.5.5와 9.6.0에서 스냅샷 8개가 모두 성공했다. 이 중 4개에는 필요한 접수 기록이 없었다. 주문을 복원한 뒤 건수를 맞춰도 취소 내역을 반영하기 전까지 결제 목록이 틀렸다.
- **데이터 설계 05** · 검색 96건을 대조했다. 네 노드 모두 정상 상태에서도 frozen을 제외하면 필수 문서 4건 중 2건만 보였다. 일반 인덱스로 복원한 뒤에는 쓰기 차단이 남아 첫 쓰기 4건이 모두 거부됐다.
- **검증 범위** · 새 독립 환경 8곳의 기록 688건과 과거 Hosted 요약을 구분했다. 한영 모델 응답 184개에 중간 오답과 최종 서술형에서 놓친 조건도 보존했다. 실제 탐지 기한과 비용, 실제 독자의 이해도는 측정하지 않았다.

[검토 기록](https://github.com/Munsik/engineering-notes/blob/068e015d611ea41bc713a64b850ebd5ab79621e3/planning/reviews/evidence-103/batch151-review.md) · [주장별 출처](https://github.com/Munsik/engineering-notes/blob/068e015d611ea41bc713a64b850ebd5ab79621e3/planning/reviews/evidence-103/batch151-sources.tsv) · [직전 본문](https://github.com/Munsik/engineering-notes/blob/068e015d611ea41bc713a64b850ebd5ab79621e3/planning/reviews/evidence-103/pr100-history-07ccae8.md)

| 구분 | 최신 근거 | 남은 확인 |
| --- | --- | --- |
| [공통 54개 기준](https://github.com/Munsik/engineering-notes/blob/068e015d611ea41bc713a64b850ebd5ab79621e3/planning/reviews/evidence-103/matrix.tsv) | 확인 4,356건, 적용 밖 1,154건 | 21편 52건 |
| [추가 11개 기준](https://github.com/Munsik/engineering-notes/blob/068e015d611ea41bc713a64b850ebd5ab79621e3/planning/reviews/evidence-103/project-v1.tsv) | 전체 1,133건 중 확인 515건 | 등록 원고 79건과 미등록 49편 539건, 총 618건 |

전체 미결은 `python3 -B labs/editorial-103/check_matrix.py --show-pending`으로 확인할 수 있다. 미등록을 적용 제외로 처리하지 않는다. `--require-complete`는 미결 때문에 종료 코드 1이다. 모델 대리 시험과 실제 독자 검증, 편집 승인은 별개다.

2026-12-27 KST. 한영 빌드·링크·SEO·번역과 실험 기록 검산, 보안 실습, 320·1280px의 103쌍 일반 진입, 대상 두 편의 표·언어 전환과 요점 직행 검사를 통과했다. [GitHub Actions](https://github.com/Munsik/engineering-notes/actions/runs/52113628294)에서 이 커밋의 build 성공을 확인했다. Ready 전환·병합·배포는 하지 않았다.
