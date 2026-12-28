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

## 최신 검토 · [10fbb87](https://github.com/Munsik/engineering-notes/commit/10fbb87dc281d37885c630b3be242b94d6bac3d1) · Draft 유지

이상 탐지 11과 검색 04의 한영 원고를 개정했다. 작업 목록은 페이지별 ID를 대조한 뒤 실제로 노드에 배정된 작업만 센다. 한국어 구문 검색은 단어 사이에 다른 단어가 들어가도 되는지 먼저 정하고 전환 전에 기대한 문서 ID를 확인한다.

- 보안 36편을 포함한 한영 103편의 [54개 기준](https://github.com/Munsik/engineering-notes/blob/10fbb87dc281d37885c630b3be242b94d6bac3d1/planning/reviews/evidence-103/matrix.tsv) 중 두 편의 기능 상태와 배포 범위(C06)를 확인했다. 미결 **281→279건, 41편**이다. 근거 4,129건, 적용 밖 1,154건이다. 검토표 정합성은 통과했고 `--require-complete`는 미결로 종료 코드 1이다.
- [v1.0 추가 검토](https://github.com/Munsik/engineering-notes/blob/10fbb87dc281d37885c630b3be242b94d6bac3d1/planning/reviews/evidence-103/project-v1.tsv)는 기존 한영 대조 범위를 재확인해 등록 44편, 근거 282건, 미확인 202건이다. 미등록 59편을 포함해 103편 모두 승인 전이다.
- [검토 근거와 반론](https://github.com/Munsik/engineering-notes/blob/10fbb87dc281d37885c630b3be242b94d6bac3d1/planning/reviews/evidence-103/batch91-review.md) · [공식 문서와 원본](https://github.com/Munsik/engineering-notes/blob/10fbb87dc281d37885c630b3be242b94d6bac3d1/planning/reviews/evidence-103/batch91-sources.tsv) · [합성 비교](https://github.com/Munsik/engineering-notes/tree/10fbb87dc281d37885c630b3be242b94d6bac3d1/labs/editorial-103/page-and-position). 자체 관리형 9.6.0 Trial에서 두 번 모두 첫 페이지를 반복 조회하면 a만 보였고 다음 페이지에는 b가 있었다. 두 작업 모두 중지 상태였다. Nori 구문 검색에서 slop을 0→1→0으로 바꾸자 중간 단어가 있는 문서가 추가됐다가 빠졌다. Hosted 용량·운영 검색 품질을 새로 측정하지 않았다.
- [요점 독해 대리 시험](https://github.com/Munsik/engineering-notes/tree/10fbb87dc281d37885c630b3be242b94d6bac3d1/labs/editorial-103/reader/retest91)에서 선택지 제한과 설명형의 답이 갈려 두 편 모두 C26과 V09를 미결로 유지했다. 실제 독자 시험은 미확인이다.
- [인계 14편과 편별 커밋](https://github.com/Munsik/engineering-notes/blob/10fbb87dc281d37885c630b3be242b94d6bac3d1/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 이번 한국어 f9b4535와 영어 89e585f에서 이상 탐지 11을 재심해 인계 미결 88→87건을 전체에 포함했다. 검색 04는 인계 밖이다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/10fbb87dc281d37885c630b3be242b94d6bac3d1/planning/reviews/evidence-103/pr100-history-2085bdc.md)

2026-12-25 한국 시각 02:32:58 시작. 두 편의 계획과 근거 초안 작업은 02:35:13~02:37:57에 겹쳤다. 02:41:30~02:44:04 최종 원고 빌드, 링크 251쪽, SEO 250쪽, 번역·보관 원본과 320·1280px 한영 일반 진입 및 요점 직행 각 8건, 언어 전환·표·도식을 확인했다. 02:45:01 추가 검사 종료. 02:45:45 정상 푸시 후 원격 트리, 103편 양 언어 해시와 번역 기준 커밋의 원문 일치를 확인했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51637298806)는 02:45:50에 생성됐다. build는 02:45:58~02:50:44(4분 46초)에 실행돼 검토 근거·탐지 실습·화면 검사까지 성공했다. 02:50:52 결과 확인을 마쳤다. 최종 승인·Ready 전환·병합·배포는 하지 않았다.
