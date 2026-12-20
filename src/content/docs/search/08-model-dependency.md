---
title: "Elasticsearch embedding 모델 교체와 검색 품질 검증"
description: "차원이 같아도 서로 다른 모델의 벡터를 섞으면 오류 없이 순위가 바뀔 수 있습니다. 새 index에서 문서와 질문의 모델을 맞춘 뒤 검색 결과를 비교하고 alias를 전환합니다."
related:
  - search/06-retrieval-layer
  - search/10-rag-evaluation
  - change/10-data-migration
sidebar:
  label: 08. 모델 의존성과 교체
  order: 8
---

임베딩 모델을 교체한 뒤에도 오류는 없고 벡터 차원도 같습니다. 그런데 같은 질문에서 상위 문서가 달라졌습니다. 새 질의 벡터를 기존 문서 벡터와 비교해도 되는지 무엇으로 확인할까요?

:::note[기준]
- Elasticsearch 9.x 기준입니다. 공식 문서는 2026년 11월에 다시 확인했습니다.
- 모델은 [06](../06-retrieval-layer/)과 같이 EIS의 Jina 모델 기준입니다. 같은 원리가 다른 embedding 제공자에도 적용됩니다.
- 실측은 Elastic Cloud Hosted 9.5.5에서 Kibana console proxy로 했습니다. 06의 문서 묶음과 질의 36개를 그대로 씁니다.
- 실험 코드와 결과는 [`labs/search/model-dependency/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/model-dependency)에 있습니다.
- 로컬 Elasticsearch 9.6.0 환경에서 모델 전환과 복귀 시간, 검색 품질도 두 차례 확인했습니다.

Elastic Inference Service는 Enterprise 항목입니다. 실제 모델과 리전 가용성은 대상 배포에서 확인하세요. ([자체 구축](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), 2026-12-19)
:::

[핵심 판단](#key-takeaway)

## 모델에 의존하는 지점

```mermaid
flowchart LR
  subgraph IDX["색인"]
    D["문서"] --> M1["모델 A로 embedding"] --> V[("vector 저장")]
  end
  subgraph SRCH["검색"]
    Q["질의"] --> M2["모델 ?로 embedding"] --> S["가까운 vector 찾기"]
  end
  V --> S
  M2 -.->|"A가 아니면<br/>오류 없이 순위만 틀어짐"| S
```

어긋나는 경우는 네 가지입니다.

| 경우 | 언제 생기나 | 오류가 나나 |
| --- | --- | --- |
| 기본 endpoint가 바뀜 | `inference_id` 없이 만든 index를 업그레이드 뒤에 새로 만들 때 | 나지 않음 |
| 같은 차원의 다른 모델로 `inference_id`를 바꿈 | mapping만 고쳐 모델을 바꾸려 할 때 | 나지 않음 |
| 차원이 다른 모델로 바꿈 | nano(768)나 `dimensions`를 줄인 endpoint로 갈 때 | 납니다 |
| 여러 index를 한 번에 검색 | alias나 wildcard가 모델이 다른 index를 함께 가리킬 때 | 나지 않음 |

## 기본 endpoint는 버전마다 다르다

`semantic_text`에 `inference_id`를 적지 않으면 기본 endpoint를 씁니다. 기본값은 배포 형태와 버전에 따라 다릅니다([Default endpoints](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-setup-configuration#default-endpoints)).

| ECH 버전 | 기본 `inference_id` | 모델 |
| --- | --- | --- |
| 9.0에서 9.2 | `.elser-2-elasticsearch` | ELSER, ML node에서 실행 |
| 9.3 | `.elser-2-elastic` | ELSER, EIS에서 실행 |
| 9.4 이후 | `.jina-embeddings-v5-text-small` | Jina v5 text small, EIS에서 실행 |

lab(ECH 9.5.5)에서 `inference_id` 없이 만든 필드의 mapping을 보면 `.jina-embeddings-v5-text-small`, 1024차원, `cosine`이 들어가 있었습니다.

문제는 index를 날짜나 버전마다 새로 만드는 구성입니다. 9.3에서 만든 index는 ELSER로, 9.4로 올린 뒤 만든 index는 Jina로 embedding됩니다. 두 index를 한 alias로 검색하면 sparse와 dense 점수가 섞입니다. 공식 문서도 이 경우를 경고합니다.
운영 index에는 `inference_id`를 항상 적습니다. index template에도 적습니다.

```json
PUT _index_template/it-manual
{
  "index_patterns": ["it-manual-*"],
  "template": {
    "mappings": {
      "properties": {
        "content": {
          "type": "semantic_text",
          "inference_id": ".jina-embeddings-v5-text-small"
        }
      }
    }
  }
}
```

## 같은 차원의 다른 모델로 바꾸면 조용히 망가진다

`semantic_text`의 `inference_id`는 Stack 9.3부터 update mapping API로 바꿀 수 있습니다. 공식 문서는 "새 endpoint가 지금 것과 호환될 때" 바꿀 수 있고, 이미 색인된 embedding과 호환되는 모델, 보통은 같은 모델이어야 한다고 적고 있습니다.
Elasticsearch가 확인하는 호환은 차원, similarity 같은 모델 설정입니다. 모델이 같은지는 확인하지 않습니다.

`jina-embeddings-v3`로 색인한 index(65개 절)의 `inference_id`를 `jina-embeddings-v5-text-small`로 바꿨습니다. 둘 다 1024차원, `cosine`입니다.

```json
PUT lab-rl-c4/_mapping
{
  "properties": {
    "content": {
      "type": "semantic_text",
      "inference_id": ".jina-embeddings-v5-text-small",
      "chunking_settings": { "strategy": "none" }
    }
  }
}
```

요청은 성공했습니다. 이후 검색 결과는 이렇습니다.

| | 정답 절 1등 | 정답 문서 1등 |
| --- | --- | --- |
| 바꾸기 전(v3로 색인, v3로 검색) | 0.889 | 0.944 |
| 바꾼 뒤(v3로 색인, v5 small로 검색) | 0.000 | 0.056 |

"SL-2040"의 상위 3개가 Kubernetes 자원 할당, 알림 규칙, 당직 문서였습니다. 오류도 경고도 없었습니다. 같은 차원이라도 모델이 다르면 vector 공간이 다르기 때문입니다.

차원이 다른 모델(nano 768차원 index를 v5 small 1024차원으로)로 바꾸려 하면 거부됩니다.

```text
Cannot update [semantic_text] field [content] because inference endpoint [.jina-embeddings-v5-text-nano] with model settings [service=elastic, task_type=text_embedding, dimensions=768, similarity=cosine, element_type=float, ...
```

`inference_id` 변경은 같은 모델을 가리키는 endpoint 이름을 바꿀 때만 씁니다. 예를 들어 같은 모델로 색인용과 검색용 endpoint를 나눠 `search_inference_id`를 따로 줄 때입니다. 모델을 바꿀 때는 아래의 새 index 절차를 따릅니다.

## similarity와 정규화

`semantic_text`는 모델 설정에서 similarity를 가져오므로 직접 정하지 않습니다. 외부 모델의 vector를 `dense_vector`에 직접 넣을 때는 정해야 합니다.

| similarity | 조건 | 쓰는 경우 |
| --- | --- | --- |
| `cosine`(기본) | 없음. 색인할 때 unit length로 정규화합니다 | 모델 출력이 정규화돼 있는지 모를 때 |
| `dot_product` | float vector는 문서와 질의 모두 unit length여야 합니다 | 모델 출력이 항상 정규화돼 있다고 보장될 때 |

`dot_product`의 허용 오차는 문서에 없어 직접 넣어 봤습니다. 4차원 vector의 길이를 조금씩 늘렸습니다.

| vector 길이 | 결과 |
| --- | --- |
| 1.0 | 색인됨 |
| 1.0001 | 색인됨 |
| 1.001 | 거부: `The [dot_product] similarity can only be used with unit-length vectors.` |
| 1.01, 1.05 | 거부 |

외부 모델이 버전을 올리며 정규화를 빼거나, float를 다른 정밀도로 바꿔 길이가 1에서 조금 벗어나면 그날부터 색인이 거부됩니다. 이 경우는 오류가 나서 알 수 있지만, 수집 pipeline 전체가 멈춥니다. 출력 정규화를 제가 통제할 수 없는 모델이면 `cosine`을 씁니다.

## 교체 절차: 새 index, 검증, alias 전환

모델을 바꿀 때는 새 index를 만들고, 검증하고, alias를 한 번에 옮깁니다.

```mermaid
flowchart TD
  A["서비스는 alias로만 검색<br/>it-manual → it-manual-v3-2026-11"] --> B["새 index 생성<br/>it-manual-v5s-2026-11, inference_id 명시"]
  B --> C["reindex<br/>embedding을 새 모델로 다시 만듦"]
  C --> D["같은 질의 세트로 새 index 직접 검증"]
  D --> E{"기준 이상"}
  E -->|"예"| F["_aliases 한 요청으로<br/>remove + add"]
  E -->|"아니오"| G["새 index 삭제, alias 그대로"]
  F --> H["옛 index는 보관 기간 뒤 삭제<br/>되돌릴 때는 alias만 다시 옮김"]
```

```json
POST _reindex?wait_for_completion=true
{
  "source": { "index": "lab-md-v3-2026-11" },
  "dest": { "index": "lab-md-v5s-2026-11" }
}

POST _aliases
{
  "actions": [
    { "remove": { "index": "lab-md-v3-2026-11", "alias": "lab-md-search" } },
    { "add": { "index": "lab-md-v5s-2026-11", "alias": "lab-md-search", "is_write_index": true } }
  ]
}
```

lab에서 65개 절을 reindex하는 데 0.5초가 걸렸고 실패는 없었습니다. 대상 index의 `inference_id`가 원본과 달라서 embedding을 새로 만들었습니다. 원본과 같은 `inference_id`면 `_source.exclude_vectors: false`로 embedding을 그대로 옮겨 inference를 다시 하지 않을 수 있습니다(Stack 9.2+). 실제 운영 규모에서는 문서 수와 EIS 색인 rate limit(v5 small은 분당 30,000 요청, 30,000,000 token)으로 걸리는 시간을 먼저 계산합니다.

전환 중에 하기 쉬운 실수가 alias가 두 index를 함께 가리키는 상태입니다. 두 index를 같이 검색하자 오류 없이 결과가 나왔습니다. `semantic` 질의는 index마다 그 index의 모델로 질의를 embedding하므로 각자 점수는 나옵니다. 하지만 같은 절이 두 번 나왔고, 서로 다른 모델의 점수가 한 순위에 섞였습니다.

| 순위 | index | 절 | 점수 |
| --- | --- | --- | --- |
| 1 | v5 small | vpn-win#3 | 0.706 |
| 2 | v3 | vpn-win#3 | 0.699 |
| 3 | v3 | vpn-mac#3 | 0.680 |
| 4 | v5 small | vpn-mac#3 | 0.651 |

alias 전환은 remove와 add를 한 `_aliases` 요청에 넣어 원자적으로 합니다. 두 요청으로 나누면 그 사이에 위 상태가 생깁니다.

## EIS를 쓸 때 대비할 것

| 변화 | 영향 | 대비 |
| --- | --- | --- |
| 모델 EOL | 정해진 날짜 뒤 endpoint를 쓸 수 없음 | EIS 모델 목록의 EOL 날짜를 운영 일정에 넣고, 그 전에 위 절차로 교체 |
| region preference 변경 | 허용 region에 모델이 없으면 요청이 실패하고 다른 region으로 넘기지 않음 | 바꾸기 전에 쓰는 모델이 그 region에 있는지 확인 |
| rate limit | 넘으면 429. 재색인과 대량 색인에서 먼저 닿음 | bulk 크기와 동시성을 조절하고, 전체 재색인 시간을 미리 계산 |
| 지연 | 검색마다 질의 embedding 왕복이 들어감. 서울 ECH에서 도쿄 EIS까지 약 60ms(06 실측) | 검색 응답 시간 목표에 포함 |

외부 LLM 제공자가 바뀌는 경우(Agent Builder의 연결 LLM 교체)는 [09](../09-agents-in-production/)에서 다룹니다.

## 감시할 것

모델 어긋남은 오류가 나지 않으므로 결과 품질로 감시합니다.

- 질의 세트를 정기적으로 돌립니다. [06](../06-retrieval-layer/#진행-순서)에서 만든 질의 세트로 매일 정답 절 1등 비율을 기록하고, 크게 떨어지면 알립니다. 업그레이드, mapping 변경, alias 변경 직후에는 반드시 돌립니다.
- mapping을 확인합니다. alias가 가리키는 index들의 `semantic_text` 필드가 같은 `inference_id`를 쓰는지 아래 요청으로 봅니다. 결과에 `inference_id`가 두 종류 이상 나오면 한 alias에 다른 모델이 섞인 상태입니다. 정기적으로 돌리려면 Workflow의 Elasticsearch 요청 step으로 만들 수 있습니다.

```json
GET lab-md-search/_mapping/field/content
```

## 모델 교체와 복귀에 걸린 시간

Elasticsearch 9.6.0에 BGE-M3 1,024차원과 EmbeddingGemma-2 270M 768차원을 별도 색인했습니다. 65개 절과 질문 44개 임베딩, 색인 생성, 적재와 refresh까지 각각 3.51 / 2.05초와 4.47 / 1.56초가 들었습니다. 모델 캐시를 비우지 않았습니다.

읽기 alias의 remove와 add를 한 번에 요청해 승인 응답까지 재니 전환 35.09 / 25.76ms, 복귀 30.12 / 27.09ms였습니다. 전환 직후 건수는 매번 65였지만 36개 평가 질문의 벡터 Hit@3은 36개에서 32개로 떨어졌습니다. 건수와 함께 정답 적중률을 점검하고, 기준에 못 미치면 질의 모델과 alias를 함께 되돌리세요. 동시 요청 중 가용성이나 원격 서비스 장애는 시험하지 않았습니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [rank1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/rank1.json) · [rank2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/rank2.json) · [models.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/models.json)

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**벡터 차원이 같아도 질의 모델만 교체하지 마세요.**

서로 다른 모델의 벡터를 섞으면 오류 없이 순위가 달라질 수 있습니다. 별도 index에 새 모델로 문서를 다시 임베딩하고 같은 질문으로 순위를 비교하세요. 필수 결과가 밀리면 alias 전환을 미루세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| `inference_id` | 운영 index와 template에 항상 명시 |
| 모델 교체 | 새 index, reindex, 질의 세트 검증, `_aliases` 한 요청으로 전환 |
| `inference_id` 변경 | 같은 모델을 가리키는 endpoint로 바꿀 때만 |
| similarity | 출력 정규화를 통제할 수 없으면 `cosine` |
| 여러 index 검색 | 같은 모델로 만든 index만 한 alias에 |
| 감시 | 질의 세트 정기 실행, mapping의 `inference_id` 기록 |
