# 데이터 설계 06 한영 재검토

검토 시작 2026-12-22 05:30:56 KST. 기준 b91346b098efa45b38031f8f301ee0a7832d1a11.

## 수정 전 계획

- V02 data/06-mappings-and-fields.md 원문 보관 기한 안에 누락된 로그를 복구할 수집 운영자 한 명을 기준으로 삼는다. 어떤 입력이 매번 새 필드를 만드는가? 201을 받은 문서의 필수 값이 실제 검색되는가? 한도를 높인 뒤 어느 문서를 다시 보내야 하는가? 원문과 매핑을 먼저 대조하고 구조 변경과 제한적 재처리 여부를 결정한다.
- V03 data/06-mappings-and-fields.md [한글](../../../src/content/docs/data/index.md)과 [영문](../../../src/content/docs/en/data/index.md) 목차에서 06으로 곧장 올 수 있다. [1-6 계획](../../collections/01-data-design.md)의 05 보관 기한과 03 원문 재구성은 복구의 전제다. 04의 분리 비용, 07의 시계열 식별은 별도 판단이다. [이전 검토](batch-fields-review.md)에서 구분한 실패 저장소와 일반 색인, 한도 변경과 과거 문서 검색을 유지한다. 수집 06의 비율과 이 글의 건별 판정을 연결한다.
- V05 data/06-mappings-and-fields.md 9.5.5의 합성 입력과 Bulk 응답 집계, 검색 표본, 9.6.0의 과거·신규 ID 대조를 읽고 측정 단위와 누락을 구분한다. 합계가 같아도 필수 ID가 다르면 복구를 완료할 수 없다. 원문이나 최신 변경을 확인할 수 없으면 재전송을 보류한다. 산출물은 입력 경로, 기대 ID·값, 항목별 응답, 실제 일치 ID와 재처리 목록이다. 원본 재계산과 새 실행을 구별하고 운영 처리량, 미기록 항목의 실패 원인, 관리형 배포의 동작은 추론하지 않는다.

## 공식 근거 대조 · 2026-12-22

- V04 data/06-mappings-and-fields.md [Mapping limit settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit)의 total_fields.limit과 ignore_dynamic_beyond_limit, [dynamic](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/dynamic)의 false 및 한도 절을 대조했다. columnar에서 한도 밖 값이 사라지는 조건과 9.7 이전에 생성한 index에서 dynamic false로 값이 사라지는 조건을 구분한다. [구독표](https://www.elastic.co/subscriptions)의 Logsdb indices for logs에서 Basic 포함, Synthetic _source for logsdb indices에서 Enterprise 표시와 다른 등급의 각주 15, Columnar indices의 기술 미리 보기 표기를 확인했다. [logsdb 설정](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-configure)의 원문 재구성 및 ignore 설정을 대조했다. 계약별 권한은 추론하지 않는다.
- V04 data/06-mappings-and-fields.md [failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)의 색인 응답 used와 failed, [무시된 필드](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-ignored-field)의 exists와 term 및 columnar의 ignore_above 예외를 확인했다. [Fleet](https://www.elastic.co/docs/reference/fleet/data-streams)의 Edit the Elasticsearch index template에 따라 기본 mapping을 보존한다. [flattened](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/flattened)의 Supported operations와 Mapped sub-fields를 대조했다.

## 반증과 이견 검토 · 2026-12-22

- V06 data/06-mappings-and-fields.md [실험 B와 C](../../../labs/data/mappings-and-fields/results/)에서 498개와 702개의 합은 입력 키 1,200개다. 문서 기준으로는 1건 중 1건이다. 비율은 이번에 제안한 계산이며 당시 코드는 이름 수를 기록했다. C의 123·2,000·2,000은 각각 2,000개 항목 중 상태가 300 미만인 수다. 검색 결과 1건으로 문서 ID를 확정할 수 없다. [과거 ID 비교](../../../labs/editorial-103/keep-matches/)의 두 원본에서 한도 변경 직후, 신규 쓰기, 기존 ID 재처리 뒤 일치 ID가 각각 없음, new, new와 old였다. [경계 입력](../../../labs/editorial-103/boundaries/) 두 회차에서 ID 1만 exists, ID 2만 무시된 필드명으로 검색됐다. 3과 4는 양쪽 모두 빠졌다.
- V08 data/06-mappings-and-fields.md C47의 한영 용어와 단위를 맞추고 영어에서 전송한 2,000건 전체를 색인했다고 읽히던 문장을 고쳤다. C15의 분모, 한 문서에 여러 이름이 있는 경우, 분모 0과 비율 0의 차이를 양쪽에 명시했다.
- V10 data/06-mappings-and-fields.md 책임자의 반론은 한도만 높여 재처리 비용을 피하자는 것이다. 과거 ID가 이미 모두 검색되면 동의한다. 시니어 운영자는 일괄 재처리로 최신 값을 덮어쓸 위험을 지적할 수 있다. 누락 ID가 있어도 원문과 최신 변경을 대조할 때까지 보류한다. C26에서 입력 대조와 고정 필드로의 변경 예시를 붙이고 과거 ID 검증은 별도 문단에 뒀다.

## 초안 인계 때 남은 확인

기존 결과 재검산이다. 새 실행, 대량 요청별 원본 복구와 마지막 키 누락의 원인, 버전별 기능 단계 전체, 모든 외부 링크와 화면 검증, 새 독해 시험과 실제 독자 평가는 남았다. 외부 심사나 발행 승인으로 간주하지 않는다.
초안 인계 2026-12-22 05:35:03 KST

## 통합 검토 · 2026-12-22

- V01 data/06-mappings-and-fields.md main 8261b4a과 PR b91346b, 열린 #101·102와 별도 작업 중인 경로를 대조했다. 한영 색인과 본문, 컬렉션 기획, 출처와 양 언어 문체·용어, 권리 고지를 확인했다. [추가 기준](project-v1.md)의 49개와 54개 차이를 유지한다. 본문 CC BY 4.0과 코드 MIT, 제3자 자료 범위를 공개 시점에 다시 대조한다.
[이전 검토](batch-fields-review.md) 당시의 두 해시는 [이전 표](https://github.com/Munsik/engineering-notes/blob/b91346b098efa45b38031f8f301ee0a7832d1a11/planning/reviews/evidence-103/project-v1.tsv)에 있다. 원문이 바뀐 부분은 재심했다. 앞서 다룬 동일 ID 재처리 결과는 비교 범위를 유지했다.

### 수치와 반례

9.5.5의 다섯 입력에 대해 매핑 JSON의 바이트 수를 1,024로 나누고 힙 추정 증가량을 다시 계산했다. 50,000개에서 1,400,084바이트는 1,367.3 KiB다. 51,217,408바이트는 50,017 KiB다. [9.5.5 소스](https://github.com/elastic/elasticsearch/blob/v9.5.5/server/src/main/java/org/elasticsearch/index/IndexService.java#L368-L374)의 매퍼당 1,024바이트는 추정식이다. 차이 17개를 모두 설명할 원본은 없다. 실험 B의 문서 한 건에서 매핑한 498개와 무시된 702개를 중복 문서로 세지 않는다. D는 두 경우 모두 한 건이 일치했고 객체 매퍼만 7개 차이다.

새 비교에서 대상은 일반 인덱스 둘, 각 세 문서다. [동적 템플릿의 Structured search](https://www.elastic.co/docs/manage-data/data-store/mapping/dynamic-templates)대로 문자열 매핑만 바꿨다. 원문은 모두 남았다. 기본 설정은 두 키에서 네 자리를 써서 세 번째 이름이 무시됐다. keyword만 쓰면 세 자리로 충분했다. 두 번 모두 k3의 존재 여부와 정확한 값 검색은 각각 0건에서 1건으로 달라졌다. 실행 간 ID와 건수 편차는 0이다. 전문 검색이 필요하거나 임의 키가 계속 늘면 이 조치를 권하지 않는다.

현재 [Fleet](https://www.elastic.co/docs/reference/fleet/data-streams)의 component template 우선순위와 [필드 기능 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-field-caps)를 대조했다. 개별 설치의 템플릿 구성과 세대별 타입 충돌은 별도 확인 대상이다. 같은 매퍼 한도와 키 입력에서 운영 부하 효과까지 뒷받침할 최근 독립 연구는 확인하지 못했다. [Elasticsearch 9.6.0](https://www.elastic.co/docs/release-notes/elasticsearch)의 변경 사항을 9.5.5에서 기록하지 않은 항목별 응답으로 소급할 수 없다. C13은 대량 입력의 개별 응답 누락으로 보류한다.

### 독해와 판정

[처음 응답](batch-mapper-first.jsonl)은 010ed6f의 자유 답변, 단답, 설명 순이다. 처음 한국어 자유 답변은 재전송 점검에 집중했고 영어도 구체적인 구조 변경까지 말하지 않았다. 둘째 원고에서 요청 ID를 고정 필드로 옮기는 조치를 첫 문장에 뒀다. 두 자유 답변 모두 변경을 찾았고 설명은 두 차례 모두 Y·Y였다. 한도 상향 전 입력을 점검할지 묻는 단답은 두 차례 모두 한국어 Y와 영어 N이었다. C26은 계속 보류한다. [최종 자유 답변](../../../labs/editorial-103/reader/after.jsonl)과 [단답·설명](../../../labs/editorial-103/reader/transfer/)은 형식과 모델을 구별한다. [절 문답](batch-mapper-reader.jsonl) 여섯 판정은 모두 [기대값](section-questions.tsv)과 일치했다. 한영 발췌문과 질문 해시가 같아 요점 수정 뒤에는 해당 절 응답을 재사용했다. 대리 모델의 문항별 결과다. 실제 독자의 이해도나 편집 승인을 뜻하지 않는다.

한국어 4d36473과 영어 010ed6f 이후 요점을 한국어 1d0abcf, 영어 c761d9c에서 재심했다. [원전별 조회와 해시](batch-mapper-sources.tsv) · [새 합성 비교와 과거 재계산](../../../labs/editorial-103/review-denominators/) · [결정](decisions.tsv). 기존 재현 안내는 main에 두고 원본은 28869e7에 고정했다. 두 언어의 코드와 절별 수치, 부정과 마감 조건, 용어를 대조했다. 본문 자체의 예측과 해설이며 별도 조작식 실습이나 초기화 버튼은 없다.

C06·08·21·42~45의 버전별 예외와 문장별 전수 대조, 모든 연결 대상의 인용 위치 확인은 남았다. V01·02·06·10에 한해 기록한다. V03의 전 경로와 종료 과제, V04·05의 반대 근거와 과거 실험, V07~09의 전체 공개 범위와 독해, V11의 교차 검증은 보류한다. 최종 승인 보류.

### 최종 화면 확인

로컬 빌드에서 한영 320px·1280px 일반 진입과 언어 전환, 표와 본문 이동을 확인했다. 각 언어의 `#key-takeaway`로 바로 들어가도 해당 영역이 화면에 있었고 문서 너비 초과가 없었다. 해당 본문에 별도 이미지와 Mermaid 흐름도는 없다. 브라우저 자동 검사다. 실기기나 독자 시험, 배포 검증은 남았다.
