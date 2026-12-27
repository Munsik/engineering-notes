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

## 최신 검토 · [10431b2](https://github.com/Munsik/engineering-notes/commit/10431b25b54744b9906ab83d9f9238742c71571e) · Draft 유지

- **수집 06** · 입력량과 처리량이 함께 줄어들 때 같은 구간의 송신 성공 ID와 저장 ID를 먼저 대조한다. 송신 성공이 4건인 사례에서 처음에 보이지 않던 ID 3·4가 재조회 때 나타나는 과정을 한영 요점에 반영했다.
- **근거와 한계** · 기존 실험의 응답과 배포 파일을 대조했다. 과거 화면 세 장은 원자료와 확인 절차로 대체했다. 새 제품 실행은 없다. 수집 05는 비교에만 사용했다.

[152회차](https://github.com/Munsik/engineering-notes/commit/bd9d180bc2529b941e8382fadf33050c72bec801)에서 추가 기준이 일부 남았던 36편 중 13편은 현재 한영 원고의 공통·추가 근거가 모두 기록됐다. 기존 자료를 대조해 공통 12건과 추가 25건을 보완했다. 전체 103편 가운데 두 표에 미결이 없는 원고는 31편이다. [36편별 검토 결과와 남은 원자료](https://github.com/Munsik/engineering-notes/blob/10431b25b54744b9906ab83d9f9238742c71571e/planning/reviews/evidence-103/batch159-scope.md)에서 재실험 또는 원본 확인이 필요한 23편을 구분했다.

[검토 기록](https://github.com/Munsik/engineering-notes/blob/10431b25b54744b9906ab83d9f9238742c71571e/planning/reviews/evidence-103/batch159-review.md) · [주장별 출처](https://github.com/Munsik/engineering-notes/blob/10431b25b54744b9906ab83d9f9238742c71571e/planning/reviews/evidence-103/batch159-sources.tsv) · [직전 본문](https://github.com/Munsik/engineering-notes/blob/10431b25b54744b9906ab83d9f9238742c71571e/planning/reviews/evidence-103/pr100-history-4fdefee.md)

| 구분 | 최신 근거 | 남은 확인 |
| --- | --- | --- |
| [공통 54개 기준](https://github.com/Munsik/engineering-notes/blob/10431b25b54744b9906ab83d9f9238742c71571e/planning/reviews/evidence-103/matrix.tsv) | 확인 4,370건, 적용 밖 1,154건 | 14편 38건 |
| [추가 11개 기준](https://github.com/Munsik/engineering-notes/blob/10431b25b54744b9906ab83d9f9238742c71571e/planning/reviews/evidence-103/project-v1.tsv) | 전체 1,133건 중 확인 544건 | 등록 원고 50건과 미등록 49편 539건, 총 589건 |

전체 미결은 `python3 -B labs/editorial-103/check_matrix.py --show-pending`으로 확인할 수 있다. 미등록을 적용 제외로 처리하지 않는다. `--require-complete`는 미결 때문에 종료 코드 1이다. 모델 대리 시험과 실제 독자 검증, 편집 승인은 별개다.

2026-12-28 KST. 한영 빌드·링크·SEO·번역과 실험 기록 검산, 보안 실습, 320·1280px의 103쌍 일반 진입, 수집 06과 비교용 수집 05의 표·언어 전환과 요점 직행 검사를 통과했다. [GitHub Actions](https://github.com/Munsik/engineering-notes/actions/runs/52132654445)에서 이 커밋의 build 성공을 확인했다. Ready 전환·병합·배포는 하지 않았다.
