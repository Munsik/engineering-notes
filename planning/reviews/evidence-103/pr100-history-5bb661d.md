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

## 최신 검토 · [5bb661d](https://github.com/Munsik/engineering-notes/commit/5bb661d1b0db73c91bbc55aecec88d8e52d0a9ba) · Draft 유지

이상 탐지 04와 수집 04의 한영 원고를 개정했다. 서브에이전트 두 명이 한 쌍씩 출처·문장 대조를 맡고 조정자가 다시 확인했다. [편별 근거](https://github.com/Munsik/engineering-notes/blob/5bb661d1b0db73c91bbc55aecec88d8e52d0a9ba/planning/reviews/evidence-103/batch105-review.md) · [주장별 출처](https://github.com/Munsik/engineering-notes/blob/5bb661d1b0db73c91bbc55aecec88d8e52d0a9ba/planning/reviews/evidence-103/batch105-sources.tsv) · [수집 04 문장 대조](https://github.com/Munsik/engineering-notes/blob/5bb661d1b0db73c91bbc55aecec88d8e52d0a9ba/planning/reviews/evidence-103/batch105-sentences.tsv) · [독해 재시험](https://github.com/Munsik/engineering-notes/tree/5bb661d1b0db73c91bbc55aecec88d8e52d0a9ba/labs/editorial-103/reader/retest105)

- 수집 04는 RELP 확인 응답의 근거를 omfwd 문서로 바꾸고 판단 표의 버퍼 조정을 같은 부하 반복 비교에서 개선이 재현될 때로 한정했다. 링크한 relay 예시가 본문이 경고한 구성이라 전용 ruleset 구성으로 맞췄다. 외부 44개 URL, 링크 문장 58건, 사실 문장 83개를 대조하고 저장 원본의 수치를 다시 계산했다.
- 이상 탐지 04는 영어에만 있던 효과 주장 두 문장을 지워 한국어와 맞췄다. 같은 단답 프롬프트를 gemma4:31b로 보낸 진단에서 한영 두 회차 모두 기대값과 일치해, 반복된 한국어 단답 불일치를 소형 모델 용량 문제로 진단했다. 요점의 결정·첫 기록·뒤집는 조건이 한영 일치해 C26을 확인했다. 실제 독자 시험은 아니다.
- [54개 기준](https://github.com/Munsik/engineering-notes/blob/5bb661d1b0db73c91bbc55aecec88d8e52d0a9ba/planning/reviews/evidence-103/matrix.tsv)은 근거 4,163건·적용 밖 1,154건·미결 249→245건이다. `--require-complete`는 종료 코드 1이다. [추가 검토](https://github.com/Munsik/engineering-notes/blob/5bb661d1b0db73c91bbc55aecec88d8e52d0a9ba/planning/reviews/evidence-103/project-v1.tsv)는 V04 두 편과 V09 한 편을 확인해 확인 292건·미확인 192건이다. V05·07은 사전 등록 재실행과 그림·화면 권리 기록이 남았다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/5bb661d1b0db73c91bbc55aecec88d8e52d0a9ba/planning/reviews/evidence-103/pr100-history-7009191.md)

2026-12-25 한국 시각 19:18:49 시작. 한국어 [3c704a4](https://github.com/Munsik/engineering-notes/commit/3c704a49b9a220b1d0408a9da45910053a9a476f), 영어 [cc43965](https://github.com/Munsik/engineering-notes/commit/cc439655c3240f55ffd8e53587f1f820888e7c08), 기록 [5bb661d](https://github.com/Munsik/engineering-notes/commit/5bb661d1b0db73c91bbc55aecec88d8e52d0a9ba). 빌드와 링크 251쪽·SEO 250쪽·한영 번역, 기존 검사 묶음, 320·1280px 일반 진입과 요점 직행 각 8건을 확인했다. 정상 푸시 1회 후 원격과 일치했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51771752705)의 build는 19:38:15~19:42:48에 통과했다. Ready 전환·병합·배포는 하지 않았다.
