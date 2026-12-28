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

## 최신 검토 · [438d283](https://github.com/Munsik/engineering-notes/commit/438d283ac5245ae2ef34074190b860ae304c795f) · Draft 유지

**103편 중 41편에 공통 미결 321건이 남았다.** 두 편의 기획상 확인 목록 C08을 대조했다. [공통 표](https://github.com/Munsik/engineering-notes/blob/438d283ac5245ae2ef34074190b860ae304c795f/planning/reviews/evidence-103/matrix.tsv)는 미결 323→321건, 확인 4,087건, 비해당 1,154건이다. [추가 표](https://github.com/Munsik/engineering-notes/blob/438d283ac5245ae2ef34074190b860ae304c795f/planning/reviews/evidence-103/project-v1.tsv)는 두 편의 V08을 확인해 등록 41편 중 확인 207→209건, 미확인 244→242건이다. 일부 확인 39편, 전부 미확인 2편, 보안 36편 포함 미등록 62편이다. 최종 승인 0편이다. `check_matrix.py --require-complete`는 미결로 종료 코드 1을 반환했다.

- [수집 08](https://github.com/Munsik/engineering-notes/blob/438d283ac5245ae2ef34074190b860ae304c795f/planning/reviews/evidence-103/batch-fleetcheck-review.md)에서 재등록 직후 두 버전 모두 online이어도 어느 등록이 새 파일을 읽었는지 확인할 수 없었다. 순번이 전부 있어도 이전 등록이 수집했거나 수집자를 확인할 수 없으면 다음 그룹 배포를 보류하도록 했다. [한국어](https://github.com/Munsik/engineering-notes/commit/96d0b0240f91711b342c8bedcde1108bf5c9d663) · [영어](https://github.com/Munsik/engineering-notes/commit/5bc933c913f9c0790e1965c323259d31c7510736)
- [탐지 03](https://github.com/Munsik/engineering-notes/blob/438d283ac5245ae2ef34074190b860ae304c795f/planning/reviews/evidence-103/batch-detection-review.md)은 같은 그룹의 확인 건수만으로 재발한 경보의 인계를 판단할 수 없는 경우를 추가했다. 점검 중 시작해 종료 뒤에도 열린 경보는 따로 시험하고 첫 평가의 발송 정책과 실제 수신 기록을 맞춘다. [한국어](https://github.com/Munsik/engineering-notes/commit/8a03949b6106c454681a351bd1ed8b0aa5adb82b) · [영어](https://github.com/Munsik/engineering-notes/commit/7a20798b530783c2c6e8d2b2fa14d0aaa8dc447d)
- [합성 사례 13개와 보관 기록 재집계](https://github.com/Munsik/engineering-notes/blob/438d283ac5245ae2ef34074190b860ae304c795f/labs/editorial-103/collector-and-alert/README.ko.md)를 두 번 검산했다. 두 결과 파일은 바이트 단위로 같았다. 제품을 새로 실행하지 않았다. [모델 발췌문 시험](https://github.com/Munsik/engineering-notes/blob/438d283ac5245ae2ef34074190b860ae304c795f/planning/reviews/evidence-103/section-questions.tsv)은 12/12였다. [탐지 두 초안](https://github.com/Munsik/engineering-notes/blob/438d283ac5245ae2ef34074190b860ae304c795f/planning/reviews/evidence-103/section52-detection-drafts.jsonl)의 오독과 재시험을 남겼다. 수집 08은 영어 전이 단답이 설명형과 달라 C26을 보류한다. 실제 독자는 미확인이다.
- [인계 14편과 편별 커밋](https://github.com/Munsik/engineering-notes/blob/438d283ac5245ae2ef34074190b860ae304c795f/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 기준 원고 28개를 대조했다. 인계 원고의 공통 미결 100건도 포함한다.

2026년 12월 23일 한국 시각 12:35:35 시작, 12:37:35 예약, 두 편의 재검토는 12:38:08~12:40:11에 겹쳤다. [검토 기록](https://github.com/Munsik/engineering-notes/blob/438d283ac5245ae2ef34074190b860ae304c795f/planning/reviews/evidence-103/README.md) · [판정 근거](https://github.com/Munsik/engineering-notes/blob/438d283ac5245ae2ef34074190b860ae304c795f/planning/reviews/evidence-103/decisions.tsv) · [직전 본문](https://github.com/Munsik/engineering-notes/blob/438d283ac5245ae2ef34074190b860ae304c795f/planning/reviews/evidence-103/pr100-history-e2c89ed.md).

최종 합본은 12:50:40~12:54:42에 빌드, 링크 251쪽, SEO 250쪽, 번역, 보관 원본과 모델 기록, 보안 실습 계산을 확인했다. 두 글 모두 320·1280px에서 한영 일반 진입과 언어 전환, 표·이미지·요점 이동과 직행을 확인하고 390px에서 핵심 판단을 다시 읽었다. 이번 비교는 본문과 코드로 제공한다. 공통 표 해시 206개, 추가 표 해시 82개가 일치했다.

12:55:18 정상 푸시, 12:55:24 원격 36개 변경 파일과 한영 원고·검토표 재확인. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51242085246)는 12:55:22~12:58:36 성공했고 build 작업은 12:55:27~12:58:36에 진행됐다. 12:59:08 최신 검사 결과를 확인하고 검증을 마쳤다. 병합·배포하지 않았다.
