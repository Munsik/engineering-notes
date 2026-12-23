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

## 최신 검토 · [0acc83e](https://github.com/Munsik/engineering-notes/commit/0acc83e7e4a7dd7c28a3ce0d1100c21297845803) · Draft 유지

보안 36편을 포함한 103편 중 41편에 [공통 미결 316건](https://github.com/Munsik/engineering-notes/blob/0acc83e7e4a7dd7c28a3ce0d1100c21297845803/planning/reviews/evidence-103/matrix.tsv)이 남았다. 확인 4,092건, 비해당 1,154건으로 변동이 없다. [추가 기준](https://github.com/Munsik/engineering-notes/blob/0acc83e7e4a7dd7c28a3ce0d1100c21297845803/planning/reviews/evidence-103/project-v1.tsv)은 두 편의 V11과 데이터 설계 04의 V03을 확인해 등록 44편의 확인이 236→239건, 미확인이 248→245건으로 바뀌었다. 미등록 59편도 검토 대상이다. `--require-complete`는 미결로 종료 코드 1이다.

- **변경 10** · 이관 전후에 공통으로 나타난 날짜만 맞추면 첫날 거래가 통째로 빠져도 놓칠 수 있다. 응답의 완전성을 확인한 뒤 달력 전체를 원장과 대조한다. 9.6.0에서 서로 다른 두 거래를 같은 ID로 차례로 재색인하면 뒤의 한 건만 남았고, 원본별로 ID를 구분하면 두 건 모두 남았다. 같은 거래의 정정본이면 최신 상태를 확인한다.
- **데이터 설계 04** · 7일이 지나도 가장 큰 기본 샤드가 설정한 최소 크기에 못 미치면 롤오버가 늦어질 수 있다. 저장 크기와 조건 응답이 어긋난 첫 시험을 분리했다. 새 노드 두 회차 모두 227·4,437바이트일 때 최소 1kb 조건은 참, 1gb는 거짓이었다. dry run으로 조건만 확인했다. 실제 전환·삭제 시점은 미확인이다.
- [한국어](https://github.com/Munsik/engineering-notes/commit/dd0cb80aa13bfa9b214e914e2c761d1617fc6d0c) · [영어](https://github.com/Munsik/engineering-notes/commit/91d3279ab8b3459ac0a4216cd7b12f4578a8f178) · [시험 코드와 원본](https://github.com/Munsik/engineering-notes/tree/0acc83e7e4a7dd7c28a3ce0d1100c21297845803/labs/editorial-103/rollover-and-ids) · [반론과 재심](https://github.com/Munsik/engineering-notes/blob/0acc83e7e4a7dd7c28a3ce0d1100c21297845803/planning/reviews/evidence-103/batch70-review.md) · [출처 73행](https://github.com/Munsik/engineering-notes/blob/0acc83e7e4a7dd7c28a3ce0d1100c21297845803/planning/reviews/evidence-103/batch70-sources.tsv)
- 한영 320·1280px 일반 진입과 핵심 판단 직행 각 8/8, 언어 전환과 표·도식·링크를 확인했다. 입력 해시가 같은 요점의 모델 응답을 재사용했다. 새 본문의 실제 독자 시험은 미확인이다.
- [인계 14편](https://github.com/Munsik/engineering-notes/blob/0acc83e7e4a7dd7c28a3ce0d1100c21297845803/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 이들 원고의 미결 101건은 전체 316건에 포함한다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/0acc83e7e4a7dd7c28a3ce0d1100c21297845803/planning/reviews/evidence-103/pr100-history-ba86d6f.md) · [오프라인 작업 대조](https://github.com/Munsik/engineering-notes/blob/0acc83e7e4a7dd7c28a3ce0d1100c21297845803/planning/reviews/evidence-103/batch65-review.md)

2026-12-24 한국 시각 05:28:09 시작, 두 편의 독립 편집이 겹친 시간은 05:29:49~05:31:31이다. 빌드, 링크 251쪽, SEO 250쪽, 번역, 보관 원본과 검토표 정합성 검사를 통과했다. 05:38:35 정상 푸시 후 변경 파일 29개와 원고 해시 206개, 추가 검토표 해시 88개를 원격과 대조했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51432859188)는 05:38:39~05:43:11에 성공했다. build는 05:38:47~05:43:11에 실행됐다. 05:43:23에 최신 SHA의 검사 결과를 확인했다. 최종 승인·Ready 전환·병합·배포는 하지 않았다.
