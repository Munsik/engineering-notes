# 재전송 ID의 출처와 이관 수치의 근거

2026년 12월 25일 한국 시각 18:41:54 착수(잠금 18:42:07). 기준 2af5e929db3df5c04060998bf5fee3ce3c78d515, PR base 8261b4abce6278db30227b168e53723195e7247f, main bc6c19e99787c8f165ff378e2734b13836afa63e. ChatGPT Codex에서 Claude Code로 인계받은 첫 회차다. 한 명의 조정자가 두 편을 차례로 검토했다. 병렬 작업은 없었다. main은 B 이후 9개 커밋이 더 있으나 planning과 두 글을 바꾸지 않았다.

[사전 계획](../../../labs/editorial-103/ledger-and-migration/plan.md)은 18:44에 실행 전 기대값과 철회 기준을 적었다. 독해 기준선 18:44:02~18:45:02, 외부 링크 수집 18:45:29, fingerprint 시험 18:50:33~18:51:57, 한국어 7549831b35d070ea68bc18630bda7cc3a8801484, 영어 d6c932fc274889fd3df850160cc04c5f5848bd97, 개정 후 독해 18:58:32~18:59:28. [시험과 재검산](../../../labs/editorial-103/ledger-and-migration/README.ko.md) · [주장별 출처 대조](batch104-sources.tsv)

## 수집 05 · 같은 이벤트에 같은 ID

- 출처 대조. 한영이 같은 외부 링크 39개 URL을 모두 GET해 HTTP 200, 리디렉션 0을 확인했다. 주장 44건 중 40건은 페이지 문장과 일치했다. 네 건을 고쳤다. Agent fingerprint processor 문서에는 `@metadata._id` 예가 없고 기본 대상은 `fingerprint`다. 이 예는 Filebeat 중복 제거 문서로 한정하고 Agent에서의 문서 ID 연결은 확인하지 않았다고 적었다. 9.1 failure store의 링크를 GA 배지가 있는 failure store 문서로 바꿨다. `logsdb 기본값(true)`은 문서 근거를 찾지 못해 실험 index에서 조회한 설정값으로 표현을 줄였다. DLQ input 이벤트가 DLQ에 다시 들어가지 않는다는 문장에 DLQ 문서 링크를 달았다. Agent·Fleet 단계와 failure store 9.2 기본 적용, DLQ 기본값, ES|QL 반환 상한, Data Set Quality beta를 다시 확인했다.
- 새 실행. 로컬 Logstash 9.5.5(output 12.1.6)와 Elasticsearch 9.6.0, 내부 네트워크 두 회차. 세 필드 해시에서 e3은 저장되지 않았고 409 경고 한 줄과 종료 코드 0이 남았다. `seq`를 더하면 저장됐다. e1 재전송은 두 대상 모두 409, rollover 뒤 재전송은 409 없이 새 backing index에 한 건 더 저장됐다. 1·2회차 모두 사전 기대값 (4,1,5,0)·(4,2,5,1)·(5,2,6,1)과 같았다. 철회한 문장은 없다. 본문에서 "재처리 실험은 rollover를 측정하지 않았다"를 fingerprint 시험과 DLQ 시험으로 나눠 고쳤다.
- **C12 확인.** 같은 입력에서 해시 대상 필드 하나만 바꿔 두 번 실행했고 편차는 0이다. 처리량과 색인 비용은 재지 않았으며 본문도 측정하지 않았다고 적는다. 다중 Logstash, 실제 장애 중 재전송, Kafka 뒤 ID 보존은 범위 밖이다.
- **C21·43 확인.** 공식 문서로 확인한 사실에 출처를 달고 Agent 경로는 확인하지 않았다고 표시했다. 기본값과 기능 단계는 위 대조와 일치한다.
- **C44 확인.** 외부 링크는 위와 같고 저장소 링크는 `references.py`의 객체·유형 검사, 화면 링크는 아래 검사를 따른다.
- C13은 이전 검토가 남긴 잘못된 날짜 경로와 과거 ECH 요청 원본을 이번에 확인하지 않아 유지한다. C42는 링크가 없는 문장 전체를 새로 대조하지 않아 유지한다.

## 변경 10 · 이관 수치의 근거

- 출처 대조. 한영이 같은 외부 링크 24개 URL을 모두 GET해 HTTP 200, 리디렉션 0을 확인했다. 외부 주장 33건은 모두 페이지 문장과 일치했다. 원격 PIT(9.5+), `cluster.reindex.pit.keep_alive` 15m, whitelist의 scheme 무시와 조정 노드, blocklist(9.4+), ECH·ECE 기본 허용 목록, 원격 복사의 slicing 불가와 100mb 버퍼, `_source` 요구, 설정·mapping 미복사, data stream의 `op_type: create`, 충돌 기본 중단, Get reindex 권한, `date_histogram` 기본 UTC와 첫·마지막 버킷, cardinality 근사, alias `must_exist`, archive index의 읽기 전용 제약을 문서와 맞췄다. 자체 관리형 구독표 PDF 3쪽을 이미지로 렌더링해 Searchable snapshots와 Snapshot as simple archives가 1쪽 열 제목의 Enterprise 열에만 표시됨을 확인했다. archive 기능과 표의 행 이름 대응은 해석이다.
- 재검산. `udp-and-cutover/verify.py`·`trial.py`, `routing-and-identity/recount.py`, `boundaries/verify.py`, `retries-and-revisions/check.py`·`recount.py`, `bulk-and-deletes/check.py`를 두 번씩 실행했다. 출력은 회차 간 바이트가 같았다. 4,500건 복사와 재시도 충돌 4,500건(276/179, 71/45 ms), Hosted 41건의 219→317→219, 서울 경계 12·6과 10/1 2·10/31 4, 49개 요청, 일반 인덱스와 rollover 뒤 A 두 건, 1일 재복사 삭제 0건이 본문과 같았다. 새 실행으로 세지 않는다.
- 개별 응답이 없는 Elastic Cloud Hosted 9.5.5 점검은 어떤 수치도 기대지 않아 기준 절에서 뺐다. 원본이 없는 과거 결과를 새 결과로 대체하지 않았다.
- **C13 확인.** 본문 수치마다 저장 원본·코드·버전이 남은 실험만 남았다. 재검산과 새 실행을 구분했다.
- **C21·43·44 확인.** 위 대조와 링크 검사 범위다. OpenSearch 조합은 본문에서 계속 확인 필요로 둔다.
- C42는 링크 없는 문장 전체의 새 대조가 남아 유지한다.

## 독해와 화면

[retest104](../../../labs/editorial-103/reader/retest104) 개정 전후 각 두 회차, 네 형식. 요점 문단을 바꾸지 않았으므로 개정 후 출력은 개정 전과 바이트가 같았다. 변경 10은 자유·제한 단답·설명·비제한 단답이 한영 모두 기대 N과 일치했다. 수집 05는 기대 Y에 대해 영어 제한 단답 Y, 한국어 제한 단답 N(두 회차), 설명과 비제한 단답은 한영 Y다. 같은 질문에서 출력 형식만 제한할 때 한국어 답이 갈리므로 모델 형식 문제일 가능성이 있으나 확인하지 않았다. 모델에 맞춰 본문을 바꾸지 않고 수집 05의 C26을 유지한다. 실제 독자 시험이 필요하다.

## 공통 검사

최종 원고로 `npm ci`, 빌드, 링크 251쪽, SEO 250쪽, 번역 검사를 통과했다. replay 세 검사, editorial-103 열네 검사, fingerprint 저장 원본 검증, repeat-96, `references.py`(main 기준 165개 경로와 고정 556개), 탐지 실습, `check_matrix.py`가 종료 코드 0이다. `--require-complete`는 종료 코드 1과 `DRAFT: unresolved criteria remain`으로 끝났다. 미결에 따른 실패이며 다른 오류는 없었다. 103쌍의 한영 해시와 번역 기준 원문이 일치했다.

playwright-core 1.56.1과 Chrome으로 320·1280px 한영 일반 진입 8건(표 8·4개 마지막 셀, 가로 넘침 0, 요점 링크 두 곳, 언어 전환)과 `#key-takeaway` 직접 진입 8건(요점이 첫 화면 안, 콘솔 오류 0, 실패한 요청 0, 깨진 그림 0)을 확인했다. 두 글에 조작형 실습은 없다.

[위치표](locations.tsv)의 네 행은 이전 값에 원고 전후의 구간 수 차이를 더했다. 원래 분할 코드가 저장소에 없어 같은 규칙(제목·설명, 문장, 표 행)으로 전후를 세어 차이만 반영했다. 바뀐 줄 중 링크가 없는 줄은 미연결로 되돌렸다. 새 저장소 링크는 [출처](sources.tsv) 1782번이다.

## 남은 범위

두 편 모두 V04 연구·반대 근거, V05 과거 비교의 사전 조건, V07 파생물 권리, V09 실제 독해가 미결이다. V 값은 바꾸지 않았고 해시만 갱신했다. 기존 E는 [수집 05 검토](batch-ledger-review.md)와 [변경 10 검토](batch-move-review.md)의 범위를 유지한다. 최종 승인과 실제 독자 시험은 없다.
