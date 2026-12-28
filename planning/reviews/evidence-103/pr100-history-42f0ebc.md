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

## 최신 검토 · [42f0ebc](https://github.com/Munsik/engineering-notes/commit/42f0ebcf53bb0b1eabae81f71a714b71d80148f9) · Draft 유지

2026년 12월 23일 · [공통 표](https://github.com/Munsik/engineering-notes/blob/42f0ebcf53bb0b1eabae81f71a714b71d80148f9/planning/reviews/evidence-103/matrix.tsv) · [추가 표](https://github.com/Munsik/engineering-notes/blob/42f0ebcf53bb0b1eabae81f71a714b71d80148f9/planning/reviews/evidence-103/project-v1.tsv) · [판정 근거](https://github.com/Munsik/engineering-notes/blob/42f0ebcf53bb0b1eabae81f71a714b71d80148f9/planning/reviews/evidence-103/decisions.tsv) · [직전 이력](https://github.com/Munsik/engineering-notes/blob/42f0ebcf53bb0b1eabae81f71a714b71d80148f9/planning/reviews/evidence-103/pr100-history-91755b7.md)

**103편 중 41편에 공통 미결 325건이 남았다.** 이번 두 편의 C08을 확인해 미결은 327→325건으로 줄었다. 확인 4,083건, 비해당 1,154건이다. 두 편의 V08도 확인했다. 추가 표에 등록된 41편에서 확인 203→205건, 미확인 248→246건이다. 일부 확인 39편, 전부 미확인 2편, 보안 36편 포함 미등록 62편이다. 최종 승인 0편이다. `check_matrix.py --require-complete`는 미결로 종료 코드 1을 반환했다.

- [데이터 설계 07](https://github.com/Munsik/engineering-notes/blob/42f0ebcf53bb0b1eabae81f71a714b71d80148f9/planning/reviews/evidence-103/batch-gauges-review.md)에서 두 호스트의 최고치 90은 원본에서 1분 차이로 나타났다. 5분 요약을 1분 간격으로 조회하면 두 최고치가 같은 시각에 표시됐다. 급증 순서를 확인해야 할 때 원본을 남기도록 했다.
- [이상 탐지 02](https://github.com/Munsik/engineering-notes/blob/42f0ebcf53bb0b1eabae81f71a714b71d80148f9/planning/reviews/evidence-103/batch-valuegap-review.md)에서 인접한 두 조회 구간에 경계 시각을 모두 포함하자 요청 3건이 4건으로 집계됐다. 지연을 의심하기 전에 구간 조건과 요청 ID를 대조하도록 했다. 데이터 피드나 경보 동작은 새로 시험하지 않았다.
- [한국어·번역 기준](https://github.com/Munsik/engineering-notes/commit/cb450f5c614e22cd20bd45c8fc540ecadb5f07c5) · [영어](https://github.com/Munsik/engineering-notes/commit/e809e49de7be5ad0a62014b056ae9f38b32c67f6) · [실험과 원본](https://github.com/Munsik/engineering-notes/blob/42f0ebcf53bb0b1eabae81f71a714b71d80148f9/labs/editorial-103/sample-boundaries/README.ko.md). 첫 집계 오류를 별도로 남겼다. 자체 관리형 Elasticsearch 9.6.0 Trial의 새 격리 노드 두 곳에서 같은 입력을 순차 실행했다. 다섯 지표, 결과가 있는 분 구간과 검색 ID 집합이 일치했다.
- [모델 대리 시험](https://github.com/Munsik/engineering-notes/blob/42f0ebcf53bb0b1eabae81f71a714b71d80148f9/planning/reviews/evidence-103/section-questions.tsv)에서 새 문단의 한영 선택 12개가 예상과 일치했다. 한국어 답변 한 건은 수집 지연을 판단할 수 없는 이유를 충분히 설명하지 못했다. 두 편의 C26은 미결이고 실제 독자 시험은 미확인이다.
- [인계 14편과 개별 커밋](https://github.com/Munsik/engineering-notes/blob/42f0ebcf53bb0b1eabae81f71a714b71d80148f9/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 기준 원본 28개와 순차 교체 해시를 재확인했다. 인계 원고의 공통 미결 100건은 전체에 포함한다.

한국 시각 08:28:47 시작, 08:30:46 예약, 두 담당자 병렬 작업 08:31:37~08:32:11. [실험·독해 기록](https://github.com/Munsik/engineering-notes/blob/42f0ebcf53bb0b1eabae81f71a714b71d80148f9/planning/reviews/evidence-103/README.md). 08:37:27~08:40:52 합본 빌드, 링크 251쪽, SEO 250쪽, 번역과 한영 320·1280px 일반 진입·핵심 판단 직행·언어 전환·표, 390px 판단 문단을 확인했다. 이번 비교에는 별도 조작형 웹 실습이 없다. 공통 표 해시 206개와 추가 표 82개가 일치했다.

08:42:59 정상 푸시 확인, 08:43:28 원격 원고 4개와 검토표·근거 및 변경 파일 30개의 Git 객체 대조를 마쳤다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51200455690)는 08:43:04~08:46:57에 성공했다. 빌드는 08:43:11~08:46:57로 3분 46초였다. 08:47:17 최신 SHA의 검사를 다시 확인하고 검증을 마쳤다. 병합·배포하지 않았다.
