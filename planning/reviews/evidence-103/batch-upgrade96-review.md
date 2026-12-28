# 변경 관리 11 한영 검토

## 편집 전 계획 (2026-12-22)

자체 관리형 Elasticsearch 9.5.7에서 9.6.0으로 전환을 승인할 당직 플랫폼 엔지니어가 독자다.

1. deprecations 응답이 비어 있어도 언제 전환을 보류해야 하나?
2. 지금 쓰는 색인과 다음 세대의 보관 정책을 어디서 비교하나?
3. 기존 파이프라인이 실행되는데 배포는 왜 실패하나?
4. 사전 점검이 중단되면 누락된 대상을 어떻게 구분하나?

03에서 관리형 템플릿의 수정 위치, 04에서 정의별 제한, 08에서 전반적 업그레이드 절차를 확인한다. 양쪽 색인의 TSDS 삭제와 배포 400 진입점을 유지한다. 이 글에서는 한 번의 점검으로 놓치는 최초 동작을 재현해 전환을 보류하거나 재심한다. 공식 9.6.0 변경 목록과 합성 입력 두 회차를 대조한다. 기존 실행 성공과 같은 정의의 PUT 거부가 함께 나오는 경우가 반례다. 전환 기록에는 대상, 세대별 관리 주체, 예상과 실제 보관 작업, 배포 응답, 클라이언트 처리 결과와 미확인을 남긴다. 순차 교체, 관리형 환경 적용, 성능 추정은 제외한다.

## 근거와 적용 범위 (2026-12-22)

- Elastic [Breaking changes 9.6.0](https://www.elastic.co/docs/release-notes/elasticsearch/breaking-changes)의 ILM, Ingest Node, Search, TSDB 다섯 항목을 기준으로 삼았다. [Known issues](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues)의 9.6.0 문제는 별도 점검이다. [구독표](https://www.elastic.co/subscriptions)의 Data management와 Stack management를 대조했다. 단일 노드의 인증 비활성 시험으로 실제 권한, 특정 구독 등급이나 관리형 배포의 설정 가능 여부를 입증하지 않는다. 출시된 버전의 동작만 다루며 새 기능의 지원 단계나 효과를 일반화하지 않는다.
- [Simulate an index template](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-simulate-template)의 Required privileges와 실제 코드 분기를 대조했다. 템플릿 변경 없이 POST를 쓰며 보안 사용 시 해당 요청에는 manage_index_templates가 필요하다. 오류 후 미출력을 정상으로 해석하지 않는다.
- [Data stream lifecycle settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/data-stream-lifecycle-settings)의 Cluster level settings와 [Modify a data stream](https://www.elastic.co/docs/manage-data/data-store/data-streams/modify-data-stream)의 기존·신규 세대 적용 범위를 확인했다. 최소 수명주기는 전역 보관 설정이 있어도 삭제하지 않는다. [Ingest settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/ingest-settings)의 세 한도, [Dense vector](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/dense-vector)의 입력 형식과 신규 인덱스 기본값을 대조했다.
- [실습 원본](https://github.com/Munsik/engineering-notes/tree/main/labs/change/upgrade-95-96)의 2026-12-14 수동 및 rerun 결과를 재독했다. 이 과거 실험을 새로 실행하지 않았다. 957-state-before, 960-state-after-start와 rerun의 957-state, 960-state에는 필터로 선택한 여섯 범주가 모두 비었다. 같은 두 벡터의 fields 결과는 전환 전 서로 달랐고 전환 후 두 입력 모두 배열이었다. binary와 원본은 rerun/960-after에서 확인했다.
- 960-dsl-rollover, 960-optout과 재실행에서 metrics 세대 1과 2의 관리자가 달랐다. 3세대 관리자는 두 설정을 끈 뒤에 조회했다. 957-preferfalse와 960-preferfalse는 별도 생성이며 3650d 경과 후 삭제나 용량 증가 실측이 없다. 957-lookup-move의 07:18:21과 07:18:46 간격은 25초다. 960-lookup에서 07:31:31에 일반 인덱스만 사라졌다. 재실행에서 두 인덱스 모두 보인 시점이 있어 만료 후 결과 반복으로 세지 않았다.
- fixtures.sh의 Python 직렬화와 마지막 개행을 재계산하면 1,100,097바이트다. 960-pipeline-size, 960-pipeline-count와 rerun/960-after에서 동일 이름의 큰 본문 재등록은 2회 중 2회 400, 작은 정의 교체는 2회 모두 승인됐다. 개수 제한 23에서 신규 거부와 기존 수정 승인이 공존했다. 전자의 크기 시험과 후자의 개수 시험은 별개다.

## 반증과 재심

시니어 운영자라면 18개가 보이는데 한도 23에서 왜 생성이 거부되는지 묻는다. after-96.sh의 설명 필터가 설명 없는 notes-small 등을 누락하므로 18개는 전체 개수의 증거가 아니다. 재실행 당시 무필터 개수와 설치 시점의 영향은 미확인이다. 변경 책임자는 응답이 정상인 서비스의 전환 연기에 이의를 제기할 수 있다. 두 언어 모두 시뮬레이션이 입력 msg만 보여 주는데 같은 정의를 재배포하면 실패한다는 반례를 먼저 확인한다. 재등록과 실제 출력, 보관 작업과 클라이언트 검증으로 보류를 재심한다. 무조건적인 정책 제거와 한도 상향을 권하지 않는다.

시리즈 양쪽 색인의 기존 절 링크를 유지했다. 실습 README와 스크립트 설명의 GET 전용 표기, README의 집계 차이 해석은 원본 코드와 불일치해 조정자가 아래와 같이 수정했다. 실제 보안 환경, 순차 교체, 새 실행과 화면·독자 검증, 공개 권리 및 합본 검사는 이 기록에서 완료 처리하지 않는다.

## 독립 재검토 · 2026-12-22

- V01 change/11-upgrade-95-96.md main 8261b4a와 Draft a2463a1, 다른 열린 PR 두 건의 변경 경로와 한영 색인·본문을 대조했다. 출처, 양쪽 문체, 용어집, 보안 기준은 두 리비전에서 동일하다. main 49개에 PR의 54개를 우선하고 추가 기준을 별도 기록한다. 본문 CC BY 4.0, 별도 코드 MIT, 제3자 자료의 범위는 [대조 기록](project-v1.md)을 따르고 공개 시 재확인한다. 보안 전용 실습 기준을 이 원고에 확대하지 않았다.
- V02 change/11-upgrade-95-96.md 08의 버전 간 경로와 복원 절차로는 첫 재배포에서 원래 정의를 다시 등록할 수 있는지 판단할 수 없다. 첫 점검, 첫 rollover, 첫 PUT의 기록을 기존 11에 모았다.
- V06 change/11-upgrade-95-96.md 배포 승인의 독립 조건은 기존 입력의 처리 후 필드, 정책상 삭제와 클라이언트의 좌표 복원이다. 응답에 msg만 보이면 tagged는 미확인이다. 1,100,097바이트는 fixtures.sh의 생성식을 다시 계산한 값이다. 다른 대형 본문도 있어 첫 회차의 추가 1.1mb 오류는 같은 본문의 반복으로 세지 않았다. 두 노드에서 기본·binary·기본으로 요청했을 때 문자열 클라이언트가 좌표 세 개를 모두 복원한 문서는 각각 0/2·2/2·0/2건이었다. 실제 배포와 보관 완료는 관측하지 않았다.
- V10 change/11-upgrade-95-96.md 재심에서 9.5.7 점검의 여섯 범주와 9.6.0의 HTTP 400을 다시 열어 확인했다. 권한이 없으면 시뮬레이션 이후를 확인하지 못한다. 스크립트 설명과 README의 GET 전용 문구를 수정했다. 전체 개수 해석도 철회했다. 별도의 [API 변경 연구](https://doi.org/10.1016/j.jss.2024.112110)는 소비자 의존성에 관한 인터뷰다. 이 배포의 실패율 근거로 쓰지 않는다.

첫 원고에서 한국어 자유 답변은 전환 조건은 찾았지만 지원 중단 정보가 없다고 했다. 경고 여부를 첫 문장에 명시했다. 최종본에서 기존 클라이언트가 읽지 못하는데도 진행할지 묻자 설명은 한영 N/N, 단답은 Y/N이었다. 첫 단답 N/N보다 나빠졌다. C26을 재심한다. pipeline 절의 여섯 문답은 지문과 질문의 해시가 같아 그대로 썼다. C05·06·08·21·42~45는 기존 TSDS 설정과 각 버전의 제약·출처를 문장별로 끝까지 확인해야 한다. C12·13은 9.5.7 이미지가 로컬에 없어 전체 업그레이드 시험과 당시 무필터 결과가 남았다.

[출처와 해시](batch-upgrade96-sources.tsv) · [격리 시험](../../../labs/editorial-103/vector-and-exclusions/README.ko.md) · [첫 요점 문답](batch-upgrade96-first.jsonl) · [최종 절 문답](batch-upgrade96-reader.jsonl) · [문항과 기준](section-questions.tsv) · [개별 결정](decisions.tsv)

첫 한영본 4dd4fd9·3137804, 재심 후 7fa7968·7f28453. 두 회차의 상태 코드와 비교 대상 값·ID 집합은 일치했다. 성능이나 실서비스의 효과를 추정하지 않았다. 절 문답은 6/6이지만 요점의 전이 문답과 구별한다. 모델 대리 시험이며 실제 초독자와 외부 실무자의 승인은 없다. V03~05·07~09·11은 전체 시리즈의 종료 과제, 문장별 근거, 반례·반복 범위, 권리·문체, 전이 문답과 독자 검토가 더 필요하다. 발행 보류.

## 최종 원고 화면 확인

7f28453의 빌드에서 [Chrome 검사](../../../labs/editorial-103/article_tables.cjs)로 한국어와 영어 각각 320px·1280px의 표 마지막 셀, 문서 가로 넘침, 두 요점 링크와 언어 전환을 확인했다. 네 경우 모두 가로 넘침은 0px였다. 해당 글 안의 실험은 코드와 기록으로 제공하며 예측·초기화 버튼이 있는 별도 대화형 실습은 없다. 실서비스와 실제 독자 시험은 미확인이다.
