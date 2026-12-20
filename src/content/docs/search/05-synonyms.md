---
title: "Elasticsearch Synonyms API로 재색인 없이 동의어 바꾸기"
description: "검색 시점에 동의어를 적용하면 기존 문서의 토큰을 바꾸지 않고 표현을 추가할 수 있습니다. 운영 반영 전에 Nori 분석 결과와 캐시된 검색 결과를 확인합니다."
related:
  - search/04-korean-analysis
  - change/04-data-definitions
  - search/06-retrieval-layer
sidebar:
  label: 05. Synonyms API
  order: 5
---

‘노트북’으로 등록한 상품을 ‘랩탑’으로도 찾게 하려 합니다. 기존 문서를 다시 색인해야 할까요? [형태소 분석 결과](../04-korean-analysis/)가 맞다면 검색 때 동의어를 확장하고, 기존 표현까지 그대로 검색되는지 확인할 수 있습니다.

:::note[기준]
- Elasticsearch 9.5.x와 analysis-nori 플러그인 기준입니다. 공식 문서는 2026년 11월에 다시 확인했습니다. filter 하나에 synonym set 여러 개를 쓰는 기능과 rule 개수 설정은 9.5부터입니다.
- 실측은 로컬 Elasticsearch 9.5.7 단일 노드(vCPU 1, JVM heap 1GB, 보안 끔)에서 했습니다. 실험 코드와 결과는 [`labs/search/synonyms/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/synonyms)에 있습니다. 보완 실측(실험 H)은 Elastic Cloud Hosted 9.5.5에서 같은 절차로 했고, 본문에 "ECH 9.5.5"로 표시했습니다.
- 본문의 Dev Tools 요청은 [`labs/search/console/05-synonyms.console`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/console)에 모아 두었고, ECH 9.5.5에서 모두 실행해 확인했습니다.
- analyzer 구성은 [04의 권장 구성](../04-korean-analysis/#권장-구성)을 그대로 쓰고, search analyzer에만 synonym을 붙였습니다.
- 로컬 Elasticsearch 9.6.0에서 동의어 20개의 일괄 반영을 두 차례 확인했습니다. 2026년 12월 20일에는 별도로 요청 캐시를 우회하는 조건을 추가해 두 번 시험했습니다.
:::

[핵심 판단](#key-takeaway)

## 사전과 synonym의 역할

두 가지는 고치는 대상과 반영 방식이 다릅니다.

| | 사용자 사전 | synonym |
| --- | --- | --- |
| 고치는 것 | 형태소가 잘못 잘리는 문제(오픈서치가 오픈, 서치로) | 표기가 다른 같은 말(노트북과 랩탑, 갤럭시와 galaxy), 오타 |
| 적용 위치 | tokenizer. 색인과 검색 모두 | search analyzer의 token filter |
| 반영 | index 재오픈과 재색인 | Synonyms API로 바로 |
| 반영 주기 | 정기 배치(재색인 일정에 맞춤) | 수시 |

결과가 0건인 검색어를 받았을 때 저는 이 순서로 나눕니다.

```mermaid
flowchart TD
  A["결과 0건 또는 엉뚱한 결과의 검색어"] --> B["_analyze로 검색어와 문서의 token 비교"]
  B --> C{"단어가 잘못 잘림"}
  C -->|"예"| D["사용자 사전 후보<br/>다음 재색인 때 반영"]
  C -->|"아니오"| E{"같은 뜻, 다른 표기"}
  E -->|"예"| F["synonym rule<br/>검증 후 바로 반영"]
  E -->|"아니오"| G{"오타, 철자 변형"}
  G -->|"자주 나오는 몇 개"| H["단방향 synonym<br/>(겔럭시 => 갤럭시)"]
  G -->|"불특정 다수"| I["fuzziness, 의미 검색<br/>(검색 품질 단계)"]
```

사전에 넣어야 할 단어를 급하게 synonym으로 막아 두고, 다음 재색인 때 사전으로 옮기는 운영도 가능합니다. 이때는 사전에 넣은 뒤 그 synonym rule이 계속 필요한지 다시 봅니다. 사전이 바뀌면 synonym rule의 분석 결과도 바뀌기 때문입니다.

## search-time synonym과 Synonyms API

공식 문서는 대부분의 경우 search-time synonym을 권합니다. index-time synonym은 rule을 바꿀 때마다 재색인이 필요하고 저장 공간과 점수 통계에 영향을 줍니다([Configure synonyms](https://www.elastic.co/docs/solutions/search/full-text/search-with-synonyms#synonyms-index-search-time)).

rule을 두는 방법은 네 가지입니다.

| 방법 | 반영 | 쓰임 |
| --- | --- | --- |
| Synonyms API(`synonyms_set`) | rule을 바꾸면 쓰는 analyzer가 자동 reload | 운영 기본. search analyzer 전용 |
| Kibana Synonyms UI | 같은 set을 화면에서 관리, 자동 reload | 운영자가 직접 관리할 때 |
| 파일(`synonyms_path`) | 모든 노드에 파일을 맞춘 뒤 reload API 호출 | index-time synonym이 꼭 필요할 때 |
| inline(`synonyms`) | index 설정 변경 | 시험용. 많아지면 cluster state가 커짐 |

![Kibana의 Synonyms 화면(Elasticsearch, Relevance, Synonyms). API로 만든 set의 rule이 그대로 보이고, 여기서 고쳐도 같은 set이 바뀝니다.](../../../assets/search/synonyms-ui-set.jpg)

Synonyms API와 Kibana UI로 만든 set은 search time에만 씁니다. index-time synonym이 필요하면 파일이나 inline rule을 `synonym` filter에 둡니다([Configure synonyms](https://www.elastic.co/docs/solutions/search/full-text/search-with-synonyms#synonyms-store-synonyms)). 실측에서 `synonyms_set`과 `updateable: true`를 둔 filter를 index analyzer에 넣으면 mapping 단계에서 `analyzer [a] contains filters [s] that are not allowed to run in index time mode` 오류가 났습니다.

### 구성

```console
PUT _synonyms/ko-domain
{
  "synonyms_set": [
    { "id": "laptop", "synonyms": "노트북, 랩탑" },
    { "id": "typo-galaxy", "synonyms": "겔럭시 => 갤럭시" }
  ]
}

PUT _synonyms/ko-brand
{
  "synonyms_set": [
    { "id": "galaxy", "synonyms": "갤럭시, galaxy" }
  ]
}

PUT catalog-v2
{
  "settings": {
    "analysis": {
      "tokenizer": {
        "ko_tok": { "type": "nori_tokenizer", "decompound_mode": "discard",
                    "user_dictionary_rules": ["오픈서치", "비급여", "비정상"] }
      },
      "filter": {
        "ko_pos": { "type": "nori_part_of_speech" },
        "ko_syn": { "type": "synonym_graph", "synonyms_set": ["ko-domain", "ko-brand"], "updateable": true }
      },
      "analyzer": {
        "ko_index":  { "tokenizer": "ko_tok", "filter": ["ko_pos", "nori_readingform", "lowercase"] },
        "ko_search": { "tokenizer": "ko_tok", "filter": ["ko_pos", "nori_readingform", "lowercase", "ko_syn"] }
      }
    }
  },
  "mappings": {
    "properties": {
      "title": { "type": "text", "analyzer": "ko_index", "search_analyzer": "ko_search" }
    }
  }
}
```

- `synonym_graph`를 씁니다. 여러 단어로 된 synonym을 바르게 처리하고 search analyzer 전용입니다([Synonym graph token filter](https://www.elastic.co/docs/reference/text-analysis/analysis-synonym-graph-tokenfilter)).
- `updateable: true`를 두면 그 filter는 search analyzer 전용이 되고, set의 rule이 바뀔 때 analyzer가 reload됩니다.
- `synonyms_set` 배열(set 여러 개)은 9.5부터입니다. filter 하나에 최대 100개입니다. `synonym_graph` filter를 여러 개 이어 붙이지 말라고 공식 문서가 적고 있습니다. 9.4 이하에서는 set 하나에 rule을 모읍니다.
- set당 rule은 기본 100,000개이고, 9.5부터 `synonyms.max_synonym_rules`로 바꿉니다.
- set은 index보다 먼저 있어야 합니다. 없는 set을 참조해 index를 만들면 index가 반쯤 만들어진 채로 쓸 수 없게 됩니다.
- set을 관리하려면 `manage_search_synonyms` cluster 권한이 필요합니다.
- 결과는 `_validate/query?explain`으로 봅니다. 위와 같은 analyzer chain에서 "겔럭시"는 `title:갤럭시`로, "galaxy"는 `Synonym(title:galaxy title:갤럭시)`로 바뀌었습니다(ECH 9.5.5 실측).

![`_validate/query?explain` 결과. rule이 적용되면 검색어 galaxy가 `Synonym(title:galaxy title:갤럭시)`로 바뀝니다.](../../../assets/search/validate-query-synonym.jpg)

### rule 형식

| 형식 | 예 | 동작 |
| --- | --- | --- |
| 같은 말(양방향) | `노트북, 랩탑` | 어느 쪽으로 찾아도 둘 다 찾음(`expand: true`가 기본) |
| 단방향 | `겔럭시 => 갤럭시` | 왼쪽으로 찾으면 오른쪽으로 바꿈. 오타 교정에 씀 |
| 여러 단어 | `무선 이어폰, 블루투스 이어폰` | `synonym_graph`가 graph로 처리 |

![Synonyms 화면에서 rule을 추가할 때 고르는 형식. Equivalent는 양방향, Explicit은 `=>` 단방향 rule입니다.](../../../assets/search/synonyms-ui-rule-type.jpg)

set과 rule은 아래 요청으로 보고 고칩니다. rule 하나를 넣거나 지워도 그 set을 쓰는 analyzer가 reload됩니다.

```console
# set 목록과 set마다 rule 수
GET _synonyms

# set의 rule 전체, rule 하나
GET _synonyms/ko-domain
GET _synonyms/ko-domain/laptop

# rule 하나만 바꾸기
PUT _synonyms/ko-domain/laptop
{ "synonyms": "노트북, 랩탑, 랩톱" }

# rule 하나 지우기
DELETE _synonyms/ko-domain/laptop
```

rule의 각 단어도 synonym filter 앞의 analyzer chain(Nori tokenizer, 품사 필터, 소문자)으로 분석됩니다. 그래서 rule에 쓴 단어가 analyzer에서 어떻게 나오는지가 rule의 성패를 정합니다. 아래 함정이 모두 여기서 생깁니다.

## 재색인 없이 바뀌는지

문서 세 건(랩탑, 갤럭시, 블루투스이어폰)이 든 index에 rule 하나를 더했습니다.

```console
PUT _synonyms/lab-syn-b/r2
{ "synonyms": "갤럭시, galaxy" }
```

[실험 B](https://github.com/Munsik/engineering-notes/blob/main/labs/search/synonyms/results/exp_b.json)의 응답에서 `ko_search`가 규칙을 다시 읽은 것을 확인했습니다. 그런데 `galaxy`로 조회한 `_count`는 변경 전후 모두 0건이었습니다. 분석기가 바뀌었는데도 같은 건수가 나온 이유를 확인하기 위해 조회 방법을 바꿨습니다.

<span id="바꾼-직후-같은-요청이-옛-결과를-돌려준다"></span>

### 동의어를 바꿨는데 건수가 그대로라면

[별도 실험 H](https://github.com/Munsik/engineering-notes/blob/main/labs/search/synonyms/results/exp_h.json)에서는 ECH 9.5.5에서 규칙을 추가한 직후 이전과 같은 `_count` 요청은 0건, `size: 10` 검색은 1건을 반환했습니다. 이때 캐시 적중 횟수는 1에서 2로 늘었고 실패 횟수는 1로 유지됐습니다. 요청 캐시를 비운 뒤 `_count`도 1건이 됐습니다.

캐시만 우회하면 어떻게 될까요? [9.6.0에서 두 번 더 확인했습니다](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/synonym-cache). 매번 새 컨테이너에서 primary 하나에 `laptop` 문서 한 건을 넣고 `notebook`을 검색했습니다. 자동 새로 고침은 끄고 문서를 넣을 때 한 번만 새로 고쳤습니다. Nori의 영향을 분리하려고 standard 토크나이저를 썼습니다. 아래는 `laptop, notebook`을 추가한 직후 같은 순서로 실행한 결과입니다.

| 요청 | 1회차 | 2회차 |
| --- | ---: | ---: |
| 앞서 실행한 `_count` | 0건 | 0건 |
| 앞서 실행한 `_search`, `size: 0` | 0건 | 0건 |
| 같은 `size: 0` 검색에 `request_cache=false` 지정 | 1건 | 1건 |
| `_search`, `size: 10` | 1건 | 1건 |
| 요청 캐시를 비운 뒤 `_count`와 `size: 0` 재실행 | 각각 1건 | 각각 1건 |

두 회차 모두 첫 두 요청에서 캐시 적중 횟수가 2에서 3, 4로 늘었습니다. 우회한 검색은 적중 횟수가 4인 채로 기존 문서를 찾았습니다. 이 조건에서는 이전 결과가 캐시에 남아 있었습니다. 얼마나 오래 남는지는 측정하지 않았습니다.

[기본 설정](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-request-cache)에서 `size: 0` 검색은 캐시 대상이 될 수 있습니다. `now`를 쓰는 질의는 대부분 캐시되지 않습니다. 같은 질의를 캐시 없이 보내 결과를 비교하세요. [분석기 재로딩 안내](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-reload-search-analyzers)에 따라 해당 index의 요청 캐시를 비운 뒤 원래 요청으로 다시 확인하세요.

```console
POST catalog/_cache/clear?request=true
```

## Nori와 같이 쓸 때 rule이 빠지는 조건

synonym map은 겹친 position(같은 자리에 token 두 개)을 받지 못합니다. rule의 단어가 빈자리나 겹친 자리를 만들면 rule을 만들 수 없습니다([Synonym graph token filter](https://www.elastic.co/docs/reference/text-analysis/analysis-synonym-graph-tokenfilter#analysis-synonym-graph-token-order)). Nori에서는 세 가지 경우를 확인했습니다.

| 원인 | 예 | `lenient: true`(실험 설정) | `lenient: false` |
| --- | --- | --- | --- |
| search analyzer가 `decompound_mode: mixed` | `노트북, 랩탑`(노트북은 노트, 북으로 나뉘는 복합명사) | rule이 조용히 빠짐 | `term: 노트북 analyzed to a token (노트) with position increment != 1 (got: 0)` |
| 품사 필터가 단어를 모두 지움 | `그리고, 그러나`(접속부사), `의, 에서`(조사) | rule이 조용히 빠짐 | `term: 그리고 was completely eliminated by analyzer` |
| 품사 필터가 단어 가운데를 지움 | `검증용규칙`(접미사 "용"이 빠짐) | rule이 조용히 빠짐 | `term: 검증용규칙 analyzed to a token (규칙) with position increment != 1 (got: 2)` |

`decompound_mode`별로 같은 set을 붙였을 때의 결과입니다.

| 검색어 | `discard` | `mixed` | `none` |
| --- | --- | --- | --- |
| 노트북 | 랩탑, 노트, 북 | 노트북, 노트, 북(**rule 빠짐**) | 랩탑, 노트북 |
| 핸드폰 | 휴대, 스마트, 핸드, 폰 ... | 핸드폰, 핸드, 폰(**rule 빠짐**) | 휴대폰, 스마트폰, 핸드폰 |
| 갤럭시 | galaxy, 갤럭시 | galaxy, 갤럭시 | galaxy, 갤럭시 |

`mixed`에서는 복합명사가 든 rule만 빠졌고, "갤럭시"처럼 나뉘지 않는 단어의 rule은 동작했습니다. 그래서 일부만 동작해 원인을 찾기가 더 어렵습니다.
`lenient`의 기본값은 `updateable`을 따릅니다. 여기서는 `updateable: true`로 설정했습니다. 분석기가 처리하지 못한 규칙은 응답에 실패로 표시되지 않은 채 빠졌습니다.

[동의어 맵을 만들 때](https://www.elastic.co/docs/reference/text-analysis/analysis-synonym-graph-tokenfilter#synonym-graph-tokenizer-circuit-breaker)는 heap 사용량을 확인합니다. [상위 circuit breaker 한도](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings)의 기본값은 `indices.breaker.total.use_real_memory: true`이면 heap의 95%, `false`이면 70%입니다. 한도에 걸리면 `lenient: true`에서는 빈 동의어 맵을 쓰고 오류를 로그에 남깁니다. `false`에서는 해당 index가 red 상태가 됩니다.

## lenient: false에서 생기는 시한폭탄

`lenient: false`로 두면 실패가 드러나기는 합니다. 하지만 실측에서는 다른 문제가 생겼습니다.

| 단계 | 결과 |
| --- | --- |
| 1. `lenient: false` index, rule `노트북, 랩탑` | green, "노트북" 검색 1건 |
| 2. 처리할 수 없는 rule(`그리고, 그러나`)을 PUT | **200, `"result": "created"`**. `reload_analyzers_details`에 실패 1건. set에 rule이 저장됨 |
| 3. 그대로 검색 | 1건. 이전 analyzer로 계속 동작 |
| 4. index를 close, open(재시작, shard 재배치도 같은 상황) | **RED**. 검색 실패 |
| 5. 잘못된 rule 삭제 | 여전히 RED |
| 6. 다시 close, open | green, 1건 |

잘못된 rule이 set에 저장된 채로 남고, 당장은 아무 일도 없다가 노드 재시작이나 shard 재배치 때 index가 열리지 않습니다. 공식 문서도 `lenient: false`에서 잘못된 rule이 있으면 index를 다시 열 수 없다고 적고 있습니다. 반면 API 문서의 "rule이 잘못되면 오류를 돌려준다"는 문구는 rule 형식 오류를 말하는 것으로 보입니다. analyzer가 처리하지 못하는 rule은 200으로 저장됐습니다(실측).

정리하면 두 설정 모두 위험이 있습니다.
- `lenient: true`에서는 동의어가 빠져도 index가 열립니다. 그 규칙이 있어야 찾을 수 있는 검색어로 확인하세요.
- `lenient: false`로 시험했을 때는 잘못된 규칙이 세트에 남아 index를 다시 열 수 없었습니다.

가용성이 우선이면 격리한 환경에서 `lenient: false`로 검증한 뒤 운영에는 `true`로 반영합니다. 필수 동의어가 하나라도 빠지면 안 되는 서비스라면 새 세트로 필수 검색어가 모두 통과할 때까지 변경을 보류하세요. 반영 후에 깨지면 직전 세트로 복구합니다.

## 안전한 변경 절차

검증 전용 index와 검증 전용 set을 둡니다. 검증 index는 운영과 같은 analyzer chain에 `lenient: false`만 다르게 두고, 검증 set만 참조합니다.

```mermaid
flowchart LR
  A["rule 후보"] --> B["검증 set에 PUT"]
  B --> C{"reload 실패가<br/>검증 index에 있나"}
  C -->|"있음"| D["원인 기록, rule 수정"]
  C -->|"없음"| E["검증 set에서 삭제"]
  D --> E
  E --> F["운영 set에 PUT"]
  F --> G["request cache 삭제"]
  G --> H["_validate/query로 결과 확인"]
```

Dev Tools에서 같은 절차를 손으로 밟으면 이렇습니다. 검증 index `syn-validator`는 운영 index와 같은 analysis 설정에 `ko_syn` filter만 `"synonyms_set": "syn-validate"`, `"lenient": false`로 둡니다.

```console
# 1. 검증 index가 green인지 먼저
GET _cluster/health/syn-validator?wait_for_status=green&timeout=30s

# 2. 후보를 검증 set에 넣고 실패만 본다
PUT _synonyms/syn-validate/cand-1?filter_path=result,reload_analyzers_details._shards.failures
{ "synonyms": "그리고, 그러나" }

# 3. 결과와 관계없이 바로 지운다. 남기면 다음 후보에도 실패가 섞이고, 검증 index가 다음 open에서 RED
DELETE _synonyms/syn-validate/cand-1

# 4. 통과한 rule만 운영 set에
PUT _synonyms/ko-domain/earphone
{ "synonyms": "무선이어폰, 블루투스이어폰" }

# 5. 옛 결과를 담은 request cache를 지우고 결과 확인
POST catalog/_cache/clear?request=true

GET catalog/_validate/query?explain
{ "query": { "match": { "title": "블루투스이어폰" } } }
```

2번 응답에 `"index": "syn-validator"`와 `failed to build synonyms`가 든 failure가 있으면 운영 set에 넣지 않습니다. 통과한 rule은 `{ "result": "created" }`만 남습니다. 5번에서 "블루투스이어폰"은 `(title:"무선 이어폰" title:"블루투스 이어폰")`으로 바뀌었습니다(ECH 9.5.5).

같은 절차를 스크립트로 돌릴 때 쓰는 함수입니다.

```python
def validate(rule_id, rule, val_set="syn-validate", val_index="syn-validator"):
    r = es.put(f"/_synonyms/{val_set}/{rule_id}", {"synonyms": rule})
    failures = [f for f in r["reload_analyzers_details"]["_shards"].get("failures", [])
                if f["index"] == val_index]
    es.delete(f"/_synonyms/{val_set}/{rule_id}")   # 성공, 실패와 관계없이 지움
    return not failures, failures
```

후보 rule 네 개를 이 절차로 걸렀습니다.

| rule | 검증 결과 | 운영 set 반영 |
| --- | --- | --- |
| `갤럭시, galaxy` | 통과 | 반영 |
| `그리고, 그러나` | `term: 그리고 was completely eliminated by analyzer` | 제외 |
| `무선이어폰, 블루투스이어폰` | 통과 | 반영 |
| `의, 에서` | `term: 에서 was completely eliminated by analyzer` | 제외 |

검증 rule은 바로 지우므로 검증 index가 RED가 되지는 않습니다. 다만 검증 index 자체는 처음 만들 때 seed rule이 유효해야 합니다. 처음에 품사 필터가 가운데를 지우는 단어를 seed로 넣었다가 검증 index가 열리지 않은 적이 있습니다. 검증 index의 상태가 green인지 먼저 봅니다.

그 밖의 운영 규칙입니다.

- rule의 원본은 저장소에 둡니다. Synonyms API에 직접 손으로 넣지 않고, 저장소의 rule 파일을 CI에서 검증한 뒤 API로 반영합니다. 변경 이력과 되돌리기가 쉬워집니다([변경 관리 01](../../change/01-change-map/)).
- rule ID에 의미를 둡니다. `laptop`, `typo-galaxy`처럼 두면 rule 단위로 바꾸고 지우기 쉽습니다.
- 대량 변경은 reload를 한 번만 합니다. rule마다 `?refresh=false`로 넣고 마지막에 reload API를 부릅니다. 실측에서 `refresh=false`로 넣은 rule은 reload 전까지 적용되지 않았고, `POST <index>/_reload_search_analyzers` 뒤에 적용됐습니다.

```console
PUT _synonyms/ko-brand/model3?refresh=false
{ "synonyms": "모델3, model3" }

# rule마다 같은 방식으로 refresh=false를 붙여 넣는다

POST catalog/_reload_search_analyzers
```

reload 전후로 `_validate/query?explain`에 `match: model3`을 보내면 차이가 보입니다. reload 전은 `title:model title:3`, reload 뒤는 `(title:"모델 3" title:"model 3")`이었습니다(ECH 9.5.5).

- rule은 analyzer가 남기는 형태로 씁니다. 조사나 접미사가 붙은 형태를 피하고 명사 원형으로 씁니다. 사전에 넣은 단어는 사전 형태 그대로 씁니다.
- 사전을 바꾸면 set 전체를 다시 검증합니다. 같은 chain으로 rule을 분석하므로 사전 변경 뒤 기존 rule이 빠질 수 있습니다.

<span id="reload를-포함해도-일괄-반영이-빨랐을까"></span>

## 다시 불러오는 시간을 포함한 일괄 반영 속도

로컬 9.6.0에서 같은 초기 사전으로 조건마다 새 색인을 만들고 동일한 규칙 20개를 추가했습니다. 두 번째는 순서를 뒤집었습니다. `refresh=false` PUT 왕복 시간의 합은 486.400 / 448.752ms, 마지막 reload는 14.171 / 6.057ms였습니다. 합계 500.571 / 454.809ms로 매번 갱신한 582.975 / 536.212ms보다 두 번 모두 짧았습니다.

`모델3`에 대한 `model` 토큰은 일괄 방식에서 reload 전에는 나오지 않았습니다. 반영 대기 시간이 길면 개별 갱신을, 처리 시간이 길면 일괄 갱신과 마지막 토큰 확인을 고려하세요. 합계는 API 왕복의 합이며 검사용 분석 요청과 실제 사용자 검색 지연은 제외했습니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [syn1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/syn1.json) · [syn2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/syn2.json)

## 판단 기준

영문 한 건으로 규칙 교체만 분리해 봤습니다. `laptop`의 동의어를 `notebook`에서 `portable`로 바꾸자 재색인 없이 새 표현은 검색됐고 기존 표현은 빠졌습니다. 원래 단어는 계속 검색됐습니다. 한국어 형태소 처리는 별도로 시험해야 합니다. [로컬 9.6.0에서 두 번 확인한 결과](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**동의어를 추가할 때는 새로 찾을 표현과 그대로 유지할 질의를 함께 시험하세요.**

규칙을 교체하니 새 표현으로는 문서를 찾았지만 이전 표현으로는 찾지 못했습니다. Nori가 만든 토큰을 확인한 뒤 `size: 0` 검색을 캐시 사용 여부만 바꿔 비교하세요. 캐시를 우회할 때만 결과가 맞으면 해당 index의 요청 캐시를 비우고 다시 조회하세요. 기존 필수 질의가 계속 실패하면 배포를 멈추세요.

</aside>

| 상황 | 권장 |
| --- | --- |
| 단어가 잘못 잘림 | 사용자 사전, 재색인 일정에 맞춰 반영 |
| 같은 뜻, 다른 표기 | Synonyms API의 search-time `synonym_graph` |
| 자주 나오는 오타 몇 개 | 단방향 rule(`오타 => 정답`) |
| 불특정 오타, 뜻이 비슷한 말 | fuzziness, 의미 검색. 검색 품질 단계에서 측정 |
| search analyzer의 `decompound_mode` | `discard` 또는 `none`. `mixed`는 복합명사 rule이 빠짐 |
| `lenient` | 검증은 `false`로 진행. 운영에 `true`를 쓰면 reload 뒤에 필수 검색어 확인 |
| rule 반영 직후 | `_cache/clear?request=true`, `_validate/query?explain`으로 확인 |
| rule이 수천 개 이상 | heap 사용량과 상위 circuit breaker 한도 확인. set을 도메인별로 나누고 9.5 이상이면 filter 하나에 여러 set |
| 대량 변경 | `refresh=false`로 넣고 reload 한 번 |
| 9.4 이하 | set 하나에 rule을 모음. filter를 이어 붙이지 않음 |

## 참고 문서

- [Configure synonyms in Elasticsearch](https://www.elastic.co/docs/solutions/search/full-text/search-with-synonyms)
- [Synonym graph token filter](https://www.elastic.co/docs/reference/text-analysis/analysis-synonym-graph-tokenfilter)
- [Create or update synonym set API examples](https://www.elastic.co/docs/solutions/search/full-text/create-update-synonyms-api-example)
- [Create or update a synonym set API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-synonyms-put-synonym)
- [Reload search analyzers API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-reload-search-analyzers)
- [Shard request cache](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-request-cache)
- Search Labs: [Update your synonyms in Elasticsearch: Introducing the synonyms API](https://www.elastic.co/search-labs/blog/update-synonyms-elasticsearch-introducing-synonyms-api)
- Search Labs: [Phrase synonyms like a boss with the Elasticsearch synonyms API](https://www.elastic.co/search-labs/blog/phrase-synonyms-api)
