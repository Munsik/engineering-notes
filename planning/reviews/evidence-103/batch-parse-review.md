# 수집 02 · 저장과 필드 복원

2026-12-21 · 012bf2b · [한국어](../../../src/content/docs/ingest/02-where-to-parse.md) · [영어](../../../src/content/docs/en/ingest/02-where-to-parse.md)

- V02 ingest/02-where-to-parse.md 수집 담당자는 [01에서 고른 경로](../../../src/content/docs/ingest/index.md)를 따라간다. 실패가 어디에 남을까? 재색인만 끝나면 사용자별 집계를 재개할까? 05의 송신·저장 ID 대조에 앞서 필드가 검색되는지 확인한다. 파서 간 처리량은 비교하지 않았다.
- V03 ingest/02-where-to-parse.md [영어 목차](../../../src/content/docs/en/ingest/index.md)와 한국어 목차, 02 재처리 FAQ를 대조했다. 처음부터 원문·변환·저장을 대조해 누락 필드와 실패 시각을 남기고 03에서 경로 중단, 05에서 송신 ID별 누락·중복을 확인한다.
- V06 ingest/02-where-to-parse.md 사용자별 보고가 목적이면 사용자 필드가 필요하다. 전체 문서는 300건이어도 user.name이 색인된 문서는 270건이다. 단순 보관이 목적이라도 ID별 중복과 누락은 집계만으로 알 수 없다.
- V10 ingest/02-where-to-parse.md 책임자 관점에서 복구율 100%는 사용자별 집계까지 복원했다는 뜻으로 읽힌다. 분모를 문서 생성 60/60과 필드 존재 270/300으로 나눴다. 운영자 관점에서 남은 실패 60건을 다시 보내면 이미 처리한 문서가 섞일 수 있다. 실행 시각과 실패 이력을 빼면 과거 실패와 새 실패를 구별할 수 없다.

## 원본 대조

[9.5.5](../../../labs/ingest/failure-remediation/results/remediation.json)와 [생성 코드](../../../labs/ingest/failure-remediation/run.py)에서 expected_good 240은 생성 기준이다. 적재 직후 대상의 실측값으로 쓴 표를 수정했다. [9.6.0 첫째](../../../labs/replay/results/failure1.json)와 [둘째](../../../labs/replay/results/failure2.json)는 각각 created 60, 충돌 0, 실패 목록 비어 있음, 최종 300, labels.response_raw 30, user.name 270으로 차이 0이다. 기존 요약을 대조했다. 필드값의 정확성과 30건의 개별 ID는 확인할 수 없다.

## 기획과 출처

[2-2](../../collections/02-ingest.md)의 [파이프라인](https://www.elastic.co/docs/manage-data/ingest/transform-enrich/ingest-pipelines), [실패 저장](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)의 보존 기한, [Logstash 통합](https://www.elastic.co/docs/reference/logstash/using-logstash-with-elastic-integrations)의 첫 필터, [Streams](https://www.elastic.co/docs/solutions/observability/streams/manage-data-quality)의 오류 유형을 확인했다. 기획의 처리량 실험은 이 글의 근거로 삼지 않았다.

[Elasticsearch output](https://www.elastic.co/docs/reference/logstash/plugins/plugins-outputs-elasticsearch)의 Retry policy에서 요청 413을 별도 DLQ 설정으로 처리할 수 있어 문서별 400·404와 분리했다. [Fleet 정책](https://www.elastic.co/docs/reference/fleet/upgrade-integration)의 자동화 예외와 [rollback](https://www.elastic.co/docs/reference/fleet/roll-back-integration)의 기간 변경 및 Space 권한을 추가했다. [Logstash 9.6.0](https://www.elastic.co/docs/release-notes/logstash)의 [필터 9.6.1](https://www.elastic.co/docs/reference/logstash/plugins/plugins-filters-elastic_integration)은 Enterprise, Java 21 이상이다. Streams 유형별 상태와 배포별 롤백 등급, 과거 화면의 개별 응답, 전체 인용 재심은 남는다.

## 통합 재심 · 2026-12-21

[출처와 해시](batch-parse-sources.tsv) · [독립 시험](../../../labs/editorial-103/field-visibility/README.ko.md) [8a613d0](https://github.com/Munsik/engineering-notes/commit/8a613d0c803ce6225110dd9a980a1715031deb5e) · 한국어 [216afbd](https://github.com/Munsik/engineering-notes/commit/216afbde3bc37351d1432b83e1af8e04d63a650b) · 영어 [b604419](https://github.com/Munsik/engineering-notes/commit/b6044199cee8361969132139edaaa336d88b739c) · 재심 [ec3af3e](https://github.com/Munsik/engineering-notes/commit/ec3af3eb98f9574c0689f41ef5b6bbb62841d64a) / [2d7a4e5](https://github.com/Munsik/engineering-notes/commit/2d7a4e5921e953306294a4eb4bd0d288f72e7940)

새 입력의 b는 긴 값 하나, c는 짧은 값과 긴 값, d는 필드가 없다. 한도 4에서 exists로 빠진 집합은 b·d, 무시 목록은 b·c였다. 길이 한도만 5로 바꾸고 다시 색인하니 b·c에서 긴 값을 찾았다. 필드 존재만 보면 c를 놓친다. 두 회차에서 집합 차이는 없었다. 이로써 과거 30건의 정체를 확인할 수는 없다.

[Streams](https://www.elastic.co/docs/solutions/observability/streams/get-data-in)의 Stack 9.2+ 화면과 Ingest new data with wired streams 절의 preview를 대조했다. [Data Set Quality](https://www.elastic.co/docs/solutions/observability/data-set-quality-monitoring)는 beta다. [Fleet](https://www.elastic.co/docs/reference/fleet/data-streams)의 8.12 맞춤 단계와 [업그레이드](https://www.elastic.co/docs/reference/fleet/upgrade-integration)의 강제 자동 갱신 세 항목을 대조해 Elastic APM도 넣었다. 롤백은 Stack 9.3+ 문서에서 특정 구독으로 제한한다. [자체 구축](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud)의 일반 Fleet integrations 행만으로 세부 등급을 정하지 않았다. C07을 다시 열었다.

첫 영어 자유 답변은 무엇을 볼지 불명확했다. ID와 필수 값을 구체화하자 한영 모두 원문과 변환 결과, 저장본을 대조했다. 단답과 설명은 모두 N이다.

[첫 응답](batch-parse-first.jsonl), [재심 자유 응답](../../../labs/editorial-103/reader/after.jsonl), [단답](../../../labs/editorial-103/reader/transfer/responses.jsonl), [설명](../../../labs/editorial-103/reader/transfer/explain.jsonl)은 모델 대리 시험이다. [별도 발췌](section-questions.tsv)의 [결과](batch-parse-reader.jsonl)는 6문항의 기호가 일치했다. 해시가 같은 문항은 재사용했다. 수집 02 영문에서 비율 옆에 한글과 동일하게 분자와 분모를 명시한 뒤 [d338bf4](https://github.com/Munsik/engineering-notes/commit/d338bf4fb7f09910507eff2360689010088aac01) 변경된 영어 세 문항만 다시 실행했다. 실제 초독자 시험은 미확인이다.

첫 빌드에서 수집 02 한국어 320px의 결과 링크 검사에 실패했다. 두 편 네 원고를 확인해 결과 링크를 추가했다. 이어서 한영 숫자 대조에서 영문의 270/300 표기가 빠진 것을 발견해 고쳤다. 재빌드 후 320px와 1280px에서 한영 진입, 표 마지막 열, 두 판단 링크와 언어 전환을 확인했다. 자체 대화형 실습은 없다. Console 예시와 외부 인용의 전수 확인, 공개 시점의 권리와 실사이트는 미확인이다. V02·03·06·10의 개정 근거만 확인하고 최종 승인은 보류한다.
