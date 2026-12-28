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
tags: [korean, search, changes]
measuredVersions: ["9.5.5", "9.5.7", "9.6.0"]
lastReviewed: '2026-12-27'
---

‘노트북’으로 등록한 상품을 ‘랩탑’으로도 찾게 하려 합니다. 먼저 [색인 당시와 현재의 토큰](../04-korean-analysis/)을 대조하세요. 단어가 제대로 나뉘었다면 검색 분석기에 동의어를 추가할 수 있습니다. 그런데 변경 뒤 기존 검색어로 찾던 상품이 사라져 직전 규칙으로 되돌렸습니다. 이제 새 검색어로 상품이 안 보이면 복구가 실패한 걸까요?

:::note[기준]
- 자체 관리형 Elasticsearch 9.5.x와 Elastic Cloud Hosted(ECH) 9.5.5에서 [Nori](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori)를 쓰는 예입니다. 2026년 12월 25일 기준 [최신 배포판](https://www.elastic.co/downloads/elasticsearch)은 9.6.0입니다.
- [동의어 관리와 Kibana 화면](https://www.elastic.co/docs/solutions/search/full-text/search-with-synonyms), [`synonym_graph`](https://www.elastic.co/docs/reference/text-analysis/analysis-synonym-graph-tokenfilter)는 Elastic Stack과 Serverless의 Elasticsearch 프로젝트에서 정식 지원됩니다. [Serverless](https://www.elastic.co/docs/deploy-manage/deploy/elastic-cloud/differences-from-other-elasticsearch-offerings)에서는 동의어 파일, [세트별 규칙 한도 변경](https://www.elastic.co/docs/reference/text-analysis/analysis-synonym-graph-tokenfilter), index 닫기와 다시 열기를 지원하지 않습니다.
- [기존 실험](https://github.com/Munsik/engineering-notes/tree/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/search/synonyms) A–G는 로컬 Elasticsearch 9.5.7 단일 노드([Basic](https://www.elastic.co/subscriptions), vCPU 1개, JVM heap 1GB, 보안 끔)에서, H는 ECH 9.5.5에서 각각 한 번 실행했습니다. 결과 파일은 응답의 일부만 담은 요약이고 9.5.7 환경은 README에만 기록돼 있습니다.
- 2026년 12월 27일에는 같은 호스트에서 로컬 Elasticsearch 9.6.0 단일 노드(Basic, Nori)를 매번 새로 만들어 [같은 코드로 A–H를 두 번 실행했습니다](https://github.com/Munsik/engineering-notes/tree/a04697ab63f219ea527d1c0ea99246befbf53a1f/labs/search/synonyms/rerun-local). [사전에 정한 항목](https://github.com/Munsik/engineering-notes/blob/a04697ab63f219ea527d1c0ea99246befbf53a1f/labs/search/synonyms/rerun-local/PLAN.md)은 두 번 모두 기존 기록과 [일치했습니다](https://github.com/Munsik/engineering-notes/blob/a04697ab63f219ea527d1c0ea99246befbf53a1f/labs/search/synonyms/rerun-local/results/compare.json). 처리 시간과 캐시 메모리 사용량은 비교에서 제외했습니다. [1회차 요청과 응답](https://github.com/Munsik/engineering-notes/blob/a04697ab63f219ea527d1c0ea99246befbf53a1f/labs/search/synonyms/rerun-local/results/env1/calls.jsonl) · [2회차 요청과 응답](https://github.com/Munsik/engineering-notes/blob/a04697ab63f219ea527d1c0ea99246befbf53a1f/labs/search/synonyms/rerun-local/results/env2/calls.jsonl)
- ECH 9.5.5에서 실행한 [`05-synonyms.console`](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/search/console/05-synonyms.console)은 `lab-syn-` 이름과 운영 세트 한 개를 씁니다. 응답은 보존하지 않았습니다. 아래는 세트 두 개를 쓰는 별도 예입니다. 새 실습 환경에서 실행하세요.
- [04의 권장 구성](../04-korean-analysis/#권장-구성)을 그대로 쓰고 검색 분석기에만 동의어를 추가했습니다.
- 로컬 Elasticsearch 9.6.0 노드 하나에서 동의어 20개의 일괄 반영을 두 차례 확인했습니다. 2026년 12월 20일에는 별도로 요청 캐시를 우회하는 조건을 추가해 두 번 시험했습니다.
- [자체 관리형](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud) 구독표에서 동적 갱신(Dynamically updateable synonyms)과 세트 관리(Synonym management)를 각각 확인하세요. 아래 Basic과 Trial은 시험 환경입니다. 2026년 12월 25일 기준 두 기능 모두 자체 관리형 Basic과 Hosted Standard부터 표시됩니다. 신규 고객에게 판매하지 않는 자체 관리형 Gold에는 동적 갱신만 표시됩니다.
:::

[핵심 판단](#key-takeaway)

## 사전과 synonym의 역할

‘노트북’을 엉뚱한 단위로 나누는 문제와 ‘랩탑’으로 찾지 못하는 문제는 해결 방법이 다릅니다.

| | 사용자 사전 | 동의어 |
| --- | --- | --- |
| 고치는 것 | 형태소가 잘못 잘리는 문제(오픈서치가 오픈, 서치로) | 표기가 다른 같은 말(노트북과 랩탑, 갤럭시와 galaxy), 오타 |
| 적용 위치 | 색인·검색 분석기의 토크나이저 | 이 예에서는 검색 분석기의 토큰 필터 |
| 반영 | 기존 문서의 색인 토큰을 바꾸려면 재색인 | 검색 분석기 갱신 후 캐시와 검색 결과 확인 |
| 반영 주기 | 정기 배치(재색인 일정에 맞춤) | 수시 |

검색 결과가 없거나 엉뚱한 문서가 나올 때는 현재 토큰이 색인 당시와 같은지부터 확인합니다.

```mermaid
flowchart TD
  A["결과 0건 또는 엉뚱한 결과의 검색어"] --> B["현재 분석 결과와 색인 당시 기록 비교"]
  B --> C{"단어가 잘못 잘림"}
  C -->|"예"| D["사용자 사전 후보<br/>다음 재색인 때 반영"]
  C -->|"아니오"| E{"같은 뜻, 다른 표기"}
  E -->|"예"| F["synonym rule<br/>검증 후 바로 반영"]
  E -->|"아니오"| G{"오타, 철자 변형"}
  G -->|"자주 나오는 몇 개"| H["단방향 synonym<br/>(겔럭시 => 갤럭시)"]
  G -->|"불특정 다수"| I["fuzziness, 의미 검색<br/>(검색 품질 단계)"]
```

재색인 전까지 동의어로 표기 차이를 보완할 수 있다면 사전을 고친 뒤에도 그 규칙이 필요한지 확인하세요. 사전이 바뀌면 동의어 규칙을 분석할 때 나오는 토큰도 달라질 수 있습니다.

## search-time synonym과 Synonyms API

동의어는 대개 검색 시점에 적용하는 편이 좋습니다. 색인 시점에 확장하면 저장 공간과 점수 계산에 쓰는 통계도 달라집니다. 바뀐 규칙을 기존 문서의 토큰에 반영하려면 재색인해야 합니다([Configure synonyms](https://www.elastic.co/docs/solutions/search/full-text/search-with-synonyms#synonyms-index-search-time)).

어디에서 규칙을 관리할지 정합니다. Kibana와 API는 같은 세트를 다룹니다.

| 방법 | 반영 | 쓰임 |
| --- | --- | --- |
| Synonyms API(`synonyms_set`) | 기본 설정에서 규칙을 바꾸면 해당 검색 분석기를 자동 갱신 | 검색 시점에 규칙을 자주 바꿀 때 |
| Kibana Synonyms UI | 같은 세트를 화면에서 관리하고 분석기를 자동 갱신 | 운영자가 직접 편집할 때 |
| 파일(`synonyms_path`) | 모든 노드에 배포한 뒤 갱신 가능한 검색 분석기를 다시 불러옴 | 색인 시점에도 사용 가능. 기존 토큰 변경은 재색인 |
| 인라인(`synonyms`) | index 설정 변경 | 시험용. 규칙이 많아지면 클러스터 상태 정보가 커짐 |

규칙이 어느 세트에 들어갔는지 이름과 ID로 확인하세요.

- [실험 E](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/search/synonyms/results/exp_e.json)의 `lab-syn-prod`에는 기존 규칙 외에 `갤럭시, galaxy`(`r2`)와 `무선이어폰, 블루투스이어폰`(`r4`)이 있었습니다.
- [실험 F의 설정](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/search/synonyms/run.py#L162-L169)에서 `lab-syn-brand`는 `갤럭시, galaxy`(`b1`) 한 개로 시작했습니다. `lab-syn-multi`의 `ko_search`는 이 세트와 `lab-syn-domain`을 함께 썼고, [`갤럭시`를 분석하면](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/search/synonyms/results/exp_f.json) `galaxy`와 `갤럭시`가 나왔습니다.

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

- 여러 단어로 된 동의어를 처리할 때는 검색 분석기 전용 필터인 `synonym_graph`를 씁니다([Synonym graph token filter](https://www.elastic.co/docs/reference/text-analysis/analysis-synonym-graph-tokenfilter)).
- `updateable: true`인 필터는 검색 시점에만 쓸 수 있습니다. 기본적으로 규칙을 바꾸면 분석기를 다시 불러옵니다.
- Stack 9.5부터 `synonyms_set` 배열로 필터 하나에 세트를 최대 100개까지 지정할 수 있습니다. `synonym_graph` 필터를 여러 개 이어 붙이지 마세요. 9.4 이하에서는 규칙을 한 세트에 모으세요.
- [Stack 9.5](https://www.elastic.co/docs/release-notes/elasticsearch)부터 세트당 규칙 수의 기본 한도가 10,000개에서 100,000개로 늘었습니다. `synonyms.max_synonym_rules`로 한도를 조정할 수 있습니다.
- index보다 먼저 세트를 만드세요. 없는 세트를 참조하면 index가 일부만 생성돼 사용할 수 없습니다.
- 세트 관리에는 클러스터 권한 `manage_search_synonyms`가 필요합니다. 수동 reload와 요청 캐시 삭제([Clear the cache](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-clear-cache))에는 대상 index의 `manage` 권한이 필요합니다.
- [`_validate/query`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-validate-query)로 검색어가 어떻게 바뀌는지 확인하세요. 이 API는 검색을 실행하지 않습니다.

실험 H의 로컬 9.6.0 두 회차에서 `lab-syn-h-live`에 `_validate/query?explain=true`로 보낸 두 query는 모두 `valid: true`였습니다. [ECH 9.5.5의 요약](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/search/synonyms/results/exp_h.json)에도 아래와 같은 query 설명이 남아 있습니다.

| `title`에 보낸 검색어 | query 설명 |
| --- | --- |
| `galaxy` | `Synonym(title:galaxy title:갤럭시)` |
| `겔럭시` | `title:갤럭시` |

오타 `겔럭시`의 설명에는 영문 표현이 없습니다. 오타로도 영문 상품을 찾아야 한다면 제목이 `galaxy`인 문서를 넣고 `겔럭시`로 검색해 그 문서의 ID를 확인하세요.

### rule 형식

| 형식 | 예 | 동작 |
| --- | --- | --- |
| 같은 말(양방향) | `노트북, 랩탑` | 기본값인 `expand: true`에서는 어느 쪽을 입력해도 두 표현으로 query를 확장 |
| 단방향 | `겔럭시 => 갤럭시` | 왼쪽으로 찾으면 오른쪽으로 바꿈. 오타 교정에 씀 |
| 여러 단어 | `무선 이어폰, 블루투스 이어폰` | `synonym_graph`가 graph로 처리 |

[규칙 형식](https://www.elastic.co/docs/solutions/search/full-text/search-with-synonyms)을 고를 때 두 표현을 양방향으로 연결해야 하는지 먼저 정하세요. [실험 H](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/search/synonyms/run.py#L197-L222)에서 `갤럭시, galaxy`는 두 표현을 서로 연결하는 Equivalent 규칙이고, `겔럭시 => 갤럭시`는 오타를 한쪽으로만 고치는 Explicit 규칙입니다.

상품 a의 제목은 `sofa`, b는 `couch`입니다. `sofa`로는 두 상품을, `couch`로는 b만 찾으려 합니다. `sofa => couch`를 쓰면 a도 남을까요?

[자체 관리형 9.6.0 Basic에서 두 번](https://github.com/Munsik/engineering-notes/tree/c49414adecd1342cb7a145c587493da91423ca7a/labs/editorial-103/ownership-and-expansion) 검색했습니다. `standard` 토크나이저와 검색 시점의 `synonym_graph`를 쓰고 요청 캐시를 우회했습니다. 처음에는 어느 검색어로도 b만 나왔습니다. `sofa => sofa, couch`로 바꾸자 `sofa`로는 a와 b가, `couch`로는 b만 나왔습니다. 원래 규칙으로 되돌리자 a가 다시 빠졌습니다. 기존 표현도 살리려면 화살표 오른쪽에 그 표현을 남기고 양쪽 검색어로 확인하세요.

두 표현을 `sofa, couch`로 묶으면 어떨까요? [자체 관리형 9.6.0 Trial에서](https://github.com/Munsik/engineering-notes/tree/64bca689a76b09db6bde3cb919f59162239f684b/labs/editorial-103/calendar-retry-and-direction) 두 번 확인했습니다. `sofa`는 단방향 규칙 `sofa => sofa, couch`와 동등 규칙 모두 a와 b를 찾았습니다. 차이는 `couch`에서 드러났습니다. 단방향일 때는 b만, 동등 규칙으로 바꾸면 a와 b가 나왔습니다. 원래 단방향 규칙으로 되돌리자 다시 b만 남았습니다.

[핵심 판단](#key-takeaway)

세트 단위 [PUT](https://www.elastic.co/docs/api/elasticsearch/operation/operation-synonyms-put-synonym)은 기본적으로 세트 전체를 교체합니다. 세트 [GET](https://www.elastic.co/docs/api/elasticsearch/operation/operation-synonyms-get-synonym)은 기본 10개만 반환하므로 첫 페이지만 복구에 쓰면 나머지 규칙이 사라집니다. 백업할 때는 편집을 잠시 멈추고 모든 페이지를 보관하세요. 규칙 하나를 고칠 때는 아래처럼 규칙 ID까지 지정하세요. Stack 9.5부터 세트 PUT에 `append=true`를 지정하면 기존 규칙을 유지하면서 같은 ID의 규칙은 덮어씁니다. 기본값은 `false`입니다. 갱신을 미루는 `refresh=false`는 Stack 9.1부터 쓸 수 있습니다.

백업에 규칙이 전부 들어갔는지는 `count`만 보고 알 수 없습니다. [Elasticsearch 9.6.0 Trial에서 11개 규칙을 두 번 복원했습니다](https://github.com/Munsik/engineering-notes/tree/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/editorial-103/restore-and-scope). 편집을 멈춘 상태에서 기본 조회의 `count`는 11이었지만 `synonyms_set`에는 10개만 있었습니다. 두 번 모두 이 배열만 새 세트에 넣으면 `r10`이 빠졌습니다. `from=10&size=10`으로 다음 페이지까지 받아 복원하니 11개 규칙의 ID와 내용이 원본과 일치했습니다.

예를 들어 복원 파일에서 `r10`의 내용만 `pc10, computer10`에서 `pc10, computer1`로 바뀌면 규칙 수와 ID 11개가 모두 일치합니다. 복구할 때는 `append=true`로 직전 규칙을 추가해도 새 ID가 남습니다. 세트 전체를 직전 버전으로 교체한 뒤 변경 전 백업과 ID별 규칙 본문까지 대조하고, 차이가 있으면 배포를 보류하세요. 복원 뒤에는 실제 검색도 따로 확인하세요.

```console
# 세트 목록과 세트별 규칙 수
GET _synonyms

# 세트 첫 페이지와 개별 규칙
GET _synonyms/ko-domain
GET _synonyms/ko-domain/laptop

# 규칙 하나만 바꾸기
PUT _synonyms/ko-domain/laptop
{ "synonyms": "노트북, 랩탑, 랩톱" }

# laptop 규칙을 원래대로 복구
PUT _synonyms/ko-domain/laptop
{ "synonyms": "노트북, 랩탑" }

```

규칙도 Nori 토크나이저와 `ko_pos`, `nori_readingform`, `lowercase`를 차례로 거칩니다. `title`은 [`match`](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-match-query)로 시험하세요. 여러 토큰으로 확장된 표현은 기본적으로 구문으로 찾습니다. 동의어가 붙은 토큰에는 `fuzziness`가 적용되지 않습니다. [`term`](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-term-query)은 검색어를 분석하지 않아 이 규칙을 거치지 않습니다.

## 재색인 없이 바뀌는지

문서 세 건(랩탑, 갤럭시, 블루투스이어폰)이 있는 index에 동의어 규칙을 하나 추가했습니다.

```console
PUT _synonyms/lab-syn-b/r2
{ "synonyms": "갤럭시, galaxy" }
```

[실험 B](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/search/synonyms/results/exp_b.json)의 응답에서 `ko_search`가 규칙을 다시 읽은 것을 확인했습니다. 그런데 `galaxy`로 조회한 `_count`는 변경 전후 모두 0건이었습니다. 분석기가 바뀌었는데도 같은 건수가 나온 이유를 확인하기 위해 조회 방법을 바꿨습니다.

<span id="바꾼-직후-같은-요청이-옛-결과를-돌려준다"></span>

### 동의어를 바꿨는데 건수가 그대로라면

[별도 실험 H](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/search/synonyms/results/exp_h.json)에서는 ECH 9.5.5에서 규칙을 추가한 직후 이전과 같은 `_count` 요청은 0건, `size: 10` 검색은 1건을 반환했습니다. 이때 캐시 적중 횟수는 1에서 2로 늘었고 캐시 미스는 1회로 유지됐습니다. 요청 캐시를 비운 뒤 `_count`도 1건이 됐습니다. 로컬 9.6.0 두 회차에서도 건수와 캐시 적중·미스 횟수가 같았습니다.

캐시만 우회하면 어떻게 될까요? [9.6.0에서 두 번 더 확인했습니다](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/synonym-cache). 매번 새 컨테이너에서 primary 하나에 `laptop` 문서 한 건을 넣고 `notebook`을 검색했습니다. 자동 새로 고침은 끄고 문서를 넣을 때 한 번만 새로 고쳤습니다. Nori의 영향을 분리하려고 standard 토크나이저를 썼습니다. 아래는 `laptop, notebook`을 추가한 직후 같은 순서로 실행한 결과입니다.

| 요청 | 1회차 | 2회차 |
| --- | ---: | ---: |
| 앞서 실행한 `_count` | 0건 | 0건 |
| 앞서 실행한 `_search`, `size: 0` | 0건 | 0건 |
| 같은 `size: 0` 검색에 `request_cache=false` 지정 | 1건 | 1건 |
| `_search`, `size: 10` | 1건 | 1건 |
| 요청 캐시를 비운 뒤 `_count`와 `size: 0` 재실행 | 각각 1건 | 각각 1건 |

두 회차 모두 첫 두 요청에서 캐시 적중 횟수가 2에서 3, 4로 늘었습니다. 우회한 검색은 적중 횟수가 4인 채로 기존 문서를 찾았습니다. 이 조건에서는 이전 결과가 캐시에 남아 있었습니다. 얼마나 오래 남는지는 측정하지 않았습니다.

[기본 설정](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-request-cache)에서 `size: 0` 검색은 캐시 대상이 될 수 있습니다. `now`를 쓰는 query는 대부분 캐시되지 않습니다. 같은 query를 캐시 없이 보내 결과를 비교하세요. [분석기 재로딩 안내](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-reload-search-analyzers)에 따라 해당 index의 요청 캐시를 비운 뒤 원래 요청으로 다시 확인하세요.

```console
POST catalog-v2/_cache/clear?request=true
```

## Nori와 같이 쓸 때 rule이 빠지는 조건

동의어 규칙도 먼저 토큰으로 나뉩니다. 이때 한 위치에 토큰이 둘 이상 겹치면 규칙을 만들지 못할 수 있습니다([Synonym graph token filter](https://www.elastic.co/docs/reference/text-analysis/analysis-synonym-graph-tokenfilter#analysis-synonym-graph-token-order)). ECH 9.5.5의 실험 H와 로컬 9.6.0 반복에서는 중간 위치가 비어도 규칙이 실패했습니다. Nori에서 확인한 세 가지 사례입니다.

| 원인 | 예 | `lenient: true`(실험 설정) | `lenient: false` |
| --- | --- | --- | --- |
| 검색 분석기가 `decompound_mode: mixed` | `노트북, 랩탑`(노트북은 노트, 북으로 나뉘는 복합명사) | 오류 없이 규칙 누락 | index 생성 직후 red(9.5.7 오류 원문은 보존하지 않음. 9.6.0 반복의 할당 실패 원인은 `term: 노트북 analyzed to a token (노트) with position increment != 1 (got: 0)`) |
| 품사 필터가 단어를 모두 지움 | `그리고, 그러나`(접속부사), `의, 에서`(조사) | 갱신 실패 0건. 로컬 9.6.0 두 회차에서 `그리고`와 `에서`의 분석 토큰은 각각 0개 | `term: 그리고 was completely eliminated by analyzer` |
| 품사 필터가 단어 가운데를 지움 | `검증용규칙`(접미사 "용"이 빠짐) | 로컬 9.6.0 두 회차 모두 갱신 실패 0건, 해당 규칙으로 검색한 결과는 미확인 | `term: 검증용규칙 analyzed to a token (규칙) with position increment != 1 (got: 2)` |

같은 세트로 `decompound_mode`만 바꿨을 때의 결과입니다.

| 검색어 | `discard` | `mixed` | `none` |
| --- | --- | --- | --- |
| 노트북 | 랩탑, 노트, 북 | 노트북, 노트, 북(**규칙 누락**) | 랩탑, 노트북 |
| 핸드폰 | 휴대, 스마트, 핸드, 폰 ... | 핸드폰, 핸드, 폰(**규칙 누락**) | 휴대폰, 스마트폰, 핸드폰 |
| 갤럭시 | galaxy, 갤럭시 | galaxy, 갤럭시 | galaxy, 갤럭시 |

이 실험에서 `mixed`를 쓰자 복합명사가 든 규칙이 빠졌습니다. “갤럭시”처럼 나뉘지 않는 단어는 여전히 검색됐습니다. 이런 단어만 확인하면 누락을 놓칠 수 있습니다.
`lenient`의 기본값은 `updateable`을 따릅니다. 여기서는 `updateable: true`로 설정했습니다. 위 사례에서는 일부 규칙이 빠져도 실패가 표시되지 않았습니다. 필터가 동의어 중 일부만 지우면 남은 표현끼리는 연결될 수도 있습니다. 이 경우는 시험하지 않았습니다.

[동의어 맵을 만들 때](https://www.elastic.co/docs/reference/text-analysis/analysis-synonym-graph-tokenfilter#synonym-graph-tokenizer-circuit-breaker)는 Stack 9.4부터 정식 지원되는 circuit breaker가 heap 사용량을 확인합니다. [상위 circuit breaker 한도](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings)의 기본값은 `indices.breaker.total.use_real_memory: true`이면 heap의 95%, `false`이면 70%입니다. 한도에 걸리면 `lenient: true`에서는 빈 동의어 맵을 쓰고 오류를 로그에 남깁니다. `false`에서는 해당 index가 red 상태가 됩니다.

<span id="lenient-false에서-생기는-시한폭탄"></span>

<span id="색인을-다시-열-때-드러나는-오류"></span>

## index를 다시 열 때 드러나는 오류

`lenient: false`에서 잘못된 규칙을 저장하자 분석기 갱신은 실패했지만 기존 검색어로는 여전히 1건이 나왔습니다. index를 닫았다가 다시 열자 같은 검색이 실패했습니다.

| 단계 | 결과 |
| --- | --- |
| 1. `lenient: false`로 설정하고 `노트북, 랩탑` 적용 | green, “노트북” 검색 1건 |
| 2. 분석할 수 없는 규칙 `그리고, 그러나` 저장 | `result: created`. 세트에는 규칙이 남았지만 `reload_analyzers_details`에는 실패 1건이 기록됨 |
| 3. 그대로 검색 | 1건. 같은 `_count`만으로는 캐시 영향을 배제할 수 없음 |
| 4. index를 닫았다가 다시 열기 | **red**. 로컬 9.6.0 두 회차 모두 `_open?wait_for_active_shards=0`은 HTTP 200이었지만 3초를 기다린 뒤 확인한 활성 primary shard는 0개였고 `_count`는 HTTP 503 반환 |
| 5. 잘못된 규칙 삭제 | 2초 뒤 한 번 확인했을 때도 red |
| 6. 다시 닫고 열기 | green, 검색 1건 |

실험 [C](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/search/synonyms/results/exp_c.json)에서는 `result: created`와 함께 `reload_analyzers_details._shards.failed: 1`이 기록됐고, 세트 조회에도 문제 규칙이 남았습니다. 재시작과 shard 이동은 별도로 시험하지 않았습니다. 운영에서는 문제 규칙을 먼저 복구하고 할당 실패 원인을 확인하세요. index를 닫으면 그동안 검색할 수 없습니다.

설정에 따라 점검할 항목이 달라집니다.
- 로컬 9.6.0 두 회차에서 `lenient`를 기본값(여기서는 `true`)으로 두자 같은 규칙을 넣어도 갱신 실패는 0건이었습니다. 다시 연 index는 green이고 ‘노트북’은 1건이었습니다. 이 검색은 기존 규칙만 거칩니다. 새 규칙이 필요한 검색어도 따로 확인하세요.
- `lenient: false`에서는 저장 직후 응답에서 갱신 실패 대상을 확인하세요. [index 열기](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-open) 요청이 성공해도 [index 상태](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-health)에서 primary shard가 활성화됐는지 살피고 실제 검색을 확인하세요.

가용성이 우선이면 격리한 환경에서 `lenient: false`로 검증한 뒤 운영에는 `true`로 반영합니다. 필수 동의어가 하나라도 빠지면 안 되는 서비스라면 새 세트로 필수 검색어가 모두 통과할 때까지 변경을 보류하세요. 반영 후에 깨지면 직전 세트로 복구합니다.

## 안전한 변경 절차

검증 전용 세트 `syn-validate`를 유효한 `노트북, 랩탑` 규칙으로 초기화하세요. 위 `catalog-v2` 설정을 복사해 `syn-validator`를 만들되 `ko_syn`에 `"synonyms_set": "syn-validate"`와 `"lenient": false`를 지정합니다. 단일 노드 실습은 replica 수를 0으로 설정해야 green이 됩니다.

규칙 [PUT](https://www.elastic.co/docs/api/elasticsearch/operation/operation-synonyms-put-synonym-rule) 응답에서 `reload_analyzers_details._shards.failed`가 0이고 `reload_details`에 대상 index와 `ko_search`, 갱신된 노드가 있는지 확인하세요. 갱신은 shard가 있는 노드별로 진행됩니다. 공유 세트라면 영향받는 모든 index와 노드를 대조하세요.

```mermaid
 flowchart TD
  A["격리한 세트에서 후보 시험"] --> B{"갱신과 검색 결과가 모두 맞나?"}
  B -->|"아니요"| C["후보 삭제 후 원인 수정"]
  C --> A
  B -->|"예"| D["후보 삭제와 복구 확인"]
  D --> E["운영 반영 후 갱신 확인과 캐시 삭제"]
  E --> F{"기대 ID와 제외 ID가 맞나?"}
  F -->|"아니요"| G["직전 버전 복구 후 재검사"]
  F -->|"예"| H["변경 유지"]
```

세트를 처음 만들 때는 아직 참조하는 index가 없어 `reload_details`가 비어 있을 수 있습니다. 반면 이미 연결한 index가 목록에서 빠지면 배포를 멈추고 세트 이름과 분석기 설정을 확인하세요.

아래 예에서는 검증 index에만 문서를 넣습니다. `cand-1`과 `cand-2`는 비어 있는 ID를 사용하세요. 한 번에 한 후보만 처리하고, 응답을 확인한 뒤 다음 요청을 실행합니다.

```console
GET _cluster/health/syn-validator?wait_for_status=green&timeout=30s

PUT syn-validator/_doc/test-1?refresh=true
{ "title": "무선이어폰" }

PUT _synonyms/syn-validate/cand-1
{ "synonyms": "그리고, 그러나" }

DELETE _synonyms/syn-validate/cand-1

GET syn-validator/_search?request_cache=false
{ "query": { "match": { "title": { "query": "블루투스이어폰", "operator": "and" } } } }

PUT _synonyms/syn-validate/cand-2
{ "synonyms": "무선이어폰, 블루투스이어폰" }

GET syn-validator/_search?request_cache=false
{ "query": { "match": { "title": { "query": "블루투스이어폰", "operator": "and" } } } }

DELETE _synonyms/syn-validate/cand-2
```

`cand-1`은 품사 필터가 단어를 지워 탈락합니다. `match`의 기본값인 `or`로 검색하면 동의어가 없어도 두 표현에 공통으로 들어 있는 ‘이어폰’만으로 `test-1`이 나올 수 있습니다. 그래서 `operator: "and"`로 조건을 고정합니다. `cand-2`를 추가하기 전에는 `test-1`이 없어야 하고 추가한 뒤에는 나와야 합니다. 규칙을 삭제한 뒤에는 분석기 갱신을 확인하고 같은 검색을 반복해 `test-1`이 다시 빠졌는지 보세요. 요청이 중단됐다면 남은 후보를 먼저 조회하고 정리하세요. [`_validate/query`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-validate-query)는 검색을 실행하지 않습니다. 배포 전에는 운영 세트 전체를 복제해 필수 query와 오탐 사례도 확인하세요.

[로컬 9.6.0 Basic과 Nori에서 두 번](https://github.com/Munsik/engineering-notes/tree/a54395b11aa69391d732864e7b221d9389ece86d/labs/editorial-103/rule-check) 검증 index로 위 후보를 시험했습니다. 두 회차 모두 `cand-1`은 HTTP 201로 저장됐지만 분석기 갱신은 한 건 실패했습니다. 이 규칙을 삭제하고 `cand-2`를 추가하기 전, 추가한 뒤, 삭제한 뒤에 검색한 결과는 각각 0건, 1건(`test-1`), 0건이었습니다. 아래 운영 반영 예시는 실행하지 않았습니다.

[Elasticsearch 9.6.0 Trial에서 두 번](https://github.com/Munsik/engineering-notes/tree/bffb67a8d01fb3ef9878284f891d0e7e215d41bf/labs/editorial-103/tier-and-synonym) 영문 제목 `navy case`(a)와 `red case`(b)를 넣고 `blue case`를 검색했습니다. `blue => navy` 규칙을 넣기 전과 넣은 뒤, 다시 지운 뒤에도 기본 검색은 `case`가 같은 두 상품을 모두 찾았습니다. `and`로 검색하면 규칙이 있을 때만 a가 나왔고 나머지 두 번은 결과가 없었습니다. 여기서는 `standard` 토크나이저를 썼습니다. 위 Nori 검증과 마찬가지로 규칙의 영향을 구분하기 위해 `and`를 썼습니다. 운영에서 쓰는 검색 조건도 그대로 시험하세요.

변경 전에 아래 GET 요청 세 개를 먼저 실행해 비교할 결과를 남기세요. 검증을 통과한 규칙만 반영하세요. 아래 예에서는 `earphone`이 비어 있는 ID라고 가정합니다. 분석기 갱신에 실패하면 배포를 멈추고 직전 버전을 복구하세요. 갱신에 성공하면 아래 순서대로 요청 캐시를 우회해 검색한 뒤 캐시를 비우고 일반 검색을 반복하세요.

```console
PUT _synonyms/ko-domain/earphone
{ "synonyms": "무선이어폰, 블루투스이어폰" }

GET catalog-v2/_validate/query?explain
{ "query": { "match": { "title": { "query": "블루투스이어폰", "operator": "and" } } } }

GET catalog-v2/_search?request_cache=false
{ "query": { "match": { "title": { "query": "블루투스이어폰", "operator": "and" } } } }

POST catalog-v2/_cache/clear?request=true

GET catalog-v2/_search
{ "query": { "match": { "title": { "query": "블루투스이어폰", "operator": "and" } } } }
```

`catalog-v2`를 위 설정으로만 만들었다면 문서가 없어 0건입니다. 실제 비교에는 변경 전부터 기대 문서와 제외할 문서가 있는 index를 쓰세요. 아래는 기존 [실험 E](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/search/synonyms/results/exp_e.json)에서 후보 네 개를 검증하고 통과한 두 개를 실험용 세트 `lab-syn-prod`에 추가한 결과입니다. 여기서는 분석기 갱신과 세트 내용까지 확인했고 상품 검색은 시험하지 않았습니다.

| 규칙 | 검증 결과 | 실험용 세트 반영 |
| --- | --- | --- |
| `갤럭시, galaxy` | 통과 | 반영 |
| `그리고, 그러나` | `term: 그리고 was completely eliminated by analyzer` | 제외 |
| `무선이어폰, 블루투스이어폰` | 통과 | 반영 |
| `의, 에서` | `term: 에서 was completely eliminated by analyzer` | 제외 |

검증 세트에 잘못된 규칙이 남으면 검증 index도 다시 열리지 않을 수 있습니다.

### 규칙을 자주 바꾼다면

- 규칙 파일을 저장소에서 관리하고 CI에서 검증한 버전을 API로 반영하세요. 문제가 생기면 [변경 이력](../../change/01-change-map/)에서 직전 버전을 찾을 수 있습니다.
- 규칙별로 `laptop`, `typo-galaxy`처럼 용도를 알아볼 수 있는 ID를 붙이면 개별 수정과 삭제가 쉽습니다.
- 여러 규칙을 한꺼번에 반영한다면 각 요청에 `?refresh=false`를 붙인 뒤 마지막에 대상 index의 검색 분석기를 다시 불러오세요. 실험에서는 `POST <index>/_reload_search_analyzers`를 호출한 뒤에야 검색어 분석 결과가 바뀌었습니다.

```console
PUT _synonyms/ko-brand/model3?refresh=false
{ "synonyms": "모델3, model3" }

# 나머지 규칙도 같은 방식으로 refresh=false를 붙여 넣는다

POST catalog-v2/_reload_search_analyzers
POST catalog-v2/_cache/clear?request=true
```

reload 전후로 `_validate/query?explain`에 `match: model3`을 보내 차이를 확인하세요. 같은 규칙을 넣은 로컬 9.6.0 두 회차에서 `모델3`의 분석 토큰은 reload 전 `모델`, `3`이었고 reload 뒤 `model`, `모델`, `3`, `3`이었습니다.

- 이 한국어 예제에서는 조사와 접미사를 뺀 명사 원형을 씁니다. 사용자 사전에 넣은 단어는 사전 표기와 맞춥니다.
- 사전을 바꾸면 세트 전체를 다시 검증하세요. 규칙을 분석한 결과가 달라져 기존 규칙이 빠질 수 있습니다.

<span id="reload를-포함해도-일괄-반영이-빨랐을까"></span>

## 다시 불러오는 시간을 포함한 일괄 반영 속도

실험 F에서는 일괄 반영 시간에서 마지막 분석기 갱신을 뺐습니다. 아래는 그 시간까지 포함한 별도 비교입니다. 로컬 9.6.0 노드 하나에서 같은 초기 동의어 세트로 조건마다 새 index를 만들고 동일한 규칙 20개를 추가했습니다. 두 번째는 순서를 뒤집었습니다. `refresh=false` PUT 왕복 시간의 합은 486.400 / 448.752ms, 마지막 reload는 14.171 / 6.057ms였습니다. 합계 500.571 / 454.809ms로 매번 갱신한 582.975 / 536.212ms보다 두 번 모두 짧았습니다.

`모델3`에 대한 `model` 토큰은 일괄 방식에서 reload 전에는 나오지 않았습니다. 반영 대기 시간이 길면 개별 갱신을, 처리 시간이 길면 일괄 갱신과 마지막 토큰 확인을 고려하세요. 두 번의 비교로 운영 환경의 절감률은 예측할 수 없습니다. 합계는 API 왕복의 합이며 검사용 분석 요청과 실제 사용자 검색 지연은 제외했습니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [당시 코드](https://github.com/Munsik/engineering-notes/tree/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/replay) · [syn1.json](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/replay/results/syn1.json) · [syn2.json](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/replay/results/syn2.json)

## 기존 규칙을 남기는 방법

제목이 `laptop`인 상품 `a` 한 건에 기존 규칙 `old`(`notebook => laptop`)가 있습니다. 새 규칙 `new`(`portable => laptop`)를 추가하려 합니다. 직전 버전으로 복구할 때와 새 버전을 배포할 때 각각 어떤 검색어로 `a`가 나와야 할지 먼저 적어 보세요.

[로컬 Elasticsearch 9.6.0 Basic의 두 회차](https://github.com/Munsik/engineering-notes/tree/313d9851bc8b56ac38c3492eb34ae4cd3abbce5a/labs/editorial-103/keep-matches) 모두 `standard` 토크나이저와 소문자 변환, 검색 시점의 `synonym_graph`를 썼습니다. 각 단계에서 요청 캐시를 끄고 두 검색어로 한 번씩 검색했습니다. 표는 두 회차에서 일치한 문서 ID입니다.

| 세트 변경 순서 | `notebook` | `portable` |
| --- | --- | --- |
| 1. 기존 규칙만 사용 | `a` | 없음 |
| 2. 새 규칙만 넣어 세트 교체 | 없음 | `a` |
| 3. 두 규칙을 함께 넣어 세트 교체 | `a` | `a` |
| 4. 기존 규칙만 있던 상태로 복구 | `a` | 없음 |
| 5. 별도 ID로 새 규칙 추가 | `a` | `a` |

2단계에서도 `titles`의 `lookup` 분석기는 갱신됐고 일치 건수 합계는 1건이었습니다. 빠진 규칙은 세트 조회에서, 놓친 상품은 `notebook` 검색에서 드러났습니다. 4단계와 5단계를 구분해 [배포 여부를 판단하세요](#key-takeaway).

이 표본에는 오탐을 확인할 두 번째 상품이 없고 일반 검색도 실행하지 않았습니다. 실제 검증에서는 버전별로 검색어와 필수·제외 ID, 확인할 결과 범위를 정해 두세요. [검색 응답](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search)에서 `timed_out`이 참이거나 `_shards.failed`가 0보다 크면 판정을 보류하세요. 첫 페이지에 없는 상품도 다음 페이지에 나올 수 있습니다.

## 판단 기준

한국어 상품명은 실제 Nori 설정으로 다시 검증하세요. 표기 차이를 해결해도 필요한 문서가 빠지면 [후보 검색 방식](../06-retrieval-layer/)을 검토하세요.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**기존 검색어로 필수 상품을 찾지 못하면 검색 운영자는 새 규칙 배포를 멈추세요.** 두 검색어의 결과를 합치면 1건으로 같아도, `notebook` 대신 `portable`만 상품 `a`를 찾았다면 기존 검색이 깨졌습니다.

복구할 때는 저장된 규칙의 ID와 내용을 직전 버전과 대조하고 그 버전을 복원하세요. 이 예에서는 `notebook`으로만 `a`가 나오면 복구에 성공한 겁니다. `portable`이 0건인 게 정상입니다. 새 규칙 배포는 계속 보류하세요.

배포를 재개하려면 기존 규칙과 새 규칙을 함께 넣고 두 검색어 모두 `a`를 찾는지 확인하세요. 복구와 새 버전 검증 때마다 대상 분석기의 갱신을 확인하고, 요청 캐시를 우회해 검색한 뒤 캐시를 비우고 일반 검색을 반복하세요. 새 버전에서 두 방식 모두 검색어별 필수 ID가 전부 나오고 제외 ID가 하나도 나오지 않아야 합니다. 갱신 실패, 검색 시간 초과, shard 실패가 있으면 재개하지 마세요.

</aside>

| 상황 | 권장 |
| --- | --- |
| 단어가 잘못 잘림 | 사용자 사전, 재색인 일정에 맞춰 반영 |
| 같은 뜻, 다른 표기 | Synonyms API와 검색 분석기의 `synonym_graph` |
| 자주 나오는 오타 몇 개 | 단방향 규칙(`오타 => 정답`) |
| 불특정 오타, 뜻이 비슷한 말 | fuzziness, 의미 검색. 검색 품질 단계에서 측정 |
| 검색 분석기의 `decompound_mode` | `discard` 또는 `none` 검토. 실험에서 `mixed`로 분석한 복합명사 규칙이 누락됨 |
| `lenient` | 검증은 `false`로 진행. 운영에서 `true`를 쓰면 갱신 뒤 필수 검색어 확인 |
| 규칙 반영 직후 | 갱신 대상과 실패 수 확인, 요청 캐시 삭제 후 실제 검색 ID 비교 |
| 대규모 규칙 세트 | heap 사용량과 상위 circuit breaker 한도 확인. 분야별로 세트를 나누고 9.5 이상이면 필터 하나에 여러 세트 지정 |
| 대량 변경 | `refresh=false`로 저장한 뒤 마지막에 분석기 갱신 |
| 9.4 이하 | 세트 하나에 규칙을 모으고 동의어 필터를 이어 붙이지 않음 |

## 참고 문서

- [Configure synonyms in Elasticsearch](https://www.elastic.co/docs/solutions/search/full-text/search-with-synonyms)
- [Synonym graph token filter](https://www.elastic.co/docs/reference/text-analysis/analysis-synonym-graph-tokenfilter)
- [Create or update synonyms set API examples](https://www.elastic.co/docs/solutions/search/full-text/create-update-synonyms-api-example)
- [Create or update a synonym set API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-synonyms-put-synonym)
- [Reload search analyzers API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-reload-search-analyzers)
- [Shard request cache](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-request-cache)
- Search Labs: [Update your synonyms in Elasticsearch: Introducing the synonyms API](https://www.elastic.co/search-labs/blog/update-synonyms-elasticsearch-introducing-synonyms-api)
- Search Labs: [Elasticsearch synonyms: Phrase synonyms using the synonyms API](https://www.elastic.co/search-labs/blog/phrase-synonyms-api)
