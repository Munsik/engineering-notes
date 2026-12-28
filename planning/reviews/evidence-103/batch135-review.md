# ES|QL과 제조 AIOps의 효과 주장 출처 계보 재심

2026년 12월 26일 착수. 기준 1b0339a. 서브에이전트 두 명이 검색 03과 이상 탐지 09의 V04를 한 편씩 읽기 전용으로 검토했고 조정자가 근거와 수정 제안을 원 자료로 다시 확인했다. 두 글의 원고 해시가 matrix 기록과 같아 기존 대조표를 재사용했다. 검색 03 한국어 d584472, 영어 1d13c1e. 이상 탐지 09 한국어 41be3aa, 영어 db2a97d. 주장별 출처는 [batch135-sources.tsv](batch135-sources.tsv)에 있다.

## 검색 03 · ES|QL

- Elastic 원문 41개가 2026-12-26 GET에서 HTTP 200이었고 동적 구독표를 뺀 40개가 114회차와 해시가 같았다. 본문이 적은 기능 단계 배지 22개가 원문과 같았다. ES|QL은 자체 운영 네 등급과 Cloud 네 열에 모두 체크돼 있다.
- 실험 원본(`labs/search/esql/results/exp_a–h.json`, README가 회차별 결과와 본문 중앙값을 밝힘)과 12월 18일 표의 원본(`labs/repeat-96/ech-runtime.json`)을 다시 계산해 본문과 같았다.
- 효과 주장은 실측 범위나 공식 문구 강도 안에 있고 ES|QL과 Query DSL의 우열은 본문이 판단을 보류한다. 푸시다운 최적화 문헌(MagicPush SIGMOD 2023, PLAQUE 2024, PVLDB 2024 파이프 SQL 등)과 ES|QL이 더 느렸다는 공급사 비교를 대조했고 ES|QL 자체를 다룬 동료 심사 연구는 찾지 못했다.
- 한국어 설명문의 "처리량이 달라집니다"가 영어 "can leave different amounts of work"와 성능 가이드("pushed down to Lucene, which skips irrelevant documents entirely")보다 강해 "ES|QL이 처리할 문서 수가 달라질 수 있습니다"로 좁혔다. 영어는 그대로다.

## 이상 탐지 09 · 제조 AIOps

- Elastic 문서 13쪽이 HTTP 200이었고 12쪽은 122회차와 해시가 같았다. `labs/field-validation`의 `mes.json`·`steps.json` 원값(1352, 94.89, 1530, 승인 2/2·거절 0/2)이 본문과 같다. 본문은 합성·1장애 범위로 한정되고 실제 공장 경험을 사실처럼 쓴 문장은 없다.
- 결정 표 10번의 이유 "알림 피로를 줄이되"/"Reduces alert fatigue"는 측정하지 않은 사람에 대한 효과라 호출 조건이 실제로 보장하는 "사람을 부르는 횟수를 줄이되"/"Pages people less often"으로 한영 모두 좁혔다. 서브에이전트가 제안한 "측정하지 않았다" 문장은 표 칸이 길어져 넣지 않았다. 선택 제안 두 건(AI 역할 표현, 시나리오 3 단정)은 본문 범위 한정으로 충분해 넣지 않았다.
- 서브에이전트가 읽지 못한 Journal of Intelligent Manufacturing 2024 논문(doi 10.1007/s10845-024-02352-z)은 조정자가 Crossref API로 초록을 읽었다(출판사 페이지 HTTP 503). 비지도 예지 정비 평가 지표의 한계를 다룬 사례로 본문과 충돌하지 않는다. 구독표의 Single metric and multi-metric 행이 Platinum·Enterprise만 체크임을 HTML로 다시 확인했다.

## 한계

문헌은 일반 웹 검색과 초록 기준이며 학술 데이터베이스와 전문을 직접 확인하지 않았다. 두 글의 요점은 바꾸지 않았다. 두 글의 C12·C13·C26 미결은 이번 범위가 아니다.
