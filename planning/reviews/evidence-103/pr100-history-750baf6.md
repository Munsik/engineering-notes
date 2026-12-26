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

## 최신 검토 · [750baf6](https://github.com/Munsik/engineering-notes/commit/750baf625cb145523f6091c82a9132a42d322cc0) · Draft 유지

보안 36편 포함 103편 중 41편에 [공통 미결 317건](https://github.com/Munsik/engineering-notes/blob/750baf625cb145523f6091c82a9132a42d322cc0/planning/reviews/evidence-103/matrix.tsv)이 남았다. 검색 07과 이상 탐지 09의 C15, 이상 탐지 09의 C47을 확인해 320건에서 3건 줄었다. 확인 4,091건, 비해당 1,154건이다. [추가 검토](https://github.com/Munsik/engineering-notes/blob/750baf625cb145523f6091c82a9132a42d322cc0/planning/reviews/evidence-103/project-v1.tsv)는 등록 44편에서 확인 233건, 미확인 251건이며 59편은 미등록이다. `--require-complete`는 미결로 종료 코드 1이다.

- **검색 07** · 절 ID가 같아도 시행일 조건을 빼자 두 번 모두 신판 기본 기한과 구판 예외가 섞였다. 검색 결과와 실제 입력을 구별하고 전달 기록이 없으면 원인 판단을 보류한다.
- **이상 탐지 09** · 요청 103건에서 분별 평균 26.67%만 20%를 넘었다. 전체 요청 기준은 3.88%다. 기존 승인 단계 완료 기록에는 거절도 두 건 있었다. 실제 재시작은 확인하지 않았다.
- [9.6.0 격리 실행 2회와 원본](https://github.com/Munsik/engineering-notes/tree/750baf625cb145523f6091c82a9132a42d322cc0/labs/editorial-103/versions-and-rates) · [한국어](https://github.com/Munsik/engineering-notes/commit/4859da97e744fd22dc54b3b8d9f6dd91c304ffa7) · [영어](https://github.com/Munsik/engineering-notes/commit/50505fe82c0226bd4e960644c37eb5828ff48904) · [편별 근거와 반론](https://github.com/Munsik/engineering-notes/blob/750baf625cb145523f6091c82a9132a42d322cc0/planning/reviews/evidence-103/batch67-review.md) · [출처 대조표](https://github.com/Munsik/engineering-notes/blob/750baf625cb145523f6091c82a9132a42d322cc0/planning/reviews/evidence-103/batch67-sources.tsv)
- 두 편 모두 영어 모델의 단답과 설명이 엇갈려 C26을 보류했다. 실제 독자 검증은 미확인이다. 한영 PC·모바일 일반 진입 8건과 요점 직행 8건, A2 직행 4건은 통과했다. 검색 07의 ‘출처와 날짜’ 직행은 PC 두 언어에서 제목이 화면 위로 벗어나 V11을 보류했다. 로컬 Chrome 1280×900에서 두 번씩 대조했다. [도식 로딩 후 위치 보정](https://github.com/Munsik/engineering-notes/blob/750baf625cb145523f6091c82a9132a42d322cc0/src/lib/article-fragments.ts) 대상에 이 절을 임시로 넣고 ID를 디코딩하자 제목 상단이 한글 −119px, 영어 −103px에서 양쪽 모두 약 88px로 이동했다. 브라우저 응답만 바꾼 시험으로 이번 커밋에는 이 수정이 없다. 공통 경로와 사용자가 스크롤한 경우를 재검토해야 한다.
- [인계 14편](https://github.com/Munsik/engineering-notes/blob/750baf625cb145523f6091c82a9132a42d322cc0/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 해당 101건은 공통 미결에 포함한다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/750baf625cb145523f6091c82a9132a42d322cc0/planning/reviews/evidence-103/pr100-history-4a3d271.md) · [오프라인 작업 대조](https://github.com/Munsik/engineering-notes/blob/750baf625cb145523f6091c82a9132a42d322cc0/planning/reviews/evidence-103/batch65-review.md)

2026-12-24 한국 시각 02:32:27 시작, 두 편의 독립 편집이 겹친 시간은 02:34:43~02:37:39다. 로컬 빌드, 링크 251쪽, SEO 250쪽, 번역과 기존 원본·근거표 정합성 검사를 통과했다. 02:46:51 정상 푸시 후 변경 파일 27개와 한영 원고 해시 206개, 추가 검토표 해시 88개를 원격과 대조했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51398425621)는 02:46:58~02:51:00에 성공했다. build는 02:47:17~02:50:59에 실행됐다. 02:51:18에 원격 검사 확인을 마쳤다. 최종 승인·Ready 전환·병합·배포는 하지 않았다.
