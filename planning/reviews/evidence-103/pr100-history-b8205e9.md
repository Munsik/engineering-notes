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

## 최신 검토 · [b8205e9](https://github.com/Munsik/engineering-notes/commit/b8205e941e4028a831b1bf78b6db367a3ce2ddf8) · Draft 유지

2026년 12월 23일 · [공통 표](https://github.com/Munsik/engineering-notes/blob/b8205e941e4028a831b1bf78b6db367a3ce2ddf8/planning/reviews/evidence-103/matrix.tsv) · [추가 표](https://github.com/Munsik/engineering-notes/blob/b8205e941e4028a831b1bf78b6db367a3ce2ddf8/planning/reviews/evidence-103/project-v1.tsv) · [판정 사유](https://github.com/Munsik/engineering-notes/blob/b8205e941e4028a831b1bf78b6db367a3ce2ddf8/planning/reviews/evidence-103/decisions.tsv) · [직전 이력](https://github.com/Munsik/engineering-notes/blob/b8205e941e4028a831b1bf78b6db367a3ce2ddf8/planning/reviews/evidence-103/pr100-history-ed49330.md)

**103편 중 41편에 공통 기준 미결 329건이 남았다.** 두 편에서 기획 목록의 확인 결과와 남은 질문을 구분해 C08 미결을 해소했다. 전체 미결 331→329건, 확인 4,079건, 비해당 1,154건이다. 추가 지침은 데이터 설계 06의 V08을 확인했다. 등록 41편의 확인 200→201건, 미확인 251→250건이다. 39편 일부 확인, 2편 전부 미확인, 보안 36편 포함 62편 미기록이다. 최종 승인 0편이며 `check_matrix.py --require-complete`는 미결로 종료 코드 1을 반환했다.

- [수집 06](https://github.com/Munsik/engineering-notes/blob/b8205e941e4028a831b1bf78b6db367a3ce2ddf8/planning/reviews/evidence-103/batch-flow-review.md)에서 관측 시각보다 1초 늦은 기록 하나가 15분 무수신 행을 가렸다. 원래 배포 파일은 비교 기준으로 유지했다. 본문 예제에 종료 시각을 포함하고 미래 시각은 별도로 조사하도록 했다. Kibana 패널의 실제 시간 필터는 미확인이다.
- [데이터 설계 06](https://github.com/Munsik/engineering-notes/blob/b8205e941e4028a831b1bf78b6db367a3ce2ddf8/planning/reviews/evidence-103/batch-fieldcopy-review.md)에서 같은 배열 문서가 존재 검색과 무시된 필드 검색에 모두 일치했다. 필요한 값을 문서 ID별로 대조하도록 고치고 columnar의 생성 버전 예외를 명시했다. columnar 동작은 문서 대조에 한정했다.
- [한국어·번역 기준](https://github.com/Munsik/engineering-notes/commit/ad293cb5814910c46694d56388f2b6a8cd858478) · [영어](https://github.com/Munsik/engineering-notes/commit/a8087cdd4700739830bdc86908165544cef201bf) · [실험과 원본](https://github.com/Munsik/engineering-notes/blob/b8205e941e4028a831b1bf78b6db367a3ce2ddf8/labs/editorial-103/clock-and-arrays/README.ko.md). 자체 관리형 Elasticsearch 9.6.0 Trial 격리 노드를 두 번 새로 띄웠다. 두 실행의 비교 행과 ID 집합은 같았다. [발췌문 모델 시험](https://github.com/Munsik/engineering-notes/blob/b8205e941e4028a831b1bf78b6db367a3ce2ddf8/planning/reviews/evidence-103/section-questions.tsv) 한영 12개 답과 근거가 맞았다. 두 편 모두 기존 요점 독해 C26은 미결이며 실제 독자는 미확인이다.
- [인계 14편과 개별 커밋](https://github.com/Munsik/engineering-notes/blob/b8205e941e4028a831b1bf78b6db367a3ce2ddf8/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 기준 28개와 순차 교체 해시를 재확인했다. 수집 06을 포함한 인계 미결 101→100건은 전체에 포함한다.

한국 시각 06:30:45 시작, 06:32:07 예약, 두 초안의 병렬 기록 구간 06:32:51~06:33:01. [실험·독해 기록](https://github.com/Munsik/engineering-notes/blob/b8205e941e4028a831b1bf78b6db367a3ce2ddf8/planning/reviews/evidence-103/README.md). 06:36:59~06:40:21 합본 빌드, 링크 251쪽, SEO 250쪽, 번역, 한영 320·1280px 일반 진입·요점 직행·언어 전환·표와 수집 06 이미지, 390px 요점을 확인했다. 별도 조작형 웹 실습은 없다. 공통 표 해시 206개, 추가 표 82개가 일치했다.

06:41:08 정상 푸시 확인, 06:41:32 원격 원고 4개와 검토표·근거 및 변경 파일 30개의 Git 객체 대조를 마쳤다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51177086671)는 06:41:14~06:45:01에 성공했다. 빌드는 06:41:30~06:45:00로 3분 30초였다. 06:45:19 최신 SHA에서 결과를 재확인하고 검증을 마쳤다. 병합·배포하지 않았다.
