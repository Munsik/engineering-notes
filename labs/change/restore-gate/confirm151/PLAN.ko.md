# 같은 버전 복구와 분석기 비교 사전 계획

[English](PLAN.md)

2026년 12월 27일 KST. 기존 기록으로 예상 결과를 정한 후속 확인이다. 8.19.10 복원과 9.6.0 업그레이드의 최초 계획으로 소급하지 않는다. 아래 기준과 [입력](cases.py)·[실행기](run.py)·[검산기](verify.py)를 결과보다 먼저 고정한다. 한영 계획 파일과 세 코드 파일의 SHA-256을 각 회차에 보관한다.

## 시험 범위

자체 관리형 9.5.5 두 노드, 9.6.0 두 노드를 한 번에 한 대만 새로 만든다. 고정한 공식 Docker 이미지가 로컬에 있어야 한다. 회차마다 새 단일 노드, Basic 활성, CPU 1개, 메모리 2,160 MiB, 힙 768 MiB, 보안·ML·GeoIP 자동 다운로드 비활성, 외부 네트워크 없음, 공개 포트·호스트 마운트 없음이다. 컨테이너 안의 루프백과 임시 파일 저장소만 쓴다. 컨테이너 데이터 경로의 저장소는 이 시험에서만 사용한다. 실제 장애에서 노드와 함께 소실될 저장소다.

버전별로 이미지 ID·빌드 해시가 같아야 하고 네 클러스터의 UUID는 달라야 한다. [GET /](https://www.elastic.co/docs/api/elasticsearch/operation/operation-info)의 version.build_hash는 Elasticsearch가 보고한 빌드의 Git 커밋 SHA다. Docker 이미지 ID, 아래 소스 파일의 SHA-256 및 이 글의 커밋과 구분한다. 시작 확인 뒤 고정 요청마다 시각, 메서드, 경로, 본문, HTTP 상태와 JSON 응답을 저장한다. 라이선스와 노드 환경 요청만 필요한 응답 필드를 선택한다. 시작을 기다리는 내부 확인 요청은 결과에 포함하지 않는다. 경고 API는 응답 필터 없이 기록한다. 경고 항목 수나 빈 응답은 합격 조건이 아니다. 새 노드의 응답으로 구버전 경고나 Kibana의 업그레이드 준비 여부를 판정하지 않는다.

## 스냅샷의 성공과 복구 가능성

[생성](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-create)·[조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-get)·[복원](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-restore)·[버전 호환성](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)

1. 기본 샤드 1개, 복제본 0개인 주문 인덱스에 A 한 건을 결제 상태, 업무 순번 1로 기록한다. 별도 이벤트 데이터 스트림에 합성 접수 기록 한 건을 넣는다. 두 대상 모두 필수다. 이름과 백킹 인덱스는 실제 목록에서 대조한다.
2. 쓰기를 멈춘 채 주문만 선택한 short와 주문 및 스트림을 선택한 full을 순서대로 만든다. 전역 상태와 기능 상태는 양쪽 모두 제외한다. 두 PUT은 비동기 접수 응답을 기대한다. 각 요청 후 최대 90회 조회하며 진행 중이면 1초 쉬고 다시 본다. 첫 조회에서 이미 완료돼도 된다. 두 건 모두 SUCCESS, 실패 0개를 기대한다. short는 1/1개 샤드에 필수 스트림이 없고 full은 2/2개이며 스트림과 백킹 인덱스가 있어야 한다. 성공만 보고 승인하면 short를 잘못 허용한다.
3. full에서 주문 인덱스 하나만 다른 이름으로 복원한다. 한 샤드 성공과 green을 확인한다. 합성 마감 원장은 A 취소 순번 2, B 결제 순번 1이다. 두 주문의 변경은 서로 독립이다. 원본에는 더 쓰지 않는다. 복원본에 B만 추가하고 이어서 A의 누락된 취소를 반영한다. 매 단계 전체 주문과 결제 주문을 조회한다. 모든 ID와 원문을 확인하고 시간 초과·샤드 실패·누락·초과를 허용하지 않는다.

| 복원본 | 전체 ID | 결제 조회 ID | 마감 대조 |
| --- | --- | --- | --- |
| 복원 직후 | A | A | 불일치 |
| B만 반영 | A, B | A, B | 건수 일치, A의 상태와 순번·결제 조회 불일치 |
| A 취소도 반영 | A, B | B | 두 조회와 마감 원장 일치 |

위 두 조회는 작은 합성 주문의 판정 조건이다. 복구 시간이나 허용 가능한 중단 시간을 측정하지 않는다. 스트림의 복원·재개, 기능 상태와 전역 상태 복구, 실제 주문 유입·취소·재시도, 다른 버전 간 복귀, 실제 업무 앱의 전체 조회를 입증하지 않는다.

## 동일한 패턴의 버전별 반례

2026년 12월 27일에 [알려진 문제](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues)의 9.6.0 절, [9.5.7 릴리스 기록](https://www.elastic.co/docs/release-notes/elasticsearch), [제보](https://github.com/elastic/elasticsearch/issues/164857), [수정](https://github.com/elastic/elasticsearch/pull/164859)과 두 공개 태그의 SimplePatternTokenizerFactory.java를 대조했다. 아래는 원문 바이트의 SHA-256이다. 링크와 지문만 남긴다.

- [v9.5.5](https://raw.githubusercontent.com/elastic/elasticsearch/v9.5.5/modules/analysis-common/src/main/java/org/elasticsearch/analysis/common/SimplePatternTokenizerFactory.java) · `3f455f66fd358d0f22c5908ffcda417f53d6adc5a123cde6c212e19698b58db1` · 생성자에 문자열을 전달한다.
- [v9.6.0](https://raw.githubusercontent.com/elastic/elasticsearch/v9.6.0/modules/analysis-common/src/main/java/org/elasticsearch/analysis/common/SimplePatternTokenizerFactory.java) · `af164daa4612fb94b99cf54b4e5bb911a535db45274ae6d25c9ba65d589ac8b0` · 필요할 때 Operations.determinize를 호출하고 dfa.get() 결과를 전달한다.

[분석 요청](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-analyze)으로 두 버전에 같은 세 가지 simple_pattern을 보낸다. 대조군 [a-z]+는 두 버전 모두 abac, xx, ab 순서로 예상한다. 원래 Console의 문자식과 날짜식은 9.5.5에서 각각 HTTP 400과 `please determinize the incoming automaton first`를, 9.6.0에서 각각 HTTP 200과 ab·ac·ab 및 12/14/2026·2026-12-14를 예상한다. 제보와 태그 차이, 기존 로컬 결과에서 정한 가설이다. 문서의 9.6.0 경고와 충돌하므로 빌드와 입력별로 기록한다.

9.6.0에서는 별도 새 인덱스 두 곳에 각 분석기를 연결한다. 생성 및 샤드 승인, green, 분석 결과를 확인한다. 원 Console과 같은 짧은 문자 입력 abac에는 ab·ac 두 토큰, 날짜 입력은 단독 분석과 같은 두 토큰을 예상한다. 원 Console의 CAT 조회 대신 인덱스별 상태 API를 쓰고 날짜식 새 인덱스를 추가했다. 기존 인덱스 재개방이나 롤링 업그레이드를 시험하지 않는다. 태그의 구현이 다르다는 사실만으로 다른 모든 환경의 원인을 특정하지 않는다.

## 검산과 중단

Python 3.10 이상에서 이 디렉터리를 기준으로 한다. 첫 명령은 입력만 읽는다. 두 번째는 로컬 Docker의 새 노드에서만 실행하며 기존 출력 경로를 거부한다. 마지막 명령은 오프라인 검산이다.

```sh
python3 -B verify.py --plan
python3 -B run.py --capture raw
python3 -B verify.py --raw raw
```

9.5.5는 28단계, 9.6.0은 34단계이며 각각 스냅샷 조회 두 단계를 포함한다. 조회 반복 횟수와 시각·임시 ID는 달라도 된다. 측정 단위는 각 노드에서의 한 절차다. 생성·설정·통신 실패, 원본 누락과 검사 불일치를 남기고 해당 결론을 보류한다. 분석기 HTTP 오류가 나도 남은 분석 요청을 기록하고 판정은 검산기에 맡긴다. 같은 버전 두 회차가 다르거나 한 번이라도 예상과 다르면 일치 주장을 철회한다. 사후에 기준을 바꿔 통과시키지 않는다. 정상 종료와 예외 처리에서 이번에 만든 컨테이너와 익명 볼륨만 지운다.

과거 Hosted의 개별 응답과 예비 실행의 시간 초과는 복원하지 않는다. 8.19.10의 Kibana 리허설, 9.5.7에서 9.6.0으로 올린 실측과도 별도다. 새로운 시험 결과를 과거 기록에 합산하지 않는다.
