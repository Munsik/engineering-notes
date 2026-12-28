# 직전 PR 검토 기록

## 최신 검토 · [aad7f1e](https://github.com/Munsik/engineering-notes/commit/aad7f1e22c61b4aa2776673deb82c246c7bb8a29) · Draft 유지

2026년 12월 23일 · [공통 표](https://github.com/Munsik/engineering-notes/blob/aad7f1e22c61b4aa2776673deb82c246c7bb8a29/planning/reviews/evidence-103/matrix.tsv) · [추가 표](https://github.com/Munsik/engineering-notes/blob/aad7f1e22c61b4aa2776673deb82c246c7bb8a29/planning/reviews/evidence-103/project-v1.tsv) · [편별 판정](https://github.com/Munsik/engineering-notes/blob/aad7f1e22c61b4aa2776673deb82c246c7bb8a29/planning/reviews/evidence-103/decisions.tsv) · [직전 이력](https://github.com/Munsik/engineering-notes/blob/aad7f1e22c61b4aa2776673deb82c246c7bb8a29/planning/reviews/evidence-103/pr100-history-ee48c1d.md)

**공통 54개 기준은 103편 중 41편에 미결 337건이 남았다.** 수집 04와 이상 탐지 01의 기획상 확인 목록(C08)을 대조해 339→337건이 됐다. 확인 4,071건, 비해당 1,154건이다. 두 편 모두 C06·21·42·43·44를 남겼다. 추가 지침은 두 편의 V08을 확인해 등록 41편에서 확인 191→193건, 미확인 260→258건이다. 39편은 일부 확인, 2편은 전부 미확인이다. 보안 36편 포함 62편은 추가 표 미기록이다. 최종 승인 0편이며 `check_matrix.py --require-complete`는 미결로 종료 코드 1을 반환했다.

- [수집 04](https://github.com/Munsik/engineering-notes/blob/aad7f1e22c61b4aa2776673deb82c246c7bb8a29/planning/reviews/evidence-103/batch-packet-review.md)에서 수신 순번이 모두 남아도 끝이 잘리는 경우를 확인했다. Linux 루프백에서 10,241바이트 메시지를 10,240바이트 한도로 읽으면 마지막 한 바이트가 빠졌다. 소켓 대기열을 바꾸기 전에 원문과 메시지별 한도를 대조한다. 실제 Agent 저장과 VIP 전환은 미확인이다.
- [이상 탐지 01](https://github.com/Munsik/engineering-notes/blob/aad7f1e22c61b4aa2776673deb82c246c7bb8a29/planning/reviews/evidence-103/batch-forecast-review.md)에서 3주 뒤 실측값을 비교할 때 필요한 보관 조건을 확인했다. Elasticsearch 9.6.0 Trial에서 같은 336건을 학습한 두 작업 모두 시간별 예측값이 24개였다. 만료 예정일은 기본 14일 뒤, `expires_in=30d`에서 30일 뒤였다. 실제 삭제 시각과 예측 정확도는 미확인이다.
- [한국어·번역 기준](https://github.com/Munsik/engineering-notes/commit/c6a2f870f670717728cf9b3b50e84f3d3493769c) · [영어](https://github.com/Munsik/engineering-notes/commit/a8e8634d4a0dd947fa2aae780886f0ece3167876) · [새 비교와 원본](https://github.com/Munsik/engineering-notes/blob/aad7f1e22c61b4aa2776673deb82c246c7bb8a29/labs/editorial-103/payload-and-expiry/README.ko.md). 두 시험을 각각 두 번 반복해 경계값과 판정이 일치했다. 종전 UDP 누락률과 24·25시간 예측은 기존 원본을 재검산했다.
- [본문 발췌 모델 시험](https://github.com/Munsik/engineering-notes/blob/aad7f1e22c61b4aa2776673deb82c246c7bb8a29/planning/reviews/evidence-103/section-questions.tsv)은 두 글 한영 12개 답과 근거가 기대와 일치했다. 이전 질문의 오답과 구분했다. 실제 독자 및 실사이트는 미확인이다.
- [인계 14편과 편별 커밋](https://github.com/Munsik/engineering-notes/blob/aad7f1e22c61b4aa2776673deb82c246c7bb8a29/planning/reviews/evidence-103/handoff-7f1a678.md)은 [012bf2b](https://github.com/Munsik/engineering-notes/commit/012bf2b1761afc34d4d40409b60f9861138fd448)까지 반영 14편, 부분 반영·보류·대기 각 0편이다. 기준 28개와 순차 교체 해시를 재확인했다. 해당 14편의 미결 109→107건은 공통 표에 포함한다.

한국 시각 02:36:14 공유 트리 확인, 02:36:56 예약, 두 초안의 병렬 작업 02:37:32~02:37:52. [실험과 독해 시각](https://github.com/Munsik/engineering-notes/blob/aad7f1e22c61b4aa2776673deb82c246c7bb8a29/planning/reviews/evidence-103/README.md)을 별도로 기록했다. 02:43:01~02:46:18 최종 원고 빌드, 링크 251쪽, SEO 250쪽, 번역, 한영 320·1280px 일반 진입·요점 직행·언어 전환·표·그림과 390px 요점을 확인했다. 두 글에는 별도 조작형 실습이 없다. 공통 표 206개와 추가 표 82개 원고 해시가 일치했다.

02:47:18 정상 푸시 확인, 02:47:51 원격 한영 원고 4개와 두 표·편별 근거·인계 대조, 02:47:52 변경 33개 파일의 원격 Git 객체 대조를 마쳤다. [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/51127378290)는 02:47:25~02:52:14에 성공했다. 빌드는 02:47:33~02:52:13으로 4분 40초였다. 02:52:40 최신 SHA의 검사 결과를 재확인했다. 병합·배포하지 않았다.
