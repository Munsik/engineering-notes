# 매핑과 필드, 파싱 위치의 효과 주장 출처 계보 재심

2026년 12월 26일 착수. 기준 2410934. 서브에이전트 두 명이 데이터 06과 수집 02의 V04를 한 편씩 읽기 전용으로 검토했고 조정자가 근거와 수정 제안을 원문으로 다시 확인했다. 두 글의 원고 해시가 matrix 기록과 같아 기존 출처·기본값·문장 대조표를 재사용했다. 데이터 06 한국어 1525a0268fb5587d3410d2c555af60c324ec6cb1, 영어 46422fca2e18beccb8aa9a330c2296b3487b1e8a. 수집 02 한국어 d86dc3d379262faac8146840bbe41aeb072f9a0a, 영어 b5330a850bafe7239192931d9e437860f8658267.

## 데이터 06 · 매핑과 필드

- 출처 42개가 2026-12-26 GET에서 HTTP 200이었다. 해시가 바뀐 4개(IndexService 소스 줄, put-mapping, explicit-mapping, 구독표)는 다시 대조해 내용이 같았다. 실험 A(`exp_a_field_count.json` 51,217,408바이트)와 9.6.0 시간 기록이 본문 표와 맞았다. `ignore_dynamic_beyond_limit`은 8.13에 생겼고 8.x 문서는 기본값 false만, 현행은 logsdb에서 true라고 적는다.
- 2023~2026 동료 심사 연구와 반대 결과는 찾지 못했다. 입력 구조를 바꾸라는 권고의 계보는 Elastic Mapping explosion 문서와 2022년 블로그로 이어지며 독립 근거는 아니다.
- 한영 모두 고쳤다. 출처 없는 "흔한 원인"/"A common cause"를 Mapping explosion 문서의 "typically signals an upstream data formatting issue"로 바꿨다. `flattened` 목록에 문서의 "not fully supported in Kibana yet"과 열린 이슈 kibana#25820(조정자가 GitHub API로 open 확인, sources 1805)을 넣었다. 업그레이드 뒤 설정 유지 주장에 통합 자산 모범 사례의 덮어쓰기와 `@custom` 위험("broken indexing, data loss, and breaking of integration package upgrades")을 붙였다. 조정자가 세 문구를 원문에서 다시 확인했다.

## 수집 02 · 파싱 위치

- Elastic 원문 21개와 Kibana license.ts가 HTTP 200이었고 license.ts 해시가 기록과 같았다. 실측 원본(9.6.0 `failure1.json`·`failure2.json`은 바이트 단위로 같음, 9.5.5 `remediation.json`)의 created 60/60, 최종 300건, user.name 270건이 본문과 맞았다. 처리량은 측정하지 않았고 본문도 순위를 주장하지 않는다.
- 2023~2026 동료 심사 연구 중 처리 위치나 grok·dissect 비용을 같은 조건에서 다룬 것은 찾지 못했다. 반대 방향 자료는 동료 심사가 아닌 블로그뿐이다.
- 첫 filter 문장 "바꿀수록 … 결과와 달라집니다"/"the more the result differs"를 공식 문서 문구("the higher the risk that the modifications will have meaningful effect", 조정자 재확인)에 맞춰 위험으로 낮췄다. 배열 실험 문단의 한국어 끝 문장을 영어처럼 필드가 없는 문서 목록(`exists`로 못 찾은 b·d)이 c를 놓친다는 뜻으로 맞췄다. dissect 문서 링크 추가 제안은 결함이 아니라 넣지 않았다.

## 한계

문헌 탐색은 일반 웹 검색 기준이며 학술 데이터베이스를 직접 조회하지 않았다. 두 글의 요점은 바꾸지 않아 저장된 독해 기록은 유효하다. 두 글의 C13 미결은 이번 범위가 아니다.
