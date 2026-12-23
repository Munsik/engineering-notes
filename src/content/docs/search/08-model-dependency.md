---
title: "Elasticsearch embedding 모델 교체와 검색 품질 검증"
description: "질의 모델만 교체하면 차원이 같아도 순위가 달라질 수 있습니다. 새 모델로 문서를 다시 색인하고 같은 질문에서 필수 결과가 밀리면 전환을 보류합니다."
related:
  - search/06-retrieval-layer
  - search/10-rag-evaluation
  - change/10-data-migration
sidebar:
  label: 08. 모델 의존성과 교체
  order: 8
---

연말 배포 동결 기간에 긴급 패치를 내보내려는 직원이 예외 승인 절차를 찾습니다. 검색 화면에는 결과가 세 건만 보입니다. 새 임베딩 모델로 문서를 모두 옮겼고 검색도 됩니다. 전환을 결정하기 전에 그 절차가 여전히 세 건 안에 드는지 어떻게 확인할까요?

[핵심 판단](#key-takeaway)

:::note[기준]
- 2026-12-24에 Elasticsearch 9.x의 매핑과 재색인, EIS 사용 조건을 다시 확인했습니다. Elastic Cloud Hosted(ECH) 9.5.5에서는 Elastic Inference Service(EIS)의 Jina 모델을, 로컬 9.6.0에서는 별도 모델 두 개를 썼습니다. [06](../06-retrieval-layer/)의 합성 문서 65개 절과 평가 질문 36개를 씁니다.
- [실험 코드](https://github.com/Munsik/engineering-notes/tree/main/labs/search/model-dependency)와 [ECH 결과](https://github.com/Munsik/engineering-notes/blob/main/labs/search/model-dependency/results/ech-9.5.5.json)는 기존 기록입니다. Kibana console proxy는 오류도 HTTP 200으로 돌려줘 응답 본문을 확인했습니다. ECH 반복 편차는 알 수 없습니다.
- ECH Enterprise에서는 EIS가 자동으로 활성화됩니다. 자체 구축에서 EIS를 쓰려면 Elasticsearch 9.3 이상에서 [Cloud Connect](https://www.elastic.co/docs/deploy-manage/cloud-connect) 연결과 Enterprise 또는 체험 라이선스가 필요합니다. EIS 사용료와 모델별 제공 단계는 배포 전에 확인하세요. [자체 구축 구독표](https://www.elastic.co/subscriptions) · [ECH 구독표](https://www.elastic.co/subscriptions/cloud)
:::

## 모델에 의존하는 지점

문서와 질의를 각각 숫자 벡터로 바꿔 가까운 문서를 찾습니다. 두 벡터의 길이와 차원이 같아도 각 좌표의 의미가 다르면 가까운 문서가 달라집니다.

[`semantic_text` 설정](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-reference)에서 `inference_id`는 문서를 임베딩할 endpoint입니다. `search_inference_id`가 있으면 검색할 때는 그쪽을 씁니다. 생략하면 `inference_id`가 양쪽에 쓰입니다. 따라서 endpoint 이름이 달라도 같은 모델과 호환되는 설정으로 색인과 검색을 분리할 수 있습니다.

## 기본 endpoint는 버전마다 다르다

[ECH 기본값](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-setup-configuration#default-endpoints)은 `semantic_text` 필드를 매핑할 때 정해집니다. 클러스터를 업그레이드해도 기존 필드는 매핑할 때 선택한 endpoint를 유지합니다. 아래 표는 필드에 `inference_id`를 지정하지 않고 인덱스 기본값도 따로 설정하지 않은 경우입니다.

| 필드 추가 시점 | 기본 endpoint |
| --- | --- |
| ECH 9.3 | `.elser-2-elastic` |
| ECH 9.4 이상, 9.4 전에 생성한 index | `.elser-2-elastic` |
| ECH 9.4 이상, 9.4 이상에서 생성한 index | `.jina-embeddings-v5-text-small` |

ECH 9.5.5에서 새 index의 기본값은 Jina v5 small, 1,024차원, `cosine`이었습니다. 업그레이드 뒤 새 index를 기존 alias에 붙이면 ELSER와 Jina의 점수가 섞일 수 있습니다. 운영 index와 index template에 endpoint를 명시하세요.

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

<span id="같은-차원의-다른-모델로-바꾸면-조용히-망가진다"></span>

## 같은 차원에서 달라진 순위

이미 값이 있는 필드의 endpoint를 바꾸려면 기존 임베딩과 호환돼야 합니다. 아직 값이 없는 필드는 이 제약을 받지 않습니다. 실험에서는 Jina v3로 임베딩한 65개 절을 그대로 두고 `inference_id`를 v5 small로 바꿨습니다. [06의 실험 C](https://github.com/Munsik/engineering-notes/blob/main/labs/search/retrieval-layer/results/ech-9.5.5.json)에서 두 모델의 차원은 모두 1,024였습니다. 이 필드에는 별도 `search_inference_id`가 없어 검색도 새 모델을 씁니다. 변경 후 새로 색인하는 문서에도 새 모델이 적용되므로 실험 중에는 문서를 추가하지 않았습니다. 기존 실험용 index를 변경하므로 운영 환경에서는 실행하지 마세요.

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

질문 36개 중 첫 결과의 절 ID가 정답과 일치한 비율과 문서 ID만 일치해도 인정한 비율을 각각 계산했습니다. 예를 들어 `vpn-win#3`의 문서 ID는 `vpn-win`입니다. 정확한 절이 필요할 때는 첫 번째 비율을 보세요.

| 문서 / 질의 모델 | 정답 절 1위 | 정답 문서 1위 |
| --- | --- | --- |
| v3 / v3 | 0.889 | 0.944 |
| v3 / v5 small | 0.000 | 0.056 |
| 새 index의 v5 small / v5 small | 0.861 | 0.917 |

36개 질문과 표의 반올림한 비율로 계산하면 정답 절이 1위인 질문은 각각 32개, 0개, 31개입니다. 두 번째 행에서도 문서 ID만 보면 2개가 맞습니다.

mapping 변경은 성공했지만 `SL-2040`으로 검색하자 자원 할당, 알림 규칙, 당직 절이 차례로 나왔습니다. 반면 768차원 nano에서 1,024차원 small로 바꾸는 요청은 거부됐습니다. 세 번째 행은 별도 재색인 결과입니다. 새 index를 직접 검색했을 때와 전환 후 alias로 검색했을 때 비율이 같았습니다. 이 집계만으로 어떤 질문이 정답을 놓쳤는지는 알 수 없습니다.

[별도 합성 시험](https://github.com/Munsik/engineering-notes/tree/f54bac790a988fcc17c0334b377f6047e3cd8370/labs/editorial-103/scope-and-ranking)에서는 정답을 a로 정하고 a와 b에 각각 (1, 0)과 (0, 1)을 넣었습니다. 질의는 (1, 0)입니다. 두 벡터를 맞바꾼 새 index로 읽기 alias만 옮기자 1위가 b로 바뀌었습니다. 질의도 (0, 1)로 맞추면 a가 다시 1위였습니다. 두 회차 모두 원래 index와 질의로 복귀한 뒤에도 a가 1위였습니다. 좌표를 직접 정했으므로 실제 모델의 품질을 비교할 수는 없습니다.

### 후보가 같아도 첫 절이 바뀐다

첫 번째 절만 답변에 넣는다고 가정해 보세요. [두 절을 고정한 시험](https://github.com/Munsik/engineering-notes/tree/2a406dcb2b5a21a7234d29dc59284c7180a54fdc/labs/editorial-103/verdict-and-rank)에서 필수 절 a의 벡터는 (1, 0), 다른 절 b는 (0, 1)입니다. 코사인 유사도로 정렬하면 질의 벡터가 (1, 0)일 때 a가 먼저 나왔습니다. (0, 1)로 바꾸면 b가 앞섰고 원래 벡터로 복원하면 다시 a가 1위였습니다. 두 절을 모두 넘기면 이 단계에서 a는 빠지지 않습니다. 자체 구축 Elasticsearch 9.6.0 Basic에서 두 번 모두 순서가 같았습니다. 좌표는 직접 정했고 모델은 호출하지 않았습니다.

## similarity와 정규화

외부에서 만든 float 벡터를 [`dense_vector`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/dense-vector)에 직접 넣는다면 모델이 권장하는 유사도부터 확인하세요. `cosine`은 색인 때 길이를 1로 맞추며 영벡터는 허용하지 않습니다. `dot_product`는 문서와 질의 모두 길이가 1이어야 합니다.

별도 시험에서 자체 관리형 Elasticsearch 9.6.0 Trial에 네 좌표가 모두 0.5인 벡터를 넣었습니다. 값을 두 배로 키우자 `cosine`은 색인했지만 `dot_product`는 거절했습니다. 영벡터는 양쪽 모두 거절했고 원래 벡터로 되돌리면 둘 다 색인했습니다. 두 번 모두 같았습니다. 색인에 성공해도 모델 간 호환성은 따로 검증해야 합니다.

ECH에서 4차원 `[0.5, 0.5, 0.5, 0.5]`를 배수로 늘렸습니다. `dot_product`는 길이 1과 1.0001을 받아들였고 1.001, 1.01, 1.05를 거부했습니다. 이 경곗값을 허용 규격으로 쓰지 마세요. 실패한 항목의 벡터 길이와 모델 출력 정규화를 확인하세요.

## 교체 절차

기존 alias가 이전 index 하나만 가리키고 쓰기를 멈출 수 있는 경우입니다. 쓰기가 계속된다면 그동안의 추가·수정·삭제를 양쪽에 반영하고 검증할 방법부터 정하세요.

1. [재색인 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex)는 원본 설정을 복사하지 않습니다. 대상 index에 분석 설정과 mapping을 미리 만들고 `content`에는 위의 v5 small과 `chunking_settings.strategy: none`을 지정합니다. 실험에서는 이미 절 단위로 잘랐습니다.
2. 다음 요청으로 원문을 다시 임베딩합니다. 같은 `inference_id`로 옮길 때만 9.2 이상에서 [`_source.exclude_vectors: false`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-search-retrieval)로 기존 임베딩을 재사용할 수 있습니다. 원본과 대상의 `inference_id`가 다른데 기존 임베딩까지 넘기면 해당 문서의 재색인이 실패합니다.

```json
POST _reindex?wait_for_completion=true&refresh=true
{
  "source": { "index": "lab-md-v3-2026-11" },
  "dest": { "index": "lab-md-v5s-2026-11" }
}
```

ECH의 재색인 요약에는 65건, 실패 0건, 540ms가 남아 있습니다. 한 번의 기록이므로 전환에 필요한 시간을 이 값으로 잡지 마세요. 실패 목록과 ID를 대조한 뒤 같은 질문으로 기존 alias와 새 index를 직접 비교하세요. 필수 절이 합의한 순위 밖이면 기존 alias를 유지합니다.

예를 들어 질문 네 개 중 세 개 이상에서 정답 절이 상위 세 건에 들어야 하고, 긴급 패치 질문은 반드시 통과해야 한다고 가정하세요. 세 질문이 통과했을 때 긴급 패치 절이 3위라면 전환할 수 있습니다. 다른 질문이 대신 통과하고 긴급 패치 절이 4위로 밀렸다면 전환을 보류합니다. 그 질문의 응답이 없다면 순위를 미확인으로 기록하고 전환 전에 다시 질의하세요.

통과하면 [alias API](https://www.elastic.co/docs/manage-data/data-store/aliases) 한 요청으로 옮깁니다. 아래는 실험 요청에 `must_exist`를 추가한 운영 예시입니다. 이전 alias가 없어 제거에 실패할 때 추가만 성공하는 상황을 막습니다.

```json
POST _aliases
{
  "actions": [
    { "remove": { "index": "lab-md-v3-2026-11", "alias": "lab-md-search", "must_exist": true } },
    { "add": { "index": "lab-md-v5s-2026-11", "alias": "lab-md-search", "is_write_index": true } }
  ]
}
```

`acknowledged`와 `errors`를 확인하고 alias 대상과 순위를 다시 조회합니다. 두 index를 함께 검색한 실험에서는 `SL-2040`의 1위와 2위가 모두 `vpn-win#3`이었습니다. 점수는 각각 0.706과 0.699였습니다.

## EIS를 쓸 때 대비할 것

- [모델 목록](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis)에서 기존 모델의 지원 종료일과 [허용 리전](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-region-and-hosting)을 확인합니다. 복귀할 모델도 허용 리전에서 쓸 수 있어야 합니다.
- [조직별 모델 한도](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-rate-limits)에서 Jina v5 small의 색인 한도는 분당 30,000요청과 30,000,000토큰입니다. 먼저 닿는 한도가 적용됩니다. 429가 나오면 동시 요청을 줄이고 실제 처리량으로 남은 시간을 다시 계산하세요. 검색 한도는 별도입니다.

Agent Builder의 연결 LLM 교체는 [09](../09-agents-in-production/)에서 다룹니다.

## 감시할 것

업그레이드나 mapping 변경 직후와 전환 전후에 대상 index와 두 endpoint 설정을 기록하세요. [06의 질문 세트](../06-retrieval-layer/#진행-순서)를 다시 실행해 질문별 정답 절의 순위도 남기세요.

```json
GET _alias/lab-md-search
GET lab-md-search/_mapping/field/content
```

## 모델 교체와 복귀에 걸린 시간

로컬 9.6.0에서 모델별로 절 65개와 질문 44개를 임베딩했습니다. [실행 코드](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/retrieval.py)는 06의 질문 36개에 07의 질문 8개를 더했습니다. 뒤의 8개에는 정답 절 ID를 지정하지 않아 앞의 36개만 채점했습니다. Hit@3은 벡터 검색 상위 세 건에 정답 절이 하나라도 있는 질문의 비율입니다. 모든 절에 `cosineSimilarity`를 계산했습니다. 실행 코드에는 회차 사이에 모델 캐시를 비우는 단계가 없습니다.

| 측정 항목 | 1회 | 2회 |
| --- | --- | --- |
| BGE-M3 1,024차원 준비 | 3.51초 | 2.05초 |
| EmbeddingGemma-2 270M 768차원 준비 | 4.47초 | 1.56초 |
| 읽기 alias 전환 승인 | 35.09ms | 25.76ms |
| 복귀 승인 | 30.12ms | 27.09ms |

준비 시간에는 문서와 질문 임베딩, index 생성, 적재와 refresh가 포함됩니다. 전환과 복귀는 각각 alias 변경 요청부터 응답까지 쟀습니다. 이후 건수 조회와 순위 확인은 이 시간에 들어가지 않습니다.

두 회차 모두 전환 뒤 65건이었지만 Hit@3은 36/36에서 32/36으로 떨어졌습니다. “급한 보안 패치를 연말에 내보내야 해요”의 정답 `deploy-freeze#2`는 두 번 모두 1위에서 5위로 밀렸습니다. 노출을 다섯 건으로 늘리면 이 질문은 통과합니다. 하지만 “새벽에 호출 왔는데 못 받으면 어떻게 되나요”에서는 당직 문서의 다른 절인 `oncall#3`이 1위이고 정답 `oncall#2`는 두 번 모두 6위였습니다.

긴급 패치 절이 상위 세 건 안에 있어야 한다면 전환을 보류하세요. 이미 전환했다면 기존 index가 최신인지 확인하고 alias와 외부 질의 모델을 함께 되돌린 뒤 같은 질문으로 순위를 확인하세요. 실험에서는 복귀 후 건수만 확인했습니다. 긴급 패치 절이 복귀 뒤 몇 위였는지는 알 수 없습니다. 동시 요청 중 가용성도 측정하지 않았습니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [rank1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/rank1.json) · [rank2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/rank2.json) · [models.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/models.json)

[핵심 판단](#key-takeaway)

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**벡터 차원이 같다는 이유로 질의 모델만 교체하지 마세요.**

먼저 색인과 질의에 쓰는 모델과 설정이 호환되는지 확인하세요. Jina v3로 색인한 문서에 v5 small로 질의하자 정답 절이 1위인 질문이 36개 중 하나도 없었습니다. 별도 로컬 시험에서는 문서까지 다시 임베딩해도 긴급 패치 절이 1위에서 5위로 밀렸습니다.

검색 담당자는 필수 질문별로 정답 절 ID와 허용 순위를 정하세요. 새 index에서 모두 통과한 뒤 alias를 옮기고, 전환 뒤 필수 절이 기준을 벗어나면 최신 상태인 이전 index와 그에 맞는 질의 모델로 복귀하세요.

</aside>
