# 경보 실험의 단일 회차와 수집 출력 보장의 문서 범위

2026년 12월 26일 한국 시각 07:45:50 착수. 기준 f5d00c9, PR base 8261b4abce6278db30227b168e53723195e7247f, main bc6c19e99787c8f165ff378e2734b13836afa63e. 서브에이전트 두 명이 한 쌍씩 원본·출처·기본값·문장·수치 대조와 초안 수정을 맡았고 조정자가 수정과 근거를 다시 확인했다. 실험·모델·커밋은 조정자만 실행했다. 한국어 b0db15f002903fae25bb5603e9a9a783ca2b8936, 영어 61ca5d15d6f344e7aa2642b03bfa18a2f74ef9c8. [주장별 출처](batch121-sources.tsv) · [기본값·제약 대조](batch121-defaults.tsv) · [문장 전수 대조](batch121-sentences.tsv) · [수치 재집계](batch121-records.tsv) · [독해 재시험](../../../labs/editorial-103/reader/retest121)

## 탐지 01 · 믿을 수 있는 경보

- ECH 9.5.5 실험이 2026년 11월 30일에 한 번 실행한 기록이라고 두 언어에 밝혔다. 조정자가 결과 파일 `_env`의 `date`와 `t0_utc` 07:17:31을 확인했다. 도식 ④의 "정지/disabled"는 룰 실행 자체를 멈추는 기능이라 알림만 누르는 snooze로 바꿨다. flapping 경보의 회복 지연 문장에 [view-alerts 문서](https://www.elastic.co/docs/explore-analyze/alerting/alerts/view-alerts)를 연결했고, 조정자가 "A flapping alert changes to recovered when the rule's conditions are unmet for a specific number of consecutive runs" 구절을 확인했다. 문서에 없는 "flapping 필터"를 "flapping 상태인 alert 확인"으로 좁혔다.
- 로컬 9.6.0 고부하 표본이 16·14개로 줄어든 원인을 "실행 지연"에서 생성기의 요청과 중간 조회 시간으로 고쳤다. 근거는 `notify.py` 루프 구조다. 영어의 후속 시험 수를 한국어 "두 차례"에 맞췄다.
- **C21·42·43·44·45 확인.** 외부 링크 18개가 모두 HTTP 200이고 기존 17개 페이지 해시가 batch90 기록과 같다. flapping 기본값 20/4와 한계 2~20, 룰 API 필드 이름을 Kibana v9.5.5·v9.6.0 태그 소스에서 확인했다. 수치 32건을 두 번씩 재계산해 바이트까지 같고 본문과 모두 맞았다. 오프라인 검사(`check.py`, `trial.py`, `recount.py`)를 두 번씩 통과했고 Docker를 띄우는 `compare.py`는 실행하지 않았다. 보안 v1.4 관점의 공격 절차·자격 증명·고객 정보는 없다.
- **C12·C13은 보류한다.** 9.5.5 본 실험이 한 번이고 생성 문서·event log 행·Alerts 원본 없이 집계만 남았다. host-c 07:29·07:33 평균이 계획한 구간 경계와 약 15초 어긋난 원인은 원본이 없어 확인하지 못했다. `run_in_kibana.js` 주석(6-7분)과 코드(6~8분)의 차이는 labs 파일이라 남긴다.
- **C26 확인.** 한영 요점의 결정(통지가 빠지면 마지막 확인 단계부터 추적), 사례(룰 실행 34번 성공·Webhook 6번 실패, 재시도 여부를 몰라 누락 통지 수 미확인), 첫 기록(수집 담당의 검색 가능 시각과 룰 담당의 실제 실행 시각 대조), 전환 조건(실행 이력이 없으면 룰 담당, 경보가 열렸으나 수신 기록이 없으면 통지 담당, 필수 경로마다 수신 기록이 있어야 전달 성공)이 같다. 기대 Y인 전이 질문에 31b 단답·설명형이 한영 Y로 개정 전후 두 회차 같았다. gemma4:latest 제한 응답은 영어 N으로 다르다.
- V04 · 정의(문서 기본값·기능 단계), 구현(9.5.5·9.6.0 관측), 효과 주장(없음)을 나눠 버전·배포를 남겼다. V09 · C26과 같은 근거이고 320·1280px 한영 화면을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다. V05는 9.5.5 실험이 한 번이고 원본이 없어, V07은 캡처 두 장의 배포·버전 기록이 따로 없어 보류한다.

## 수집 03 · 빠짐없는 수집

- at-least-once 문장을 [Deduplicate data](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-deduplication)가 다루는 Beats로 한정하고, Agent [Logstash 출력](https://www.elastic.co/docs/reference/fleet/logstash-output)의 `max_retries`(기본 3) 뒤 이벤트가 대개 버려진다는 구절을 더했다. 한국어에 영어처럼 429 재시도의 무작위 지연을 더했다. Kafka 기본 ack를 [Agent Kafka 출력](https://www.elastic.co/docs/reference/fleet/kafka-output)의 `required_acks: 1`과 [Kafka 문서](https://kafka.apache.org/41/configuration/producer-configs/)(1803번)의 `acks=1` 손실 조건으로 받쳤다.
- 기록에 없던 stream `id` 형식과 "(lab 확인)"을 지우고 Fleet 시험 6·5단계만 남겼다. 조정자가 같은 표의 "처음부터 다시 읽음"을 [filestream 입력 참조](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-filestream)의 "may cause data duplication"에 맞춰 "중복이 생길 수 있음"으로 좁히고 링크를 달았다. `take_over`는 입력 참조가 beta, 이전 안내가 GA로 표시해 두 문서가 다르다고 적었다. 자동 업그레이드에 Stack 9.1 이상, 내장 알림에 Stack 9.2 이상을 더했다. 공식 근거가 없던 "Fleet Server가 멈춰도 데이터 전송은 계속된다"를 [Fleet Server](https://www.elastic.co/docs/reference/fleet/fleet-server)의 제어 계층 역할로 좁히고 데이터 전송은 시험하지 않았다고 적었다. 3초 응답 대기가 시험 설정이고 기본값이 아님을 밝혔다.
- 서브에이전트가 본문에 남긴 "확인 필요" 표기 세 곳은 조정자가 독자용 문장(문서에서 확인하지 못함, 두 문서의 단계가 다름, 시험하지 않음)으로 바꿨다.
- **C21·42·43·44·45 확인.** 링크한 페이지 41개가 모두 HTTP 200이고 리다이렉트가 없다. 고정 SHA 16개가 HEAD와 같은 객체이고 main 링크 4개가 열린다. 조정자가 Kafka `required_acks` 기본값, Kafka `acks=1` 손실 구절, Logstash 출력 `max_retries`, Fleet Server control plane 구절을 다시 열어 확인했다. 오프라인 검사와 재계산을 두 번씩 돌려 바이트까지 같고 본문 수치가 기록과 모두 맞았다. filestream 문서의 1024바이트 미만 파일 설명이 페이지 안에서 엇갈리지만 본문은 그 값에 기대지 않는다.
- **C12·C13은 보류한다.** Fleet 출력 시험이 한 번이고 API 원 응답이 없다. Fleet 시험 환경은 README와 스크립트 주석에만 있고 Kafka 409의 원 응답이 없다.
- **C26 확인.** 한영 요점의 결정(다음 수집기를 멈추기 전에 송신 목록과 저장 기록의 빠진 순번 대조), 사례(초당 500건 정지 시험에서 4,000개 모두 저장, 130개 두 번 저장, 정상 종료 10회 중복 없음), 첫 기록(적체 해소와 마지막 쓰기 반영 뒤 같은 구간의 누락·초과 사본을 따로 계수, 소스·실행별 대조), 전환 조건(송신 목록이 없거나 누락이 남거나 차이를 설명할 수 없으면 정지 보류)이 같다. 기대 Y인 전이 질문에 31b 단답·설명형이 한영 Y로 개정 전후 두 회차 같았다. gemma4:latest 제한 응답은 한국어 N으로 다르다.
- V04 · 정의(출력·입력 문서), 구현(시험 관측), 효과 주장(없음)을 나누고 기능 단계·버전 조건(9.1·9.2)·문서 간 단계 차이를 출처와 함께 남겼다. V09 · C26과 같은 근거이고 320·1280px 한영 화면을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다. V05는 과거 실험에 사전 기대값이 없고 장애·PQ 복구를 실행하지 않아, V07은 캡처의 버전이 커밋 메시지와 README로만 암시돼 보류한다. 기준 상자의 확인일(12월 25일)은 값 변동이 없어 바꾸지 않았다.

## 독해

[retest121](../../../labs/editorial-103/reader/retest121) 개정 전후 각 두 회차, 네 형식과 31b 단답 진단. 개정 전 측정은 서브에이전트 수정과 분리된 깨끗한 worktree에서 했다. 요점을 바꾸지 않아 개정 전후 출력이 바이트 단위로 같았다.
