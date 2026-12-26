# 직전 PR 검토 기록

## 최신 검토 · [c59c137](https://github.com/Munsik/engineering-notes/commit/c59c1371c961cd240773eecba18a76244d79d06f) · Draft 유지

2026년 12월 22일 · [공통 54개 기준](https://github.com/Munsik/engineering-notes/blob/c59c1371c961cd240773eecba18a76244d79d06f/planning/reviews/evidence-103/matrix.tsv) · [추가 기준](https://github.com/Munsik/engineering-notes/blob/c59c1371c961cd240773eecba18a76244d79d06f/planning/reviews/evidence-103/project-v1.tsv) · [판정 사유](https://github.com/Munsik/engineering-notes/blob/c59c1371c961cd240773eecba18a76244d79d06f/planning/reviews/evidence-103/decisions.tsv) · [직전 기록](https://github.com/Munsik/engineering-notes/blob/c59c1371c961cd240773eecba18a76244d79d06f/planning/reviews/evidence-103/pr100-history-e45fc9e.md)

**103편 중 41편의 공통 미결 342건을 유지한다.** 확인 4,066건, 비해당 1,154건이다. 추가 기준 V08 두 건을 확인해 등록 41편에서 확인 184→186건, 미확인 267→265건이다. 39편은 일부 확인, 2편은 전부 미확인이다. 보안 36편 포함 62편은 추가 표 미기록이다. 최종 승인 0편이며 `check_matrix.py --require-complete`는 미결로 종료 코드 1을 반환했다.

- [데이터 설계 03](https://github.com/Munsik/engineering-notes/blob/c59c1371c961cd240773eecba18a76244d79d06f/planning/reviews/evidence-103/batch-footprint-review.md)에서 배열 순서를 보존해도 점이 들어간 키가 중첩 구조로 바뀌면 기존 조회가 실패하는 사례를 추가했다. 앱 출력이 일치할 때까지 전환을 보류하고 예산은 현재 압축 방식을 기준으로 산정한다.
- [수집 06](https://github.com/Munsik/engineering-notes/blob/c59c1371c961cd240773eecba18a76244d79d06f/planning/reviews/evidence-103/batch-flow-review.md)에서 수신·저장이 똑같이 4건에서 2건으로 줄어도 송신 ID에 따라 미확인이 0건 또는 2건임을 확인했다. 증설 전에 송신량을 대조한다.
- [한국어와 번역 기준](https://github.com/Munsik/engineering-notes/commit/0a45057f33556af1f1152f4cc6c9141194e8f1a6) · [영어](https://github.com/Munsik/engineering-notes/commit/6973b47ed8ef9858d9cfabf9d907c0c193a6541b). [Elasticsearch 9.6.0 Trial 격리 비교](https://github.com/Munsik/engineering-notes/blob/c59c1371c961cd240773eecba18a76244d79d06f/labs/editorial-103/keys-and-senders/README.ko.md) 두 회차 결과가 같았다. 합성 자료로 확인한 범위에 한정한다. 운영 앱과 UDP 전송은 이번에 측정하지 않았다.
- [추가 발췌 문항](https://github.com/Munsik/engineering-notes/blob/c59c1371c961cd240773eecba18a76244d79d06f/planning/reviews/evidence-103/section-questions.tsv) 12개는 모델 답이 모두 기대 기호와 같았다. 기존 두 영어 단답은 [출력 형식 대조](https://github.com/Munsik/engineering-notes/blob/c59c1371c961cd240773eecba18a76244d79d06f/labs/editorial-103/reader/transfer/format39.md) 두 회차 모두 선택지를 강제하면 N, 제약을 없애면 Y였다. 두 C26을 유지한다. 실제 독자 검증은 미확인이다.
- [인계 14편과 편별 커밋](https://github.com/Munsik/engineering-notes/blob/c59c1371c961cd240773eecba18a76244d79d06f/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 기준본 28개와 교체 구간·해시를 대조했다. 14편의 공통 미결 111건은 전체에 포함했다.

한국 시각 23:36:33 공유 트리 확인, 23:37:38 예약, 두 초안 작업이 겹친 시간은 23:38:31.21~23:39:46.11이다. 격리 비교 23:39:38~23:40:40, 모델 시험 23:42:17~23:43:53, 빌드·화면 23:43:53~23:47:08, 출력 형식 대조 23:47:08~23:47:13. 링크 251쪽, SEO 250쪽, 번역 125건과 과거 원본을 검산했다. 한영 320·1280px 일반 진입과 요점 직행, 언어 전환, 표·도식과 390px 요점을 확인했다. 공통 표 206개와 추가 표 82개 원고 해시가 일치했다.

23:49:55 정상 푸시 후 23:50:22 원격 원고 4개와 두 표·편별 근거·인계 기록을 대조했다. 23:50:23 변경 파일 37개의 Git 객체가 모두 일치했다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51087247812)는 23:50:01~23:54:01에 성공했다. 빌드 작업은 23:50:21~23:54:00으로 3분 39초였다. 23:54:20 최신 SHA의 검사 재확인을 마쳤다. 병합 및 배포는 하지 않았다.
