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

## 최신 검토 · [e2c89ed](https://github.com/Munsik/engineering-notes/commit/e2c89ed66e631149f5878e0abb0ee487c9487f3d) · Draft 유지

2026년 12월 23일 · [공통 표](https://github.com/Munsik/engineering-notes/blob/e2c89ed66e631149f5878e0abb0ee487c9487f3d/planning/reviews/evidence-103/matrix.tsv) · [추가 표](https://github.com/Munsik/engineering-notes/blob/e2c89ed66e631149f5878e0abb0ee487c9487f3d/planning/reviews/evidence-103/project-v1.tsv) · [판정 근거](https://github.com/Munsik/engineering-notes/blob/e2c89ed66e631149f5878e0abb0ee487c9487f3d/planning/reviews/evidence-103/decisions.tsv) · [직전 이력](https://github.com/Munsik/engineering-notes/blob/e2c89ed66e631149f5878e0abb0ee487c9487f3d/planning/reviews/evidence-103/pr100-history-42f0ebc.md)

**103편 중 41편에 공통 미결 323건이 남았다.** 두 편에서 컬렉션의 사실 확인 목록을 대조해 C08을 확인했다. 미결 325→323건, 확인 4,085건, 비해당 1,154건이다. 추가 기준은 두 편의 V08을 확인했다. 등록 41편에서 확인 205→207건, 미확인 246→244건이다. 일부 확인 39편, 전부 미확인 2편, 보안 36편 포함 미등록 62편이다. 최종 승인 0편이다. `check_matrix.py --require-complete`는 미결로 종료 코드 1을 반환했다.

- [데이터 설계 05](https://github.com/Munsik/engineering-notes/blob/e2c89ed66e631149f5878e0abb0ee487c9487f3d/planning/reviews/evidence-103/batch-retcheck-review.md)에서 일반 인덱스의 샤드는 같은 노드에 있었다. 선호 티어 순서를 바꾸자 전체 검색에서 계속 보이던 장부가 hot 필터 결과에서만 빠졌다. 필수 장부가 모두 포함되는지, 실제 룰이 첫 실행부터 기한을 지키는지 확인하고 이전을 결정하도록 고쳤다.
- [검색 05](https://github.com/Munsik/engineering-notes/blob/e2c89ed66e631149f5878e0abb0ee487c9487f3d/planning/reviews/evidence-103/batch-restore-review.md)에서 공통 단어 case 때문에 기본 검색은 동의어 추가 전과 적용 중, 삭제 후 모두 두 상품을 찾았다. AND로 비교하면 규칙을 적용할 때만 필수 상품 한 건이 나왔다. 검증과 배포 예제의 검색 조건을 맞추고 이전 규칙 복구 후 필수·제외 ID를 모두 대조하도록 했다.
- [한국어·번역 기준](https://github.com/Munsik/engineering-notes/commit/9fd32cd3305624227ec931270bdce6d692e1eb07) · [영어](https://github.com/Munsik/engineering-notes/commit/28c6a6fc8401422384e1a30b198eb7e7921a9a1d) · [실험과 원본](https://github.com/Munsik/engineering-notes/blob/e2c89ed66e631149f5878e0abb0ee487c9487f3d/labs/editorial-103/tier-and-synonym/README.ko.md). 자체 관리형 Elasticsearch 9.6.0 Trial의 격리 노드 두 곳에서 각각 같은 요청 28개를 순차 실행했다. 검색 ID 집합은 두 회차 모두 일치했다. 스냅샷·탐지 룰·Nori의 과거 기록과 구분했다.
- [모델 문단 시험](https://github.com/Munsik/engineering-notes/blob/e2c89ed66e631149f5878e0abb0ee487c9487f3d/planning/reviews/evidence-103/section-questions.tsv)은 9/12였다. 실제 기한을 알 수 있느냐고 묻는 두 문항은 N도 타당해 원채점과 사유를 함께 남겼다. 변경한 핵심 판단의 전이 시험에서는 두 편 모두 한국어 단답이 설명형과 달랐다. C26은 두 편 모두 미결이고 실제 독자는 미확인이다.
- [인계 14편과 편별 커밋](https://github.com/Munsik/engineering-notes/blob/e2c89ed66e631149f5878e0abb0ee487c9487f3d/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 기준 원본 28개와 순차 교체 해시를 대조했다. 인계 원고의 미결 100건도 전체에 포함한다.

한국 시각 09:33:21 시작, 09:35:52 예약, 계획 기록부터 한영 초안 검증까지 09:36:56~09:38:12가 겹쳤다. [실험·독해 기록](https://github.com/Munsik/engineering-notes/blob/e2c89ed66e631149f5878e0abb0ee487c9487f3d/planning/reviews/evidence-103/README.md). 09:42:28~09:46:52 합본 빌드, 링크 251쪽, SEO 250쪽, 번역과 한영 320·1280px 일반 진입·핵심 판단 직행·언어 전환·표·도식·이미지, 390px 판단 문단을 확인했다. 이번 비교는 본문과 코드로 제공한다. 공통 표 해시 206개와 추가 표 82개가 일치했다.

09:48:23 정상 푸시 확인, 09:49:06 원격 한영 원고와 검토표·근거 및 변경 파일 32개의 Git 객체 대조를 마쳤다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51211964620)는 09:48:28~09:52:40에 성공했다. 빌드는 09:48:35~09:52:39로 4분 4초였다. 09:52:59 최신 SHA의 검사 결과를 재확인하고 검증을 마쳤다. 병합·배포하지 않았다.
