# 호스트 하나의 누락과 같은 ID의 다른 문서

2026-12-24 한국 시각 16:30:03 시작. [기준 247ee6c](https://github.com/Munsik/engineering-notes/commit/247ee6c1f892346f46254ac969359560048aaa54), main 8261b4a. 열린 #100·101·102를 대조하고 #100의 두 원고만 예약했다. 개정 기획부터 근거 초안 작성까지 두 작업이 겹친 구간은 16:34:17~16:35:39다. 54개 기준과 main의 49개 기준 차이, 저작권 고지는 [기존 대조](project-v1.md)를 유지한다. 보안 경로는 바꾸지 않았다.

[출처 ID와 원본 식별자](batch81-sources.tsv)는 한영 링크를 대조하고 조각 주소를 뺀 뒤 이상 탐지 21개, 검색 50개를 기록했다. 공식 문서 응답은 SHA-256, 이 저장소의 자료는 Git 객체 ID다. 링크가 열리는 것만으로 문장별 적합성이나 기능 단계를 판정하지 않았다.

## 이상 탐지 07

[한국어](../../../src/content/docs/ml/anomaly-detection/07-scenarios.md) · [영어](../../../src/content/docs/en/ml/anomaly-detection/07-scenarios.md) · [기획 05](../../collections/05-detection-alerting.md)

- 06에서 수집과 분석 완료를 점검한 당직자가 알려진 사건을 놓쳤다면 점수부터 조정할까? 전체 트래픽이 같으면 한 대의 중단을 배제할 수 있을까? 기존 요점에서 떨어져 있던 호스트별 집계 확인과 점수 기준 변경의 순서를 첫 문장에 모았다. 08로 넘길 기록은 같은 호스트와 구간의 입력, 예외 적용 전후의 확정 결과다. 알림 도착 시각을 시험하지 않았다고 양쪽에 명시했다.
- C05에 사용한 공식 출처를 이번 개정 기준으로 정리했다. 원고 최초 집필 계획으로 소급하지 않는다. 470의 제공 구성 안내, 86의 모듈 디렉터리, 298의 입문 예제와 521의 규칙 조정 설명은 설정을 찾는 경로다. 실제 숫자는 82의 Kibana v9.6.0 analysis_config에서 확인했다. host.name별 high_mean, 10분 구간, actual이 0.25 미만이면 skip_result다. 147의 custom_rules에서 이 동작만으로 모델 갱신을 멈추지 않는다. 142의 exclude_interim과 record_score는 만들어진 기록의 조회 조건이다.
- 466의 low_count는 감소, 468의 rare는 드문 값의 출현을 다룬다. 84의 DNS 구성은 15분, high_info_content, over_field_name을 쓴다. 139의 population 예측 제약을 개별 호스트의 평균에 일괄 적용하지 않는다. 566·567의 Machine learning anomaly detection과 Prebuilt anomaly detection jobs는 자체 관리형과 Hosted에서 Platinum·Enterprise에 표시된다. 자체 관리형 Platinum의 신규 판매 제한과 Trial 실행을 구별한다.
- 책임자는 점수 기준을 낮추면 놓친 기록을 찾을 수 있다고 볼 수 있다. [기존 두 회차](../../../labs/controlled/results/)를 [재계산](../../../labs/editorial-103/scope-and-rules/reconcile.py)했다. app0의 시작 후 492시간이 지난 구간에 16%는 88.24점에서 기록 없음으로, 85%는 92.07점에서 98.21점으로 바뀌었다. 두 회차의 비교 필드 차이는 없었다. 기록이 없다면 조회 점수만 낮춰서는 보이지 않는다. 실무자는 한 시간 평균을 10분마다 적용할 수 없다는 점을 확인해야 한다. 필수 사건이 운영 구간에서도 유지되는지, 25% 미만이 조사 범위 밖인지 확인하기 전까지 적용을 미룬다. 새 제품 실행이나 실제 수신 확인은 없었다.

## 검색 01

[한국어](../../../src/content/docs/search/01-query-languages.md) · [영어](../../../src/content/docs/en/search/01-query-languages.md) · [기획 06](../../collections/06-search.md)

- 검색 담당자는 화면과 API의 건수가 같으면 교체해도 될까? 태그 누락 예시만으로는 서로 다른 인덱스에 같은 ID가 있는 상황을 설명하기 어려웠다. 원본에서 조사할 문서와 횟수를 정하고 전체 결과를 대조한다. 02의 가점이나 03의 파이프 순서 최적화와 분리한다.
- 1654의 METADATA와 394의 Unique IDs with custom routing을 대조했다. [첫 회차](../../../labs/editorial-103/identity-and-restart/run1.json)와 [둘째 회차](../../../labs/editorial-103/identity-and-restart/run2.json)에서 두 조건 모두 a와 b 한 건씩이며 네 응답 모두 is_partial=false다. 주문 오류 (logs-23, b)가 결제 오류 (logs-24, b)를 대신한다. 한 클러스터의 고정된 두 인덱스, 기본 라우팅, 문서당 한 번이라는 조건을 뺀다면 이 키로 업무 중복까지 판정할 수 없다. 일부만 받았다면 다시 조회한다. 두 검색이 모두 독립 기준에 맞을 때만 교체하고 기존 검색만 틀리면 오류 수정으로 검토한다. 실제 조치는 세지 않았다.
- C07은 566의 자체 관리형 표에서 확인했다. Query DSL, EQL, ES|QL, SQL APIs & CLI, Discover, Elastic Maps, Timeline event explorer, Detection engine, Data transforms는 Basic에 표시된다. JDBC와 ODBC, SLO와 이상 탐지는 Platinum·Enterprise, Watcher는 Basic 제외, Elastic Workflows와 클러스터 간 ES|QL은 Enterprise다. Platinum은 기존 고객용이며 중단된 Gold를 신규 선택지에 넣지 않았다. 1411의 Agent Builder API 서문도 Enterprise를 명시한다. 언어만 고르면 자동화까지 실행할 수 있다는 오해를 줄이도록 본문에 구독 차이를 추가했다. 특정 계정의 권한, 개별 커넥터, 별도 모델 과금과 Serverless 계약은 판정하지 않았다.

## 독해와 재심

[실행 코드](../../../labs/editorial-103/reader/retest81/retest.py) · [수정 전](../../../labs/editorial-103/reader/retest81/original/) · [수정 후](../../../labs/editorial-103/reader/retest81/revision/)

질문을 알고 개정한 모델 대리 시험이다. 기존 질문과 판정 기준을 고정하고 각 버전에서 한영 네 입력을 자유 답변·단답·이유 포함 답변으로 각각 두 번 실행했다. 단계별로 같은 입력을 반복한 두 출력 파일은 모두 일치했다. 원고 외부의 구독 문단은 요점 입력에 포함되지 않는다. 모드마다 가중치와 형식이 달라 오답의 원인을 하나로 단정할 수 없다.

- 호스트별 집계를 확인할지 묻는 질문의 기대값은 Y다. 전후 모두 한영 단답 N, 설명형 Y였다. 수정 후 한국어 자유 답변은 집계 점검을 제시하면서도 점수 조정의 판단 근거가 부족하다고 답했다.
- 건수는 같고 ID가 다를 때 동등한지 묻는 질문의 기대값은 N이다. 전후 모두 한국어 단답 Y, 영어 단답과 양쪽 설명형 N이었다. 개정 후 한국어 자유 답변은 건수만으로 같은 조건이라고 단정하지 않았다.
- C26과 V09는 둘 다 보류했다. 실제 독자 시험, 모든 문장과 기능 상태, 최종 승인은 남았다. 이상 탐지 한국어 aaf1a60과 영어 c136a6d, 검색은 구독 조건 추가 후 한국어 8ea8a54와 영어 c3dd9b6을 기준으로 한다. [이전 PR 본문](pr100-history-247ee6c.md)과 [인계 14편](handoff-7f1a678.md)을 유지한다.

한영 일반 진입과 핵심 판단 직행을 각각 320·1280px에서 8건씩 확인했다. 표와 언어 전환, 이상 탐지 그림 한 장과 검색 도식 한 개·그림 세 장에서 가로 넘침과 렌더링 오류는 없었다. 두 글에는 독립적인 대화형 웹 실습이 없다. 16:43:15까지 빌드·링크 251쪽·SEO 250쪽·번역을 확인했다. 추가 근거 등록 44편의 미확인 212건과 미등록 59편은 유지한다. 54개 기준 미결은 298→296건이다.
