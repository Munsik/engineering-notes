---
title: "Elasticsearch RAG 검색 설계와 chunking·hybrid search·reranking"
description: "RAG 답변에 필요한 원문이 검색 후보에 들어오는지 먼저 확인합니다. 같은 질문으로 chunk 경계와 lexical·vector 검색 조합을 바꿔 보고 reranking 전후의 순위를 비교합니다."
related:
  - search/07-context-assembly
  - search/08-model-dependency
  - search/10-rag-evaluation
sidebar:
  label: 06. RAG 검색 계층 구성
  order: 6
tags: [search, rag]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-28'
---

검색 결과 맨 위에 맞는 매뉴얼이 떴는데, 답변에 필요한 절이 빠졌습니다. reranker를 바꾸기 전에 문서를 어디서 나눴는지, 어느 검색 단계에서 그 절이 빠졌는지 확인하세요.

:::note[정정 · 2026년 12월 19일]
query 한 건이 바뀔 때마다 지표가 0.028씩 움직인다는 설명을 수정했습니다. 36건 중 하나가 실패에서 적중으로 바뀐 경우의 Hit@3 변화량입니다. 순위에 따라 가중치를 주는 지표에는 그대로 적용할 수 없습니다.
:::

:::note[기준]
- Elasticsearch 9.x 기준입니다. 2026년 12월 23일에 결합과 reranker 창, EIS 이용 조건을 다시 확인했습니다.
- 클라우드 실험에서는 한국어 문서에 Elastic Inference Service(EIS)의 Jina 모델을 썼습니다. ELSER와 자체 ML 노드 배포는 비교하지 않았습니다.
- 실측은 Elastic Cloud Hosted 9.5.5(AWS 서울 region)에서 Kibana console proxy로 했습니다. EIS endpoint metadata에 나온 처리 region은 `ap-northeast-1`(도쿄)입니다.
- 실험 데이터는 직접 만든 가상의 사내 IT 운영 매뉴얼 18개 문서(65개 절)와 query 36개입니다. Hit@3에서 한 query만 실패에서 성공으로 바뀌면 전체 비율은 1/36(약 0.028) 오릅니다. 순위별로 점수를 다르게 주는 지표에서는 이동 폭이 달라집니다. 모델 순위를 정하는 벤치마크가 아닙니다.
- 실험 코드, 문서 묶음, 결과는 [`labs/search/retrieval-layer/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/retrieval-layer)에 있습니다.

2026년 12월 18일 추가 실측 · [환경·데이터·재현 절차](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)
- 로컬 Elasticsearch 9.6.0 환경에서 두 로컬 임베딩 모델의 검색 순위와 RRF 결과도 두 차례 확인했습니다.

Elasticsearch의 RRF를 쓰려면 [자체 구축](https://www.elastic.co/subscriptions) 또는 [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) 구독표의 RRF 항목을 확인하세요. 두 표 모두 Enterprise에 표시되어 있습니다. 마지막 Hit@3 비교에서는 클라이언트가 순위를 합쳤습니다. 아래의 결합 창 시험에서는 서버의 RRF를 사용했습니다. [Cloud Connect](https://www.elastic.co/docs/deploy-manage/cloud-connect)로 자체 구축 환경에서 EIS를 사용하려면 Elasticsearch 9.3 이상과 Enterprise 라이선스 또는 무료 체험이 필요합니다. Hosted Enterprise에서는 EIS가 자동으로 활성화됩니다. 모델 사용량에 따른 비용은 별도로 확인하세요.
:::

[핵심 판단](#key-takeaway)

## 검색 계층의 구성 요소

RAG에서 답변에 쓸 문단을 찾으려면 먼저 원본을 정리하고 검색할 단위(chunk)로 나눠 임베딩을 만듭니다. 이미 색인한 문서에 새 분할 기준을 적용하려면 다시 색인해야 합니다. 같은 index에서 검색 결과를 결합하고 reranking을 수행하는 방법은 요청을 바꿔 가며 비교할 수 있습니다.

```mermaid
flowchart LR
  subgraph IDX["색인 쪽: 바꾸면 재색인"]
    A["원본 문서"] --> B["정리<br/>구조, 중복, 권한, 메타데이터"]
    B --> C["chunking<br/>경계, 크기, 제목 붙이기"]
    C --> D["embedding<br/>모델, 차원"]
    D --> E[("index<br/>text 필드 + vector")]
  end
  subgraph QRY["query 쪽: 요청만 바꿈"]
    Q["query"] --> F["lexical 검색"]
    Q --> G["semantic 검색"]
    F --> H["결합<br/>rrf 또는 linear"]
    G --> H
    H --> I["rerank<br/>상위 N건"]
  end
  E --> F
  E --> G
  I --> J["context 조립<br/>(07)"]
```

context 조립(무엇을 몇 건, 어떤 형태로 LLM에 넘길지)은 [07](../07-context-assembly/)에서 따로 다룹니다.

## 문서 준비

### 정해야 하는 것

원본을 나누기 전에 다음 항목을 확인하세요.

| 항목 | 정할 것 | 놓치면 |
| --- | --- | --- |
| 구조 | 제목 계층(문서 제목, 절 제목), 표, 목록을 텍스트로 바꿀 때 보존 | 절 경계를 모르니 chunk가 절을 가로지릅니다 |
| 중복과 버전 | 복사본은 합치고 이전 버전은 구분 | 이전 절차가 최신 절차보다 위에 나올 수 있습니다 |
| 권한 | 문서마다 누가 볼 수 있는지 필드로 | 권한 없는 문서가 LLM context에 들어갑니다([07](../07-context-assembly/)) |
| 메타데이터 | 출처 URL, 갱신 날짜, 담당 조직, 문서 유형 | 출처를 밝히거나 담당 조직별로 결과를 거르기 어렵습니다 |

PDF와 스캔 문서는 형식별로 몇 건씩 뽑아 추출한 텍스트를 원본과 대조하세요. 표가 한 줄로 뭉개지거나 머리글이 본문에 끼면 추출 과정부터 고쳐야 합니다.

### Elastic에서는

- 텍스트 추출은 ingest pipeline의 `attachment` processor로 할 수 있습니다. 구조 보존이 중요하면 pipeline 밖에서 Markdown으로 바꿔 넣는 편이 다루기 쉽습니다. PDF, 이미지, 웹 페이지를 Markdown으로 바꾸는 EIS의 Jina Reader(`document_extraction`)는 Stack 9.6부터 preview입니다(Serverless도 preview). 이 글의 실측은 9.5.5에서 했기 때문에 쓰지 않았습니다. 스캔 문서는 그 안에서 `jina-ocr-v1` 모델로 OCR을 합니다([Document extraction with Jina Reader on EIS](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis#document-extraction-on-eis)).
- 메타데이터는 `keyword`, `date` 필드로 따로 둡니다. 뒤에서 filter와 권한에 그대로 씁니다.
- 본문은 `semantic_text` 필드와 Nori를 쓰는 `text` 필드에 같이 넣습니다. lexical과 semantic을 한 index에서 합치기 위해서입니다([hybrid](#hybrid-lexical과-semantic을-합치는-방법)).

## chunking

### 정해야 하는 것

여기서는 검색한 chunk를 답변에 쓸 문맥 후보로 삼습니다. 문서를 나눌 때는 세 가지를 정합니다.

- 경계: 고정 길이로 자를지, 문서 구조(제목, 문단)를 따라 자를지
- 크기와 겹침: 한 chunk에 한 가지 주제만 들어가는 크기. 겹침은 경계에서 잘린 문맥을 이어 주지만 저장량과 중복 결과가 늘어납니다
- 문맥 붙이기: chunk만 보면 무엇에 대한 내용인지 모를 때 문서 제목과 절 제목을 앞에 붙일지

**제목을 붙이면 토큰이 얼마나 늘어날까요?** 같은 한국어 65개 절을 [Jina v5 small 공개 tokenizer](https://huggingface.co/jinaai/jina-embeddings-v5-text-small/tree/dd76d535f5447ca3897a9c893fb1e612ead98192)로 두 번 셌습니다. 본문만 넣으면 공백 기준 1,692어절이 4,704토큰입니다(절당 중앙값 71, 범위 40–141). 문서 제목과 절 제목을 붙이면 6,057토큰으로 **28.8%** 늘었습니다(중앙값 92, 범위 58–163). tokenizer를 새로 읽어도 모든 절에서 차이는 0이었습니다.

실제로 넘기는 문자열을 인코딩한 뒤 ID 개수를 셌습니다. 특수 토큰과 작업 지시문은 뺐습니다. 입력이 길수록 같은 한도에 담을 수 있는 본문이 줄어듭니다. 가장 긴 절이 한도를 넘으면 반복되는 제목부터 줄이고 검색 품질을 다시 봅니다. 아래 실험에서 제목 유무에 따른 차이는 1위와 상위 세 자리에서 방향이 달랐습니다. 토큰 수는 로컬에서 쟀고 EIS 호출이나 과금량은 측정하지 않았습니다. [원본 결과](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/local-tokens.json)

### Elastic에서는

`semantic_text`는 색인할 때 텍스트를 chunk로 나누고 chunk마다 embedding을 만듭니다. 나누는 방법은 `chunking_settings`로 정합니다([Configuring chunking](https://www.elastic.co/docs/explore-analyze/elastic-inference/inference-api#infer-chunking-config)).

| strategy | 동작 | 상태 |
| --- | --- | --- |
| `sentence`(기본) | 문장 경계에서 자릅니다. 기본값은 `max_chunk_size` 250 word, `sentence_overlap` 1 | GA |
| `word` | word 수로 자르고 `overlap` word만큼 겹칩니다 | GA |
| `recursive` | separator 목록을 차례로 적용해 자릅니다. `separator_group`으로 `markdown`, `plaintext`를 고르거나 정규식 목록을 직접 줍니다 | Stack GA 9.1 |
| `none` | 자르지 않습니다. 미리 자른 텍스트를 넣을 때 씁니다 | Stack GA 9.1 |

`chunking_settings`는 inference endpoint에 줄 수도 있고 `semantic_text` 필드에 줄 수도 있습니다. 필드 설정이 우선합니다. 바꾼 설정은 그 뒤에 색인한 문서에만 적용되므로, 이미 있는 문서는 다시 색인해야 합니다.

```json
PUT lab-rl-a4b
{
  "mappings": {
    "properties": {
      "content": {
        "type": "semantic_text",
        "inference_id": ".jina-embeddings-v5-text-small",
        "chunking_settings": {
          "strategy": "recursive",
          "separator_group": "markdown",
          "max_chunk_size": 40
        }
      }
    }
  }
}
```

### 실측: 같은 문서를 여섯 가지로 자르기

Markdown 문서 18개와 query 36개, `jina-embeddings-v5-text-small` 모델을 고정하고 여섯 가지 구성을 비교했습니다. 문서 전체를 색인한 경우에는 첫 번째 semantic highlight와 공백 단위로 일치하는 어절이 가장 많은 절을 택했습니다. 동점이면 먼저 나온 절을 택하므로 일치하는 어절이 없어도 첫 절을 고를 수 있습니다. 절별로 색인한 경우에는 제목도 붙였고 절 ID로 직접 채점했습니다. 마지막 행의 차이에는 제목과 채점 방식의 영향도 섞여 있습니다.

[당시 코드](https://github.com/Munsik/engineering-notes/blob/96f74870e018d9a5658c70aa3fb4a738cc7e42ce/labs/search/retrieval-layer/run_in_kibana.js#L136-L140)는 정렬한 값 중 가운데 두 값의 큰 쪽만 저장했습니다. 따라서 짝수 개의 chunk는 가운데 두 관측값 중 큰 값을, 아래 시간 표는 각각 짧은 순으로 36개 중 19번째 값을 표시합니다. 18번째 값이 없어 두 값의 평균은 복원할 수 없습니다. [수정한 계산의 검증 예제](https://github.com/Munsik/engineering-notes/blob/7db0b6f1829deac822c34a46e5447f11bb010c4b/labs/search/retrieval-layer/check-summary.mjs)에서는 0~35ms의 중앙값이 17.5ms입니다. [같은 36개 query로 진행한 후속 실험](https://github.com/Munsik/engineering-notes/blob/0746ab75ba92f75aa474564830df88f046c0ea04/labs/editorial-103/observations/README.md)에서는 가운데 두 값 모두 기록했습니다. 로컬 어휘 검색으로는 이전 EIS 실험에서 빠진 시간을 복원할 수 없습니다.

같은 65개 절을 Nori로 분석한 후속 실험에서 절 제목 가중치만 1에서 2로 올리자 두 번 모두 정답 절이 1위인 query가 36개 중 30개에서 31개로 늘었습니다. 19번은 2위에서 1위로 올랐지만 20번은 4위에서 5위로, 23번은 3위에서 4위로 내려갔습니다. 상위 세 절만 넘긴다면 23번에서 정답 절이 빠집니다.

| 구성 | chunk 수 | chunk 길이(어절, 가운데 두 값 중 큰 쪽) | 절을 가로지른 chunk | 정답 절 1등 | 정답 문서 1등 |
| --- | --- | --- | --- | --- | --- |
| 문서 통째, `sentence` 기본값 | 18 | 118 | 18 | 0.444 | 0.972 |
| 문서 통째, `sentence` 60/1 | 52 | 48 | 37 | 0.667 | 0.917 |
| 문서 통째, `word` 60/20 | 54 | 56 | 52 | 0.583 | 0.917 |
| 문서 통째, `recursive` markdown 120 | 27 | 85 | 20 | 0.500 | 0.944 |
| 문서 통째, `recursive` markdown 40 | 83 | 28 | 0 | 0.889 | 0.917 |
| 절 단위로 미리 자름, 제목 붙임, `none` | 65 | 미기록 | 0 | 0.861 | 0.917 |

문서와 절을 따로 채점하면 분할 방식에 따른 차이가 보입니다.

- 기본 설정에서는 문서 18개가 각각 chunk 하나에 들어갔습니다. 정답 문서가 1위인 비율은 0.972였지만 앞의 방식으로 고른 절이 정답인 비율은 0.444였습니다.
- `sentence`와 `word`로 크기를 줄이면 절 정확도는 오르지만 chunk의 70% 이상이 절 경계를 가로질렀습니다. `sentence` 60에서는 "## 2. 처음 접속하기"의 번호가 앞 chunk에 남고 "처음 접속하기"부터 다음 chunk가 시작했습니다. 제목이 문장 경계로 인식되지 않기 때문입니다.
- `recursive` markdown은 제목에서 먼저 자릅니다. 다만 `max_chunk_size`가 절 여러 개를 담을 만큼 크면 절을 합쳐 버립니다(120에서 20개가 가로지름). 절 하나보다 약간 큰 값(40)으로 주자 가로지르는 chunk가 0이 됐습니다.
- 미리 절 단위로 자르고 `none`으로 넣은 구성과 `recursive` 40은 비슷한 결과였습니다. 차이는 절 하나가 길 때 나옵니다. `recursive`는 긴 절을 다시 나누는데, 나뉜 두 번째 chunk에는 절 제목이 없습니다.

다음 순서로 분할 기준을 정해 보세요.

1. 원본에 제목 구조가 있으면 구조를 따라 자릅니다. Markdown이면 `recursive`의 `markdown` group, 아니면 pipeline 밖에서 절 단위로 잘라 넣습니다.
2. 크기는 "절 하나가 대부분 들어가는 크기"에서 시작합니다. 문서 유형별로 절 길이 분포를 먼저 봅니다.
3. 긴 절이 나뉘면 각 chunk에 문서 제목과 절 제목을 붙일지 시험하세요. 위 표의 마지막 두 행은 채점 방식도 달라 제목의 효과를 가리기 어렵습니다. 별도로 같은 65개 절을 ID로 채점한 기록(A5와 A6)을 보면 제목을 붙였을 때 36개 query 중 정답 절이 1위인 경우는 32개에서 31개로 줄고, 상위 세 자리에 든 경우는 34개에서 36개로 늘었습니다. 실제로 몇 개의 절을 넘길지 정한 뒤 그 기준으로 비교하세요.

## embedding 모델과 차원

### 정해야 하는 것

| 항목 | 볼 것 |
| --- | --- |
| 언어 | 한국어 query와 문서로 평가된 모델인지. 다국어 모델이라도 언어별 성능은 다릅니다 |
| 최대 입력 길이 | chunk 크기보다 충분히 긴지. 넘으면 뒷부분이 잘리거나 오류가 납니다 |
| 차원 | 벡터 저장 공간과 검색에 필요한 메모리 |
| quantization | 같은 차원에서 저장량을 줄이는 방법. 정확도 손실을 rerank로 메우는지 |
| 교체 비용 | 모델을 바꾸면 모든 문서를 다시 embedding해야 합니다([08](../08-model-dependency/)) |
| 처리 위치 | 문서와 query가 어느 region, 어느 회사 인프라로 가는지. 보안성 심의 항목입니다 |

### Elastic에서는: EIS의 Jina 모델

EIS는 Elastic이 운영하는 GPU에서 embedding, rerank, LLM을 제공합니다. ML node를 따로 두지 않고 inference endpoint 이름만으로 씁니다. 한국어 문서에서 후보는 Jina 모델입니다([Jina models](https://www.elastic.co/docs/explore-analyze/machine-learning/nlp/ml-nlp-jina)).

| 모델 | endpoint | 차원 | 최대 입력 |
| --- | --- | --- | --- |
| jina-embeddings-v5-text-small | `.jina-embeddings-v5-text-small` | 1024 | 32K token |
| jina-embeddings-v5-text-nano | `.jina-embeddings-v5-text-nano` | 768 | 8K token |
| jina-embeddings-v3 | `.jina-embeddings-v3` | 1024 | 이전 세대. 2026년 11월 Jina 모델 문서의 표에는 없지만 [EIS 지원 모델 목록](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-supported-models)에는 있고, lab에도 endpoint가 있었습니다 |

- ECH 9.4 이상에서 `semantic_text` 필드를 추가할 때 [기본 endpoint](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-setup-configuration#default-endpoints)는 **index를 생성한 Elasticsearch 버전**에 따라 달라집니다. 필드에 `inference_id`를 지정하지 않고 index 기본값도 따로 설정하지 않으면 9.4 이전에 만든 index는 `.elser-2-elastic`을, 9.4 이상에서 만든 index는 `.jina-embeddings-v5-text-small`을 사용합니다. 운영 환경에서는 [index와 index template에 `inference_id`를 명시하세요](../08-model-dependency/).
- EIS 지원 모델 표는 v5 text small을 GA로 분류하고 Stack 버전에 9.3을 표시합니다. 실험 환경(ECH 9.5.5)의 엔드포인트 상태는 `ga`였습니다. 도입할 때는 대상 배포에서 사용할 수 있는지 확인하세요.
- 텍스트, 이미지, PDF를 한 vector 공간에 넣는 `jina-embeddings-v5-omni-small`, `jina-embeddings-v5-omni-nano`도 있습니다. Stack GA 9.3이고, `semantic_text`에는 9.4부터 텍스트만, 9.5부터 `semantic` 필드에 모든 형식을 넣을 수 있습니다([Jina v5 omni embedding models](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis#jina-embeddings-v5-omni)). 여기서는 텍스트 문서만 다뤄 쓰지 않았습니다.
- 차원을 줄이려면 별도 엔드포인트에서 `dimensions`를 더 작게 설정하고 같은 query의 순위 변화를 확인하세요.

```json
PUT _inference/text_embedding/lab-jina-v5-small-d256
{
  "service": "elastic",
  "service_settings": {
    "model_id": "jina-embeddings-v5-text-small",
    "dimensions": 256
  }
}
```

이 실험에서 `semantic_text` 필드의 mapping을 `include_defaults`로 조회했을 때 `index_options.dense_vector.element_type`은 `bfloat16`이었습니다. 다른 index에서는 mapping을 직접 확인하세요.

### 실측: 모델과 차원

절 단위 + 제목 구성에서 모델만 바꿨습니다. vector 크기는 force merge 뒤 `_disk_usage`로 쟀습니다.

| 모델 | vector 하나당 저장(bytes) | 정답 절 1등 | 서술형 query 1등 | 검색 took 19번째 |
| --- | --- | --- | --- | --- |
| v5 text small 1024 | 약 2,190 | 0.861 | 0.917 | 60ms |
| v5 text small 256 | 약 784 | 0.833 | 0.833 | 60ms |
| v5 text nano 768 | 약 1,646 | 0.944 | 1.000 | 58ms |
| v3 1024 | 약 2,190 | 0.889 | 0.750 | 137ms |

- v5 text small의 벡터당 저장 공간은 1024차원에서 약 2,190바이트, 256차원에서 약 784바이트였습니다. 이 측정값으로는 원본과 양자화된 값이 각각 얼마나 차지했는지 알 수 없습니다.
- 정답 절이 1위인 query는 36개 중 nano가 34개, small 1024가 31개였습니다. 이 세 건 차이만으로 다른 문서에서도 nano가 앞설지 알 수 없습니다.
- 검색 시간을 경로별로 정렬했을 때 19번째 값은 키워드 검색이 1ms, v5 text small 1024가 60ms였습니다. query 임베딩과 서울에서 도쿄 EIS까지의 왕복 시간을 따로 재지 않아 59ms 차이 중 각 단계의 몫은 알 수 없습니다.

모델은 이렇게 고릅니다.

1. v5 text small로 시작한다면 제목까지 붙인 입력이 32K 토큰 안에 드는지 확인하세요.
2. 문서가 많아 vector 저장과 메모리가 문제가 되면 nano나 `dimensions`를 줄인 endpoint를 같은 query 세트로 비교합니다. 줄어든 정확도를 rerank로 얼마나 되찾는지도 같이 봅니다([rerank](#rerank)).
3. 모델을 바꾸면 재색인이므로, 처음부터 index 이름에 모델을 드러내고 alias로 서비스합니다([08](../08-model-dependency/)).

### EIS를 쓸 때 같이 정할 것

| 항목 | 내용 |
| --- | --- |
| 처리 region | ECH는 가장 가까운 EIS region으로 보냅니다. 서울 배포는 도쿄(`ap-northeast-1`)로 갔습니다. self-managed는 Cloud Connect로 us-east-1을 씁니다. region preference는 Stack GA 9.5입니다([Region and hosting](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-region-and-hosting)) |
| 데이터 보관 | Jina 모델은 요청 데이터 보관 0일, 학습에 쓰지 않음으로 표시돼 있습니다 |
| rate limit | 조직 단위, 모델별입니다. v5 small과 nano는 검색 분당 60,000 요청과 6,000,000 token, 색인 분당 30,000 요청과 30,000,000 token입니다. reranker는 분당 600 요청입니다. 넘으면 429를 받습니다([Rate limits](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-rate-limits)) |
| 과금 | token 단위입니다. 처음 전체 색인과 재색인의 token 수를 미리 계산해 둡니다 |

**초당 10건을 보장하는 한도는 아닙니다.** [Jina Reranker v3의 조직별 한도](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-rate-limits)는 분당 600회와 600만 토큰입니다. 둘 중 먼저 도달하는 쪽을 적용합니다. 검색마다 한 번 호출하고 다른 트래픽이 없다면 요청 수 기준으로는 분당 600건입니다. 호출마다 20,000토큰을 쓰는 예에서는 600만 ÷ 20,000 = 300건, 분당 평균을 초로 환산하면 5건입니다. 이동 시간 창에 사용량이 몰리면 평균이 낮아도 429가 발생할 수 있습니다. 재시도와 다른 서비스의 사용량까지 더해 예산을 잡으세요. [외부 처리 위치와 보관 조건](../../access/05-security-review/)도 확인해야 합니다.

## hybrid: lexical과 semantic을 합치는 방법

### 정해야 하는 것

lexical(형태소 분석 + BM25)과 semantic(vector)은 잘하는 query가 다릅니다.

| query | 잘 찾는 쪽 | 이유 |
| --- | --- | --- |
| 오류 코드, 제품명, 설정 키, 짧은 키워드 | lexical | 정확한 문자열이 맞아야 합니다. vector는 비슷한 코드끼리 가깝게 둡니다 |
| 상황을 풀어 쓴 query, 문서와 다른 단어 | semantic | 같은 뜻을 다른 말로 써도 가깝게 둡니다 |
| 고유명사 + 서술 | 둘 다 필요 | 고유명사로 문서를 좁히고 서술로 절을 고릅니다 |

합치는 방법은 두 가지입니다.

- [순위 기반 결합(RRF)](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/rrf-retriever)은 이 실험에서 각 목록에 절이 등장할 때마다 1을 (60 + 순위)로 나눠 더합니다. 양쪽에 나온 절은 두 번 점수를 받습니다. 각 목록에서 절반씩 뽑는 방식과 결과가 다를 수 있습니다.
- 이 실험의 가중 합은 각 목록의 점수를 `minmax`로 0과 1 사이로 정규화하고 가중치를 곱해 더합니다. 가중치를 고를 때는 query 유형별로 결과를 비교합니다.

두 검색 모두 사용자가 읽을 수 있는 문서로 범위를 제한하세요. 기간과 문서 유형도 결합 전에 양쪽에 적용하세요. 결합 후에만 거르면 상위 후보가 모두 탈락할 수 있습니다.

### Elastic에서는

`rrf`와 `linear`에서 `rank_window_size`는 각 검색에서 결합에 쓸 후보 수의 상한입니다. 결합 결과를 바로 반환할 때는 창을 요청의 `size` 이상으로 잡으세요. 위의 RRF 참조 문서는 기본 창을 10으로, [RRF 계산 설명](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reciprocal-rank-fusion)은 `size`로 안내합니다. 아래 실험의 기본 설정에서는 `size`가 10이라 두 설명이 일치합니다. 반환 수를 바꿔 비교할 때는 결합 창도 명시하세요.

[자체 구축 9.6.0 Trial에서 두 번 확인했습니다](https://github.com/Munsik/engineering-notes/blob/0e49559d8b4fa19b767e2fe071e894e707234794/labs/editorial-103/windows-and-buckets/check.py). 합성 문서 5개를 두 검색이 각각 1·2·3·4·5번과 3·2·4·1·5번 순서로 내놓게 했습니다. 반환 수는 2로 고정했습니다. **결합 창을 2로 지정하면 2번이, 창을 생략하면 3번이 1위**였습니다. 창을 10으로 지정했을 때도 3번이 1위였습니다. 이 입력으로는 기본 창이 정확히 10인지 알 수 없습니다. 창이 5 이상이면 문서가 전부 들어가기 때문입니다.

[같은 버전에서 후보를 검색별로 11개씩 두고 다시 비교했습니다](https://github.com/Munsik/engineering-notes/blob/7bc4d8445d27ec9348af8d4511ab7f31762d1642/labs/editorial-103/weights-and-windows/compare.py). A는 두 목록에서 각각 1위와 11위, B는 2위와 10위였습니다. 나머지는 한쪽에만 있었습니다. 순위 상수는 60, 반환 수는 2로 고정했습니다. 창이 10이면 A의 11위가 계산에서 빠져 B가 앞섰습니다. 창을 11로 늘리면 A가 앞섰고, 10으로 되돌리면 B가 다시 1위였습니다. 두 번 모두 창을 생략한 순서는 창 10과 같았습니다. reranking은 하지 않았습니다.

예를 들어 두 목록에서 A절이 각각 1위와 11위, B절이 양쪽 2위, C절이 양쪽 6위이고 나머지 절은 한쪽에만 있다고 합시다. 가중치가 같고 순위 상수가 60이면 창 10에서 상위 두 절은 B와 C입니다. 창 11에서는 A가 두 번째 목록에서도 점수를 받아 B에 이어 2위가 됩니다. 단, 두 번째 검색이 10건만 넘기면 결합 창을 늘려도 A는 C를 앞서지 못합니다. 이 예는 순위를 가정한 모의 계산입니다. 창을 바꾸기 전에 각 검색이 실제로 넘긴 절 ID와 순위를 확인하세요.

`linear`의 `minmax`, `l2_norm` normalizer와 상위 `normalizer` 지정은 [Linear retriever](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/linear-retriever) 문서에 버전별로 정리돼 있습니다.

```json
POST lab-rl-c1/_search
{
  "retriever": {
    "linear": {
      "retrievers": [
        {
          "retriever": { "standard": { "query": { "multi_match": { "query": "SL-5010 오류", "fields": ["title", "heading^2", "passage"] } } } },
          "weight": 0.3,
          "normalizer": "minmax"
        },
        {
          "retriever": { "standard": { "query": { "semantic": { "field": "content", "query": "SL-5010 오류" } } } },
          "weight": 0.7,
          "normalizer": "minmax"
        }
      ]
    }
  }
}
```

위 예시는 Hosted 9.5.5의 [실험 코드](https://github.com/Munsik/engineering-notes/blob/96f74870e018d9a5658c70aa3fb4a738cc7e42ce/labs/search/retrieval-layer/run_in_kibana.js#L147-L153)처럼 `semantic` query를 사용하고 별도 필터를 걸지 않았습니다. 새 프로젝트에는 Elastic이 [`match`를 권장합니다](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-semantic-query). 필터를 추가할 때는 query 형태부터 확인하세요.

- Stack 9.3부터 밀집 벡터를 쓰는 `semantic_text` 필드에 `match`를 적용하면 상위 `bool.filter`의 일반 `term` 조건은 벡터 후보를 고를 때 [자동으로 적용됩니다](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-reference). 같은 위치의 `nested` query나 ES|QL의 `WHERE TO_LOWER(my_field) == 'a'` 같은 조건은 후보를 고른 뒤 적용됩니다.
- 같은 필드에 `knn` query를 직접 쓰면 자동 적용을 기대할 수 없습니다. 후보를 고를 때부터 기간을 제한하려면 [`knn.filter`](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-knn-query)에 기간 조건을 넣으세요. 필요한 절이 빠졌다면 결합 창을 넓히기 전에 벡터 검색만 실행해 해당 절이 후보에 있는지 확인하세요.

ES|QL에서는 [`FORK`](https://www.elastic.co/docs/reference/query-languages/esql/commands/fork)로 키워드 검색과 벡터 검색을 나누고 [`FUSE`](https://www.elastic.co/docs/reference/query-languages/esql/commands/fuse)로 결과를 합칠 수 있습니다. Stack에서 `FORK`는 9.4부터, `FUSE`는 9.5부터 정식 지원합니다. 아래 표는 retriever로 얻은 결과입니다.

### 실측: lexical, semantic, rrf, linear

| 방법 | 정답 절 1등 | 키워드 query | 서술형 query | 혼합 query |
| --- | --- | --- | --- | --- |
| lexical(Nori) | 0.833 | 1.000 | 0.583 | 0.917 |
| semantic | 0.861 | 0.917 | 0.917 | 0.750 |
| rrf(기본값) | 0.833 | 0.917 | 0.833 | 0.750 |
| linear 0.3 / 0.7 | 0.944 | 1.000 | 0.917 | 0.917 |
| linear 0.5 / 0.5 | 0.917 | 1.000 | 0.833 | 0.917 |
| linear 0.7 / 0.3 | 0.861 | 1.000 | 0.667 | 0.917 |

가중치는 lexical / semantic 순서입니다. 세 query의 순위를 비교했습니다. 어떤 단어가 순위를 바꿨는지는 따로 시험하지 않았습니다.

- "SL-5010 오류": lexical은 macOS 문서의 정답 절을 1등에 올렸습니다. semantic은 SL-로 시작하는 코드가 모인 Windows 문서 절을 1등에 두었습니다. rrf도 semantic 쪽 순서를 따랐습니다.
- "집에서 회사망 붙었는데 위키가 안 열려요": lexical은 "위키"가 제목에 있는 위키 작성 규칙 문서를 1등에 올렸습니다. semantic은 VPN 문서의 DNS 절을 찾았습니다.
- "월말에 운영 반영이 막혀 있는 이유"에 대해 lexical 상위 3건에는 정답 절이 없었습니다. semantic은 배포 동결을 설명하는 `deploy-freeze#1`을 1위에 올렸습니다.

36개 중 정답 절이 1위인 query는 RRF 30개, semantic 31개, linear 0.3 / 0.7은 34개였습니다. 이 가중치를 고른 세트에서의 결과입니다. 새 query에서도 같은 조합이 앞설지는 별도로 확인하세요.

제가 쓰는 순서는 이렇습니다.

1. RRF로 기준선을 잡고 반환 수, 결합 창, 각 검색의 후보 수와 순위 상수를 기록합니다.
2. query 세트가 생기면 linear로 바꾸고 가중치 몇 가지를 비교합니다. 사용자 query 로그에서 키워드형과 서술형의 비율을 먼저 봅니다.
3. 같은 query로 가중치를 바꿔 가며 새로 찾은 절과 놓친 절을 각각 기록합니다.

## rerank

### 정해야 하는 것

reranker는 query와 후보의 관련도를 다시 평가합니다. 모델에 따라 후보를 하나씩 평가하거나 여러 후보를 함께 읽습니다. 정답 절이 오히려 밀린 query도 따로 세세요.

예를 들어 결합한 후보 30개에서 필요한 절이 15위라고 가정해 보겠습니다. 첫 페이지에 10건을 요청하고 추가 필터 없이 reranker 창만 10에서 30으로 늘리면 그 절도 평가합니다. reranking 후 9위라면 응답에 들어오고 11위라면 빠집니다. 두 순위는 판단을 설명하기 위한 예시입니다.

창의 효과만 보려고 [Elasticsearch 9.6.0에서 합성 문서 30건을 한 shard에 넣고 두 번 시험했습니다](https://github.com/Munsik/engineering-notes/blob/6f41005d0a15d2e99f619fd0abd860d9c5f7af22/labs/editorial-103/rank-and-calendar/compare.py). 모델 대신 `rescore` query로 15위 문서에만 50점을 더하도록 했습니다. 두 번 모두 창이 10이면 이 문서는 상위 10건에서 빠졌고, 30이면 1위였습니다. 창을 30으로 유지하고 가산점만 1점으로 낮추자 다시 빠졌습니다. 이 실험으로는 모델이 어떤 절을 올릴지 알 수 없습니다.

- reranker 창을 넓힌 뒤 최종 응답에 새로 들어온 정답 절과 추가 비용
- reranker에 본문만 보낼지, 제목도 함께 보낼지
- reranking을 거쳐도 목표 응답 시간을 지키는지

### Elastic에서는

[`text_similarity_reranker`](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/text-similarity-reranker-retriever)가 하위 검색 결과 중 상위 몇 건을 다시 평가할지는 `rank_window_size`로 정합니다. 기본값은 10입니다. [EIS 지원 모델](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-supported-models)에서 아래 세 reranker는 GA이며 표에 적힌 Stack 버전은 9.3입니다.

| 모델 | endpoint | 방식 | 입력 |
| --- | --- | --- | --- |
| jina-reranker-v2-base-multilingual | `.jina-reranker-v2-base-multilingual` | cross-encoder, 문서마다 따로 | 모델 입력 1K 토큰 |
| jina-reranker-v3 | `.jina-reranker-v3` | listwise, 여러 후보를 함께 평가 | [Jina 모델 설명](https://jina.ai/news/jina-reranker-v3-0-6b-listwise-reranker-for-sota-multilingual-retrieval/)의 입력 사양과 EIS 요청 한도는 따로 확인 |
| jina-reranker-v3.5 | `.jina-reranker-v3.5` | listwise | 131K token |

9.5.5 실험의 [입력 길이 점검 코드](https://github.com/Munsik/engineering-notes/blob/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665/labs/search/retrieval-layer/run_in_kibana.js#L245-L265)는 앞에 붙이는 영어 단어 수를 바꿉니다. 토큰 수를 측정하지 않았고 보관한 요약에 이 시험의 응답이 없어, 어느 위치에서 잘리는지와 한 요청에 몇 건까지 받는지는 확정할 수 없습니다. 긴 절을 쓴다면 같은 문장을 앞과 뒤로 옮겨 점수와 순위가 달라지는지 확인하세요.

```json
POST lab-rl-c1/_search
{
  "retriever": {
    "text_similarity_reranker": {
      "retriever": {
        "rrf": {
          "retrievers": [
            { "standard": { "query": { "multi_match": { "query": "운영 DB에서 데이터 좀 조회해야 합니다", "fields": ["title", "heading^2", "passage"] } } } },
            { "standard": { "query": { "semantic": { "field": "content", "query": "운영 DB에서 데이터 좀 조회해야 합니다" } } } }
          ]
        }
      },
      "field": "passage",
      "inference_id": ".jina-reranker-v3",
      "inference_text": "운영 DB에서 데이터 좀 조회해야 합니다"
    }
  }
}
```

아래 오류는 9.5.5에서 하위 RRF 창이 10일 때 reranker 창만 30으로 지정한 결과입니다.

```text
[text_similarity_reranker] requires [rank_window_size: 30] to be smaller than or equal to its sub retriever's rrf [rank_window_size: 10]
```

### 실측: reranker 세 가지와 창 크기

| 구성 | 정답 절 1등 | MRR | took 19번째 | 요청 왕복 19번째 |
| --- | --- | --- | --- | --- |
| rrf만 | 0.833 | 0.917 | 61ms | 111ms |
| rrf + reranker v2 | 0.944 | 0.968 | 177ms | 254ms |
| rrf + reranker v3 | 0.972 | 0.986 | 151ms | 208ms |
| rrf + reranker v3.5 | 1.000 | 1.000 | 153ms | 236ms |
| rrf(창 30) + reranker v3(창 30) | 0.972 | 0.986 | 225ms | 288ms |
| linear 0.3 / 0.7 + reranker v3 | 0.972 | 0.986 | 149ms | 216ms |

- RRF만 썼을 때 36개 중 30개, v3로 reranking을 적용했을 때 35개에서 정답 절이 1위였습니다. 집계만으로는 어떤 query에서 순위가 올랐는지, 정답 절이 여러 개일 때 reranking 전에 그 절이 모두 3위 안에 있었는지 알 수 없습니다.
- RRF와 v3의 창을 **둘 다** 10에서 30으로 늘리자 정답 1위 비율과 MRR은 같았고, `took`의 19번째 값은 74ms, 왕복의 19번째 값은 80ms 늘었습니다. 다음 시험은 최종 반환 수 `size`를 10으로 고정하고 RRF 창과 reranker 창을 10/10 → 30/10 → 30/30 순으로 바꿔 보세요. 가운데 조합은 이번에 측정하지 않았습니다.
- v3를 쓴 RRF와 linear의 두 품질 지표도 같았습니다. 비교한 가중치 한 쌍에 한정된 결과입니다.
- RRF만 쓴 경우와 v3를 추가한 경우의 차이는 `took` 90ms, 왕복 97ms입니다. 두 구성에서 각각 구한 19번째 값의 차이이며, 개별 요청의 추가 처리 시간을 측정한 값은 아닙니다. [변경 판단](#key-takeaway)

## 진행 순서

제가 쓰는 순서입니다. 한 번에 하나만 바꾸고, 같은 query 세트로 비교합니다.

```mermaid
flowchart TD
  A["query 세트 만들기<br/>30에서 50개, query 유형 표시, 정답 절"] --> B["lexical 기준선<br/>Nori + BM25"]
  B --> C["chunking 정하기<br/>구조 기반, 절이 대부분 들어가는 크기"]
  C --> D["semantic 추가<br/>v5 text small 기본값"]
  D --> E["결합<br/>rrf로 시작"]
  E --> F["rerank 추가<br/>기본 창 10"]
  F --> G{"목표에 닿았나"}
  G -->|"아니오"| H["틀린 query를 유형별로 보고<br/>chunking, 가중치, 모델 중 하나만 바꿈"]
  H --> D
  G -->|"예"| I["운영 query 로그로 세트를 계속 늘림"]
```

1. query마다 필요한 절과 query 유형(키워드, 서술, 혼합)을 먼저 정합니다. 이 실험은 합성 query 36개로 범위를 한정했습니다.
2. 같은 query로 키워드 검색의 적중률과 응답 시간을 재서 비교 기준으로 삼습니다.
3. 문서 분할과 임베딩 모델을 먼저 정한 다음, 같은 index에서 결합 방식과 reranking 설정을 하나씩 바꿔 봅니다.
4. 놓친 query마다 정답보다 위에 오른 문서를 읽습니다. 예를 들어 비슷한 제품 코드나 제목의 한 단어가 순위에 영향을 줬는지 확인합니다.

검색 순위 평가 지표는 Elasticsearch의 [`_rank_eval`](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/search-rank-eval) API 문서를 참고하세요. 이 실험에서는 검색 구성별로 순위와 지연을 함께 비교하려고 스크립트에서 query를 직접 보냈습니다.

<span id="결합하면-항상-정답을-더-많이-찾을까"></span>

## 검색 결과 결합 전후의 적중률

로컬 9.6.0에서 문서 18개를 65개 절로 나눴습니다. 모델별로 두 번, 매번 새 index를 만들어 같은 질문 중 정답 절이 지정된 36개로 적중률을 평가했습니다. 정답 절이 없는 8개는 이 지표에서 제외했습니다. Hit@3은 상위 세 절 중 정답이 하나라도 있는 질문의 비율입니다. 두 번 모두 표준 분석기 BM25는 30/36, 65개 절의 코사인 유사도를 모두 계산한 BGE-M3 exact kNN은 36/36, 각 목록에서 최대 10개씩을 RRF(상수 60)로 합치면 **35/36**이었습니다.

EmbeddingGemma-2 270M은 벡터 검색 32/36에서 결합 후 34/36으로 올랐습니다. 어떤 질문에서 달라졌을까요? 두 회차의 저장 순위를 [질문 목록](https://github.com/Munsik/engineering-notes/blob/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665/labs/search/retrieval-layer/corpus.json) 순서대로 다시 대조했습니다. 두 번 모두 17~20번은 정답이 상위 세 자리에 새로 들었고 13번과 34번은 밀려났습니다. 34번은 USB 없이 파일을 옮기는 방법을 묻습니다. 정답 절 `laptop-replace#3`은 벡터 검색 1위에서 결합 후 9위가 됐습니다.

20번은 고객 서비스가 완전히 멈추면 누구에게 언제 보고할지 묻습니다. 결합 후 장애 등급을 정하는 `incident-sev#1`은 1위, 보고 대상과 시간을 알려 주는 `incident-sev#2`는 10위였습니다. Hit@3으로는 성공이지만 상위 세 절만 전달하면 보고 기준이 빠집니다. 정답으로 표시한 절을 **모두** 상위 세 자리에서 찾은 질문은 결합 후 31/36입니다. 여러 절이 필요한 질문은 빠진 절의 ID를 남기고 [전달할 문맥](../07-context-assembly/)을 정하세요. 이 비교는 합성 질문과 클라이언트 결합에 한정됩니다. ANN이나 EIS에서 같은 순위가 나온다고 볼 수 없습니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [rank1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/rank1.json) · [rank2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/rank2.json) · [models.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/models.json)

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**결합 후보 30개 중 15위인 절은 reranker 창을 10에서 30으로 늘리면 평가 대상에 들어가지만, 최종 10건에 남는지는 응답에서 확인하세요.**

검색 담당자는 query별로 필요한 절의 ID와 키워드 검색, 벡터 검색, 결합, reranking 단계의 순위를 기록하세요. 결합 후보에 그 절이 없으면 reranker 창은 그대로 두세요. 두 검색 모두 놓쳤다면 필터와 문서 분할을, 한쪽에서 찾았는데 결합하면서 빠졌다면 결합 창과 적용한 가중치를 확인하세요.

결합 조건을 고정하고 reranker 창만 넓혀 비교하세요. 최종 응답에 필요한 절의 ID가 있고 지연과 비용이 모두 예산 안에 들 때만 변경을 유지하세요.

</aside>

| 결정 | 시작점 | 바꾸는 신호 |
| --- | --- | --- |
| chunk 경계 | 문서 구조(제목) | 구조가 없는 문서: `sentence` |
| chunk 크기 | 절 하나가 대부분 들어가는 크기 | 1등 chunk에 다른 주제가 섞임: 줄임. 답에 필요한 문맥이 잘림: 늘리거나 제목 붙이기 |
| 한국어 크기 | word 수 기본값을 그대로 쓰지 않음 | 실제 chunk 길이 분포를 보고 정함 |
| 모델 | `jina-embeddings-v5-text-small`, `inference_id` 명시 | 저장과 메모리 부담: nano나 `dimensions` 축소를 같은 세트로 비교 |
| 결합 | `rrf` | query 세트가 생김: `linear`로 가중치 비교 |
| rerank | Jina reranker, 기본 창 10 | 결합 순위가 창 밖이면 reranker 창 확대 시험. 요청 수나 토큰 한도에 가까워지면 대상 query를 선별 |
| filter | 결합 전, 두 검색 모두에 | |
