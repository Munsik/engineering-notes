# 2026-12-18 · Elasticsearch 9.6.0 반복 실측

한국어와 영어 본문의 추가 실험입니다. 9.5.x 기록은 과거 관측으로 남기고 9.6.0의 반복 횟수에 합치지 않았습니다. [점검 범위와 남은 제약](../../planning/measurement-review-2026-12-18.md)

## 결과를 읽는 순서

| 본문 | 바꾼 조건 | 회차별 JSON |
| --- | --- | --- |
| 검색 03 | 20만 건, 7개 조건을 순서를 바꿔 4회씩 | [runtime](ech-runtime.json) |
| 운영 06 | 같은 8개 서비스에 terms와 composite, 2회 | [aggregation](ech-aggregation.json) |
| 수집 05 | 1~10 송신, 정상·양끝·중간 누락·범위 밖 추가, 새 index 2개 | [sequence](ech-sequence.json) |
| 변경 10 | 대상 값 하나 변경 후 재시도 2회, 로컬 원격 이관 2회 | [ECH](ech-migration.json) · [두 클러스터](local-remote.json) |
| 변경 04 | 기존 41건의 multi-field 채움률, 새 index 2개 | [mapping](ech-mapping.json) |
| 검색 06 | 한국어 65개 절에 제목을 붙이기 전후, tokenizer 2회 로드 | [local](local-tokens.json) |
| ML 01~05 | 15분 급증, span 3종, 예외, detector 추가, 각 2회 | [ECH](ech-ml.json) |
| ML 11 | host별 50개와 partition 1개, 매번 새 job으로 각 2회 | [ECH](ech-split.json) · [로컬](local-ml.json) |
| 운영 02·06·08, 변경 07 | 데이터 노드 한 대 중단과 재기동, 검색 제한 적용과 해제 각 2회 | [로컬](local-restart.json) |

`node labs/repeat-96/verify.mjs`는 네트워크 없이 저장한 결과를 검증합니다. ECH 값은 Kibana Console에서 `filter_path`로 받은 측정 응답입니다. Console이 더한 요청 헤더와 경고를 제외하고 응답 JSON을 실행 순서대로 보존했습니다. ES|QL은 기본 LIMIT 1,000 경고가 있었고 출력은 최대 8행이었습니다. SHA-256은 현장에서 읽은 응답에 `JSON.stringify`를 적용해 계산했습니다. split은 회차별 `jobs` 배열입니다. 준비·정리 응답, 인증 정보, 클러스터와 노드 식별자는 저장하지 않았습니다. 새 실험에서는 시간과 메모리가 달라지므로 기존 해시를 합격 기준으로 쓰지 않습니다.

## ECH에서 재현

Elastic Cloud Hosted, AWS 서울, Elasticsearch 9.6.0 / Lucene 10.5.2, Kibana Dev Tools. 합성 데이터만 사용했습니다. 측정 index마다 primary 1, replica 0, 자동 refresh 끔, 적재 뒤 직접 refresh. ML 가용 한도는 한 노드에서 25,220,349,952바이트였고 시작 전 AD 할당량은 10,387,243,008바이트였습니다. ECH 인스턴스 유형, 물리 CPU, 다른 사용자의 부하와 캐시는 통제하지 못했습니다. 시작과 종료는 green이었지만 데이터 노드가 3대에서 4대로 바뀌었고 종료 시 shard 2개가 이동 중이었습니다. 변경 시점과 원인은 확인하지 못했습니다. 처리 시간은 이 환경의 관측값입니다.

저장소 루트에서 Python 3과 requests로 요청 파일을 만듭니다. 생성기는 서버에 접속하지 않습니다. 새 경로와 임의의 접두사를 사용합니다.

```bash
python3 -m pip install requests==2.32.3
python3 -B labs/repeat-96/console.py /tmp/notes-replay-01
```

1. 격리된 lab에서 `00-preflight`를 실행합니다. 같은 접두사의 index, job, datafeed가 없어야 합니다. 버전과 상태, ML 여유를 확인합니다. 아래 묶음을 골라 각 파일을 Console에서 순서대로 실행합니다. 생성이나 적재가 실패하면 중단하고 그 회차에 직접 만든 ID만 정리합니다.
2. **검색과 집계**는 01 → 02 → 03입니다. 서비스당 25,000건을 확인합니다. runtime 배열의 첫 응답은 분포입니다. 다음 28건은 본문 1~7행을 `1234567 / 7654321 / 3456712 / 2176543` 순서로 실행했습니다. 별도 예열 없이 같은 index를 사용했습니다. 각 조건의 가운데 두 시간 평균을 중앙값으로, 최솟값과 최댓값을 범위로 봅니다. 집계는 회차마다 terms 1회, composite 4회입니다. 다음 페이지 키는 고정 데이터의 응답을 기록한 것입니다. 데이터를 바꾸면 직전 응답의 `after_key`를 사용하세요.
3. **정합성과 이관**은 04 → 05 → 06입니다. 04는 각 index의 생성과 적재 뒤 네 사례에 관측 범위식과 고정 범위식을 번갈아 실행합니다. `KEEP`에 적힌 순서가 결과 열 순서입니다. 05의 `values`는 문서 수와 순번 합입니다. 06은 같은 대상 index에 하위 필드를 추가합니다.
4. **ML**은 `ad`와 `split`이 서로 독립입니다. 각 묶음에서 0-input → 1-start → 1-stats → 2-start → 2-stats 순으로 진행합니다. start는 각 job의 과거 datafeed를 시작합니다. stats에서 전부 `closed`가 될 때까지 확인하고 입력 수와 `memory_status`를 봅니다. 회차 2는 역순입니다. split은 51개씩 생성하므로 소량씩 실행하고 앞선 job의 종료와 자원 여유를 확인하세요. 기존 600개 동시 할당 실험이나 upgrade mode는 실행하지 않습니다.
5. **정리**는 생성된 `cleanup-jobs`와 `cleanup-indices` 중 실제로 만든 항목만 선택합니다. 명시한 job 삭제 시 연결된 datafeed도 삭제됩니다. 00을 다시 실행해 남은 항목을 확인합니다. 이번 ECH에서는 index 13개, job 및 datafeed 각 112개를 생성하고 잔여 0을 확인했습니다.

### ML 입력과 판정

- 공통 구간은 2026-12-03 00:00 이상, 12-17 00:00 미만 UTC입니다. 5분 간격, datafeed frequency 5분, `high_mean`. 기본 한도 16mb, partition만 256mb입니다. ECH에서는 요청을 순서대로 시작해 일부 처리가 겹칩니다. 로컬은 하나씩 종료를 기다립니다. 동일한 동시 부하 실험으로 해석하지 않습니다.
- ad는 4,032개 표본의 지연이 `50 + (7i mod 11)`ms, 오류가 1입니다. 0부터 센 i=3960~3962에 150ms와 오류 25개를 더했습니다. 12월 16일 18:00~19:00 UTC의 확정 결과를 봅니다. 회차마다 job 통계 다음에 5m, 15m, 1h, skip, dual 순서입니다. record는 timestamp 내림차순입니다. 75와 90은 글에서 비교용으로 정한 기준입니다.
- split은 [공통 생성기](../anomaly-detection/operating-loop/gen_metrics.py)의 seed 42, 50대 × 4,032건입니다. 두 환경에서 분석에 쓰는 지연 값 201,600개를 host 순, 시간 순으로 0.1ms 정수 배열로 직렬화한 SHA-256이 같았습니다(`3f8ac25f8042b76d1263b462f0deb505be71ff12b6ddafcbac4ce8669f9e3abc`). ECH에는 분석에 필요한 필드만 넣었습니다. 로컬은 원본의 requests와 errors도 저장합니다. 단독 job의 influencer는 서비스, partition은 서비스와 host입니다. job 수와 설정을 함께 바꾼 두 설계 비교입니다.
- 로컬의 5m, 1h, skip, dual은 **다른 입력**인 h12(55분 상승)로 수행한 추가 대조입니다. 15m 기준은 h12입니다. 두 번 모두 해당 한 시간의 확정 record는 각각 11, 1, 0, 8개, h12는 4개였습니다. ECH의 15분 사례와 달리 이 구간에서는 skip 이후 높은 점수가 남지 않았습니다. 예외 효과를 다른 지속 시간에 그대로 적용하지 않습니다.

## 로컬 재현

macOS arm64, Elasticsearch 9.6.0 tar, Python 3.14, requests 2.32.3. 보호 설정과 재시작은 `python3 labs/repeat-96/restart.py /path/to/elasticsearch-9.6.0`으로 돌립니다. 비어 있는 loopback 포트 19470~19472, 19570~19572와 임시 데이터 경로를 사용합니다. master 1대와 data 2대를 새로 기동합니다. 각 heap 512MiB, ActiveProcessorCount 2입니다. 같은 머신의 프로세스 재시작입니다. 호스트 장애나 zone 상실을 재현하지 않습니다.

`ml.py` 및 `remote.py`에는 별도 단일 노드 두 개를 씁니다. 다음은 **외부 접근이 없는 일회용 로컬 lab 전용**입니다. 독립된 빈 경로에서 각 프로세스를 별도 터미널에 실행합니다. 인증을 끄므로 외부에 노출하지 않습니다. ML은 trial 기능을 사용할 수 있어야 합니다.

```bash
# ES_HOME은 압축을 푼 Elasticsearch 9.6.0 경로입니다. 두 터미널에서 서로 다른 빈 작업 폴더를 씁니다.
ES_JAVA_OPTS="-Xms1g -Xmx1g -XX:ActiveProcessorCount=4" "$ES_HOME/bin/elasticsearch" \
 -Ediscovery.type=single-node -Ecluster.name=notes-local-ad -Enetwork.host=127.0.0.1 \
 -Ehttp.port=19276 -Etransport.port=19376 -Expack.security.enabled=false \
 -Expack.license.self_generated.type=trial -Eingest.geoip.downloader.enabled=false \
 -Epath.data="$PWD/data" -Epath.logs="$PWD/logs"

ES_JAVA_OPTS="-Xms768m -Xmx768m -XX:ActiveProcessorCount=4" "$ES_HOME/bin/elasticsearch" \
 -Ediscovery.type=single-node -Ecluster.name=notes-local-dest -Enetwork.host=127.0.0.1 \
 -Ehttp.port=19277 -Etransport.port=19377 -Expack.security.enabled=false -Expack.ml.enabled=false \
 -Ereindex.remote.whitelist=127.0.0.1:19276 -Eingest.geoip.downloader.enabled=false \
 -Epath.data="$PWD/data" -Epath.logs="$PWD/logs"
```

저장소 복사본에서 `python3 -B labs/repeat-96/ml.py`와 `python3 labs/repeat-96/remote.py`를 실행한 뒤 두 노드를 종료합니다. 원격 이관은 ML 실험 후반과 일부 겹쳤습니다. 스크립트는 같은 폴더의 local JSON을 갱신합니다. 준비 중 datafeed 시각의 숫자 형식과 records의 최상위 size가 400을 반환했습니다. 시각을 문자열로, size를 page 안으로 바꾼 뒤 처음부터 두 회차를 완료했습니다.

토큰 측정은 Python 3.12.15에서 공개 tokenizer 파일만 사용합니다. [원본 모델](https://huggingface.co/jinaai/jina-embeddings-v5-text-small/tree/dd76d535f5447ca3897a9c893fb1e612ead98192)의 가중치와 원격 코드는 사용하지 않습니다.

```bash
python3 -m pip install tokenizers==0.21.4
curl -fL https://huggingface.co/jinaai/jina-embeddings-v5-text-small/resolve/dd76d535f5447ca3897a9c893fb1e612ead98192/tokenizer.json -o tokenizer.json
python3 labs/repeat-96/tokens.py tokenizer.json
```
