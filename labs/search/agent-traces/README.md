# Agent Builder trace 관측과 알림 실험

[11. Agent 실행을 trace로 관측하고 알림 걸기](https://munsik.github.io/engineering-notes/search/11-agent-traces/)에 쓴 실험입니다. [`../rag-eval/`](../rag-eval/)의 실행으로 쌓인 trace와, 일부러 실패시킨 agent 실행의 trace를 공식 문서의 ES\|QL 알림 예제로 확인합니다.

## 파일

| 파일 | 내용 |
| --- | --- |
| `error-tests.console` | space 설정 확인, 실패하는 ES\|QL tool 두 개와 agent 하나, 실패 세 가지(없는 index, 정수 자리에 문자열, 없는 connector)를 converse API로 다섯 번 |
| `queries.console` | span 종류별 건수, 대화별 토큰, 전체 토큰, agent 오류율, tool별 오류, trace 하나의 span 구성 |
| `rules.console` | tool 오류와 대화별 토큰 rule(ES\|QL, `groupBy: row`, action 없음), rule 실행 기록과 alert 문서 확인 |
| `cleanup.console` | 이 폴더에서 만든 객체 삭제 |
| `results/ech-9.6.0.json` | 실측 결과와 환경 |

## 실패 건수와 경보 조건

원본 요약의 “catches the missing-index case (2)”는 임계값 적용 전 보이는 두 오류를 가리킵니다. [공식 예제](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/create-alerts)의 `failures > 5`에는 두 건이 걸리지 않습니다. 등록한 [두 규칙](rules.console)은 각각 `failures > 0`, `total_tokens > 100000`을 썼습니다. 인자 오류 두 대화 중 후자의 조건에 맞는 것은 117,721개를 쓴 한 건입니다. 48,859개를 쓴 대화는 빠집니다. 오류 수를 별도로 계산해도 마지막 필터가 토큰만 비교하면 결과는 같습니다.

[로컬 9.6.0에서 검산한 조건](../../editorial-103/trace-thresholds/)과 ECH에서 실행한 규칙은 분리했습니다. `python3 -B verify_recheck.py`로 설정과 보관 자료를 확인하고, `python3 -B ../../editorial-103/trace-thresholds/replay.py`로 합성 입력에 대한 두 회차의 결과를 대조할 수 있습니다.

## 기존 경보 재검산

2026년 12월 19일에 [읽기 전용 쿼리](recheck.console)로 기존 기록을 다시 집계했다. [결과](results/recheck-9.6.0.json)는 Console에서 확인한 집계값만 옮겼다. 재검산에는 기존 실험의 경보 문서와 이벤트 로그를 읽을 권한이 필요하다. 내부 인덱스 이름은 9.6.0 시험 환경에 한정된다. 규칙을 새로 만들거나 정리 절차를 실행할 필요가 없다.

- UTC 00:46~00:52에 실행 5회, 신규 1회, 활성 5회가 각 규칙에서 확인됐다. 00:46~01:43에는 도구 53회, 대화 토큰 54회 활성 기록과 각각 복구 1회가 남았다. 구간의 끝은 제외했다.
- 경보 문서의 종료 시각과 복구 이벤트의 기록 시각은 서로 다른 필드다. 두 차이는 987 ms와 1,001 ms다. 경보 발송 지연을 측정한 값으로 쓸 수 없다.
- 조회 가능한 실험 스트림에는 로그만 있었다. [정리 절차](../rag-eval/cleanup.console)에는 trace 스트림 삭제가 포함되지만 실제 삭제 사유는 확인하지 못했다. 로그 20건을 모델 호출 수나 토큰 수로 환산하지 않는다.
- `python3 verify_recheck.py`는 새 집계와 당시 요약의 공통 필드를 대조한다. 기존 JSON의 `normal_runs_3_days.per_conversation`은 정상 표본 여부를 확인할 수 없어 정상 대화의 기준값으로 사용하지 않는다.

## 환경

Elastic Cloud Hosted 9.6.0, space `notes-96`. trace 설정은 새 space 기본값 그대로 두었습니다(trace 켜짐, 프롬프트와 응답 기록 꺼짐, 이름 익명화). 오류 시험 agent는 connector를 지정하지 않아 배포 기본 모델로 돌았습니다.

## 실행

`../rag-eval/setup.console`로 space와 매뉴얼 index를 만든 뒤 `error-tests.console`, `queries.console`, `rules.console` 순서로 보냅니다. `queries.console`의 기간 조건(`NOW() - 3 days`, `NOW() - 60 minutes`)은 실행 시점에 맞춰 바꿉니다. 미리 만든 대시보드([Elastic] Agent Builder Overview)는 Stack Management, AI, GenAI Settings의 Agent Builder Traces에서 space별로 설치합니다. space를 지우면 같이 지워집니다.
