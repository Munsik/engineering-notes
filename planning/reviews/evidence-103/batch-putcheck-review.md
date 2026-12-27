# 변경 관리 11 · 경고가 없는 전환을 보류할 조건

## 개정 전 메모

2026-12-22 11:38:31 KST 착수. 기준 b9b4102f04f42b5ea76fd29f005932a736a1f251. [이전 검토](batch-upgrade96-review.md)에서 실제 클라이언트가 응답을 읽지 못하는데도 모델 단답이 진행을 택한 경우가 있었다.

- V01 change/11-upgrade-95-96.md [기획](../../collections/04-change-management.md)과 [한국어](../../../src/content/docs/change/index.md)·[영어](../../../src/content/docs/en/change/index.md)의 첫 rollover, 재배포, 응답 형식 진입점을 확인한다. main과 PR의 차이와 권리 고지는 통합 검토에서 대조한다.
- V02 change/11-upgrade-95-96.md 독자는 9.5.7에서 9.6.0으로 올릴지 결정할 플랫폼 당직자다. 기존 클라이언트가 읽지 못하는데도 진행할까? 배포 정의의 등록과 처리 결과를 어떻게 구분할까? 새 세대와 기존 세대의 관리 주체가 다르면 어느 쪽을 보나? 08의 복원 경로, 04의 한도 확인에 이어 11에서 동일 입력을 읽는 쪽의 성공 여부까지 확인한다. 문자열을 기대하는 코드와 숫자 배열을 처리하는 코드는 같은 응답에서도 다르게 판단할 수 있다. 전체 롤링 업그레이드와 서비스 중단 시간 예측은 제외한다.
- V03 change/11-upgrade-95-96.md 01에서 변경 대상과 관리 원본을 찾는 것으로 출발한다. 03의 관리형 자산과 08의 복구 절차를 토대로 첫 rollover, 재배포와 응답 해석 결과를 전환 기록으로 남긴다. 이 시리즈 마지막 글에서 승인 또는 보류를 정하고, 누가 어떤 항목을 재시험할지 02의 변경 절차로 넘긴다. 기존 두 언어의 대표 주소를 유지한다.

## 원본과 문서 재대조 · 2026-12-22

[기존 실행과 코드](../../../labs/change/upgrade-95-96/)의 results와 rerun을 분리해 대조했다. 이 검산은 새 업그레이드 실행으로 세지 않는다.

- [9.6.0 변경 목록](https://www.elastic.co/docs/release-notes/elasticsearch/breaking-changes)의 ILM, Ingest Node, Search, TSDB에 다섯 가지 변경이 있다. 957-state-before, 960-state-after-start와 rerun의 957-state, 960-state에서 deprecations 여섯 항목을 골라 본 범위를 유지했다. [알려진 문제 9.6.0](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues)에서 s3 저장소의 예외를 확인했다. 완전 호환 제품이나 Amazon S3까지 확대하지 않았다. 공급자별 실행 결과는 없다.
- [수명주기 설정](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/data-stream-lifecycle-settings)의 Cluster level settings에서 minimum.enabled와 prefer_by_default.metrics_enabled의 기본값 true, 시계열의 512MB와 8을 확인했다. 전자는 별도 수명주기가 없더라도 ILM이 우선하면 해당 인덱스를 맡지 않는다. 후자는 첫 버전의 hot rollover만 있는 metrics 정책에 적용되며 명시값이 우선한다. [템플릿 변경](https://www.elastic.co/docs/manage-data/data-store/data-streams/modify-data-stream)은 신규 세대에 적용된다. precheck-96.py에서 explicit이 None이 아니면 두 부울 값 모두 no change가 될 수 있다. [시뮬레이션 권한](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-simulate-template)은 manage_index_templates다.
- 960-dsl-rollover에서 metrics의 1세대 ILM과 2세대 data stream lifecycle을 확인했다. 960-optout과 재실행은 3세대 생성 후 두 설정을 모두 끈 시점에만 2·3세대의 ILM 관리를 확인했다. 첫 설정 하나만으로 2세대가 바뀌었다고 읽지 않도록 정리했다. preferfalse.sh의 3650d는 정책 설정이다. 957·960-preferfalse는 별도 생성이다.
- ttl-fixtures.sh의 12m와 957-lookup-move의 10s, 07:18:21과 07:18:46의 차이 25초를 대조했다. 조회 404가 정확한 삭제 시각을 알려 주지는 않는다. 960-lookup의 07:31:31에는 일반 인덱스만 404였고 시각 줄에 시간대가 없어 UTC 표기를 뺐다. 9.6의 retry와 move가 모두 400이었다. 재실행에서는 만료 후의 삭제를 확인하지 못했다.
- [수집 설정](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/ingest-settings)의 개수 10000은 생성 시, 개별 1mb는 생성·수정 시, 총량 25mb는 증가 시 적용된다. fixtures.sh의 문자 1,100,000개와 개행을 포함한 Python 직렬화는 다시 계산해 1,100,097바이트다. 960-pipeline-size와 rerun/960-after의 notes-big PUT은 400, simulate는 msg만 보인다. 첫 회차의 추가 1.1mb 오류는 별개다. 960-pipeline-count와 재실행에서 23개 한도인 경우 신규 거부와 기존 수정 승인이 공존했다. 23과 18은 after-96.sh의 description 필터 때문에 같은 분모를 보장하지 않는다.
- [벡터 기본값](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/dense-vector)은 새 인덱스에서 exclude_source_vectors가 true다. false로 시험한 두 버전의 응답과 [별도 실험](../../../labs/editorial-103/vector-and-exclusions/)의 run1·run2 원본을 비교했다. Base64를 big-endian 단정도 실수 세 개로 풀어 1, 2, 3을 확인했다. 별도 노드의 기본·binary·기본에서 문자열 형식 문서는 두 회차 모두 0/2·2/2·0/2건이었다.

## 재심

- V06 change/11-upgrade-95-96.md 업무 조건은 새 버전에서 배포가 가능하고 원래 좌표를 읽을 수 있으며 보관 의무를 지키는 것이다. 응답 필터에서 빠진 tagged, 실제 업무 처리와 보관 완료는 미확인이다.
- V10 change/11-upgrade-95-96.md 책임자가 경고 없는 전환을 주장해도 문자열 클라이언트가 두 건 모두 읽지 못했다. 응답 형식을 바꾸면 복원되지만 재배포까지 보장하지 않는다. 시니어 운영자가 기존 템플릿의 명시값만으로 승인을 요청하더라도 세대별 관리자와 삭제 작업을 확인해야 한다. 모든 세대의 요건과 출력, 재배포를 확인한 경우에만 재심한다.

실제 초독자와 배포 환경, 구독 계약은 검증하지 않았다. 9.5.7에서의 완전한 재실행과 링크 전체의 의미 검토는 보류한다.

2026-12-22 11:42 KST에 원고와 편별 근거 대조를 마쳤다. 기준본과 대조해 양쪽의 링크 대상 목록과 절 제목이 유지됨을 확인했다.

## 통합 검토 · 2026-12-22

[직접 실행한 두 회차](../../../labs/editorial-103/pipeline-and-outcomes/) · [원고의 출처 ID와 해시](batch-putcheck-sources.tsv) · [절 문답](batch-putcheck-reader.jsonl) · [전이 문답](../../../labs/editorial-103/reader/transfer/) · [검토표](matrix.tsv)

main 8261b4a와 PR b9b4102에서 문체·용어·출처·보안 문서는 같았다. PR의 54개 기준과 제3자 권리를 분리한 고지를 적용했다. 두 색인에서 기존 대표 경로와 이어지는 과제를 대조해 V03을 확인했다. V01·02·06·10은 위 개정 범위에 한한다. 전체 문헌·비교 설계·공개 범위·문체·핵심 판단과 양 언어 독해를 다 확인하지 못해 V04·05·07·08·09·11은 남겨 둔다.

선택한 두 정의 중 line-a에만 설명을 넣었다. [조회 API](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-ingest-get-pipeline)의 와일드카드와 [응답 필터](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/common-options)를 대조했다. 두 노드에서 각각 두 이름, line-a, 두 이름을 확인했다. 삭제나 재등록은 없었고 회차 간 이름 차이는 0건이다. 필터 때문에 빠질 수 있음을 확인했지만 과거 다섯 개의 내역은 판정하지 않았다. 9.5.7 이미지는 로컬 목록에 없어 전체 버전 전환은 새로 실행하지 못했다. 두 노드 모두 Trial이다. 구독표의 파이프라인 편집 UI는 두 배포 방식의 모든 표시 등급에서 확인했다. 이 사실로 API 권한이나 배포 성공을 추정하지 않는다.

4-11의 개정 출처 여덟 곳과 적용 범위를 기획에 연결해 C05를 확인했다. C45는 위 원본·기본값·설정과 측정 시점을 대조하고 25초를 삭제 시간으로 읽을 수 있는 표현을 수정한 뒤 확인했다. 관리형 자산이 가장 자주 사고를 일으킨다는 색인 문장도 빈도 근거가 없어 삭제했다. C06·08·12·13·21·26·42·43·44는 보류한다.

모델의 한영 자유 답변은 벡터 좌표, PUT 응답과 처리 후 필드를 확인했다. 경고가 없지만 클라이언트가 새 형식을 못 읽는 전이 문항에서 단답은 한영 Y/N, 설명형은 N/N이었다. 한국어 단답이 위험한 전환을 택해 독해 판정을 보류한다.

절 문답은 지정한 판정 부호로 4/6이 일치했다. 마지막 한영 질문은 기록에서 확인할 수 있는지를 물었다. 기대 부호 U와 달리 모델은 N이라고 답했으나 설명에는 근거 부족을 명시했다. 질문 자체가 부정과 정보 부족을 모두 허용하므로 원기록을 그대로 두고 이해 실패로 단정하지 않는다. 추후에는 기록에 없는 특정 사실을 직접 묻는다. 실제 초독자 시험과 외부 승인은 미확인이다.

## 합본 화면

Chrome 320px·1280px에서 한영 일반 진입, 표 마지막 셀, 요점 링크 두 곳과 언어 전환, 핵심 판단 직접 진입을 확인했다. 문서 가로 넘침은 없었다. 390px에서도 요점을 읽었다. 글 안에 예측·초기화 버튼이 있는 실습은 없다. 실사이트는 확인하지 않았다. 언어별 표 7개를 점검했다.

## 2026-12-24 · 보관 자료와 개정본 재심

9.5.7 사전 검사와 9.6.0 실제 배포를 구분한다. notes-big의 시뮬레이션이 ok를 돌려줘도 PUT은 두 회차 모두 400이었다. 클라이언트의 두 좌표 복원과 배포·처리 필드를 함께 확인하기 전에는 전환을 미룬다. [대조 기록](batch65-review.md)에서 V02·03·06·10의 추가 근거와 나머지 검토 범위를 구분한다. C26 P · 한국어 단답과 설명의 전환 조건이 달랐다.

## 2026-12-24 · 전환 직전과 직후 재심

- V08 change/11-upgrade-95-96.md 점검 시간 재배포를 묻고 관리 주체와 실제 삭제를 나눴다. 조회용 인덱스와 벡터 값의 두 표현을 풀어 썼다. 등록과 처리 결과를 분리했다. 한영 제목과 절, 용어와 반복을 재독했다.
- V11 change/11-upgrade-95-96.md 여섯 항목, 12m, 버전 1과 2, 거절과 복구, msg 가정과 event 실측, 버전 충돌과 크기 초과를 대조했다. 한영 320·1280px 일반 및 요점 직행, 표와 언어 전환을 확인했다. 독립 웹 실습 없음. [근거와 독해 미결](batch72-review.md).

## 2026-12-25 · 전송 크기와 예약 회차 재심

- V11 change/11-upgrade-95-96.md · 두 언어 모두 540,034와 1,080,034바이트, PUT 거절 후 GET, 좌표 복원, 보관 조건을 대조했다. C26은 보류와 재심 조건 및 첫 조치가 양쪽에서 일치해 확인했다. V09는 추가 답변의 사례 혼동으로 남긴다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch99-review.md).

## 2026-12-26 · 실험 근거 범위와 요점 판정 재심

- V07 change/11-upgrade-95-96.md · 입력은 합성 데이터이고 스크립트(`labs/change/upgrade-95-96`)와 결과가 저장소에 있다. 그림·스크린샷·제3자 화면이 없다. [113회차](batch113-review.md)
- V09 change/11-upgrade-95-96.md · 한영 요점의 결정·사례·첫 기록·전환 조건이 같다. 기대 N인 전이 질문에 31b 단답·설명형과 gemma4:latest 자유 단답·제한 응답이 한영 N으로 두 회차 같았다. 320·1280px 일반 진입과 직행을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다.

## 2026-12-26 · 효과 주장과 출처 계보 재심

- V04 change/11-upgrade-95-96.md · 2026-12-26 Elastic 원문 16개와 elastic/elasticsearch PR 5건을 다시 받아(113회차 대비 페이지 해시 동일) 정의·의무(9.6.0 breaking change 5건과 9.5.7 없음, 기본값 7개의 Stack 9.6+ GA·ingest ECH·Self-managed GA, ILM Serverless 미지원과 ingest 한도 Serverless 적용, 필요 권한, 최소 수명주기의 삭제·다운샘플 없음, 9.5.7·9.6.0 s3와 9.5.7 azure 알려진 문제)와 구현 관측(results/·results/rerun/의 PUT 400·fields 배열·deprecations 빈 응답·9.5.7 not recognized, vector-and-exclusions run1·run2의 Basic과 0/2·2/2·0/2, 1,080,034·540,034바이트 재계산)을 나눴다. 효과 주장은 측정한 클라이언트·파이프라인 조건에 한정한 조건부 보류 규칙뿐이며 제목·설명의 강도가 한영 본문과 같다. 최신 패치는 9.5.9·9.6.0(v9.6.1 태그 없음)이다. 2023–2026 동료 심사 문헌(NSDI 2026 UpFuzz, FSE 2024 동작 변경 2.30%, EMSE 2024 구문 변경 11.58%·ISSTA 2023 구판 동일 수치, JSS 2024 인터뷰)과 대다수 업데이트가 무영향이라는 반대 방향 수치를 초록으로 확인했고 본문은 이를 일반화하지 않는다. 전문 독해와 ACM·IEEE 직접 검색은 하지 않았다. 문헌 탐색은 일반 웹 검색 기준이며 학술 데이터베이스를 직접 조회하지 않았다. [132회차](batch132-review.md)

## 2026-12-27 · [144회차의 독립 확인](batch144-review.md)

- V05 change/11-upgrade-95-96.md 7044287에 두 시작 환경, 전환 순서, 철회 조건을 고정했다. 빈 볼륨 두 개를 차례로 사용해 같은 데이터 경로에서 각각 전환했다. 여섯 경고 분류, 첫·다음 세대 관리 주체와 설정 복구, 삭제 정책 적용·미적용, 크기 거절과 교체, 벡터 원문과 기본·binary 조회를 대조했다. 일반 인덱스의 첫 404는 각각 742·744초였다. 조회용 인덱스는 둘 다 남았다. [신규 설치](../../../labs/change/upgrade-95-96/rerun-local)와 [직접 전환](../../../labs/change/upgrade-95-96/confirm144)은 서로 다른 입력으로 분리했다. 클라이언트 좌표 복원·이전 정의 잔존은 기존 두 노드의 기록을 재검산했다. 개인별 전환 성공률이나 롤링 배포 시간은 평가하지 않는다.
- V11 change/11-upgrade-95-96.md 기존 두 회차와 이번 직접 전환 두 건, 관리 주체와 기본값, 수동 이동과 12분 관측, 출력 필터의 한계와 벡터 인코딩을 양쪽에서 구분했다. 같은 원고의 핵심 판단 원문과 독해 기록을 유지했다. 브라우저 결과는 PR에 별도 기록한다.
