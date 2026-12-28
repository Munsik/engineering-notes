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

## 최신 검토 · [f4ecd00](https://github.com/Munsik/engineering-notes/commit/f4ecd00ea9e6929a47378cac96244c79b96e9795) · Draft 유지

데이터 계층(데이터 05)과 Query DSL(검색 02)의 출처 범위를 좁혔다. 서브에이전트 두 명이 주장 목록과 재실행 계획 초안을 읽기 전용으로 만들었고, 조정자가 핵심 근거를 직접 확인했다. 두 글 모두 로컬 9.6.0 재실행으로 C12·C13을 닫을 수 없어 새 실험은 하지 않았다. [편별 근거](https://github.com/Munsik/engineering-notes/blob/f4ecd00ea9e6929a47378cac96244c79b96e9795/planning/reviews/evidence-103/batch142-review.md) · [주장별 출처](https://github.com/Munsik/engineering-notes/blob/f4ecd00ea9e6929a47378cac96244c79b96e9795/planning/reviews/evidence-103/batch142-sources.tsv)

- 데이터 05: 핵심 판단이 인용하는 S3 첫 조회 수치는 ECH 9.5.5의 Kibana 콘솔 전사 요약이었다(코드가 내지 않는 필드가 있고 샤드 상태가 없음). 이를 본문에 밝히고, 2회차 전 처리는 코드 기준, warm 배치의 `_tier` 일치는 미시험이라고 적었다. 본문 한국어 [c01996f](https://github.com/Munsik/engineering-notes/commit/c01996f039aa62e98fa78968e8c41d95feabd9fc), 영어 [a2ebac7](https://github.com/Munsik/engineering-notes/commit/a2ebac7a6dbf71e9c6ad9f0b38e43ab34074b73d).
- 검색 02: I·J 코드 미보관, 회차는 같은 노드 연속이고 결과는 중앙값만 있음, 0/1,499는 실험 F 기준, 요청 캐시 미조회, 저장 크기 24.4%는 9.5.7 한 번임을 적었다. 본문 한국어 [c9ea5c6](https://github.com/Munsik/engineering-notes/commit/c9ea5c62da6e4907e8d9a2f649a7ec29ae2f67a6), 영어 [001ad83](https://github.com/Munsik/engineering-notes/commit/001ad837e3c747ab165466cbf1d632735caeefc8).
- C12·C13은 두 글 모두 보류이며 이유를 좁혔다. 핵심 판단 박스는 바꾸지 않았다.
- [54개 기준](https://github.com/Munsik/engineering-notes/blob/f4ecd00ea9e6929a47378cac96244c79b96e9795/planning/reviews/evidence-103/matrix.tsv)은 근거 4,347건·적용 밖 1,154건·미결 61→61건이다. `--require-complete`는 종료 코드 1이다. [추가 검토](https://github.com/Munsik/engineering-notes/blob/f4ecd00ea9e6929a47378cac96244c79b96e9795/planning/reviews/evidence-103/project-v1.tsv)는 V 변동 없음, 확인 396건·미확인 88건이다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/f4ecd00ea9e6929a47378cac96244c79b96e9795/planning/reviews/evidence-103/pr100-history-80fc0c0.md)

2026-12-27 한국 시각 17:23:02 시작. 한국어 [c9ea5c6](https://github.com/Munsik/engineering-notes/commit/c9ea5c62da6e4907e8d9a2f649a7ec29ae2f67a6), 영어 [001ad83](https://github.com/Munsik/engineering-notes/commit/001ad837e3c747ab165466cbf1d632735caeefc8), 기록 [f4ecd00](https://github.com/Munsik/engineering-notes/commit/f4ecd00ea9e6929a47378cac96244c79b96e9795). 빌드와 링크·SEO·한영 번역, 기존 검사 묶음, 320·1280px 일반 진입과 요점 직행 각 8건을 확인했다. 정상 푸시 1회 후 원격과 일치했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/52082296481)의 build는 17:35:58~17:39:46에 통과했다. Ready 전환·병합·배포는 하지 않았다.
