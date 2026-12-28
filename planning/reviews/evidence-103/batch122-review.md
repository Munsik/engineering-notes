# 이상 탐지 운영의 수기 요약과 제조 자동화의 문서 범위

2026년 12월 26일 한국 시각 08:14:18 착수. 기준 a8fa52e, PR base 8261b4abce6278db30227b168e53723195e7247f, main bc6c19e99787c8f165ff378e2734b13836afa63e. 서브에이전트 두 명이 한 쌍씩 원본·출처·기본값·문장·수치 대조와 초안 수정을 맡았고 조정자가 수정과 근거를 다시 확인했다. 실험·모델·커밋은 조정자만 실행했다. 한국어 ca7bb9f2f44e422becafaebb5f981dae355fbb9a, 영어 6dcb41ce41d180bd822fc9be30c8a0d4c2157728. [주장별 출처](batch122-sources.tsv) · [기본값·제약 대조](batch122-defaults.tsv) · [문장 전수 대조](batch122-sentences.tsv) · [수치 재집계](batch122-records.tsv) · [독해 재시험](../../../labs/editorial-103/reader/retest122)

## 이상 탐지 06 · 운영

- ECH 9.6.0 경보 실습 요약이 한 차례 실습에서 시각을 직접 적은 것이고 규칙 실행 로그 원본이 없다고 두 언어에 밝혔다. 요약의 `_env.note`가 수기 기록이라고 적고 있고 alert-ingested에 event log나 결과 export가 없다.
- forecast 표 셀의 "이력이 부족하거나 모델 메모리 상태가 좋지 않으면 시작하지 못할 수 있다"는 링크 문서와 검색에서 근거를 찾지 못해, 조정자가 확인한 [forecast API](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-ml-forecast)의 "The job must be open when you create a forecast; otherwise, an error occurs"에 맞춰 "닫힌 job에 요청하면 오류가 난다"로 바꿨다.
- **C21·42·43·44·45 확인.** 외부 링크 36개가 모두 HTTP 200이고 리다이렉트가 없으며 링크한 주장마다 근거 구절을 인용했다. 고정 SHA의 tree·blob이 있고 main 링크 replay 파일이 HEAD와 같은 blob이다. 오프라인 검사(restart-and-tools, arrival-and-delivery check·historical, identity-and-restart, operations-check)와 별도 파서를 두 번씩 돌려 바이트까지 같았다. 저장 기록의 재계산이며 새 실행이 아니다. 본문 수치가 모두 기록과 맞고 기록 없는 관측값을 찾지 못했다. 글은 Kibana Classic Alerting으로 범위를 밝힌다.
- **C12·C13은 보류한다.** ECH 실습이 한 번이고 로컬 replay는 한 클러스터의 두 job이라 독립 환경 비교가 아니다. ECH 결과는 요약만 있다.
- **C26은 보류한다.** 한영 요점의 결정(datafeed가 다시 실행 중이어도 장애 구간 처리를 모르면 정상 인계 금지), 사례(두 job 한 시간 합계 12건, 한쪽 00:15 0건·00:20 2건), 첫 기록(구간별 원본 건수와 확정 버킷 처리 건수 대조), 전환 조건(처리 확인 뒤 연속 일치 횟수, 경보가 열리면 수신처 대조)은 같다. 기대 N인 전이 질문에 31b 설명형은 한영 N이지만 31b 단답이 영어에서 개정 전후 두 회차 모두 U였다. 요점을 모델 답에 맞추려 고치지 않는다.
- V04 · 정의(API·문서 제약), 구현(ECH·로컬 관측), 효과 주장(없음)을 나누고 버전·배포·구독을 남겼다. V05는 ECH 시험과 replay에 사전 계획이 없어, V07은 경보 규칙 화면의 버전·촬영 기록이 커밋 메시지에만 있어, V09는 C26과 같은 이유로 보류한다.

## 이상 탐지 09 · 제조 AIOps

- 근거가 부족한 일반화 다섯 곳을 문서 범위로 좁혔다. trace와 transaction의 "대부분 1:1"은 요청마다 transaction 하나로 처리할 때로, APM이 `grouping_key`로 오류를 묶는다는 설명은 오류 문서에 `error.grouping_key`·`grouping_name`이 있다는 사실로, 편집기에서 payload를 복사한다는 설명은 alert 문서 형태가 rule 유형에 따라 다르다는 Alert triggers 구절과 시험 alert의 `event.alerts` 경로 확인으로 바꿨다. Workflows가 Task Manager에서 실행된다는 문장은 공식 문서에서 확인하지 못해 alert rule로 한정하고 그 사실을 적었다.
- "대기 중 실행이 어떻게 계산되는지 문서에 없다"는 틀린 설명이었다. 조정자가 [Workflow settings](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/settings)의 "When the first run reaches a terminal state, the oldest queued execution is promoted"와 timeout이 `waitForInput` 대기를 포함한다는 구절을 확인했고, 본문은 종료 전인 사람 응답 대기 실행이 다음 alert를 밀 수 있다고 적는다.
- 저장 기록이 labs와 planning 어디에도 없는 9.5.5 메모리 추정값(H1 29mb, L1 491mb)을 지우고 128mb·256mb 한도와 대조하는 절차만 남겼다. ECH 버전과 데이터 노드 네 개가 lab README에만 있고 ML 응답에는 없다고 밝혔다. 응답자가 보이지 않는 원인을 저장한 projection이 `response.approved`만 남겼고 시험 YAML의 승인 단계에 설비 ID가 없다는 기록대로 고쳤다.
- **C21·42·43·44·45 확인.** 외부 링크 77개가 모두 HTTP 200이다. 고정 SHA 경로 12개가 모두 있고 11개가 HEAD와 같다(lines-and-handlers tree는 이후 파일이 늘었다). 고정 커밋은 아직 main에 없어 병합 뒤 보존을 확인해야 한다. 수치를 두 번씩 재계산해 바이트까지 같고 모두 원본과 맞았다. 오프라인 검사 일곱 개와 `node mes.mjs`를 두 번씩 돌려 같았다. 구독표의 등급 열은 아이콘을 자동으로 읽지 못해 12월 25일 대조를 재사용했다. 자동 정지를 하지 않고 재시작을 사람 승인 뒤로 두는 설계라 자동화 안전을 과장하지 않는다.
- **C12·C13은 보류한다.** A2 ML 시험은 같은 입력을 두 job에 넣은 것이고 독립 배포 비교가 아니며 환경 원본이 없다. 일부 값이 README에만 있고, targets-and-routing README가 적은 fresh1/2.log와 실제 파일 run1/2.log가 다르며, 세 lab에 계획 파일이 없다.
- **C26은 보류한다.** 한영 요점의 결정(현장 책임자가 자동화 조치와 대상 설비를 먼저 정함), 사례(완료된 승인 네 건 중 두 건 거절), 첫 기록(같은 15분 MES 원장의 새 생산 실적), 전환 조건(승인 없으면 요청 금지, 거절 뒤 요청이 나가면 자동 조치 중지, 응답이 없으면 재시도 보류)은 같다. 기대 Y인 전이 질문에 31b 설명형이 한국어 Y·영어 N, 31b 단답이 한국어 U·영어 N으로 개정 전후 두 회차 같았다. 영어 설명형은 "The plant supervisor decides ..."를 인용하고 N으로 답했다. 영어 전이 질문은 "plant owner"이고 본문·요점은 "plant supervisor"라 질문 도구의 역할 이름이 다르다. 측정 도구를 이번 회차에 바꾸지 않고 원인 후보로 남긴다.
- V04는 ECH 9.6.0 환경이 README 기록에 의존하고 구독 등급 열을 다시 읽지 못해, V05는 세 lab에 사전 계획이 없어, V07은 화면의 배포·버전 기록이 없어, V09는 C26과 같은 이유로 보류한다.

## 독해

[retest122](../../../labs/editorial-103/reader/retest122) 개정 전후 각 두 회차, 네 형식과 31b 단답 진단. 개정 전 측정은 서브에이전트 수정과 분리된 깨끗한 worktree에서 했다. 요점을 바꾸지 않아 개정 전후 출력이 바이트 단위로 같았다.
