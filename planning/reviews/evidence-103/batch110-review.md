# 노이즈 예외의 되돌리기 조건과 쿼리 언어 기능표의 출처

2026년 12월 25일 한국 시각 21:16:53 착수. 기준 800637722c42bbd398ebd9be27669c7a09592d3e, PR base 8261b4abce6278db30227b168e53723195e7247f, main bc6c19e99787c8f165ff378e2734b13836afa63e. 서브에이전트 두 명이 한 쌍씩 출처·기본값·문장·수치 대조와 초안 수정을 맡았고 조정자가 수정과 근거를 다시 확인했다. 실험·모델·커밋은 조정자만 실행했다. 한국어 08a97d6ca454ca0e77fc08e1d2f089a22286f73c, 영어 10f199ad16023aba712f3bc649d216a5db5af1eb. [주장별 출처](batch110-sources.tsv) · [기본값·제약 대조](batch110-defaults.tsv) · [문장 전수 대조](batch110-sentences.tsv) · [수치 재집계](batch110-records.tsv) · [독해 재시험](../../../labs/editorial-103/reader/retest110)

## 이상 탐지 05 · 노이즈와 예외

- 표의 model snapshot revert 행 "job을 닫고 실행"은 링크한 revert API 페이지에 근거가 없었다. [Reverting to a model snapshot](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-reverting-model-snapshot)의 "you can use the revert model snapshots API. In this case, you need to manually close the corresponding job before reverting"에 맞춰 API 경로의 조건으로 좁히고 두 언어에 연결했다. Kibana 화면 경로에는 이 조건이 적혀 있지 않다. 같은 URL은 [sources](sources.tsv) 1788번이다. `revert-and-context` 실습은 닫힌 job만 되돌려 이 조건을 시험하지 않는다.
- 영어의 `exclude_frequent` "Unavailable for rare functions"는 rare 함수 문서의 "should not be used in conjunction with exclude_frequent"보다 강해 "Do not use it with rare functions"로 고쳤다. 한국어는 이미 문서와 같았다.
- **C21·42·43·44 확인.** 외부 URL 34개(본문 43곳)가 모두 HTTP 200이고 리다이렉트가 없다. 고정 SHA 링크 8개가 있고 main 링크는 없다. 기본값·제약·기능 단계·구독 31건과 한국어 사실 문장 75행을 대조했다. 수치 16건을 저장 원본에서 두 번 다시 계산해 일치했고 오프라인 검사 여섯 개를 두 번씩 통과했다. Docker를 띄우는 calendar `compare.py`는 실행하지 않고 원본 jsonl을 직접 재계산했다. "한국은 DST가 없어서"는 일반 사실로 두었다.
- V04 · 정의·의무(API 권한·필드), 구현 동작(9.6.0 실험), 문서 권고를 나눴고 탐지 성능 개선 같은 효과 주장이 없다. 효과 문장이 생기면 다시 심사한다.
- **C26·V09는 보류한다.** 한영 요점의 결정, 사례(점검 중 주문 서버와 점검 밖 배치 서버 장애), 첫 기록(필터 ID와 항목), 전환 조건(철회·보류)은 같다. 기대 Y인 전이 질문에 gemma4:latest 제한 응답은 한영 Y, 자유 단답은 한영 N이었고 31b 설명형은 한영 U였다. 31b 진단은 영어 Y, 한국어 U로 두 회차 모두 같았다. 105회차 판정 방법의 조건(31b 일치)을 충족하지 못한다. 모델 답을 바꾸려고 요점 문장을 고치지 않았다.
- V07은 그림 두 장이 Kibana 화면(제3자 UI)이고 `job-rule.jpg`에 보이는 값의 출처를 대조하지 못해 보류한다. 두 그림은 9.5.5 시기 커밋에서 추가됐다. V05는 ECH 75·90 비교와 로컬 h12 비교의 실행 전 기대 기록이 없어 보류한다.

## 검색 01 · 쿼리 언어

- 기능표의 근거를 보강했다. Discover 행에 KQL 문서를 연결했다. Dashboard 행은 대시보드 검색창의 Lucene 지원을 보여 주는 문서를 찾지 못해 기본 KQL로 좁혔다. Security 행에는 [Threshold](https://www.elastic.co/docs/solutions/security/detect-and-alert/threshold), [Indicator match](https://www.elastic.co/docs/solutions/security/detect-and-alert/indicator-match), [New terms](https://www.elastic.co/docs/solutions/security/detect-and-alert/new-terms) 문서를 연결했다. 세 문서 모두 `Uses "kuery" or "lucene"`을 적는다([sources](sources.tsv) 1789~1791번).
- SLO 행은 대상 문서를 고르는 query filter가 KQL이라는 범위로 좁혔다. custom query의 good·total 쿼리는 문서가 언어를 명시하지 않는다. Watcher 행에 Serverless 미지원을 밝혔다. Watcher 문서의 적용 대상은 Elastic Stack뿐이다. `esql.query.settings.time_zone`에는 문서 배지 "Generally available since 9.6"에 맞춰 9.6 이상 조건을 붙였다.
- 비교 함수에 모의 응답을 넣은 시험은 원 기록을 저장소와 작업 로그에서 찾지 못했다. 고정된 [`language.py`](https://github.com/Munsik/engineering-notes/blob/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665/labs/replay/language.py)의 `compare()`가 순번만 저장하고 SQL 응답의 `cursor`만 검사한다는 코드 사실로 두 언어를 좁혔다. 오프라인 재현을 새 시험 결과로 세지 않았다.
- **C21·42·43·44 확인.** 본문 외부 링크 78곳(앵커를 뺀 URL 60개, 이번에 더한 3개 포함)이 모두 HTTP 200이고 리다이렉트가 없다. 기능표 12행과 첫 표 7행의 모든 셀을 상태·버전·Serverless 배지와 구독표까지 대조했다. 고정 SHA 9개가 있다. main 링크 경로는 main과 HEAD의 차이가 `labs/replay/check_articles.py`뿐이고 본문과 모순되지 않는다. 수치 기록 12건을 두 번 재계산해 일치했다.
- **C26 확인.** 한영 요점의 결정(건수만으로 교체하지 않기), 사례(`(logs-23, b)`가 `(logs-24, b)`를 대신함), 첫 기록(원본의 대상과 대상별 조치 횟수), 전환 조건(일부 결과면 보류, 두 검색이 원본과 일치해야 동등)이 같다. 기대 N인 전이 질문에 31b 진단이 한영 N으로 두 회차 같았고 31b 설명형과 gemma4:latest 자유 단답도 한영 N이다. gemma4:latest 제한 응답은 한국어 Y, 영어 U로 기대와 달라 기록으로 남긴다.
- V04 · 구독표·API 기본값(정의·의무), EQL·ES|QL·라우팅 동작(구현), 효과 주장 없음을 나눴다. V09 · 위 C26 근거와 추가 응답(원본 로그의 대상·조치 횟수 대조, 일부 결과의 보류)이다. 모델 대리 독해이며 실제 독자는 미확인이다.
- V07은 그림 세 장이 Kibana 화면(제3자 UI)이라 보류한다. V05는 9.5.7 건수 표가 1회 기록이고 언어 비교의 사전 계획 문서가 없어 보류한다.

## 독해

[retest110](../../../labs/editorial-103/reader/retest110) 개정 전후 각 두 회차, 네 형식과 31b 단답 진단. 개정 전 측정은 서브에이전트 수정과 분리된 깨끗한 worktree에서 했다. 요점을 바꾸지 않아 개정 전후 출력이 바이트 단위로 같았다.

## 반영

기록 커밋이 `git diff --check`(이전 PR 본문 끝의 빈 줄)로 만들어지지 않은 채 원고 두 커밋만 먼저 push됐다. 빈 줄을 지우고 기록 커밋을 따로 push했다. 강제 push는 없다.
