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

## 최신 검토 · [ee1cb50](https://github.com/Munsik/engineering-notes/commit/ee1cb50d8386d7bfb0af9efcb10bfa99134654d0) · Draft 유지

변경 관리 11과 검색 09의 한영 원고를 개정했다. [판정과 반론](https://github.com/Munsik/engineering-notes/blob/ee1cb50d8386d7bfb0af9efcb10bfa99134654d0/planning/reviews/evidence-103/batch99-review.md) · [출처와 해시](https://github.com/Munsik/engineering-notes/blob/ee1cb50d8386d7bfb0af9efcb10bfa99134654d0/planning/reviews/evidence-103/batch99-sources.tsv) · [비교 계획·코드·응답](https://github.com/Munsik/engineering-notes/tree/767e85f7849a8f5fa49be314fc4d180be01ae642/labs/editorial-103/encoding-and-retries)

- 변경 관리 11은 배포 도구가 보낸 바이트 수와 PUT 응답을 함께 확인한다. 한글 그대로 전송한 540,034바이트는 200, 이스케이프한 1,080,034바이트는 400이었다. 거절 직후에도 앞서 저장한 정의가 조회됐다.
- 검색 09는 회차 ID가 충돌하면 수신 버전까지 대조한다. 409 두 건 중 요구한 버전은 한 건뿐이었다. 두 비교 모두 자체 관리형 9.6.0 Trial에서 새 노드로 두 번 확인했다. 과거 업그레이드·예약 실행 기록과 구분했고 실제 외부 전송은 시험하지 않았다.
- [54개 기준](https://github.com/Munsik/engineering-notes/blob/ee1cb50d8386d7bfb0af9efcb10bfa99134654d0/planning/reviews/evidence-103/matrix.tsv)에서 두 편의 기능 상태(C06)와 변경 관리 11의 핵심 판단(C26)을 확인했다. 보안 36편을 포함한 103편에서 근거 4,145건, 적용 밖 1,154건, 미결 41편 266→263건이다. `--require-complete`는 미결로 종료 코드 1이다.
- [추가 검토](https://github.com/Munsik/engineering-notes/blob/ee1cb50d8386d7bfb0af9efcb10bfa99134654d0/planning/reviews/evidence-103/project-v1.tsv)는 44편 확인 289건·미확인 195건이며 59편은 미기록이다. 두 편의 V11 근거를 갱신했다. [모델 대리 시험](https://github.com/Munsik/engineering-notes/tree/ee1cb50d8386d7bfb0af9efcb10bfa99134654d0/labs/editorial-103/reader/retest99)에서 변경 관리 11은 사례 혼동, 검색 09는 한국어 단답과 설명 불일치로 V09를 남겼다. 검색 09의 C26과 실제 독자 시험·최종 승인도 미결이다.
- [인계 14편과 편별 커밋](https://github.com/Munsik/engineering-notes/blob/ee1cb50d8386d7bfb0af9efcb10bfa99134654d0/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 14편의 미결 87건은 전체에 포함된다. 이번 두 편은 인계 밖이다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/ee1cb50d8386d7bfb0af9efcb10bfa99134654d0/planning/reviews/evidence-103/pr100-history-a24c3ad.md)

2026-12-25 한국 시각 10:28:21 시작. 개별 검토는 10:30:03~10:33:08에 겹쳤다. 한국어 [8643205](https://github.com/Munsik/engineering-notes/commit/86432059accfbf3e6a2ec591848f4182bc4b99fb), 영어 [d46b309](https://github.com/Munsik/engineering-notes/commit/d46b30907792db876b8952cbf07e75406315ca40). 10:37:25~10:39:54 빌드·링크 251쪽·SEO 250쪽·번역 206개와 320·1280px 일반 진입 및 요점 직행 각 8건, 표와 언어 전환을 확인했다. 10:42:42 추가 근거 검사를 마쳤고 103편의 한영 해시와 번역 기준 원문이 일치했다. 10:43:25 정상 푸시 1회 후 원격과 일치했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51703809003)는 10:43:30 생성됐다. build는 10:43:36~10:47:00(3분 24초)에 실행돼 근거표·탐지 실습·화면 검사까지 통과했다. 10:47:10 최신 SHA의 성공을 재확인했다. Ready 전환·병합·배포는 하지 않았다.
