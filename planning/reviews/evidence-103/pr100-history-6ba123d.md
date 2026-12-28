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

## 최신 검토 · [6ba123d](https://github.com/Munsik/engineering-notes/commit/6ba123dc718ef1366130b47987158d8366fdcdd5) · Draft 유지

- [54개 기준](https://github.com/Munsik/engineering-notes/blob/6ba123dc718ef1366130b47987158d8366fdcdd5/planning/reviews/evidence-103/matrix.tsv)에서 검색 09와 이상 탐지 11의 C08을 확인했다. 보안 36편 포함 103편 중 41편에 미결 306→304건이 남았다. 근거 기록 4,104건, 적용 범위 밖 1,154건이다. `check_matrix.py --require-complete`는 종료 코드 1이다.
- [공통 지침 v1.0](https://github.com/Munsik/engineering-notes/blob/6ba123dc718ef1366130b47987158d8366fdcdd5/planning/reviews/evidence-103/project-v1.tsv)은 두 편의 V08·V11과 이상 탐지 11의 V01을 기록했다. 등록 44편에서 확인 265건, 미확인 224→219건이다. 미등록 59편을 포함해 103편 모두 추가 검토가 남았다.
- 검색 09에서 같은 이름과 예정 시각의 합계 2건으로는 두 스페이스가 한 건씩 보낸 경우와 한 곳에서 두 건 보낸 경우를 구별하지 못했다. 독립 보고서는 각각 대조하고 수신처를 조회할 수 없으면 재전송을 보류한다. 합성 기록을 집계했고 전송은 시험하지 않았다.
- 이상 탐지 11에서 13건을 처리해도 확정 버킷은 예상한 6개 중 5개였다. 1건을 더 넣고 종료도 늦추자 6개가 확정됐고 최근 5개에 없는 10:00 구간을 직접 조회해 4건을 확인했다. 독립된 9.6.0 Trial에서 조건마다 두 번 같은 결과를 얻었다. 실시간 복구와 입력 ID 일치는 미확인이다. [계획과 원본](https://github.com/Munsik/engineering-notes/tree/6ba123dc718ef1366130b47987158d8366fdcdd5/labs/editorial-103/receipts-and-buckets) · [판단과 반례](https://github.com/Munsik/engineering-notes/blob/6ba123dc718ef1366130b47987158d8366fdcdd5/planning/reviews/evidence-103/batch77-review.md) · [출처 54행](https://github.com/Munsik/engineering-notes/blob/6ba123dc718ef1366130b47987158d8366fdcdd5/planning/reviews/evidence-103/batch77-sources.tsv)
- 한영 320·1280px 일반 진입과 핵심 판단 직행 각 8/8, 언어 전환·표·이미지를 확인했다. 영어 모델 대리 독해에서 검색은 보류 이유를 반복했고 이상 탐지는 다른 절차를 답했다. 짧은 발췌로 재시험한 결과는 별도로 보존했다. 실제 독자 검증과 C26은 두 편 모두 미결이다.
- [인계 14편](https://github.com/Munsik/engineering-notes/blob/6ba123dc718ef1366130b47987158d8366fdcdd5/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 해당 원고의 미결 101→100건은 전체 304건에 포함한다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/6ba123dc718ef1366130b47987158d8366fdcdd5/planning/reviews/evidence-103/pr100-history-689611f.md) · [기존 개정안 재심](https://github.com/Munsik/engineering-notes/blob/6ba123dc718ef1366130b47987158d8366fdcdd5/planning/reviews/evidence-103/batch65-review.md)

2026-12-24 한국 시각 12:32:06 시작, 병렬 편집 12:34:10~12:35:55. 빌드, 링크 251쪽, SEO 250쪽, 번역, 보관 원본과 검토표 정합성 검사를 통과했다. 12:46:52 정상 푸시 후 변경 파일 41개와 한영 원고 206개를 원격 Git 객체와 대조했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51503359115)는 12:46:57~12:51:04에 성공했다. build는 12:47:05~12:51:03에 실행됐고 12:51:20에 결과를 확인했다. 최종 승인·Ready 전환·병합·배포는 하지 않았다.
