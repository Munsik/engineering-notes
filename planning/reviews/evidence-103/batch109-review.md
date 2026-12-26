# 작업 규모의 구독 근거와 파싱 위치의 처리 범위

2026년 12월 25일 한국 시각 20:53:47 착수. 기준 490a64d6de87fa63725478101d1517937bae9467, PR base 8261b4abce6278db30227b168e53723195e7247f, main bc6c19e99787c8f165ff378e2734b13836afa63e. 서브에이전트 두 명이 한 쌍씩 출처·기본값·문장·수치 대조와 초안 수정을 맡았고 조정자가 수정과 근거를 다시 확인했다. 실험·모델·커밋은 조정자만 실행했다. 한국어 91e2e3cd22713d54622ddffc4350f6a0dc96e57e, 영어 70f1fb46b3af0196da3397d4827069b89be12041. [주장별 출처](batch109-sources.tsv) · [기본값·제약 대조](batch109-defaults.tsv) · [문장 전수 대조](batch109-sentences.tsv) · [수치 재집계](batch109-records.tsv) · [독해 재시험](../../../labs/editorial-103/reader/retest109)

## 이상 탐지 03 · 메모리와 규모

- **C13.** 본문 수치 13개를 저장 원본에서 두 번 다시 계산해 일치했다. 모두 기존 원본의 재집계이며 새 실행은 없다. contracts·lazy verify, scope check, limits compare와 `--fed`, cap check·memory-check, repeat-96 verify.mjs를 각 두 번 돌려 통과했다. Docker를 띄우는 collector compare.py는 실행하지 않고 원본 jsonl을 직접 재계산했다.
- 구독표에서 근거로 든 "Machine learning anomaly detection" 행은 Elastic Security(SIEM) 절의 행이었다. 머신러닝 절의 Anomaly detection 항목(Single metric and multi-metric 등)으로 바로잡았다. 두 표 모두 Platinum·Enterprise라 결론은 같다.
- 영어의 "What if only one host changes?"는 한국어 "일부만"과 아래 표(두 대가 바뀌는 행)와 맞지 않아 "some hosts"로 고쳤다.
- 집계 데이터 피드에서 레코드를 집계 후 단위로 센다는 문장은 링크가 없었다. 집계 문서의 "the anomaly detection job expects to receive aggregated input"을 두 언어에 연결했다. 같은 URL은 [sources](sources.tsv) 289번이다.
- **C21·42·43·44 확인.** 외부 URL 21개가 모두 HTTP 200이다. 고정 tree 6개가 있고 main 링크 경로는 main과 HEAD가 같다. 사실 문장 약 57개와 기본값·제약·기능 단계 21건을 현재 문서와 대조했다.
- V04 · 정의·의무(권한, 필드), 구현 동작(9.6.0 실험 5종과 ECH 1종), 문서 권고(scale 지침)로 나눴다. 메모리 증감은 API 추정값과 실험 관측값으로만 서술하고 성능·탐지 효과 주장이 없어 대조할 연구 주장이 없다. 효과 문장이 생기면 다시 심사한다.
- V07 · 입력은 모두 합성 데이터이고 이미지와 제3자 화면이 없다. 실험 JSON의 식별자는 폐기한 격리 노드의 값이다.
- V09 · 이전 보류 사유는 자유 응답에서 보류 조건이 빠진 것이었다. 이번 두 회차의 한국어 추가 응답은 재생 전후 호스트 목록과 예상·처리 건수 대조, 적용 한도·최고치를 모를 때의 보류를 모두 답했다. 영어도 같은 기록을 첫 확인으로 꼽았다. 영어 자유 단답 하나만 U이고 31b 진단은 한영 N이다. 모델 대리 독해이며 실제 독자는 미확인이다.
- V05는 ECH 16mb 실험의 사전 기대 기록을 찾지 못해 보류한다.

## 수집 02 · 어디서 파싱할까

- `elastic_integration` 필터가 처리한 이벤트에 Elasticsearch가 같은 pipeline을 다시 돌리지 않는다는 문장은 필터 문서의 "Events that are successfully handled by their ingest pipeline will have [@metadata][target_ingest_pipeline] set to _none"에 맞게 처리에 성공한 이벤트로 한정했다.
- 업그레이드 뒤 타입 충돌 문장에서 "data view에서 field conflict로 보입니다"는 공식 근거를 찾지 못했다. 조정자가 새 타입에 맞지 않는 값의 failure store 경로와 backing index 간 타입 차이로 좁혔다. 필드 한도 문장은 "업그레이드 자체가 실패"를 빼고 `Limit of total fields` 오류 범위로 좁혔다.
- **C21·42·43·44 확인.** 외부 링크 35개가 모두 HTTP 200이고 링크 문장 36곳의 근거 문구를 찾았다. 고정 커밋 링크 7개는 HEAD와 같다. main 링크 4개는 main과의 차이가 `check_articles.py` 하나이고 본문과 모순되지 않는다. 기본값·제약 29건을 대조했다. 통합 패키지 롤백의 구독 등급은 공식 문서가 "certain subscription levels"라고만 적는다. 본문은 9.6.0 코드의 Enterprise 검사 링크와 구독 확인 안내로 한정한다.
- **C13은 보류한다.** 오프라인 검사 여섯 개와 `editorial-103/verify.py`가 두 번 통과했고 원본 19개 항목을 두 번 재계산해 일치했다. 그러나 재처리 실험(9.5.5·9.6.0)의 항목별 bulk 응답, 실패 문서 `_id`, 문서별 변환 전후 값, 9.5.5 버전 응답, Streams 화면(120·35)의 요청·응답 원본이 없다. 9.6.0 `failure1.json`과 `failure2.json`은 바이트까지 같아 회차를 구분할 값이 없다. 본문은 이 한계를 밝히고 있다. 새 실행으로 과거 원본을 대체하지 않는다.
- V07은 Kibana 화면(`ingest-streams-data-quality.jpg`)이 제3자 UI이고 생성 입력과 요청·응답 원본이 없어 보류한다. V04는 롤백 등급과 dissect 우선 권고의 효과 근거가 없어 보류한다. V05는 재처리 실험의 계획 문서가 없어 보류한다.

## 독해

[retest109](../../../labs/editorial-103/reader/retest109) 개정 전후 각 두 회차, 네 형식과 31b 단답 진단. 개정 전 측정은 서브에이전트 수정과 분리된 깨끗한 worktree에서 했다. 요점을 바꾸지 않아 개정 전후 출력이 바이트 단위로 같았다. 두 글 모두 기대 N이고 이상 탐지 03 영어 자유 단답만 U다.
## 공통 검사

최종 원고로 `npm ci`, 빌드, 링크·SEO·번역 검사, replay 세 검사, editorial-103 열다섯 검사, repeat-96, `references.py`, 탐지 실습, `check_matrix.py`가 종료 코드 0이다. `--require-complete`는 종료 코드 1과 `DRAFT: unresolved criteria remain`으로 끝났다. 미결에 따른 실패이며 다른 오류는 없었다. playwright-core 1.56.1과 Chrome으로 320·1280px 한영 일반 진입 8건(표 마지막 셀, 가로 넘침 0, 요점 링크, 언어 전환)과 `#key-takeaway` 직접 진입 8건(요점이 첫 화면 안, 콘솔 오류 0, 실패한 요청 0, 지연 로딩 그림까지 깨진 그림 0)을 확인했다. 두 글에 조작형 실습은 없다. [위치표](locations.tsv)는 104회차와 같은 증분 방식으로 고쳤다.
