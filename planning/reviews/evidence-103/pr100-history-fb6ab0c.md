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

## 최신 검토 · [fb6ab0c](https://github.com/Munsik/engineering-notes/commit/fb6ab0c962814a56937e8eec85c9baa2b5a62ee9) · Draft 유지

Web logs 실습(이상 탐지 08)과 9.5→9.6 업그레이드 점검(변경 11)을 사전 계획 뒤 서로 독립인 새 로컬 9.6.0 환경 두 곳에서 반복했다. 실험·분석·커밋은 조정자가 했고 서브에이전트 두 명이 글마다 반복 가능한 주장과 좁힐 문장을 읽기 전용으로 분류했다. [편별 근거](https://github.com/Munsik/engineering-notes/blob/fb6ab0c962814a56937e8eec85c9baa2b5a62ee9/planning/reviews/evidence-103/batch139-review.md) · [주장별 출처](https://github.com/Munsik/engineering-notes/blob/fb6ab0c962814a56937e8eec85c9baa2b5a62ee9/planning/reviews/evidence-103/batch139-sources.tsv)

- 이상 탐지 08은 샘플을 새로 설치해 2026-12-18 시각으로 맞추고 응답 전체를 보존했다. 기대값 13개 중 통합 작업 3위 점수(97.03, 기대 97.24) 하나만 두 환경 모두 어긋나 편차로 적었다. actual 88·101, overall buckets 3·2·1, 예측 168·400은 9.5.5 표와 같았고, 404 101건 중 100건이 한 IP였으며, 예측 672건은 504+168로 나뉘었다. 2026-12-18 두 회차는 한 클러스터 연달아, 9.5.5 값은 한 번의 실행으로 범위를 적었다. C12 근거, C13은 9.5.5 원 응답이 없어 보류. 본문은 아래 한국어·영어 커밋. [lab](https://github.com/Munsik/engineering-notes/tree/fb6ab0c962814a56937e8eec85c9baa2b5a62ee9/labs/anomaly-detection/hands-on-lab/rerun-local)
- 변경 11은 9.6.0 새 노드 두 곳에서 같은 객체를 업그레이드 없이 처음 만들어 기대값 10개를 확인했다(라이선스·기본값은 실행 전에 기록한 보충 조회). 새로 만든 metrics TSDS는 `000001`부터 data stream lifecycle로 업그레이드한 경우와 달랐고, ECH 콘솔 요약과 lookup·pipeline·벡터 결과가 두 번 모두 재현됐다. 9.5.7 단일 회차 항목 일곱 곳의 범위를 적었다. C13 근거, C12는 로컬에 9.5.x 이미지가 없어 보류(외부 제약). 본문 한국어 [c0c01f9](https://github.com/Munsik/engineering-notes/commit/c0c01f95ff932f40a4fe0d8f45f5be70a9d00200), 영어 [95ad6e7](https://github.com/Munsik/engineering-notes/commit/95ad6e7a1e6b0d12b30bbaeb79270f2b79648697). [lab](https://github.com/Munsik/engineering-notes/tree/fb6ab0c962814a56937e8eec85c9baa2b5a62ee9/labs/change/upgrade-95-96/rerun-local)
- 두 lab 모두 첫 시도가 드라이버 오류로 멈춰 원인만 고치고 새 환경에서 처음부터 다시 했다(PLAN.md 실행 기록). 핵심 판단 박스는 바꾸지 않아 독해 재시험은 하지 않았다.
- [54개 기준](https://github.com/Munsik/engineering-notes/blob/fb6ab0c962814a56937e8eec85c9baa2b5a62ee9/planning/reviews/evidence-103/matrix.tsv)은 근거 4,344건·적용 밖 1,154건·미결 66→64건이다. `--require-complete`는 종료 코드 1이다. [추가 검토](https://github.com/Munsik/engineering-notes/blob/fb6ab0c962814a56937e8eec85c9baa2b5a62ee9/planning/reviews/evidence-103/project-v1.tsv)는 V 변동 없음, 확인 396건·미확인 88건이다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/fb6ab0c962814a56937e8eec85c9baa2b5a62ee9/planning/reviews/evidence-103/pr100-history-23b6118.md)

2026-12-27 한국 시각 14:30:41 시작. 한국어 [21be7b5](https://github.com/Munsik/engineering-notes/commit/21be7b55d1e30ec52d575d2278f70b71da1f7650), 영어 [cd8d4c5](https://github.com/Munsik/engineering-notes/commit/cd8d4c5090e2e22cd2f6964b8d7f4492ddc931b2), 기록 [fb6ab0c](https://github.com/Munsik/engineering-notes/commit/fb6ab0c962814a56937e8eec85c9baa2b5a62ee9). 빌드와 링크·SEO·한영 번역, 기존 검사 묶음, 320·1280px 일반 진입과 요점 직행 각 8건을 확인했다. 정상 푸시 1회 후 원격과 일치했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/52074438658)의 build는 16:21:34~16:26:22에 통과했다. Ready 전환·병합·배포는 하지 않았다.
