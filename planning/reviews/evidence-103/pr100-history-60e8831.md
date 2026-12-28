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

## 최신 검토 · [60e8831](https://github.com/Munsik/engineering-notes/commit/60e883141a9f2fe92aca6080215e425373d01df2) · Draft 유지

- 보안 36편을 포함한 한영 103편 중 41편에 [54개 기준](https://github.com/Munsik/engineering-notes/blob/60e883141a9f2fe92aca6080215e425373d01df2/planning/reviews/evidence-103/matrix.tsv) 미결 **287→285건**이 남았다. 근거 4,123건, 적용 밖 1,154건이다. 데이터 설계 03과 수집 06의 기능 상태(C06)를 확인했다. `check_matrix.py --require-complete`는 미결로 종료 코드 1이다.
- [v1.0 기록](https://github.com/Munsik/engineering-notes/blob/60e883141a9f2fe92aca6080215e425373d01df2/planning/reviews/evidence-103/project-v1.tsv)은 등록 44편에 근거 279건, 미확인 207→205건이다. 두 편의 한영 대조와 화면(V11)을 확인했다. 미등록 59편을 포함해 103편 모두 승인 전이다. 본문 발췌문 수정 후 두 언어의 모델 답변은 개선됐지만 실제 초독자 검증과 요점 단독 독해(C26·V09)는 남았다.
- [두 편의 원문·반례와 재검토](https://github.com/Munsik/engineering-notes/blob/60e883141a9f2fe92aca6080215e425373d01df2/planning/reviews/evidence-103/batch88-review.md) · [출처별 기록](https://github.com/Munsik/engineering-notes/blob/60e883141a9f2fe92aca6080215e425373d01df2/planning/reviews/evidence-103/batch88-sources.tsv) · [계획과 원본](https://github.com/Munsik/engineering-notes/tree/60e883141a9f2fe92aca6080215e425373d01df2/labs/editorial-103/basic-and-silence). Elasticsearch 9.6.0 Basic 두 실행에서 `logsdb_columnar`는 배열을 보존해도 객체를 점이 든 키로 바꿨다. 수집 표에서는 15분과 14분 59초의 두 지점을 합치면 A가 사라졌다. 지점을 나누자 A만 나타났다. 수신 기록이 없는 C는 미확인이다.
- [인계 14편](https://github.com/Munsik/engineering-notes/blob/60e883141a9f2fe92aca6080215e425373d01df2/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 이번 한국어 fc9300e·c508016, 영어 e2d45d5·502f82a로 이 14편의 미결 93→91건을 전체에 포함했다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/60e883141a9f2fe92aca6080215e425373d01df2/planning/reviews/evidence-103/pr100-history-54a9e58.md)

2026-12-24 한국 시각 23:35:21 시작. 두 담당자의 계획·근거 작성은 23:39:13~23:41:50에 겹쳤다. 독해 보완 뒤 23:47:36~23:49:49 최종 합본으로 빌드, 링크 251쪽, SEO 250쪽, 번역과 보관 원본 한영 각 25편을 확인했다. 두 언어에서 320·1280px 일반 진입과 요점 직행 각 8건, 언어 전환·표·도식·이미지를 확인했다. 23:51:05 정상 푸시 후 원격 트리, 한영 네 원고 해시와 번역 기준을 재확인했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51608568982)는 23:51:10 생성됐다. build는 23:51:18~23:56:03(4분 45초)에 실행돼 검토표 정합성, 원본, 탐지 실습과 화면 검사를 포함해 성공했다. 최종 승인·Ready 전환·병합·배포는 하지 않았다.
