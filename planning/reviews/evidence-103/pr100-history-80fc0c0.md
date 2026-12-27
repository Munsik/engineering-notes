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

## 최신 검토 · [80fc0c0](https://github.com/Munsik/engineering-notes/commit/80fc0c0c9f02808d68018d00fc18975eec6563f9) · Draft 유지

동의어(검색 05)와 많은 ML job(이상 탐지 11)의 단일 기록을 사전 계획 뒤 서로 독립인 새 로컬 9.6.0 환경 두 곳에서 반복했다. 서브에이전트 두 명이 주장 목록과 계획 초안을 읽기 전용으로 만들었고 실험·분석·커밋은 조정자가 했다. [편별 근거](https://github.com/Munsik/engineering-notes/blob/80fc0c0c9f02808d68018d00fc18975eec6563f9/planning/reviews/evidence-103/batch141-review.md) · [주장별 출처](https://github.com/Munsik/engineering-notes/blob/80fc0c0c9f02808d68018d00fc18975eec6563f9/planning/reviews/evidence-103/batch141-sources.tsv)

- 검색 05는 원래 `run.py`를 바꾸지 않고 실험 A–H를 다시 실행해 응답 원문을 남겼다. 사전 판정 필드가 두 곳 모두 9.5.7·ECH 결과와 같았고, 대조 네 개(`lenient` 기본값, `의, 에서`, 중간 위치, 할당 실패 원인)도 가설과 같았다. 옛 값은 한 번 실행한 요약으로 표시하고 콘솔 응답 미보존과 노드 하나의 두 회차를 밝혔다. C12·C13 근거. 본문 한국어 [8a35673](https://github.com/Munsik/engineering-notes/commit/8a35673f85a29692f687c3c877823f50ff927ef6), 영어 [6253d36](https://github.com/Munsik/engineering-notes/commit/6253d367c2a799b4f9ea86becebce6468225a691). [lab](https://github.com/Munsik/engineering-notes/tree/80fc0c0c9f02808d68018d00fc18975eec6563f9/labs/search/synonyms/rerun-local)
- 이상 탐지 11은 설정 범위(600 거부), 개수 한도, host별 분할 비교를 반복했다. 동시에 다섯 개씩 열기는 사전 기대와 달리 opening 2개 한도에서 429였다. 철회 기준대로 101개 문장을 "9.5.5 요약의 개수와 맞음"으로 줄였고, 실행 전 등록한 하나씩 열기에서 9/12와 `This node is full`을 확인했다. Linux 컨테이너의 분할 비교는 네 회차 모두 host별 50개가 16 MiB를 넘어(배율 약 46배) macOS tar 결과와 달랐고, 작업별 최대 7.34% 차이로 "로컬에서 0"을 같은 macOS 노드로 줄였다. 9.5.5 손 요약에 기대는 수치 때문에 C12·C13 보류. 본문 한국어 [2fafb4c](https://github.com/Munsik/engineering-notes/commit/2fafb4c17eadb87701ebd7f337536d7a5f7b8706), 영어 [b0caf3d](https://github.com/Munsik/engineering-notes/commit/b0caf3dc33ff762647df09e62aa8a536277f6d61). [lab](https://github.com/Munsik/engineering-notes/tree/80fc0c0c9f02808d68018d00fc18975eec6563f9/labs/anomaly-detection/many-jobs/rerun-local)
- 네 글 모두 핵심 판단 박스를 바꾸지 않아 독해 재시험은 하지 않았다.
- [54개 기준](https://github.com/Munsik/engineering-notes/blob/80fc0c0c9f02808d68018d00fc18975eec6563f9/planning/reviews/evidence-103/matrix.tsv)은 근거 4,347건·적용 밖 1,154건·미결 63→61건이다. `--require-complete`는 종료 코드 1이다. [추가 검토](https://github.com/Munsik/engineering-notes/blob/80fc0c0c9f02808d68018d00fc18975eec6563f9/planning/reviews/evidence-103/project-v1.tsv)는 V 변동 없음, 확인 396건·미확인 88건이다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/80fc0c0c9f02808d68018d00fc18975eec6563f9/planning/reviews/evidence-103/pr100-history-af705ec.md)

2026-12-27 한국 시각 16:47:57 시작. 한국어 [2fafb4c](https://github.com/Munsik/engineering-notes/commit/2fafb4c17eadb87701ebd7f337536d7a5f7b8706), 영어 [b0caf3d](https://github.com/Munsik/engineering-notes/commit/b0caf3dc33ff762647df09e62aa8a536277f6d61), 기록 [80fc0c0](https://github.com/Munsik/engineering-notes/commit/80fc0c0c9f02808d68018d00fc18975eec6563f9). 빌드와 링크·SEO·한영 번역, 기존 검사 묶음, 320·1280px 일반 진입과 요점 직행 각 8건을 확인했다. 정상 푸시 1회 후 원격과 일치했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/52080385833)의 build는 17:18:29~17:22:21에 통과했다. Ready 전환·병합·배포는 하지 않았다.
