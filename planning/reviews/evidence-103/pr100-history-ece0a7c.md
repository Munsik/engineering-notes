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

## 최신 검토 · [ece0a7c](https://github.com/Munsik/engineering-notes/commit/ece0a7cc1a76e81de40516e9be6664e8bb4deaa8) · Draft 유지

수집 01과 검색 01을 한영으로 개정했다. [편별 근거·반론](https://github.com/Munsik/engineering-notes/blob/ece0a7cc1a76e81de40516e9be6664e8bb4deaa8/planning/reviews/evidence-103/batch95-review.md) · [출처별 대조](https://github.com/Munsik/engineering-notes/blob/ece0a7cc1a76e81de40516e9be6664e8bb4deaa8/planning/reviews/evidence-103/batch95-sources.tsv) · [두 회차의 코드와 원본](https://github.com/Munsik/engineering-notes/tree/2b9ce1a90bc9a3abf7245aca332b30ca12f1b7fa/labs/editorial-103/drop-and-null).

- 수집 담당자는 원본을 삭제하기 전에 항목별 처리 결과와 보관 대상을 대조한다. 새 9.6.0 Basic 노드 두 곳에서 Bulk 응답이 `errors: false`여도 점검 신호는 200 `noop`으로 저장되지 않았다. 보관 의무를 가정한 시험에서 누락분만 다시 보내자 두 건 모두 저장됐다.
- 검색 언어를 바꾸기 전에 상태가 미확인인 티켓을 조사할지 정한다. 네 건 중 종료한 한 건만 제외하면 세 건이 남아야 한다. 두 번 모두 ES|QL 부등식은 한 건만 반환했고, 명시적 null과 필드 누락을 포함하자 원본 목록과 일치했다.
- 보안 36편 포함 103편의 [54개 기준](https://github.com/Munsik/engineering-notes/blob/ece0a7cc1a76e81de40516e9be6664e8bb4deaa8/planning/reviews/evidence-103/matrix.tsv)에서 두 편의 기능 상태(C06)를 확인했다. **미결 274→272건, 41편**이다. 근거 4,136건, 적용 밖 1,154건이다. 검토표 정합성은 통과했고 `--require-complete`는 미결로 종료 코드 1이다.
- [v1.0](https://github.com/Munsik/engineering-notes/blob/ece0a7cc1a76e81de40516e9be6664e8bb4deaa8/planning/reviews/evidence-103/project-v1.tsv)은 수집 01의 V11을 추가 확인했다. 기록 44편 중 확인 288건·미확인 196건, 미기록 59편이다. [모델 대리 독해](https://github.com/Munsik/engineering-notes/tree/ece0a7cc1a76e81de40516e9be6664e8bb4deaa8/labs/editorial-103/reader/retest95)에서 단답과 설명형이 갈렸다. 실제 독자 검증과 두 편의 C26·V09는 보류한다.
- [인계 14편과 편별 커밋](https://github.com/Munsik/engineering-notes/blob/ece0a7cc1a76e81de40516e9be6664e8bb4deaa8/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 인계 미결 87건은 전체에 포함된다. 이번 두 편은 인계 밖이다. [직전 PR 본문](https://github.com/Munsik/engineering-notes/blob/ece0a7cc1a76e81de40516e9be6664e8bb4deaa8/planning/reviews/evidence-103/pr100-history-5a781c4.md)

2026-12-25 한국 시각 06:32:42 시작. 두 편 검토는 06:34~06:37에 겹쳤다. 한국어 [99b1159](https://github.com/Munsik/engineering-notes/commit/99b11599ccb82b23cb2199f5b5e3261e00e6dd23) · 영어 [e7f4acc](https://github.com/Munsik/engineering-notes/commit/e7f4accf2f9c92c5872f308118ec10036919b3ec). 06:38:55~06:41:28 빌드와 링크 251쪽, SEO 250쪽, 번역, 320·1280px 일반 진입과 요점 직행 각 8건, 언어 전환·표·도식·이미지, 한영 각 25편 원본 대조와 controlled 검증을 통과했다. 06:42:01 추가 검사를 마쳤고 103편의 양 언어 해시와 번역 기준 원문을 확인했다. 06:42:29 한 번 정상 푸시한 뒤 원격과 일치를 확인했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51672096521)는 06:42:35 생성됐다. build는 06:42:42~06:46:35(3분 53초)에 실행돼 원본 대조·검토 근거·탐지 실습과 화면 검사까지 통과했다. 06:46:50 최신 SHA의 성공을 재확인했다. 미결이 남아 최종 승인·Ready 전환·병합·배포는 하지 않았다.
