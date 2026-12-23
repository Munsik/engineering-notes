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

## 최신 검토 · [9bfe51e](https://github.com/Munsik/engineering-notes/commit/9bfe51ece55da5291e7bab17fcb08c0fbd3bb08f) · Draft 유지

보안 36편을 포함한 103편 중 41편에 [공통 미결 316건](https://github.com/Munsik/engineering-notes/blob/9bfe51ece55da5291e7bab17fcb08c0fbd3bb08f/planning/reviews/evidence-103/matrix.tsv)이 남았다. 검색 07의 C14를 확인해 317건에서 1건 줄었다. 확인 4,092건, 비해당 1,154건이다. [추가 검토](https://github.com/Munsik/engineering-notes/blob/9bfe51ece55da5291e7bab17fcb08c0fbd3bb08f/planning/reviews/evidence-103/project-v1.tsv)는 등록 44편에서 확인 233→234건, 미확인 251→250건이다. 미등록 59편도 승인 대상이다. `--require-complete`는 미결로 종료 코드 1을 반환했다.

- **검색 07** · 문서 ID가 맞아도 기한을 뒷받침하지 않는 절을 인용할 수 있다. 합성 예시에서 두 번 모두 문서 검사만 통과했다. Hosted 9.5.5 기록에는 최종 입력과 답변 32쌍의 전문이 없어 당시의 인용 정확도나 전달 누락을 단정하지 않았다.
- **이상 탐지 09** · L2에 대한 승인으로 L1을 요청한 모의 사례에서 두 번 모두 예제 조건은 통과했지만 업무 기준은 거부였다. 대상과 권한을 확인하고 접수 여부가 불명확하면 재시도를 보류한다. 단계 실패와 전체 기한 만료를 나누고 Case 메모와 Slack 전송 경로를 바로잡았다. 이번에 Hosted나 실제 설비에서 새로 실행한 결과는 없다.
- **화면과 독해** · [도식 뒤 제목 위치](https://github.com/Munsik/engineering-notes/commit/239b498efcaf3361fbb749ca7eac449dc2da5588)를 고쳤다. 한영 PC·모바일 일반 진입 8/8, 핵심 판단 직행 8/8, [두 절 직행 2회](https://github.com/Munsik/engineering-notes/tree/9bfe51ece55da5291e7bab17fcb08c0fbd3bb08f/labs/editorial-103/section-links) 12/16→16/16으로 검색 V11을 확인했다. 모델이 최종 입력 확인 순서와 승인 주체를 일관되게 답하지 못해 두 편 모두 C26·V09를 보류했다. 실제 독자 검증은 미확인이다.
- [한국어](https://github.com/Munsik/engineering-notes/commit/d8f94bce5ac27580ef19081c47d5b10d9c5d28d6) · [영어](https://github.com/Munsik/engineering-notes/commit/dafa55b3ea3dcbf30a3996c089aa9036aa6854f1) · [편별 근거와 반론](https://github.com/Munsik/engineering-notes/blob/9bfe51ece55da5291e7bab17fcb08c0fbd3bb08f/planning/reviews/evidence-103/batch68-review.md) · [출처 대조표](https://github.com/Munsik/engineering-notes/blob/9bfe51ece55da5291e7bab17fcb08c0fbd3bb08f/planning/reviews/evidence-103/batch68-sources.tsv) · [직전 본문](https://github.com/Munsik/engineering-notes/blob/9bfe51ece55da5291e7bab17fcb08c0fbd3bb08f/planning/reviews/evidence-103/pr100-history-750baf6.md) · [오프라인 작업 대조](https://github.com/Munsik/engineering-notes/blob/9bfe51ece55da5291e7bab17fcb08c0fbd3bb08f/planning/reviews/evidence-103/batch65-review.md)
- [인계 14편](https://github.com/Munsik/engineering-notes/blob/9bfe51ece55da5291e7bab17fcb08c0fbd3bb08f/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 해당 101건은 공통 미결에 포함한다.

2026-12-24 한국 시각 03:27:23 시작, 두 편의 독립 편집이 겹친 시간은 03:29:29~03:30:51이다. 로컬 빌드, 링크 251쪽, SEO 250쪽, 번역과 원본·검토표 정합성 검사를 통과했다. 03:39:34 정상 푸시 후 변경 파일 33개와 한영 원고 해시 206개, 추가 검토표 해시 88개를 원격과 대조했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51409243215)는 03:39:41~03:44:58에 성공했다. build는 03:39:52~03:44:57에 실행됐다. 03:45:15에 원격 검사 확인을 마쳤다. 최종 승인·Ready 전환·병합·배포는 하지 않았다.
