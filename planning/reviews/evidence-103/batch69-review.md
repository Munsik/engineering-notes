# 수집 04와 이상 탐지 01 · 집계 대상 재심

2026-12-24 한국 시각 04:35:25 시작. 기준 [9bfe51e](https://github.com/Munsik/engineering-notes/commit/9bfe51ece55da5291e7bab17fcb08c0fbd3bb08f), main 8261b4a. 두 편의 독립 편집이 겹친 구간은 04:37:46~04:38:48이다. [한국어](https://github.com/Munsik/engineering-notes/commit/71ef97005a849c5808bbe9b311be8239b10852fa)를 먼저 확정하고 [영어](https://github.com/Munsik/engineering-notes/commit/a5d6a8e241c059db2ff83079f556c0f9e79a0399)의 번역 기준을 갱신했다. [직전 PR 본문](pr100-history-9bfe51e.md)과 [인계 판정](handoff-7f1a678.md)을 대조했다. 지정 리뷰의 ID·제목·기준과 28개 파일의 원문, 순차 교체와 결과 해시가 일치했다. 인계 반영 14편, 부분 반영·보류·대기 각 0편이다. 두 편은 인계에 포함되며 기존 제안을 다시 적용하지 않았다. 인계 미결 101건은 전체에 포함한다.

[실험 코드와 원본](../../../labs/editorial-103/udp-and-counts/) · [12월 24일 출처와 해시](batch69-sources.tsv). 아래는 편집 전에 잡은 질문과 시험 후 재심을 정리한 기록이다. 이전 실험의 계획으로 소급하지 않는다.

## 수집 04

수집 당직자가 03의 중단 시험을 보고 수신 버퍼를 바꾸려 한다. 수신 프로세스와 같은 네트워크 네임스페이스인가? 어떤 주소 계열의 패킷인가? 포트에 소켓이 하나뿐인가? 05에 넘길 송신 성공 순번과 같은 시간대에 수신 소켓 증가량을 확인한다.

- 책임자는 IPv4 오류가 늘지 않았으니 버퍼 문제를 배제하자고 한다. [IPv4 커널 표](https://codebrowser.dev/linux/linux/net/ipv4/proc.c.html#165)와 [IPv6 커널 표](https://codebrowser.dev/linux/linux/net/ipv6/proc.c.html#106)의 이름이 다르다. 기존 명령은 IPv6 증가량을 따로 확인하지 않았다. 두 언어의 계측 표, 명령과 측정 절차를 고치고 읽지 못한 카운터는 미확인으로 둔다. Filebeat UDP 입력 Metrics(358)의 system_packet_drops는 두 계열을 합친 Linux gauge다.
- Linux 6.18.64와 Python 3.12.16에서 IPv6 루프백 소켓을 새로 열어 256바이트씩 64건을 보낸 뒤 읽었다. 버퍼 요청 4 KiB, 조회값 8 KiB다. 두 번 모두 0~5번만 수신했다. IPv6 누계는 0→58, 58→116이었다. IPv4와 IPv6, 해당 소켓의 증가량은 두 번 모두 0·58·58로 회차 간 차이는 0건이다. 다른 소켓의 오류가 섞이면 합계만으로 귀속할 수 없다는 실무자 반론을 반영했다. 실제 Agent·릴레이·저장 경로 시험은 아니다.
- [기존 원본 검산](../../../labs/editorial-103/udp-and-cutover/verify.py)에서 64,000건 중 첫 누락 25,480건과 다음 누락 13,937건의 차이는 18.04%p다. 새 시험으로 과거 손실 위치를 추정하지 않는다.

## 이상 탐지 01

첫 작업을 설계하는 운영자가 오류와 지연을 함께 분석하려 한다. 분석 간격이 같은가? 각 집계값이 몇 건을 대표하는가? 같은 입력을 쓸 수 있을 때만 묶고 02에서 분석 간격을 정한다.

- 책임자는 15분 구간이 같으면 작업 하나로 충분하다고 한다. [생성 API](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-ml-put-job)의 analysis_config.summary_count_field_name은 집계값이 대표하는 원본 관측 수의 필드명이다. 모든 detector가 공유하며 metric 함수와 함께 쓸 수 없다. [집계 입력의 aggregate_metric_double 예](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation)에서도 value_count를 구한다. 단순한 집계 사용 여부로 설명한 표를 고쳤다.
- 같은 구간의 두 합성 요청에서 두 번째 지연 시간만 누락시키면 평균은 150→100 ms, 분모는 2→1이지만 오류율은 1/2이다. 두 독립 계산의 차이는 0이다. 원본을 함께 읽을 수 있다면 이 사유로 나누지 않아도 된다는 시니어 반론을 양쪽에 반영했다. ML 점수나 성능은 시험하지 않았다.
- [기존 예측 재집계](../../../labs/editorial-103/forecast-and-limits/archive.py)에서 두 회차 모두 advanced 672건, low 168건, population HTTP 400이었다. 672건의 detector별 내역은 복원하지 않았다. 9.6.0 릴리스 노트와 자체 관리형·Hosted의 Machine learning anomaly detection 행에서 적용 범위를 확인했다. Platinum과 Enterprise 표기를 유지한다.

## 독해와 추가 기준

두 편의 V02·06·08·10은 개정 질문과 반례, 한영 문구를 다시 읽어 기존 범위를 유지한다. 이전 독해 입력과 응답 해시를 대조했다. 수집 양쪽은 송신 기록을, 이상 탐지 양쪽은 해당 고객의 과거를 먼저 요구했다. 입력이 그대로인 요점의 모델 대리 시험만 재사용한다. 새 본문을 실제 독자가 읽었다는 증거는 없다. V04·05·07·09는 각 원고 전체의 원전·실험·권리·요점 검증이 남았다. C06·21·42·43·44는 배포별 기능 상태와 문장별 인용 전체를 확인할 때까지 유지한다.

한영 Chrome 320px와 1280px에서 일반 진입 8건과 요점 직행 8건을 확인했다. 도입·결과 링크, 언어 전환, 수집의 표 7개와 이미지·도식 각 1개, 이상 탐지의 표 8개와 이미지 3개를 확인했고 페이지 가로 넘침은 0px였다. 두 본문에 별도 조작형 실습은 없다. 다른 브라우저와 연결된 글의 실습까지 확대하지 않는다. V11 두 건을 확인해 등록 44편의 미확인은 250→248건, 미등록은 59편이다. 공통 미결 316건은 41편에 남았다. 빌드·링크·SEO·번역은 통과했으며 최종 승인은 보류한다.
