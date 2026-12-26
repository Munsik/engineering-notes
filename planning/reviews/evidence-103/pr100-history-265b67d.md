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

## 최신 검토 · [265b67d](https://github.com/Munsik/engineering-notes/commit/265b67dc8b30e78dad5bdef247fafb3ea76ecb8e) · Draft 유지

데이터 설계 05와 검색 02를 [한국어](https://github.com/Munsik/engineering-notes/commit/6fe878eb56f899152b86a19dfa71869949e2b8a7)와 [영어](https://github.com/Munsik/engineering-notes/commit/692704516c98ebcced457e01633a96835057f84f)로 개정했다. 보관 이전은 첫 실행이 기한 안에 끝나고 모든 필수 장부를 조회한 기록을 보고 결정한다. 검색 조건을 묶을 때는 점검 항목마다 일치한 절이 하나씩 늘어나는지 결과 ID로 확인한다.

- 보안 36편 포함 103편의 [54개 기준](https://github.com/Munsik/engineering-notes/blob/265b67dc8b30e78dad5bdef247fafb3ea76ecb8e/planning/reviews/evidence-103/matrix.tsv) 중 두 편의 배포 범위와 기능 상태(C06)를 확인했다. 미결 **279→277건, 41편**이다. 근거 4,131건, 적용 밖 1,154건이다. 검토표 정합성은 통과했고 `--require-complete`는 미결로 종료 코드 1이다.
- [v1.0](https://github.com/Munsik/engineering-notes/blob/265b67dc8b30e78dad5bdef247fafb3ea76ecb8e/planning/reviews/evidence-103/project-v1.tsv) 두 편의 한영 대조와 화면 확인(V11)을 기록했다. 등록 44편의 근거 284건, 미확인 202→200건이다. 미등록 59편을 포함해 103편 모두 최종 승인 전이다.
- [편별 근거와 반론](https://github.com/Munsik/engineering-notes/blob/265b67dc8b30e78dad5bdef247fafb3ea76ecb8e/planning/reviews/evidence-103/batch92-review.md) · [공식 문서와 원본](https://github.com/Munsik/engineering-notes/blob/265b67dc8b30e78dad5bdef247fafb3ea76ecb8e/planning/reviews/evidence-103/batch92-sources.tsv) · [합성 비교](https://github.com/Munsik/engineering-notes/tree/265b67dc8b30e78dad5bdef247fafb3ea76ecb8e/labs/editorial-103/scope-and-clauses). 자체 관리형 9.6.0 Basic 두 회차 모두 a·b가 그대로여도 a의 출처가 달라졌다. 최소 두 절을 요구하면서 x와 y를 한 절로 합치면 b·c 중 c만 남았다. 되돌리자 두 사례 모두 원래 결과가 복구됐다. 기존 Hosted 조회 시간과 실험 D는 보관 요약을 재계산했다.
- [독해 대리 시험](https://github.com/Munsik/engineering-notes/tree/265b67dc8b30e78dad5bdef247fafb3ea76ecb8e/labs/editorial-103/reader/retest92)에서는 데이터 05의 한국어와 검색 02의 양 언어에서 제한 단답과 설명형이 엇갈렸다. 두 편 모두 C26과 V09를 유지한다. 실제 독자 검증은 미확인이다.
- [인계 14편과 편별 커밋](https://github.com/Munsik/engineering-notes/blob/265b67dc8b30e78dad5bdef247fafb3ea76ecb8e/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 이번 두 편은 인계 밖이다. 인계 87건은 전체 미결에 포함한다. [직전 PR 본문](https://github.com/Munsik/engineering-notes/blob/265b67dc8b30e78dad5bdef247fafb3ea76ecb8e/planning/reviews/evidence-103/pr100-history-10fbb87.md)

2026-12-25 한국 시각 03:36:26 시작. 편집 계획과 근거 초안 작성은 03:39:02~03:41:37에 겹쳤다. 03:45:12~03:47:41 최종 원고 빌드, 링크 251쪽, SEO 250쪽, 번역, 320·1280px 한영 일반 진입과 요점 직행 각 8건, 언어 전환·표·도식·이미지를 확인했다. 03:48:48 보관 원본 등 추가 검사 종료. 03:49:49 정상 푸시 후 원격 트리와 103편 한영 해시, 번역 기준 커밋의 한국어 원문 일치를 확인했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51647188724)는 03:49:54에 생성됐다. build는 03:50:00~03:53:40(3분 40초)에 실행돼 원본·검토 근거·탐지 실습·화면 검사까지 성공했다. 03:53:51 결과 확인을 마쳤다. 최종 승인·Ready 전환·병합·배포는 하지 않았다.
