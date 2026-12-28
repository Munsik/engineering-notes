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

## 최신 검토 · [48f2fe8](https://github.com/Munsik/engineering-notes/commit/48f2fe8687f1fd0d94fe7f74ef5495ef70e4f122) · Draft 유지

이상 탐지 05와 검색 01의 한영 원고를 개정했다. 서브에이전트 두 명이 한 쌍씩 출처·기본값·문장·수치 대조를 맡고 조정자가 다시 확인했다. [편별 근거](https://github.com/Munsik/engineering-notes/blob/48f2fe8687f1fd0d94fe7f74ef5495ef70e4f122/planning/reviews/evidence-103/batch110-review.md) · [주장별 출처](https://github.com/Munsik/engineering-notes/blob/48f2fe8687f1fd0d94fe7f74ef5495ef70e4f122/planning/reviews/evidence-103/batch110-sources.tsv) · [독해 재시험](https://github.com/Munsik/engineering-notes/tree/48f2fe8687f1fd0d94fe7f74ef5495ef70e4f122/labs/editorial-103/reader/retest110)

- 이상 탐지 05는 모델 스냅숏 되돌리기에서 job을 닫는 조건을 API 경로로 좁혀 공식 문서를 연결하고, 영어의 `exclude_frequent` 표현을 rare 함수 문서에 맞췄다. 요점은 한영이 같지만 31b 진단의 한국어 답이 U라 C26·V09는 미결로 둔다.
- 검색 01은 기능표의 근거를 보강하고 대시보드 검색창과 SLO 필터의 범위를 문서에 맞게 좁혔다. Security 규칙 문서 3개, Watcher의 Serverless 미지원, ES|QL 시간대 설정의 9.6 조건을 반영했다. 원 기록이 없는 모의 응답 시험은 비교 함수의 코드 동작으로 바꿨다. 요점 대조와 31b 진단이 한영 N으로 맞아 C26을 확인했다.
- 기록 커밋이 `git diff --check`에 걸린 채 원고 두 커밋만 먼저 푸시됐다. 그 커밋의 GitHub 검사는 원고와 기록표가 어긋나 실패했고, 기록 커밋을 이어 푸시한 최신 SHA의 검사는 통과했다.
- [54개 기준](https://github.com/Munsik/engineering-notes/blob/48f2fe8687f1fd0d94fe7f74ef5495ef70e4f122/planning/reviews/evidence-103/matrix.tsv)은 근거 4,202건·적용 밖 1,154건·미결 215→206건이다. `--require-complete`는 종료 코드 1이다. [추가 검토](https://github.com/Munsik/engineering-notes/blob/48f2fe8687f1fd0d94fe7f74ef5495ef70e4f122/planning/reviews/evidence-103/project-v1.tsv)는 V04를 두 글에서, V09를 검색 01에서 확인해 확인 308건·미확인 176건이다. [직전 본문](https://github.com/Munsik/engineering-notes/blob/48f2fe8687f1fd0d94fe7f74ef5495ef70e4f122/planning/reviews/evidence-103/pr100-history-8006377.md)

2026-12-25 한국 시각 21:16:53 시작. 한국어 [08a97d6](https://github.com/Munsik/engineering-notes/commit/08a97d6ca454ca0e77fc08e1d2f089a22286f73c), 영어 [10f199a](https://github.com/Munsik/engineering-notes/commit/10f199ad16023aba712f3bc649d216a5db5af1eb), 기록 [48f2fe8](https://github.com/Munsik/engineering-notes/commit/48f2fe8687f1fd0d94fe7f74ef5495ef70e4f122). 빌드와 링크·SEO·한영 번역, 기존 검사 묶음, 320·1280px 일반 진입과 요점 직행 각 8건을 확인했다. 원고 푸시와 기록 푸시 두 번으로 나뉘었고 강제 푸시는 없다. 최종 원격은 최신 커밋과 일치한다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51786271095)의 build는 21:38:02~21:42:48에 통과했다. Ready 전환·병합·배포는 하지 않았다.
