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
---

답이 있는 매뉴얼을 찾았는데 정작 필요한 절은 검색 후보에 없습니다. 순위를 다시 매기는 모델을 바꾸기 전에, 문서를 나눈 경계와 최초 검색에서 그 절이 어느 위치에 있었는지 확인해야 합니다.

:::note[정정 · 2026년 12월 19일]
질의 한 건이 바뀔 때마다 지표가 0.028씩 움직인다는 설명을 수정했습니다. 36건 중 하나가 실패에서 적중으로 바뀐 경우의 Hit@3 변화량입니다. 순위에 따라 가중치를 주는 지표에는 그대로 적용할 수 없습니다.
:::

:::note[기준]
- Elasticsearch 9.x 기준입니다. 2026년 12월 23일에 결합과 재정렬 창, EIS 이용 조건을 다시 확인했습니다.
- 클라우드 실험에서는 한국어 문서에 Elastic Inference Service(EIS)의 Jina 모델을 썼습니다. ELSER와 자체 ML 노드 배포는 비교하지 않았습니다.
- 실측은 Elastic Cloud Hosted 9.5.5(AWS 서울 region)에서 Kibana console proxy로 했습니다. EIS endpoint metadata에 나온 처리 region은 `ap-northeast-1`(도쿄)입니다.
- 실험 데이터는 직접 만든 가상의 사내 IT 운영 매뉴얼 18개 문서(65개 절)와 질의 36개입니다. Hit@3에서 한 질의만 실패에서 성공으로 바뀌면 전체 비율은 1/36(약 0.028) 오릅니다. 순위별로 점수를 다르게 주는 지표에서는 이동 폭이 달라집니다. 모델 순위를 정하는 벤치마크가 아닙니다.
- 실험 코드, 문서 묶음, 결과는 [`labs/search/retrieval-layer/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/retrieval-layer)에 있습니다.

2026년 12월 18일 추가 실측 · [환경·데이터·재현 절차](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)
- 로컬 Elasticsearch 9.6.0 환경에서 두 로컬 임베딩 모델의 검색 순위와 RRF 결과도 두 차례 확인했습니다.

Elasticsearch의 RRF를 쓰려면 [자체 구축](https://www.elastic.co/subscriptions) 또는 [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) 구독표에서 RRF 항목을 확인하세요. 아래 로컬 실험은 클라이언트에서 순위를 합쳤습니다. [Cloud Connect](https://www.elastic.co/docs/deploy-manage/cloud-connect)로 자체 구축 환경에서 EIS를 사용하려면 Elasticsearch 9.3 이상과 Enterprise 라이선스 또는 무료 체험이 필요합니다. Hosted Enterprise에서는 EIS가 자동으로 활성화됩니다. 모델 사용량에 따른 비용은 별도로 확인하세요.
:::

[핵심 판단](#key-takeaway)

## 검색 계층의 구성 요소

RAG의 검색 계층은 아래 단계로 나눌 수 있습니다. 색인 쪽에서 한 결정(정리, chunking, embedding)은 바꾸려면 다시 색인해야 하고, 질의 쪽 결정(결합, rerank)은 요청만 바꾸면 됩니다. 그래서 색인 쪽을 먼저, 조심해서 정합니다.

```mermaid
flowchart LR
  subgraph IDX["색인 쪽: 바꾸면 재색인"]
    A["원본 문서"] --> B["정리<br/>구조, 중복, 권한, 메타데이터"]
    B --> C["chunking<br/>경계, 크기, 제목 붙이기"]
    C --> D["embedding<br/>모델, 차원"]
    D --> E[("index<br/>text 필드 + vector")]
  end
  subgraph QRY["질의 쪽: 요청만 바꿈"]
    Q["질의"] --> F["lexical 검색"]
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

chunking 전에 원본을 정리해야 합니다. 여기서 놓친 것은 뒤 단계에서 바로잡을 수 없습니다.

| 항목 | 정할 것 | 놓치면 |
| --- | --- | --- |
| 구조 | 제목 계층(문서 제목, 절 제목), 표, 목록을 텍스트로 바꿀 때 보존 | 절 경계를 모르니 chunk가 절을 가로지릅니다 |
| 중복과 버전 | 같은 문서의 옛 버전, 복제본을 한 건으로 | 옛 절차가 최신 절차보다 위에 나옵니다 |
| 권한 | 문서마다 누가 볼 수 있는지 필드로 | 권한 없는 문서가 LLM context에 들어갑니다([07](../07-context-assembly/)) |
| 메타데이터 | 출처 URL, 갱신 날짜, 담당 조직, 문서 유형 | 답에 출처를 달 수 없고, filter를 못 겁니다 |

PDF와 스캔 문서는 텍스트 추출 품질이 가장 큰 변수입니다. 원본 형식별로 몇 건을 뽑아 추출 결과를 사람이 먼저 읽어 보기를 권합니다. 표가 한 줄로 뭉개지거나 머리글이 본문 사이에 끼면 chunking을 아무리 다듬어도 소용이 없습니다.

### Elastic에서는

- 텍스트 추출은 ingest pipeline의 `attachment` processor로 할 수 있습니다. 구조 보존이 중요하면 pipeline 밖에서 Markdown으로 바꿔 넣는 편이 다루기 쉽습니다. PDF, 이미지, 웹 페이지를 Markdown으로 바꾸는 EIS의 Jina Reader(`document_extraction`)는 Stack 9.6부터 preview입니다(Serverless도 preview). 이 글의 실측은 9.5.5에서 했기 때문에 쓰지 않았습니다. 스캔 문서는 그 안에서 `jina-ocr-v1` 모델로 OCR을 합니다([Document extraction with Jina Reader on EIS](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis#document-extraction-on-eis)).
- 메타데이터는 `keyword`, `date` 필드로 따로 둡니다. 뒤에서 filter와 권한에 그대로 씁니다.
- 본문은 `semantic_text` 필드와 Nori를 쓰는 `text` 필드에 같이 넣습니다. lexical과 semantic을 한 index에서 합치기 위해서입니다([hybrid](#hybrid-lexical과-semantic을-합치는-방법)).

## chunking

### 정해야 하는 것

chunk는 검색 결과의 단위이자 LLM에 넘기는 단위입니다. 세 가지를 정합니다.

- 경계: 고정 길이로 자를지, 문서 구조(제목, 문단)를 따라 자를지
- 크기와 겹침: 한 chunk에 한 가지 주제만 들어가는 크기. 겹침은 경계에서 잘린 문맥을 이어 주지만 저장량과 중복 결과가 늘어납니다
- 문맥 붙이기: chunk만 보면 무엇에 대한 내용인지 모를 때 문서 제목과 절 제목을 앞에 붙일지

**제목을 붙이면 토큰이 얼마나 늘어날까요?** 같은 한국어 65개 절을 [Jina v5 small 공개 tokenizer](https://huggingface.co/jinaai/jina-embeddings-v5-text-small/tree/dd76d535f5447ca3897a9c893fb1e612ead98192)로 두 번 셌습니다. 본문만 넣으면 공백 기준 1,692어절이 4,704토큰입니다(절당 중앙값 71, 범위 40–141). 문서 제목과 절 제목을 붙이면 6,057토큰으로 **28.8%** 늘었습니다(중앙값 92, 범위 58–163). tokenizer를 새로 읽어도 모든 절에서 차이는 0이었습니다.

실제로 넘기는 문자열을 인코딩한 뒤 ID 개수를 셌습니다. 특수 토큰과 작업 지시문은 뺐습니다. 입력이 길수록 같은 한도에 담을 수 있는 본문이 줄어듭니다. 가장 긴 절이 한도를 넘으면 반복되는 제목부터 줄이고 검색 품질을 다시 봅니다. 아래 36개 질의 실험에서는 제목을 붙여도 정확도가 오르지 않았습니다. 토큰 수는 로컬에서 쟀고 EIS 호출이나 과금량은 측정하지 않았습니다. [원본 결과](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/local-tokens.json)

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

Markdown 문서 18개와 질의 36개, `jina-embeddings-v5-text-small` 모델을 고정하고 여섯 가지 구성을 비교했습니다. 문서 전체를 색인한 경우에는 첫 번째 semantic highlight와 공백 단위로 일치하는 어절이 가장 많은 절을 택했습니다. 동점이면 먼저 나온 절을 택하므로 일치하는 어절이 없어도 첫 절을 고를 수 있습니다. 절별로 색인한 경우에는 제목도 붙였고 절 ID로 직접 채점했습니다. 마지막 행의 차이에는 제목과 채점 방식의 영향도 섞여 있습니다.

[당시 코드](https://github.com/Munsik/engineering-notes/blob/96f74870e018d9a5658c70aa3fb4a738cc7e42ce/labs/search/retrieval-layer/run_in_kibana.js#L136-L140)는 정렬한 값 중 가운데 두 값의 큰 쪽만 저장했습니다. 따라서 짝수 개의 chunk는 가운데 두 관측값 중 큰 값을, 아래 시간 표는 각각 짧은 순으로 36개 중 19번째 값을 표시합니다. 18번째 값이 없어 두 값의 평균은 복원할 수 없습니다. [수정한 계산의 검증 예제](https://github.com/Munsik/engineering-notes/blob/7db0b6f1829deac822c34a46e5447f11bb010c4b/labs/search/retrieval-layer/check-summary.mjs)에서는 0~35ms의 중앙값이 17.5ms입니다. [같은 36개 질의로 진행한 후속 실험](https://github.com/Munsik/engineering-notes/blob/0746ab75ba92f75aa474564830df88f046c0ea04/labs/editorial-103/observations/README.md)에서는 가운데 두 값 모두 기록했습니다. 로컬 어휘 검색으로는 이전 EIS 실험에서 빠진 시간을 복원할 수 없습니다.

| 구성 | chunk 수 | chunk 길이(어절, 가운데 두 값 중 큰 쪽) | 절을 가로지른 chunk | 정답 절 1등 | 정답 문서 1등 |
| --- | --- | --- | --- | --- | --- |
| 문서 통째, `sentence` 기본값 | 18 | 118 | 18 | 0.444 | 0.972 |
| 문서 통째, `sentence` 60/1 | 52 | 48 | 37 | 0.667 | 0.917 |
| 문서 통째, `word` 60/20 | 54 | 56 | 52 | 0.583 | 0.917 |
| 문서 통째, `recursive` markdown 120 | 27 | 85 | 20 | 0.500 | 0.944 |
| 문서 통째, `recursive` markdown 40 | 83 | 28 | 0 | 0.889 | 0.917 |
| 절 단위로 미리 자름, 제목 붙임, `none` | 65 | 미기록 | 0 | 0.861 | 0.917 |

읽은 내용은 이렇습니다.

- 기본값으로는 문서 하나가 chunk 하나가 됐습니다. 이 문서들은 절 네 개를 합쳐도 120 word 안팎이라 250 word 안에 다 들어갑니다. 문서는 거의 다 맞혔지만(0.972), 문서 안의 어느 절인지는 절반도 맞히지 못했습니다. RAG라면 문서 전체가 LLM에 넘어갑니다.
- `sentence`와 `word`로 크기를 줄이면 절 정확도는 오르지만 chunk의 70% 이상이 절 경계를 가로질렀습니다. `sentence` 60에서는 "## 2. 처음 접속하기"의 번호가 앞 chunk에 남고 "처음 접속하기"부터 다음 chunk가 시작했습니다. 제목이 문장 경계로 인식되지 않기 때문입니다.
- `recursive` markdown은 제목에서 먼저 자릅니다. 다만 `max_chunk_size`가 절 여러 개를 담을 만큼 크면 절을 합쳐 버립니다(120에서 20개가 가로지름). 절 하나보다 약간 큰 값(40)으로 주자 가로지르는 chunk가 0이 됐습니다.
- 미리 절 단위로 자르고 `none`으로 넣은 구성과 `recursive` 40은 비슷한 결과였습니다. 차이는 절 하나가 길 때 나옵니다. `recursive`는 긴 절을 다시 나누는데, 나뉜 두 번째 chunk에는 절 제목이 없습니다.

제가 쓰는 순서는 이렇습니다.

1. 원본에 제목 구조가 있으면 구조를 따라 자릅니다. Markdown이면 `recursive`의 `markdown` group, 아니면 pipeline 밖에서 절 단위로 잘라 넣습니다.
2. 크기는 "절 하나가 대부분 들어가는 크기"에서 시작합니다. 문서 유형별로 절 길이 분포를 먼저 봅니다.
3. 절이 길어서 다시 나뉘는 문서가 많으면 미리 자르는 방식으로 바꾸고, chunk마다 "문서 제목 > 절 제목"을 붙입니다. 이 실측에서는 제목을 붙인 구성(0.861)과 안 붙인 구성(0.889)이 질의 한 개 차이였습니다. 제목을 붙이는 효과는 절 본문만으로 주제를 알기 어려운 문서에서 커지므로, 질의 세트로 확인하고 정합니다.

## embedding 모델과 차원

### 정해야 하는 것

| 항목 | 볼 것 |
| --- | --- |
| 언어 | 한국어 질의와 문서로 평가된 모델인지. 다국어 모델이라도 언어별 성능은 다릅니다 |
| 최대 입력 길이 | chunk 크기보다 충분히 긴지. 넘으면 뒷부분이 잘리거나 오류가 납니다 |
| 차원 | 저장량과 메모리. HNSW는 vector를 메모리에 올릴수록 빠릅니다 |
| quantization | 같은 차원에서 저장량을 줄이는 방법. 정확도 손실을 rerank로 메우는지 |
| 교체 비용 | 모델을 바꾸면 모든 문서를 다시 embedding해야 합니다([08](../08-model-dependency/)) |
| 처리 위치 | 문서와 질의가 어느 region, 어느 회사 인프라로 가는지. 보안성 심의 항목입니다 |

### Elastic에서는: EIS의 Jina 모델

EIS는 Elastic이 운영하는 GPU에서 embedding, rerank, LLM을 제공합니다. ML node를 따로 두지 않고 inference endpoint 이름만으로 씁니다. 한국어 문서에서 후보는 Jina 모델입니다([Jina models](https://www.elastic.co/docs/explore-analyze/machine-learning/nlp/ml-nlp-jina)).

| 모델 | endpoint | 차원 | 최대 입력 |
| --- | --- | --- | --- |
| jina-embeddings-v5-text-small | `.jina-embeddings-v5-text-small` | 1024 | 32K token |
| jina-embeddings-v5-text-nano | `.jina-embeddings-v5-text-nano` | 768 | 8K token |
| jina-embeddings-v3 | `.jina-embeddings-v3` | 1024 | 이전 세대. 2026년 11월 Jina 모델 문서의 표에는 없지만 [EIS 지원 모델 목록](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-supported-models)에는 있고, lab에도 endpoint가 있었습니다 |

- ECH 9.4 이후에 `inference_id` 없이 만든 `semantic_text`는 `.jina-embeddings-v5-text-small`을 씁니다. 기본 endpoint는 버전과 배포 형태마다 다르므로, 운영 index에는 `inference_id`를 항상 적습니다([08](../08-model-dependency/)).
- v5 text small의 상태 표시는 문서마다 다릅니다. EIS 페이지는 Stack preview 9.4로, 모델 목록은 GA 9.3으로 적고 있고, lab(ECH 9.5.5)의 endpoint metadata는 `ga`였습니다. 도입할 때 해당 버전 문서로 다시 확인합니다.
- 텍스트, 이미지, PDF를 한 vector 공간에 넣는 `jina-embeddings-v5-omni-small`, `jina-embeddings-v5-omni-nano`도 있습니다. Stack GA 9.3이고, `semantic_text`에는 9.4부터 텍스트만, 9.5부터 `semantic` 필드에 모든 형식을 넣을 수 있습니다([Jina v5 omni embedding models](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis#jina-embeddings-v5-omni)). 이 글은 텍스트 문서만 다뤄 쓰지 않았습니다.
- `dimensions`를 준 endpoint를 따로 만들면 더 짧은 vector를 받습니다. Jina v5는 앞쪽 차원에 정보가 몰리도록 학습된 모델이라 잘라 써도 성능이 덜 떨어집니다.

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

저장 쪽은 Elasticsearch가 자동으로 정합니다. 9.1부터 새로 만든 `semantic_text` dense 필드는 64차원 이상이면 `bbq_hnsw`로 quantization하고, 9.4부터는 float 대신 `bfloat16`으로 원본 vector를 저장합니다. lab의 mapping을 `include_defaults`로 보면 `index_options.dense_vector.element_type`이 `bfloat16`이었습니다.

### 실측: 모델과 차원

절 단위 + 제목 구성에서 모델만 바꿨습니다. vector 크기는 force merge 뒤 `_disk_usage`로 쟀습니다.

| 모델 | vector 하나당 저장(bytes) | 정답 절 1등 | 서술형 질의 1등 | 검색 took 19번째 |
| --- | --- | --- | --- | --- |
| v5 text small 1024 | 약 2,190 | 0.861 | 0.917 | 60ms |
| v5 text small 256 | 약 784 | 0.833 | 0.833 | 60ms |
| v5 text nano 768 | 약 1,646 | 0.944 | 1.000 | 58ms |
| v3 1024 | 약 2,190 | 0.889 | 0.750 | 137ms |

- 1024차원 vector 하나에 약 2,190 bytes가 들었습니다. `bfloat16` 원본(1024 × 2 bytes)과 BBQ로 줄인 값이 함께 저장된 크기입니다. 256차원으로 줄이면 약 1/3이 됩니다.
- 이 작은 세트에서는 nano가 small보다 좋았습니다. 질의 36개 중 3개 차이라 nano가 더 좋은 모델이라고 볼 근거는 못 됩니다. 제가 읽은 것은 "nano도 이 정도 문서에서는 충분히 쓸 만하다"는 정도입니다.
- 키워드 검색은 1ms, 이 구성은 60ms였습니다. 두 경로는 검색 방식도 다릅니다. 질의 임베딩과 서울에서 도쿄 EIS까지의 네트워크 시간을 따로 재지 않아 59ms 중 각 단계의 몫은 알 수 없습니다.

모델은 이렇게 고릅니다.

1. v5 text small로 시작한다면 제목까지 붙인 입력이 32K 토큰 안에 드는지 확인하세요.
2. 문서가 많아 vector 저장과 메모리가 문제가 되면 nano나 `dimensions`를 줄인 endpoint를 같은 질의 세트로 비교합니다. 줄어든 정확도를 rerank로 얼마나 되찾는지도 같이 봅니다([rerank](#rerank)).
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

lexical(형태소 분석 + BM25)과 semantic(vector)은 잘하는 질의가 다릅니다.

| 질의 | 잘 찾는 쪽 | 이유 |
| --- | --- | --- |
| 오류 코드, 제품명, 설정 키, 짧은 키워드 | lexical | 정확한 문자열이 맞아야 합니다. vector는 비슷한 코드끼리 가깝게 둡니다 |
| 상황을 풀어 쓴 질의, 문서와 다른 단어 | semantic | 같은 뜻을 다른 말로 써도 가깝게 둡니다 |
| 고유명사 + 서술 | 둘 다 필요 | 고유명사로 문서를 좁히고 서술로 절을 고릅니다 |

합치는 방법은 두 가지입니다.

- [순위 기반 결합(RRF)](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/rrf-retriever)은 이 실험에서 각 목록에 절이 등장할 때마다 1을 (60 + 순위)로 나눠 더합니다. 양쪽에 나온 절은 두 번 점수를 받습니다. 각 목록에서 절반씩 뽑는 방식과 결과가 다를 수 있습니다.
- 이 실험의 가중 합은 각 목록의 점수를 `minmax`로 0과 1 사이로 정규화하고 가중치를 곱해 더합니다. 가중치를 고를 때는 질의 유형별로 결과를 비교합니다.

권한, 기간, 문서 유형 같은 조건은 결합 전에 두 검색 모두에 filter로 겁니다. 결합 뒤에 거르면 상위 N건이 모두 걸러져 결과가 비는 경우가 생깁니다.

### Elastic에서는

`rrf`와 `linear` retriever를 씁니다. 두 retriever 모두 하위 retriever의 상위 `rank_window_size`건(기본 10)을 받아 합칩니다. `linear`의 `minmax`, `l2_norm` normalizer와 상위 `normalizer` 지정은 [Linear retriever](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/linear-retriever) 문서에 버전별로 정리돼 있습니다.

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

- `semantic_text` dense 질의에 filter를 주면 9.3부터 kNN 탐색 전에 적용합니다(pre-filter). 결합 뒤에 걸러서 결과가 비는 문제를 피할 수 있습니다.
- 같은 조합을 ES|QL에서도 쓸 수 있습니다. `FORK`는 Stack GA 9.4, `FUSE`는 GA 9.5입니다. 여기서는 retriever 기준으로 씁니다.

### 실측: lexical, semantic, rrf, linear

| 방법 | 정답 절 1등 | 키워드 질의 | 서술형 질의 | 혼합 질의 |
| --- | --- | --- | --- | --- |
| lexical(Nori) | 0.833 | 1.000 | 0.583 | 0.917 |
| semantic | 0.861 | 0.917 | 0.917 | 0.750 |
| rrf(기본값) | 0.833 | 0.917 | 0.833 | 0.750 |
| linear 0.3 / 0.7 | 0.944 | 1.000 | 0.917 | 0.917 |
| linear 0.5 / 0.5 | 0.917 | 1.000 | 0.833 | 0.917 |
| linear 0.7 / 0.3 | 0.861 | 1.000 | 0.667 | 0.917 |

가중치는 lexical / semantic 순서입니다. 두 방법이 갈린 질의를 보면 이유가 보입니다.

- "SL-5010 오류": lexical은 macOS 문서의 정답 절을 1등에 올렸습니다. semantic은 SL-로 시작하는 코드가 모인 Windows 문서 절을 1등에 두었습니다. rrf도 semantic 쪽 순서를 따랐습니다.
- "집에서 회사망 붙었는데 위키가 안 열려요": lexical은 "위키"가 제목에 있는 위키 작성 규칙 문서를 1등에 올렸습니다. semantic은 VPN 문서의 DNS 절을 찾았습니다.
- "월말에 운영 반영이 막혀 있는 이유": lexical 상위 3건에 정답(배포 동결)이 없었습니다. 문서에는 "운영 배포", "동결"이라고 썼기 때문입니다.

36개 중 정답 절이 1위인 질의는 RRF 30개, semantic 31개, linear 0.3 / 0.7은 34개였습니다. 이 가중치를 고른 세트에서의 결과입니다. 새 질의에서도 같은 조합이 앞설지는 별도로 확인하세요.

제가 쓰는 순서는 이렇습니다.

1. RRF 기본값으로 기준선을 잡고 각 검색의 후보 수와 순위 상수를 기록합니다.
2. 질의 세트가 생기면 linear로 바꾸고 가중치 몇 가지를 비교합니다. 사용자 질의 로그에서 키워드형과 서술형의 비율을 먼저 봅니다.
3. 같은 질의로 가중치를 바꿔 가며 새로 찾은 절과 놓친 절을 각각 기록합니다.

## rerank

### 정해야 하는 것

재정렬 모델은 질의와 후보의 관련도를 다시 평가합니다. 모델에 따라 후보를 하나씩 평가하거나 여러 후보를 함께 읽습니다. 정답 절이 오히려 밀린 질의도 따로 세세요.

- 후보 수를 늘릴 때 추가로 찾는 정답 절과 지연, 비용
- 어떤 텍스트를 넘길지: chunk 본문만, 아니면 제목을 붙여서
- 지연 예산: 검색 응답 시간 목표 안에 들어오는지

### Elastic에서는

[`text_similarity_reranker`](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/text-similarity-reranker-retriever)가 하위 검색 결과 중 상위 몇 건을 다시 평가할지는 `rank_window_size`로 정합니다. 기본값은 10입니다. [EIS 지원 모델](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-supported-models)에서 아래 세 재정렬 모델은 GA이며 표에 적힌 Stack 버전은 9.3입니다.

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

아래 오류는 9.5.5에서 하위 RRF 창이 10일 때 재정렬 창만 30으로 지정한 결과입니다.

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

- RRF만 썼을 때 36개 중 30개, v3로 재정렬했을 때 35개에서 정답 절이 1위였습니다. 보관한 집계에는 질의별 순위가 없어 어떤 질의가 개선됐는지, 재정렬 전 모든 정답이 3위 안에 있었는지 확인할 수 없습니다.
- RRF와 v3의 창을 **둘 다** 10에서 30으로 늘리자 정답 1위 비율과 MRR은 같았고, `took`의 19번째 값은 74ms, 왕복의 19번째 값은 80ms 늘었습니다. 다음 시험은 최종 반환 수 `size`를 10으로 고정하고 RRF 창과 재정렬 창을 10/10 → 30/10 → 30/30 순으로 바꿔 보세요. 가운데 조합은 이번에 측정하지 않았습니다.
- v3를 쓴 RRF와 linear의 두 품질 지표도 같았습니다. 비교한 가중치 한 쌍에 한정된 결과입니다.
- RRF만 쓴 경우와 v3를 추가한 경우의 차이는 `took` 90ms, 왕복 97ms입니다. 두 구성에서 각각 구한 19번째 값의 차이이며, 개별 요청의 추가 처리 시간을 측정한 값은 아닙니다. [변경 판단](#key-takeaway)

## 진행 순서

제가 쓰는 순서입니다. 한 번에 하나만 바꾸고, 같은 질의 세트로 비교합니다.

```mermaid
flowchart TD
  A["질의 세트 만들기<br/>30에서 50개, 질의 유형 표시, 정답 절"] --> B["lexical 기준선<br/>Nori + BM25"]
  B --> C["chunking 정하기<br/>구조 기반, 절이 대부분 들어가는 크기"]
  C --> D["semantic 추가<br/>v5 text small 기본값"]
  D --> E["결합<br/>rrf로 시작"]
  E --> F["rerank 추가<br/>기본 창 10"]
  F --> G{"목표에 닿았나"}
  G -->|"아니오"| H["틀린 질의를 유형별로 보고<br/>chunking, 가중치, 모델 중 하나만 바꿈"]
  H --> D
  G -->|"예"| I["운영 질의 로그로 세트를 계속 늘림"]
```

1. 질의마다 필요한 절과 질의 유형(키워드, 서술, 혼합)을 먼저 정합니다. 이 실험은 합성 질의 36개로 범위를 한정했습니다.
2. lexical 기준선을 잽니다. 나중에 "semantic을 붙여서 좋아졌다"를 말하려면 기준선이 있어야 합니다.
3. 색인 쪽 결정(chunking, 모델)을 먼저 끝냅니다. 바꿀 때마다 다시 색인해야 하기 때문입니다. 질의 쪽(결합, rerank)은 그다음에 요청만 바꿔 가며 비교합니다.
4. 틀린 질의를 하나씩 읽습니다. 숫자만 보면 무엇을 바꿔야 할지 모릅니다. "코드가 비슷한 다른 문서가 1등", "제목 단어에 끌려간 lexical"처럼 이유가 보여야 다음에 바꿀 것이 정해집니다.

비교는 스크립트로 했습니다. Elasticsearch의 [`_rank_eval`](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/search-rank-eval) API로도 할 수 있지만, 이 실험처럼 retriever 구성을 바꿔 가며 지연까지 같이 보려면 질의를 직접 보내는 스크립트가 다루기 쉬웠습니다.

<span id="결합하면-항상-정답을-더-많이-찾을까"></span>

## 검색 결과 결합 전후의 적중률

로컬 9.6.0에서 문서 18개를 65개 절로 나누고 같은 36개 질문을 두 번 새로 색인한 데이터에 던졌습니다. Hit@3은 상위 세 절 중 정답이 하나라도 있는 질문의 비율입니다. 두 번 모두 표준 분석기 BM25는 30/36, BGE-M3 정확 코사인 검색은 36/36, 각 목록에서 최대 10개씩을 RRF(상수 60)로 합치면 **35/36**이었습니다.

EmbeddingGemma-2 270M은 벡터 검색 32/36에서 결합 후 34/36으로 올랐습니다. 어떤 질문에서 달라졌을까요? 두 회차의 저장 순위를 [질문 목록](https://github.com/Munsik/engineering-notes/blob/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665/labs/search/retrieval-layer/corpus.json) 순서대로 다시 대조했습니다. 두 번 모두 17~20번은 정답이 상위 세 자리에 새로 들었고 13번과 34번은 밀려났습니다. 34번은 USB 없이 파일을 옮기는 방법을 묻습니다. 정답 절 `laptop-replace#3`은 벡터 검색 1위에서 결합 후 9위가 됐습니다.

20번은 고객 서비스가 완전히 멈추면 누구에게 언제 보고할지 묻습니다. 결합 후 장애 등급을 정하는 `incident-sev#1`은 1위, 보고 대상과 시간을 알려 주는 `incident-sev#2`는 10위였습니다. Hit@3으로는 성공이지만 상위 세 절만 전달하면 보고 기준이 빠집니다. 정답으로 표시한 절을 **모두** 상위 세 자리에서 찾은 질문은 결합 후 31/36입니다. 여러 절이 필요한 질문은 빠진 절의 ID를 남기고 [전달할 문맥](../07-context-assembly/)을 정하세요. 이 비교는 합성 질문과 클라이언트 결합에 한정됩니다. ANN이나 EIS에서 같은 순위가 나온다고 볼 수 없습니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [rank1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/rank1.json) · [rank2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/rank2.json) · [models.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/models.json)

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**결합한 후보에 정답 절이 없다면 재정렬 창을 그대로 두세요.**

검색 담당자는 질의별로 필요한 절의 ID와 키워드 검색, 벡터 검색, 결합, 재정렬 단계의 순위를 기록하세요. 두 검색 모두 놓쳤다면 필터와 문서 분할부터 확인하세요. 한쪽에서 찾았는데 결합하면서 빠졌다면 결합 창과 가중치를 먼저 살펴보세요.

결합한 후보 30개 중 정답 절이 15위라면 재정렬 창 10에는 들어오지 않습니다. 결합 조건을 고정하고 재정렬 창만 30으로 늘려 보세요. 필요한 절이 최종 결과에 들어오고 지연과 비용이 예산 안에 들 때만 변경을 유지하세요.

</aside>

| 결정 | 시작점 | 바꾸는 신호 |
| --- | --- | --- |
| chunk 경계 | 문서 구조(제목) | 구조가 없는 문서: `sentence` |
| chunk 크기 | 절 하나가 대부분 들어가는 크기 | 1등 chunk에 다른 주제가 섞임: 줄임. 답에 필요한 문맥이 잘림: 늘리거나 제목 붙이기 |
| 한국어 크기 | word 수 기본값을 그대로 쓰지 않음 | 실제 chunk 길이 분포를 보고 정함 |
| 모델 | `jina-embeddings-v5-text-small`, `inference_id` 명시 | 저장과 메모리 부담: nano나 `dimensions` 축소를 같은 세트로 비교 |
| 결합 | `rrf` | 질의 세트가 생김: `linear`로 가중치 비교 |
| rerank | Jina reranker, 기본 창 10 | 결합 순위가 창 밖이면 재정렬 창 확대 시험. 요청 수나 토큰 한도에 가까워지면 대상 질의를 선별 |
| filter | 결합 전, 두 검색 모두에 | |
