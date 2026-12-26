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

## 최신 검토 · [5abb81c](https://github.com/Munsik/engineering-notes/commit/5abb81c985682a99f44f794d45e2466ef46c05e0) · Draft 유지

- 보안 36편을 포함한 한영 103편 중 41편에 [54개 기준](https://github.com/Munsik/engineering-notes/blob/5abb81c985682a99f44f794d45e2466ef46c05e0/planning/reviews/evidence-103/matrix.tsv) 미결 **285→283건**이 남았다. 근거 4,125건, 적용 밖 1,154건이다. 변경 관리 08과 데이터 설계 07의 기능 단계와 배포 범위(C06)를 확인했다. 정합성 검사는 통과했고 `--require-complete`는 미결로 종료 코드 1이다.
- [v1.0 추가 검토](https://github.com/Munsik/engineering-notes/blob/5abb81c985682a99f44f794d45e2466ef46c05e0/planning/reviews/evidence-103/project-v1.tsv)는 등록 44편에서 근거 280건, 미확인 205→204건이다. 변경 08의 한영 대조와 화면(V11)을 확인했다. 미등록 59편을 포함해 103편 모두 최종 승인 전이다.
- [편별 결정과 반례](https://github.com/Munsik/engineering-notes/blob/5abb81c985682a99f44f794d45e2466ef46c05e0/planning/reviews/evidence-103/batch89-review.md) · [공식 문서와 원본](https://github.com/Munsik/engineering-notes/blob/5abb81c985682a99f44f794d45e2466ef46c05e0/planning/reviews/evidence-103/batch89-sources.tsv) · [실험과 독해 기록](https://github.com/Munsik/engineering-notes/tree/5abb81c985682a99f44f794d45e2466ef46c05e0/labs/editorial-103/replay-and-precision). 9.6.0 Basic에서 두 번 모두 잘못 기록한 결제 3은 같은 순번의 취소로 고쳐지지 않았다. 100µs 차이의 두 측정값은 date에서 충돌했고 date_nanos에서 구분됐다. 과거 인덱스 생성 설정은 현행 문서의 권장 이름과 해당 빌드가 받아들인 이름이 달랐다. 영어 모델 답변의 보류 누락과 시각·값 혼동, 실제 독자 검증, 이전 실행의 근거 공백을 남겼다.
- [인계 14편과 편별 커밋](https://github.com/Munsik/engineering-notes/blob/5abb81c985682a99f44f794d45e2466ef46c05e0/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 이번 한국어 c10bf5f·8a0b377, 영어 c519524·c572e47에서 변경 08을 재심해 인계 대상 미결 91→90건을 전체에 포함했다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/5abb81c985682a99f44f794d45e2466ef46c05e0/planning/reviews/evidence-103/pr100-history-60e8831.md)

2026-12-25 한국 시각 00:29:35 시작. 두 편의 계획·근거 초안 작성이 00:31:42~00:34:41에 겹쳤다. 최종 원고로 00:40:34~00:42:48에 빌드, 링크 251쪽, SEO 250쪽, 번역과 보관 원본 한영 각 25편을 확인했다. 320·1280px에서 두 언어 일반 진입과 요점 직행 각 8건, 언어 전환·표·도식을 확인했다. 00:43:41 추가 검사 종료. 00:44:24 정상 푸시 후 원격 트리, 원고 네 파일의 해시와 번역 기준을 재확인했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51617586096)는 00:44:28 생성됐다. build는 00:44:36~00:48:53(4분 17초)에 실행돼 검토표 정합성, 원본, 탐지 실습과 화면 검사를 포함해 성공했다. 최종 승인·Ready 전환·병합·배포는 하지 않았다.
