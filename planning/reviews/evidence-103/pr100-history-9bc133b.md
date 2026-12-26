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

## 최신 검토 · [9bc133b](https://github.com/Munsik/engineering-notes/commit/9bc133b3d8ef7e7d35b17ea4d2b28374ec0ab1b3) · Draft 유지

**다음 합본 우선 수정 · GitHub 검사 실패** — 검색 05 한영 원고의 재현 절차 링크를 커밋에 고정하면서 [원본 대조 검사](https://github.com/Munsik/engineering-notes/blob/9bc133b3d8ef7e7d35b17ea4d2b28374ec0ab1b3/labs/replay/check_articles.py#L342-L354)가 요구하는 경로가 사라졌다. 두 언어의 환경·재현 방법 링크만 `/tree/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/replay`에서 `/tree/main/labs/replay`로 복구한다. syn1·syn2 개별 원본은 고정 주소를 유지한다. 다음 예약에서 search/05-synonyms.md를 포함해 원문·번역 기준과 출처·해시·근거표를 갱신하고, 푸시 전 labs/replay에서 verify.py, check_articles.py, ../controlled/verify.py를 최종 빌드와 함께 실행한다.

04:46:36 격리 사본에서 위 링크 두 곳만 고친 뒤 기존 빌드의 홈 데이터를 사용해 세 검사를 통과했다. 한영 각 25편의 연결과 수치가 일치했다. 이 수정은 현재 브랜치에 미반영이다. 현재 SHA의 CI 성공이나 최종 승인을 뜻하지 않는다.

이상 탐지 02와 검색 05를 한영으로 개정했다. 이상을 놓쳤다면 느린 요청의 측정값이 어느 요청에 기록됐는지 먼저 대조한다. 단방향 동의어를 배포할 때는 원래 표현을 유지할지 정한 뒤 두 검색어로 필수 문서와 제외 문서를 확인한다.

- 보안 36편 포함 103편의 [54개 기준](https://github.com/Munsik/engineering-notes/blob/9bc133b3d8ef7e7d35b17ea4d2b28374ec0ab1b3/planning/reviews/evidence-103/matrix.tsv) 중 두 편의 배포 범위와 기능 상태(C06)를 확인했다. 미결 **277→275건, 41편**이다. 근거 4,133건, 적용 밖 1,154건이다. 검토표 정합성은 통과했고 `--require-complete`는 미결로 종료 코드 1이다.
- [v1.0](https://github.com/Munsik/engineering-notes/blob/9bc133b3d8ef7e7d35b17ea4d2b28374ec0ab1b3/planning/reviews/evidence-103/project-v1.tsv) 두 편의 한영 대조와 화면 확인(V11)을 기록했다. 등록 44편의 근거 286건, 미확인 200→198건이다. 미등록 59편을 포함해 103편 모두 최종 승인 전이다.
- [편별 근거와 반론](https://github.com/Munsik/engineering-notes/blob/9bc133b3d8ef7e7d35b17ea4d2b28374ec0ab1b3/planning/reviews/evidence-103/batch93-review.md) · [공식 문서와 원본](https://github.com/Munsik/engineering-notes/blob/9bc133b3d8ef7e7d35b17ea4d2b28374ec0ab1b3/planning/reviews/evidence-103/batch93-sources.tsv) · [합성 비교](https://github.com/Munsik/engineering-notes/tree/9bc133b3d8ef7e7d35b17ea4d2b28374ec0ab1b3/labs/editorial-103/ownership-and-expansion). 자체 관리형 9.6.0 Basic의 두 실행 모두 평균 50ms와 값 두 개가 유지돼도 요청별 값 수는 1·1에서 2·0으로 바뀌었다. sofa를 couch로 대체하면 a가 빠졌고 원래 표현도 남기자 a가 돌아왔다. Hosted 점수와 기존 규칙 검증 기록은 별도로 재계산했다.
- [독해 대리 시험](https://github.com/Munsik/engineering-notes/tree/9bc133b3d8ef7e7d35b17ea4d2b28374ec0ab1b3/labs/editorial-103/reader/retest93)에서 이상 탐지 02는 짧은 구간을 다시 시험할지 묻는 단답과 설명형이 갈렸다. 검색 05에서는 한국어 자유 응답이 재시험 지시를 놓쳤다. 실제 독자 검증은 미확인이다. 두 편 모두 C26과 V09를 유지한다.
- [인계 14편과 편별 커밋](https://github.com/Munsik/engineering-notes/blob/9bc133b3d8ef7e7d35b17ea4d2b28374ec0ab1b3/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 이번 두 편은 인계 밖이다. 인계 미결 87건은 전체에 포함한다. [직전 PR 본문](https://github.com/Munsik/engineering-notes/blob/9bc133b3d8ef7e7d35b17ea4d2b28374ec0ab1b3/planning/reviews/evidence-103/pr100-history-265b67d.md)

2026-12-25 한국 시각 04:29:42 시작. 두 편의 계획·근거 초안 작성은 04:31:31~04:34:30에 겹쳤다. 한국어 511bb9c·영어 adaf7a6 이후 검색 05의 단일 결정 강조를 고쳤다(한국어 e7c869f·영어 8297210). 04:38:58~04:41:20 최종 원고 빌드, 링크 251쪽, SEO 250쪽, 번역, 320·1280px 한영 일반 진입과 요점 직행 각 8건, 언어 전환·표·도식·이미지를 확인했다. 04:41:32 보관 원본 등 추가 검사 종료. 04:41:56 정상 푸시 후 원격 트리와 103편 양 언어 해시, 번역 기준 커밋의 한국어 원문 일치를 확인했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51654928926)는 04:42:02에 생성됐다. build는 04:42:09~04:43:50(1분 41초)에 실행됐다. 빌드·링크·SEO 이후 검색 05의 원본 대조에서 실패해 후속 단계는 건너뛰었다. 04:47:54 현재 SHA에서 별도로 실행한 로컬 탐지 실습·허브·화면 검사는 통과했다. 최종 승인·Ready 전환·병합·배포는 하지 않았다.
