# 분석 구간의 공식 설명과 샤드 실험의 기록 범위

2026년 12월 25일 한국 시각 20:26:55 착수. 기준 fb4d743f42290dba00b881de37f5b7c481f545d8, PR base 8261b4abce6278db30227b168e53723195e7247f, main bc6c19e99787c8f165ff378e2734b13836afa63e. 서브에이전트 두 명이 한 쌍씩 출처·기본값·문장·수치 대조와 초안 수정을 맡았고 조정자가 수정과 근거를 다시 확인했다. 실험·모델·커밋은 조정자만 실행했다. 한국어 8dd0bd18bcd196b6e3bb016b51fb173651e424e0, 영어 ce7dbe97ab6c668d9a4524f6eddb5ad4ce3a9c9d. [주장별 출처](batch108-sources.tsv) · [기본값·제약 대조](batch108-defaults.tsv) · [문장 전수 대조](batch108-sentences.tsv) · [데이터 04 수치 재집계](batch108-records.tsv) · [독해 재시험](../../../labs/editorial-103/reader/retest108)

## 이상 탐지 02 · bucket span과 데이터

- 외부 링크 30개가 한영에서 같고 모두 HTTP 200이다. 링크 39곳의 근거 문구를 찾았다. 저장소 링크 7개는 모두 고정 커밋이고 객체가 있다.
- 공식 문서와 어긋난 네 곳을 고쳤다. "1시간 미만은 권장 출발점"은 rare 함수 문서대로 드문 이벤트에 짧은 구간을 권장하고 알맞은 구간은 데이터에 따라 다르다고 좁혔다. rare 학습량 "최소 20개"는 FAQ의 "typically around 20"에 맞췄다. `query_delay` 기본값을 임의로 정하는 이유는 API 문서의 "improves the query performance when there are multiple jobs running on the same node"로 바꿨다. 집계 요약 위치 "데이터 노드"는 집계 문서대로 클러스터 분산 계산으로 고쳤다.
- 지연 데이터 검사가 확정된 분석에 빠진 문서를 반영하지 않는다는 문장(한 121행)은 지연 데이터 문서의 "it is therefore never analyzed by your anomaly detection job"으로 조정자가 확인했다.
- **C43 확인.** 기본값·제약 27건을 현재 문서와 대조했다. 이상 탐지는 Stack GA, 구독은 자체 관리형과 ECH 모두 Platinum·Enterprise다. 불일치 세 건은 위에서 고쳤다.
- **C21·42·44 확인.** 사실 문장 46행을 대조했고 저장 원본 다섯 개(`ech-ml.json`, pairs-and-values, ownership-and-expansion, receipt-windows, sample-boundaries)에서 다시 계산한 표 값과 90·93 판정이 일치했다.
- **C26.** 영어 요점의 "Reject the change"를 한국어 "변경을 보류합니다"에 맞춰 "Hold off on the change"로 고쳤다. 결정(급증을 놓치면 데이터 피드가 느린 요청의 응답 시간을 읽었는지부터 확인), 사례(합성 15분 급증의 93점), 첫 기록(원본 건수와 확정 구간 `event_count`, 요청 ID와 응답 시간), 뒤집는 조건(조회 뒤 검색 가능해진 문서, 평균에 묻힌 짧은 급증)이 한영에서 같다. 설명형과 31b 단답 진단은 개정 전후 두 회차 모두 한영 기대 Y다. gemma4:latest 단답만 한국어 N, 영어 제한 단답 U다. 105회차 방법에 따라 확인으로 둔다. 실제 독자 시험은 아니다.
- V07 · 입력은 합성 데이터와 저자 실험이고 그림이 없다. 기본 제공 작업은 이름과 설정값만 출처와 함께 인용한다.
- V09 · 한영 추가 응답이 요청 ID·응답 시간 기록과 데이터 피드 지연값을 첫 확인으로 꼽았다. 이전 보류 사유였던 영어 단답 U는 31b 진단으로 소형 모델 문제로 판단한다. 모델 대리 독해이며 실제 독자는 미확인이다.
- V04는 2023~2026 자료가 프리프린트뿐이라 보류한다. V05는 실험 계획과 결과가 같은 커밋이고 ECH ML 실험에는 계획이 없어 보류한다. repeat-96 README의 비교 기준(75·90)과 본문의 사후 기준(90·93)의 차이는 본문이 사후 기준임을 밝혀 그대로 둔다.

## 데이터 04 · 샤드와 bulk

- **C13.** 9.5.5 수치를 저장 CSV·JSONL에서 두 번 다시 계산해 76건이 일치했다. loggen으로 입력을 다시 만들어 마지막 요청 KiB 31개를 재현했다. bulk, ech, distribution, bulk-and-deletes, routing-and-restore 검사가 두 번 통과했다. 조정자가 visibility, routing-and-restore 권한 비교, routing-and-identity 재집계를 오프라인으로 두 번 돌려 같은 출력을 얻었다. 9.5.5 실험의 내장 `logs` ILM 정책 응답은 저장소에 없다. 본문은 이를 구체적으로 밝히고 그 정책의 rollover 값을 적지 않는다. 9.5.5 버전·하드웨어·재시작은 README 기록에만 있다.
- 샤드를 맡은 노드가 "회차마다 달랐다"는 문장은 crossover.json에 맞게 세 가지 배치가 두 번씩 쓰였다고 고쳤다. hot spotting 원인을 문서의 "hardware, shard distributions, and/or task load"에 맞췄다. 9.6.0 routing 실험 문장에 고정 링크를 더했다.
- main 브랜치의 실습 링크 6곳(고유 5개)은 main의 README가 옛 회차 선택(1·3회차)을 적고 있어 현재 본문(1·2회차)과 어긋났다. 결과·코드 파일은 main과 같아 [고정 커밋](sources.tsv) 1783~1787로 바꿨다. 문서 확인일을 12월 25일로 고쳤다.
- **C21·42·43·44 확인.** 외부 링크 49개가 모두 HTTP 200이다. 링크 49곳과 사실 문장 89행, 기본값·제약 23건을 대조했다. 다시 시도할 항목만 재시도하라는 문장은 색인 지침의 backoff와 bulk API의 항목 순서를 함께 인용해 유지한다. Serverless 문서 단위 보안은 본문 범위(자체 관리형·ECH) 밖이다.
- C26·V09는 이전 회차에 확인했다. 이번 31b 진단에서 한국어 단답만 두 회차 모두 U(기대 N)였고 영어와 설명형은 N이다. 한국어 요점은 "보장은 없습니다"라고 명시한다. 기존 판정은 유지하고 이 관찰을 남긴다.
- V07 · 입력은 합성 데이터와 저자 실험이고 그림은 본문 Mermaid 두 개다.
- V04는 2023~2026 동료 심사 연구를 찾지 못해 보류한다. V05는 사전 등록이 없고 순서가 교란되며 순서별 한 회차라 보류한다.

## 독해

[retest108](../../../labs/editorial-103/reader/retest108) 개정 전후 각 두 회차, 네 형식과 31b 단답 진단. 개정 전 측정은 서브에이전트 수정과 분리된 깨끗한 worktree에서 했다. 영어 요점 한 문장을 고쳤지만 형식별 판정은 개정 전후가 같았다. 바뀐 입력은 이상 탐지 02 영어 한 건이다. [수정 후 응답](../../../labs/editorial-103/reader/after.jsonl)과 [단답](../../../labs/editorial-103/reader/transfer/responses.jsonl)·[설명](../../../labs/editorial-103/reader/transfer/explain.jsonl)에서 그 행만 개정 후 1회차 결과로 바꿨다. 두 회차 결과는 같았다.
## 공통 검사

최종 원고로 `npm ci`, 빌드, 링크·SEO·번역 검사, replay 세 검사, editorial-103 열다섯 검사, repeat-96, `references.py`, 탐지 실습, `check_matrix.py`가 종료 코드 0이다. `--require-complete`는 종료 코드 1과 `DRAFT: unresolved criteria remain`으로 끝났다. 미결에 따른 실패이며 다른 오류는 없었다. playwright-core 1.56.1과 Chrome으로 320·1280px 한영 일반 진입 8건(표 마지막 셀, 가로 넘침 0, 요점 링크, 언어 전환)과 `#key-takeaway` 직접 진입 8건(요점이 첫 화면 안, 콘솔 오류 0, 실패한 요청 0, 지연 로딩 그림까지 깨진 그림 0)을 확인했다. 두 글에 조작형 실습은 없다. [위치표](locations.tsv)는 104회차와 같은 증분 방식으로 고쳤다.
