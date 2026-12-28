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

## 최신 검토 · [2085bdc](https://github.com/Munsik/engineering-notes/commit/2085bdc30e7462b52a97692b7db34048049827d3) · Draft 유지

수집 03과 탐지 01을 한영으로 개정했다. 다음 수집기를 멈추기 전에는 실행과 순번을 함께 확인하고, 통지 조사를 끝내기 전에는 사건별 필수 경로의 수신 증빙을 확인한다. [합성 기록 비교](https://github.com/Munsik/engineering-notes/tree/2085bdc30e7462b52a97692b7db34048049827d3/labs/editorial-103/identity-and-receipts)에서 두 번 모두 총 2건이어도 실행 b가 빠지거나 메일만 두 건일 수 있었다. 실제 전송과 과거 장애 재현은 미확인이다.

- 보안 36편 포함 한영 103편의 [54개 기준](https://github.com/Munsik/engineering-notes/blob/2085bdc30e7462b52a97692b7db34048049827d3/planning/reviews/evidence-103/matrix.tsv) 중 배포별 기능 상태(C06)를 두 편에서 확인했다. 미결 **283→281건, 41편**. 근거 4,127건, 적용 밖 1,154건이다. 검토표 정합성은 통과했고 `--require-complete`는 미결로 종료 코드 1이다.
- [v1.0](https://github.com/Munsik/engineering-notes/blob/2085bdc30e7462b52a97692b7db34048049827d3/planning/reviews/evidence-103/project-v1.tsv)은 두 편의 한영·화면 대조(V11)를 기록했다. 등록 44편에서 근거 282건, 미확인 **204→202건**이다. 미등록 59편을 포함해 103편 모두 최종 승인 전이다.
- [편별 근거와 반례](https://github.com/Munsik/engineering-notes/blob/2085bdc30e7462b52a97692b7db34048049827d3/planning/reviews/evidence-103/batch90-review.md) · [출처와 원본](https://github.com/Munsik/engineering-notes/blob/2085bdc30e7462b52a97692b7db34048049827d3/planning/reviews/evidence-103/batch90-sources.tsv) · [독해 대리 시험](https://github.com/Munsik/engineering-notes/tree/2085bdc30e7462b52a97692b7db34048049827d3/labs/editorial-103/reader/retest90). Filebeat 전환의 베타 조건과 Custom threshold의 9.2.8 예외를 반영했다. 탐지의 짧은 상승 구간은 T+6 이상 T+8 미만이다. 같은 질문에도 응답 형식에 따라 결론이 달라져 두 편 모두 C26·V09를 미결로 뒀다. 실제 독자 시험은 하지 않았다.
- [인계 14편과 편별 커밋](https://github.com/Munsik/engineering-notes/blob/2085bdc30e7462b52a97692b7db34048049827d3/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 이번 한국어 1ed2838·6b6a123, 영어 f88c83e·d5c6cf0에서 두 편을 재심해 인계 대상 미결 90→88건을 전체에 포함했다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/2085bdc30e7462b52a97692b7db34048049827d3/planning/reviews/evidence-103/pr100-history-5abb81c.md)

2026-12-25 한국 시각 01:30:56 시작. 계획과 근거 초안 작성은 01:33:36~01:36:05에 겹쳤다. 최종 원고로 01:42:43~01:44:53 빌드·링크·SEO 250쪽·번역·보관 원본 한영 각 25편을 확인했다. 320·1280px 일반 진입과 요점 직행 각 8건, 언어 전환·표·도식을 확인했다. 01:47:22 추가 검사 종료. 01:48:29 정상 푸시 후 원격 트리와 원고 네 파일의 해시·번역 기준을 확인했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51628168804)는 01:48:34에 생성됐다. build는 01:48:41~01:53:22(4분 41초)에 실행됐고, 탐지 실습·화면·검토 근거 검사를 포함해 성공했다. 01:53:27 검사 결과 확인을 마쳤다. 최종 승인·Ready 전환·병합·배포는 하지 않았다.
