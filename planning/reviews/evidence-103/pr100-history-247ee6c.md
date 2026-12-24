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

## 최신 검토 · [247ee6c](https://github.com/Munsik/engineering-notes/commit/247ee6c1f892346f46254ac969359560048aaa54) · Draft 유지

- [54개 기준](https://github.com/Munsik/engineering-notes/blob/247ee6c1f892346f46254ac969359560048aaa54/planning/reviews/evidence-103/matrix.tsv)에서 이상 탐지 09의 C08과 검색 06의 C05를 확인했다. 보안 36편 포함 103편 중 41편에 미결 298건이 남았다. 직전 300건에서 2건 줄었다. 근거 기록 4,110건, 적용 범위 밖 1,154건이다. `check_matrix.py --require-complete`는 종료 코드 1이다.
- [공통 지침 v1.0](https://github.com/Munsik/engineering-notes/blob/247ee6c1f892346f46254ac969359560048aaa54/planning/reviews/evidence-103/project-v1.tsv)은 두 편의 근거 범위와 해시를 갱신했다. 등록 44편에서 확인 272건과 미확인 212건은 그대로다. 미등록 59편을 포함해 103편 모두 추가 검토가 남았다.
- 격리된 Elasticsearch 9.6.0 체험판에서 두 비교를 각각 두 번 실행했다. 이상 탐지 09에서 실패 필드 값이 한 개여도 문서가 대표하는 요청 수를 바꾸면 실패율이 10%→90%→10%로 달라졌다. 실제 요청 수와 일치하는지 확인하려면 수집 전 기록이 필요하다.
- 검색 06에서 반환 두 건을 고정하고 RRF 결합 창을 10→11→10으로 바꾸자 1위가 B→A→B로 바뀌었다. 직접 지정한 knn 필터와 자동 필터의 차이를 설명하고, 기존 Nori 비교에서 23번 정답 절이 3위에서 4위로 밀린 사례를 보완했다. [편별 근거](https://github.com/Munsik/engineering-notes/blob/247ee6c1f892346f46254ac969359560048aaa54/planning/reviews/evidence-103/batch80-review.md) · [출처 108행](https://github.com/Munsik/engineering-notes/blob/247ee6c1f892346f46254ac969359560048aaa54/planning/reviews/evidence-103/batch80-sources.tsv) · [기획 원전 12곳](https://github.com/Munsik/engineering-notes/blob/247ee6c1f892346f46254ac969359560048aaa54/planning/reviews/evidence-103/batch80-collection.tsv)
- 한영 320·1280px 일반 진입과 핵심 판단 직행 각 8/8, 언어 전환·표·도식을 확인했다. 모델 대리 독해에서 검색 한국어 응답은 변경 전 1위를 명시하지 않았다. 실제 독자 시험은 미확인이다. 두 편 모두 C26과 V09를 보류했다.
- [인계 14편](https://github.com/Munsik/engineering-notes/blob/247ee6c1f892346f46254ac969359560048aaa54/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 이들 원고의 미결 98건은 전체 298건에 포함한다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/247ee6c1f892346f46254ac969359560048aaa54/planning/reviews/evidence-103/pr100-history-1338a8e.md)

2026-12-24 한국 시각 15:28:52 시작, 병렬 검토 15:31:02~15:32:40. 최종 빌드, 링크 251쪽, SEO 250쪽, 번역, 보관 원본과 검토표 정합성 검사를 통과했다. 15:41:11 정상 푸시 뒤 변경 파일 27개와 원고 206개를 원격 Git 객체와 대조했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51528806697)는 15:41:16에 생성됐다. build는 15:41:22~15:44:52에 실행됐고 15:45:04에 성공을 확인했다. 최종 승인·Ready 전환·병합·배포는 하지 않았다.
