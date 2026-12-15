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

## 환경

Elastic Cloud Hosted 9.6.0, space `notes-96`. trace 설정은 새 space 기본값 그대로 두었습니다(trace 켜짐, 프롬프트와 응답 기록 꺼짐, 이름 익명화). 오류 시험 agent는 connector를 지정하지 않아 배포 기본 모델로 돌았습니다.

## 실행

`../rag-eval/setup.console`로 space와 매뉴얼 index를 만든 뒤 `error-tests.console`, `queries.console`, `rules.console` 순서로 보냅니다. `queries.console`의 기간 조건(`NOW() - 3 days`, `NOW() - 60 minutes`)은 실행 시점에 맞춰 바꿉니다. 미리 만든 대시보드([Elastic] Agent Builder Overview)는 Stack Management, AI, GenAI Settings의 Agent Builder Traces에서 space별로 설치합니다. space를 지우면 같이 지워집니다.
