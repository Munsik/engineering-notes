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

## 최신 검토 · [ba86d6f](https://github.com/Munsik/engineering-notes/commit/ba86d6f85043b2931899c0ac4fcc0f42be6abf81) · Draft 유지

보안 36편 포함 103편 중 41편에 [공통 미결 316건](https://github.com/Munsik/engineering-notes/blob/ba86d6f85043b2931899c0ac4fcc0f42be6abf81/planning/reviews/evidence-103/matrix.tsv)이 남았다. 확인 4,092건, 비해당 1,154건으로 변동이 없다. [추가 기준](https://github.com/Munsik/engineering-notes/blob/ba86d6f85043b2931899c0ac4fcc0f42be6abf81/planning/reviews/evidence-103/project-v1.tsv)은 수집 04와 이상 탐지 01의 V11을 확인해 등록 44편에서 확인 234→236건, 미확인 250→248건이다. 미등록 59편도 검토 대상이다. `--require-complete`는 미결로 종료 코드 1이다.

- **수집 04** · IPv4 카운터가 그대로여도 IPv6에서 누락이 생긴다. 새 Linux 루프백 시험 두 번 모두 64건을 보내고 6건을 읽었다. IPv4 수신 버퍼 오류는 0건, IPv6 오류와 해당 소켓 드롭은 각각 58건 늘었다. 수신 프로세스가 쓰는 주소 계열을 확인하고 소켓별 증가량을 대조한다. 이 결과로 과거 유실 위치를 추정하지 않는다.
- **이상 탐지 01** · 같은 구간의 요청 2건 중 하나에 지연 측정이 빠지면 평균 지연 시간은 1건, 전체 오류율은 2건이 분모다. 집계값이 대표하는 관측 수가 다르면 원본을 함께 읽을 수 있는지부터 확인한다. 합성 계산 2회가 일치했다. 실제 ML 점수는 측정하지 않았다.
- [한국어](https://github.com/Munsik/engineering-notes/commit/71ef97005a849c5808bbe9b311be8239b10852fa) · [영어](https://github.com/Munsik/engineering-notes/commit/a5d6a8e241c059db2ff83079f556c0f9e79a0399) · [시험 코드와 원본](https://github.com/Munsik/engineering-notes/tree/ba86d6f85043b2931899c0ac4fcc0f42be6abf81/labs/editorial-103/udp-and-counts) · [편별 근거와 반론](https://github.com/Munsik/engineering-notes/blob/ba86d6f85043b2931899c0ac4fcc0f42be6abf81/planning/reviews/evidence-103/batch69-review.md) · [출처 60행](https://github.com/Munsik/engineering-notes/blob/ba86d6f85043b2931899c0ac4fcc0f42be6abf81/planning/reviews/evidence-103/batch69-sources.tsv)
- 한영 PC·모바일 일반 진입과 핵심 판단 직행이 각각 8/8이었다. 도입과 결과 링크, 언어 전환, 표·그림·도식을 확인했다. 요점의 모델 독해 응답은 입력 해시가 같아 재사용했다. 실제 독자 시험은 미확인이다.
- [인계 14편](https://github.com/Munsik/engineering-notes/blob/ba86d6f85043b2931899c0ac4fcc0f42be6abf81/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 해당 101건은 공통 미결에 포함한다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/ba86d6f85043b2931899c0ac4fcc0f42be6abf81/planning/reviews/evidence-103/pr100-history-9bfe51e.md) · [오프라인 작업 대조](https://github.com/Munsik/engineering-notes/blob/ba86d6f85043b2931899c0ac4fcc0f42be6abf81/planning/reviews/evidence-103/batch65-review.md)

2026-12-24 한국 시각 04:35:25 시작, 두 편의 독립 편집이 겹친 시간은 04:37:46~04:38:48이다. 빌드, 링크 251쪽, SEO 250쪽, 번역, 보관 원본과 검토표 정합성 검사를 통과했다. 04:44:22 정상 푸시 후 변경 파일 25개와 원고 해시 206개, 추가 검토표 해시 88개를 원격과 대조했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51422256493)는 04:44:27~04:48:23에 성공했다. build는 04:44:44~04:48:23에 실행됐다. 04:48:45에 최신 SHA의 검사 결과를 수집했다. 최종 승인·Ready 전환·병합·배포는 하지 않았다.
