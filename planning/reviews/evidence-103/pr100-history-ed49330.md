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

## 최신 검토 · [ed49330](https://github.com/Munsik/engineering-notes/commit/ed49330d5935506a81ae538abe1f83db064b4e42) · Draft 유지

2026년 12월 23일 · [공통 표](https://github.com/Munsik/engineering-notes/blob/ed49330d5935506a81ae538abe1f83db064b4e42/planning/reviews/evidence-103/matrix.tsv) · [추가 표](https://github.com/Munsik/engineering-notes/blob/ed49330d5935506a81ae538abe1f83db064b4e42/planning/reviews/evidence-103/project-v1.tsv) · [판정 사유](https://github.com/Munsik/engineering-notes/blob/ed49330d5935506a81ae538abe1f83db064b4e42/planning/reviews/evidence-103/decisions.tsv) · [직전 이력](https://github.com/Munsik/engineering-notes/blob/ed49330d5935506a81ae538abe1f83db064b4e42/planning/reviews/evidence-103/pr100-history-e48bfd7.md)

**103편 중 41편에 공통 기준 미결 331건이 남았다.** 두 편의 개정 기획 목록(C08)을 확인해 333→331건으로 줄었다. 확인 4,077건, 비해당 1,154건이다. 추가 지침은 탐지 01의 V01과 두 편의 V08을 대조했다. 등록 41편에서 확인 197→200건, 미확인 254→251건이다. 39편 일부 확인, 2편 전부 미확인, 보안 36편 포함 62편 미기록이다. 최종 승인 0편이며 `check_matrix.py --require-complete`는 미결로 종료 코드 1을 반환했다.

- [탐지 01](https://github.com/Munsik/engineering-notes/blob/ed49330d5935506a81ae538abe1f83db064b4e42/planning/reviews/evidence-103/batch-trigger-review.md)에서 자동 refresh를 끈 뒤 GET으로 읽히는 문서가 검색에서는 0건이었다. refresh 뒤에는 1건이었다. 도착 시각만으로 실행 당시 검색 여부를 확정하지 않도록 고쳤다. 지연 집계에서 미래 시각을 제외했다.
- [수집 03](https://github.com/Munsik/engineering-notes/blob/ed49330d5935506a81ae538abe1f83db064b4e42/planning/reviews/evidence-103/batch-delivery-review.md)에서 한 사건을 같은 ID로 재전송하자 롤오버 전에는 Bulk 항목 상태가 409, 뒤에는 201이었다. 두 인덱스에 한 건씩 남았다. 과거 UDP 중지 시험의 중복 원인은 미확인이다.
- [한국어·탐지 번역 기준](https://github.com/Munsik/engineering-notes/commit/1a30992a62a497fe62eb248480bd37bd0860000e) · [영어](https://github.com/Munsik/engineering-notes/commit/de4e3cbee62265720a8efb9be59c056cddc88587) · [수집 03 한국어·최종 번역 기준](https://github.com/Munsik/engineering-notes/commit/6bfdccff6db29286f7a042000c52803c4e3a2a60) · [수집 03 영어](https://github.com/Munsik/engineering-notes/commit/4ac9b8e9cbdd6aeceded7327cb21ca2936c319fb) · [실험과 원본](https://github.com/Munsik/engineering-notes/blob/ed49330d5935506a81ae538abe1f83db064b4e42/labs/editorial-103/visibility-and-rollover/README.ko.md). 자체 관리형 Elasticsearch 9.6.0 Trial 단일 노드를 두 번 새로 띄워 검색 건수와 항목 상태가 일치했다. [모델 발췌 독해](https://github.com/Munsik/engineering-notes/blob/ed49330d5935506a81ae538abe1f83db064b4e42/planning/reviews/evidence-103/section-questions.tsv)의 한영 12개 답과 근거가 맞았다. 이전 요점 독해 불일치 C26은 두 편 모두 미결이다. 실제 독자는 미확인이다.
- [인계 14편과 개별 커밋](https://github.com/Munsik/engineering-notes/blob/ed49330d5935506a81ae538abe1f83db064b4e42/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 기준 원고 28개와 순차 교체 해시를 재확인했다. 14편 미결 103→101건은 전체에 포함한다.

한국 시각 05:31:40 시작, 05:32:59 예약, 두 편의 초안 병렬 구간 05:33:21~05:33:43. [실험·독해 기록](https://github.com/Munsik/engineering-notes/blob/ed49330d5935506a81ae538abe1f83db064b4e42/planning/reviews/evidence-103/README.md)에 첫 합본의 수치 대조 실패와 수정 후 재시험을 구분했다. 05:43:20~05:46:41 최종 원고 빌드, 링크 251쪽, SEO 250쪽, 번역, 한영 320·1280px 일반 진입·요점 직행·언어 전환·표·도식·이미지와 390px 요점을 확인했다. 두 글에 별도 조작형 웹 실습은 없다. 공통 표 원고 해시 206개와 추가 표 82개가 일치했다.

05:48:51 정상 푸시 확인, 05:49:17 원격 원고 4개와 공통·추가 표, 편별 근거, 인계 및 변경 파일의 Git 객체 대조를 마쳤다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51166222033)는 05:48:57~05:52:51에 성공했다. 빌드는 05:49:04~05:52:51로 3분 47초였다. 05:53:08 최신 SHA에서 결과를 재확인하고 검증을 마쳤다. 병합·배포하지 않았다.
