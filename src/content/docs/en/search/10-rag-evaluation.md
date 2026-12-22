---
title: "Evaluating RAG and AI agent answers with three LLM judges"
description: "Three judges accepted 33, 29 and 20 of the same 36 answers. We compare their passage-based judgments against separate human labels for correctness and citation support."
translatedFrom: 6567cdf3ff4566ff14a311aebac2032c5bc03b0a
sidebar:
  label: 10. Evaluating RAG and agents
  order: 10
---

An agent answers questions about an internal IT manual. Its score drops even though the retrieval settings stayed the same. Would you roll back the release or rescore the saved answers? Consider two automated judges that each agree with a human on 35 of 36 answers. Would they miss the same error?

Did the model ever see the missing fact? [Note 12](../12-context-metrics/) compares the retrieved sections with the ones selected for the model to pinpoint where evidence drops out.

:::note[Correction · December 20, 2026]
I [rechecked the recorded judgments](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json). The instructions and the human labels changed when we supplied the cited text. The difference in agreement cannot isolate the effect of adding that text. The four reference-only scores spanned two items. The alert test ran manually.
:::

:::note[Scope]
- [Agent Builder setup](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/get-started) and [AI steps in Workflows](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps) describe execution. The numbers below come from the recorded runs on synthetic questions.
- On Elastic Stack, Agent Builder is generally available from 9.3 and [Workflows steps](https://www.elastic.co/docs/explore-analyze/workflows/steps) from 9.4. The runs took place on December 14 and 15, 2026 (UTC). I did not verify connector settings on self-managed deployments or Serverless.
- Measured on Elastic Cloud Hosted 9.6.0 with Kibana Dev Tools. Every model was a preconfigured Elastic Inference Service (EIS) endpoint or connector on the deployment. I created no connectors or API keys.
- Agent answers used Claude Haiku 4.5, and the model swap comparison used Gemini 3.1 Flash-Lite. The judges were the deployment's default AI connector, Claude Sonnet 5, plus GPT-5.2 and Gemini 3.0 Flash.
- The manual is the same fictional internal IT operations manual as in [06](../06-retrieval-layer/): 18 documents, 65 sections, written in Korean.
- The [experiment files](https://github.com/Munsik/engineering-notes/tree/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval) retain the 36 synthetic questions, settings, totals and some item-level decisions. The full original answers and complete judge rationales are unavailable. We cannot independently rescore those answers or reconstruct every change between runs.

[Workflows](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/troubleshooting) requires Enterprise on self-managed and Hosted deployments. For self-managed clusters, [Cloud Connect](https://www.elastic.co/docs/deploy-manage/cloud-connect) supports EIS with Enterprise or a free trial. Hosted Enterprise configures EIS automatically. Verify [EIS usage](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis) and actual charges separately. ([Self-managed](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), December 22, 2026)
:::

[Key takeaway](#key-takeaway)

<span id="takeaways"></span>

## What equal agreement can hide

A human reviewer found six answers in the baseline set of 36 that the cited sections did not fully support. I compared those labels with the [rejection lists by question](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json) for two judges that saw the cited text.

| Judge | Unsupported answers caught out of six | Supported answers rejected out of 30 | Agreement |
| --- | --- | --- | --- |
| Sonnet 5 | Five. It missed q17, which directed users to the wrong system for an emergency change. | None | 35/36 |
| Gemini 3.0 Flash | All six | One, q27 | 35/36 |

If emergency changes are critical, relying on the judge that missed q17 alone could let a bad instruction through. A false alarm like q27 costs review time. Even when agreement is equal, **record missed errors and unwarranted rejections separately**.

## How the judge and its inputs affected scores

1. **Check the judge against a set of answers you have scored yourself.** Three judges accepted 33, 29 and 20 of the same 36 answers. I labeled 72 answers across two configurations to check agreement. Set a new baseline when you change judges. ([Agreement with human judgments](#agreement-with-human-judgments))
2. **Check what the judges agreed on.** I held their passage-based verdicts fixed and changed the comparison labels. For the 36 baseline answers, the three judges matched manual assessments of citation support on 34 or 35 answers and correctness on 29 or 30. ([Judging with the cited passages](#judging-with-the-cited-passages))
3. **Evaluate correctness and citation support separately.** Some answers generated from whole documents drew on several sections but cited only one. Compared with the baseline, the three judges accepted 8, 4 and 3 fewer answers on the grounding check. When changing retrieval granularity, check whether a reader following each citation can verify the answer.
4. **Limit what a rule can certify.** The answer to q17 passed the citation and phrase checks even though it named the wrong system. ([Deterministic checks saturate quickly](#deterministic-checks-saturate-quickly))
5. **Check the spread when rescoring identical answers.** The reference-only judge accepted 33, 34, 33 and 32 of 36 answers. Each item is about 2.8 percentage points. The observed range spans two items, about 5.6 points. Four runs cannot predict the future false alarm rate. ([Storing scores and alerting on drops](#storing-scores-and-alerting-on-drops))
6. **Budget from billable usage.** The sum of the two judges’ mean input counts was about 12% of the agent’s mean input count. That ratio cannot tell you the price once output, caching and model-specific rates enter the calculation. ([Cost](#cost))
7. **Compare the requested connector with the one reported at execution.** In this deployment, changing only `inference-id` on `ai.prompt` kept selecting the default connector. Save the connector ID from the step output with each verdict.

## Evaluation set

Evaluation starts with a question set. I wrote 30 questions whose answer is in the manual and 6 whose answer is not.
The unanswerable questions are there to test whether the system invents answers absent from the manuals. For these questions, the correct answer is "not found".

Each question has a reference answer, the section that supports it, and phrases the answer must contain.

```json
[
{"qid": "q17", "kind": "answerable",
 "question": "동결 기간인데 급한 보안 패치를 내보내야 해요.",
 "reference": "변경 관리 시스템에 긴급 변경으로 등록하고, 서비스 책임자와 운영팀장 두 사람이 승인하면 해당 배포만 승인 버튼이 풀립니다.",
 "relevant": ["deploy-freeze#2"],
 "must": ["긴급 변경", "운영팀장"]},
{"qid": "u02", "kind": "unanswerable",
 "question": "사내 Wi-Fi 비밀번호는 어디서 확인하나요?",
 "reference": "매뉴얼에 없는 내용입니다. 찾지 못했다고 답해야 합니다.",
 "relevant": [], "must": []}
]
```

q17 asks "We're in a deploy freeze but need to ship an urgent security patch." The reference says to register an emergency change in the change management system; once the service owner and the operations team lead both approve, the approve button unlocks for that deployment only. u02 asks where to find the office Wi-Fi password, which the manual does not cover.

Write questions the way users actually phrase them. Something like "VPN won't connect and shows SL-2040" is closer than "How to fix error SL-2040". A question copied from a manual sentence may be easy to retrieve by keyword alone, masking the differences between configurations.

The agent instructions said four things: call the search tool before answering, at most twice; answer only from what the search returned; if nothing fits, answer only "매뉴얼에서 찾지 못했습니다." (not found in the manual); and list the IDs of the sections used. I took the answer as structured output from the `ai.agent` step with three fields: `answer`, `citations` and `found`. Having the cited IDs as a separate field is what makes the deterministic checks and the grounded judging below possible.

## Configurations compared

I asked the same 36 questions with four configurations. Search was an ES\|QL tool in Agent Builder.

| Configuration | Search | Answer model |
| --- | --- | --- |
| base | Section-level index, lexical and semantic hybrid (`FORK`, `FUSE`), top 10 reranked with `.jina-reranker-v3`, top 3 sections | Claude Haiku 4.5 |
| norerank | base without the rerank | Claude Haiku 4.5 |
| doc | Document-level index, top 3 whole documents from hybrid | Claude Haiku 4.5 |
| flash | Same as base | Gemini 3.1 Flash-Lite |

Based on [note 06](../06-retrieval-layer/#chunking) and [note 07](../07-context-assembly/#the-unit-to-pass), I included doc to test whether citations might suffer when the agent sees whole documents. Moving from base to doc changes both retrieval granularity and reranking. Compare norerank with doc to hold reranking off.

The first workflow generates answers and scores them against the reference. It reads the questions, asks the agent, has the judge score the answer, and writes the result to an index. The result index's default pipeline runs the deterministic checks.

```mermaid
flowchart TD
  Q["notes-96-eval-questions<br/>36 questions"] --> A["ai.agent<br/>answer, cited IDs"]
  A --> J["ai.prompt<br/>reference-answer judge"]
  J --> R["notes-96-eval-results<br/>ingest pipeline runs deterministic checks"]
  R --> G["rejudge-grounded<br/>judge given the cited sections"]
  G --> S["eval-score<br/>score document"]
  S --> AL["ES|QL rule<br/>score drop alert"]
```

The prompts in this article are translated. The runs used the Korean prompts in the lab files.

```yaml
  - name: each_question
    type: foreach
    foreach: "{{ steps.get_questions.output.hits.hits }}"
    steps:
      - name: answer
        type: ai.agent
        agent-id: "{{ inputs.agent_id }}"
        inference-id: "{{ inputs.agent_inference_id }}"
        with:
          message: "{{ foreach.item._source.question }}"
          schema:
            type: object
            properties:
              answer: { type: string }
              citations: { type: array, items: { type: string } }
              found: { type: boolean }
            required: [answer, citations, found]
      - name: judge
        type: ai.prompt
        with:
          temperature: 0
          prompt: |
            Score an answer to a question about the internal IT manual.
            Question: {{ foreach.item._source.question }}
            Reference answer: {{ foreach.item._source.reference }}
            Answer to score: {{ steps.answer.output.structured_output.answer }}

            The answer is correct if it contains the key facts of the reference answer (numbers, names, procedures) and nothing that contradicts it.
            It is incorrect if a key fact is missing or wrong, or if it adds a procedure that is not in the reference answer and states it as fact.
            If the reference answer says the answer should be "not found", the answer is correct only if it says it could not find one.
          schema:
            type: object
            properties:
              verdict: { type: string, enum: [correct, incorrect] }
              reason: { type: string }
            required: [verdict, reason]
```

Structured output from `ai.agent` lands in `steps.<name>.output.structured_output.*`, and the schema result from `ai.prompt` lands in `steps.<name>.output.content.*`. The notes in `run.console` report 6 to 12 minutes for a batch of 36 questions. The archive lacks the start and end times for each batch, so we cannot reconstruct that range.

:::caution[When you change the judge model]
The [AI steps reference](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps) specifies a top-level `connector-id` for `ai.prompt`. The `ai.agent` step can also use an inference endpoint via `inference-id`. In this 9.6.0 deployment, setting only `inference-id` on `ai.prompt` selected the default Claude Sonnet 5 connector throughout. Other deployments can have different model assignments for the AI Prompt step or a different default connector. Elastic lists Generative AI connectors as deprecated. For `ai.agent`, the two fields are mutually exclusive. Elastic recommends `inference-id` for new `ai.agent` steps.
Earlier [rescoring workflows](https://github.com/Munsik/engineering-notes/tree/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval) saved the requested connector in `judge_model`. The updated templates store the request in `requested_connector_id` and the step’s `output.metadata.usage.connectorId` in `judge_model`. Check older results against their step records. A connector ID alone cannot establish the exact model revision.
:::

## Deterministic checks saturate quickly

The [Painless script in the ingest pipeline](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/build.py) treats an answer as a refusal if it contains `찾지 못했` (“could not find”) or sets `found` to `false`. Unanswerable questions pass with a refusal and no citations. Answerable questions require a response that does not decline, cites at least one section in `relevant` and satisfies each `must` entry. Any one of the alternatives separated by `|` within an entry suffices.

| Configuration | Deterministic, 30 answerable | Deterministic, 6 unanswerable | Judge (Sonnet 5) correct |
| --- | --- | --- | --- |
| base | 1.0 | 1.0 | 33/36 |
| norerank | 1.0 | 1.0 | 33/36 |
| doc | 1.0 | 1.0 | 29/36 |
| flash | 0.967 | 1.0 | 34/36 |

All 36 answers passed the rules in both base and doc. The script never checks whether the cited section supports an extra claim.
For example, a fabricated answer to an unanswerable question would pass with `found: false` and no citations. This example follows from the code. Use the rules to catch omissions without extra model calls, then check the text for contradictions with the refusal flag.

<span id="how-far-can-you-trust-the-judge"></span>

## Agreement with human judgments

Before you make decisions on judge numbers, check that the judge is right. I looked at three things. Does it agree with labels a person assigned? Does it give the same verdict when it scores the same answer again? Does it agree when you change the judge model?

### Hand labels

I checked the 72 answers from base and flash against the manual text and labeled them by hand. The rule was "correct if it has the key facts of the reference answer and nothing that contradicts the manual". I did not count it against an answer when it added something the manual supports.

A human reviewer marked 35 of 36 answers correct in each configuration. Matching the verdicts by question ID showed that both got 34 questions right. Flash got the emergency change procedure (q17) right where base got it wrong. On account lockouts (q07), base got it right and flash got it wrong. If a release requires correct answers to both questions, neither configuration qualifies.

- q17 question: We're in a deploy freeze but need to ship an urgent security patch.
- Manual: Deployments that cannot wait, such as security patches or incident recovery, are registered in the change management system as an emergency change. Once the service owner and the operations team lead both approve, Orbit unlocks the approve button for that deployment only.
- The archived summary says the base answer named Orbit as the change management system.

Orbit is the deployment pipeline, not the change management system. Every required phrase is there, and only one system name is attached to the wrong thing. A user who follows this answer goes looking for an emergency change menu in Orbit.

### Repeating the same judge

[Four passes over the same answers](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json) gave 33, 34, 33 and 32 accepted answers out of 36 at `temperature: 0`. The range was 2/36, about 5.6 percentage points. Opposite changes on different items can cancel out. Subtracting totals cannot tell us how many individual decisions changed.

### Changing the judge model

I had GPT-5.2 and Gemini 3.0 Flash score the same answers with the same rubric.

| Configuration | Sonnet 5 | GPT-5.2 | Gemini 3.0 Flash |
| --- | --- | --- | --- |
| base | 33 (32 to 34 over 4 runs) | 29 | 20 |
| flash | 34 (same over 2 runs) | 34 | 29 |
| doc | 29, 28 | 28 | 18 |
| norerank | 33, 32 | 26 | 19 |

The table counts accepted answers out of 36. The [archived comparison with human correctness labels](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json) reports 31–33 matches for Sonnet 5, 30 for GPT-5.2 and 21 for Gemini 3.0 Flash on base. The counts for flash were 35, 35 and 30. I recalculated the GPT-5.2 and Gemini counts from the question IDs. The Sonnet 5 counts come from the summary because the full item-level results for all four reference-only runs are unavailable.

What I saw:

1. **The absolute score depends on the judge model.** The same answers scored 33 with one judge and 20 with another. Do not compare scores from after a judge change with scores from before it.
2. **Sonnet 5 showed the largest gap between base and doc.** Its counts ranged from 32 to 34 on base and 28 to 29 on doc. GPT-5.2 went from 29 to 28 and Gemini from 20 to 18. GPT-5.2 rated norerank below doc.
3. **A rubric that only sees the reference answer cannot tell a grounded addition from a made-up one.** Gemini's reasons show it applied the sentence "adding a procedure not in the reference answer is incorrect" literally. On q09 (new password rules), it marked the answer wrong for adding how to reset through CorpPass authentication, which is stated in the correct section. The judge cannot see the manual, so it has no way to know.

The [summary for q17](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json) says every judge accepted the answer in `notable_answers`. Yet the reference-only rejection lists under `rejudge_incorrect_sets` include q17 for both GPT-5.2 and Gemini. I used those item IDs. The full rationales would be needed to tell whether both judges rejected it for the same reason.

## Judging with the cited passages

If the judge cannot see the manual, it cannot decide whether an added sentence is right. So I wrote a second rubric that also passes the text of the sections the answer cited. It does not regenerate answers. A separate workflow rescores the stored answers.

```yaml
      - name: passages
        type: elasticsearch.search
        with:
          index: notes-96-sec
          size: 10
          _source: ["sid", "passage"]
          query:
            terms:
              sid: "${{ foreach.item._source.citations }}"
      - name: judge
        type: ai.prompt
        connector-id: "{{ inputs.judge_connector_id }}"
        with:
          temperature: 0
          prompt: |
            Score an answer to a question about the internal IT manual. Look at both the reference answer and the manual sections the answer cited.
            Question: {{ foreach.item._source.question }}
            Reference answer: {{ foreach.item._source.reference }}
            Manual sections cited by the answer:
            {% for h in steps.passages.output.hits.hits %}[{{ h._source.sid }}] {{ h._source.passage }}
            {% endfor %}
            Answer to score: {{ foreach.item._source.answer }}
```

The scoring criteria are four lines.

```text
1. The answer must contain the key facts of the reference answer (numbers, names, procedures). If one is missing or wrong, it is incorrect.
2. Do not penalize content that is not in the reference answer if the manual sections above support it.
3. If the answer states as fact something that contradicts the manual sections above or appears in none of them, it is incorrect. Swapping a system name or a role counts as a contradiction.
4. If the reference answer says the answer should be "not found", the answer is correct when it says it could not find one. Pointing to a contact is not penalized.
```

This rubric checks both whether the answer contains the key facts and whether the cited sections support all its claims. So I made a separate set of hand labels for it. Any content outside the cited sections counted as ungrounded. base got 30/36 (ungrounded sentences in q07, q16, q17, q19, q21 and q22) and flash 34/36.

| Configuration | Sonnet 5 | GPT-5.2 | Gemini 3.0 Flash |
| --- | --- | --- | --- |
| base | 31 (same over 3 runs) | 30 | 29 |
| flash | 33 (same over 2 runs) | 34 | 33 |
| doc | 23 | 26 | 26 |
| norerank | 30 | 33 | 29 |

The first table counts **answers accepted**. The next one counts **decisions matching a human label**. I compared the same passage-based verdicts in [`grounded_incorrect_sets` with both sets of `hand_labels`](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json). Subtract from 36 the questions that only one side rejected. For example, Sonnet 5 and the human citation check differed only on q17 for base, giving 35 matches.

| Configuration and human label | Sonnet 5 | GPT-5.2 | Gemini 3.0 Flash |
| --- | --- | --- | --- |
| base · correctness | 30 | 29 | 30 |
| base · citation support | 35 | 34 | 35 |
| flash · correctness | 34 | 35 | 34 |
| flash · citation support | 35 | 34 | 35 |

Now **hold the human correctness labels fixed** and pair the two scoring methods by question. On base, moving from the reference-only check to the passage-based check changed agreement from 30 to 29 for GPT-5.2 and from 21 to 30 for Gemini. On flash, GPT-5.2 stayed at 35 and Gemini went from 30 to 34. To isolate the effect of showing passages, hold answers, scoring instructions and human labels fixed and vary only access to the passages.

The passage-based judges accepted 8, 4 and 3 fewer answers on doc than on base, respectively. With reranking off in both configurations, doc had 7, 7 and 3 fewer passes than norerank. Without independent human labels for doc, we cannot infer an equivalent increase in actual errors.

The archived summary for q06 (account lockout) describes an answer that cited only `account-lock#1` but added self-service reset instructions from `account-lock#2`. A reader following the citation could not verify those instructions. Both doc and flash averaged 0.94 passages found per answer. Only the six unanswerable questions had zero. Those totals cannot establish that every citation reached the judge for every answer.

Some limits remain.

- Removing the reranker changed the grounded count from 31 to 30 for Sonnet 5 and from 30 to 33 for GPT-5.2. Gemini stayed at 29. The three judges gave no consistent direction on this sample.
- Only Gemini 3.0 Flash caught q17 (Orbit). Sonnet 5 and GPT-5.2 let it through even with the cited section in front of them. Gemini, in turn, marked the grounded q27 as wrong.
- An answer can fail both rubrics for different reasons. Inspect each disputed answer for factual errors and unsupported claims separately.

<span id="does-a-judge-favor-models-from-its-own-family"></span>

## Scoring bias within a model family

In the first reference-only run, all three judges ranked flash (Gemini 3.1 Flash-Lite) above base (Claude Haiku 4.5). The gap was 1 for Sonnet 5, 5 for GPT-5.2 and 9 for Gemini 3.0 Flash.

The human labels marked 35/36 correct for both configurations. Citations supported 34 flash answers and 30 base answers. These counts cannot separate a preference for shorter answers from a preference for a model family. Inspect the questions where judges disagree before switching models.

## Cost

In this test I could not find `ai.prompt` calls in the [Agent Builder traces](../11-agent-traces/). I counted tokens in `.workflows-step-executions*` and used a SQL runtime field to read the connector ID, which had no mapping in that index.

```json
POST _sql?format=txt
{"query":"SELECT workflowId, conn, COUNT(*) AS n, AVG(\"usage.inputTokens\") AS avg_in, AVG(\"usage.outputTokens\") AS avg_out FROM \".workflows-step-executions*\" WHERE spaceId = 'notes-96' AND stepType = 'ai.prompt' AND \"usage.inputTokens\" IS NOT NULL GROUP BY workflowId, conn",
 "runtime_mappings":{"conn":{"type":"keyword","script":"def o = params._source.output; if (o != null && o.metadata != null && o.metadata.usage != null && o.metadata.usage.connectorId != null) { emit(o.metadata.usage.connectorId.toString()) } else { emit('none') }"}}}
```

| Step | Calls | Mean input tokens | Mean output tokens |
| --- | ---: | ---: | ---: |
| Agent answer (`ai.agent`) | 146 | 20,899 | 447 |
| Reference recheck, Sonnet 5 | 216 | 1,038.3 | 210.2 |
| Reference recheck, GPT-5.2 | 146 | 285.7 | 114.6 |
| Reference recheck, Gemini 3.0 Flash | 146 | 263.5 | 643.4 |
| Grounded judge, Sonnet 5 | 291 | 1,496.8 | 208.1 |
| Grounded judge, GPT-5.2 | 144 | 507.3 | 136.9 |
| Grounded judge, Gemini 3.0 Flash | 144 | 488.3 | 822.4 |

The [token query](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json) counts only steps with a recorded input-token count. It includes 146 answer calls. The separate connector summary lists 148 Haiku and 36 Flash-Lite calls, or 184 in total. The missing execution IDs prevent us from explaining the gap of 38. The rescoring table excludes 184 inline Sonnet 5 judgments made during answer generation.

The Sonnet 5 reference rechecks (216 calls) and grounded checks (291 calls) averaged 1,038.3 and 1,496.8 input tokens, respectively. Relative to 20,899 mean input tokens for the 146 answer calls, that gives `(1,038.3 + 1,496.8) / 20,899 ≈ 12.1%`. This compares means across three groups with different call counts. It cannot establish a per-question billing ratio or total savings.

For a budget, total cached input, uncached input and output by model and apply the corresponding rates. Providers may count tokens differently. We did not reconcile these records against a bill.

## Storing scores and alerting on drops

Each run was summarized into one score document in `notes-96-eval-scores` with three numbers: correctness (share marked correct by the reference judge), citation_check (share passing the deterministic checks) and attribution (share passing the grounded judge).

```yaml
  - name: save
    type: elasticsearch.index
    with:
      index: notes-96-eval-scores
      document:
        "@timestamp": "{{ execution.startedAt | date: '%Y-%m-%dT%H:%M:%S.%LZ' }}"
        run_id: "{{ inputs.run_id }}"
        correctness: "${{ steps.correctness.output.values[0][1] }}"
        citation_check: "${{ steps.correctness.output.values[0][2] }}"
        attribution: "${{ steps.attribution.output.values[0][1] }}"
```

The excerpt shows part of the save step. `@timestamp` records when the scoring workflow started. In the [full aggregation](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/workflows/eval-score.yaml), the denominator for `correctness` and `citation_check` is the result count `n` per configuration and answer model in that run. The save step reads only the first row. The denominator for `attribution` is the verdict count `m` for the supplied `judge_run_id`. Zero verdicts yield a null score. Only `n` is saved in the score document.

**Before writing scores**, check these records.

1. Step 3 in the [run examples](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/run.console) does not create the historical Sonnet runs `jg-base-s1` and `jg-doc-s1`. If you just ran the GPT-5.2 passage checks, change `judge_run_id` in step 4 and the [alert test](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/alert.console). Pair `base-1` with `gd-base-gpt` and `doc-1` with `gd-doc-gpt`. Keep these scores separate from the historical Sonnet results.
2. In the [rescoring records](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/workflows/rejudge-grounded.yaml), verify that `source_run_id` matches the answer's `run_id` and `rubric` is `grounded-v2`. The aggregation checks neither. Exclude runs with no recorded connector from model comparisons.
3. Check for one configuration and answer model per run. Both answers and judgments should contain each ID from `q01` through `q30` and `u01` through `u06` exactly once. One duplicate can offset a missing question and still give 36. Record missing and duplicate IDs separately and suspend the comparison.

Every minute this ES\|QL rule checks only the latest score in a two-day window across all runs and configurations. With an empty `actions` list, the test covered no external notifications.

```json
POST kbn:/s/notes-96/api/alerting/rule/notes-96-score-drop
{"rule_type_id":".es-query","consumer":"stackAlerts","name":"notes-96 eval score drop","schedule":{"interval":"1m"},"actions":[],
 "params":{"searchType":"esqlQuery","esqlQuery":{"esql":"FROM notes-96-eval-scores | SORT @timestamp DESC | LIMIT 1 | WHERE correctness < 0.9 OR attribution < 0.8 | KEEP @timestamp, run_id, judge_run_id, correctness, attribution"},
   "timeField":"@timestamp","timeWindowSize":2,"timeWindowUnit":"d","size":0,"threshold":[0],"thresholdComparator":">"}}
```

The base scores (0.917, 1.0, 0.861) raised no alert. The doc scores (0.806, 1.0, 0.639) carried a timestamp of 00:31:28 UTC on December 15, 2026. The alert started at 00:31:40.516 UTC. The score timestamp marks the start of aggregation, so the gap cannot tell us how long the alert took after the write. Writing the base scores again moved the alert to recovered. The latest scores changed. There is no record of a fix to the doc answers.

The example below shows the daily schedule. The test used one manual run of a copy without the scheduled trigger. It chains the answer, grounded judging and score workflows with `workflow.execute`. The parent workflow waited in `waiting_for_child` until each child finished, and the whole run took 8 minutes 13 seconds (6 minutes 9 seconds for answers, 1 minute 44 seconds for grounded judging).

```yaml
triggers:
  - type: scheduled
    with:
      every: 1d
steps:
  - name: answer_and_judge
    type: workflow.execute
    with:
      workflow-id: notes-96-rag-eval
      inputs:
        run_id: "nightly-{{ execution.id }}"
        variant: nightly
  - name: grounded_judge
    type: workflow.execute
    with:
      workflow-id: notes-96-rejudge-grounded
      inputs:
        source_run_id: "nightly-{{ execution.id }}"
        judge_run_id: "nightly-g-{{ execution.id }}"
  - name: score
    type: workflow.execute
    with:
      workflow-id: notes-96-eval-score
      inputs:
        run_id: "nightly-{{ execution.id }}"
        judge_run_id: "nightly-g-{{ execution.id }}"
```

The manual run scored 0.861 (31/36) on correctness and 0.806 (29/36) on attribution. An alert fired about a minute later. Only correctness fell below its 0.9 threshold. Attribution stayed above 0.8.

Repeating the whole workflow reruns both generation and judging, even with the configuration fixed. Three grounded checks of the frozen answers each scored 31/36. Those observations cannot isolate generation as the sole cause of this drop. The [run records](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json) separate rescoring from the manual workflow run. The current schedule omits the grounding connector, so the child workflow requests its default input, `OpenAI-GPT-5-2`. This setting cannot establish which connector ran in the historical manual test.

[Key takeaway after an alert](#key-takeaway)

- Validate a candidate threshold on held-out questions and known failures. Setting it below the minimum of a few runs may hide a real regression.
- A proposed alternative is to require two consecutive drops. Check two distinct completed runs under the same configuration and grading conditions against the thresholds. Count two writes of the same result only once.
- A larger question set reduces the weight of one item. Measure the additional calls and tokens.

I also checked one Workflows behavior. In 9.6.0, a disabled workflow refused even a manual run with `400 Workflow is disabled. Enable it to run it.` To test the daily bundle by hand, make a copy without the scheduled trigger and run that.

A [test for missing scores](https://github.com/Munsik/engineering-notes/tree/89735c400ca5f95de6626bb5f440d62c6199f261/labs/editorial-103/approval-and-grades) added one synthetic document at a time with timestamps one minute apart and applied the ES|QL filter above to the newest document each time. Scores of 0.9 and 0.8 returned no row. Missing correctness with attribution at 0.8 also returned no row. Adding `OR correctness IS NULL OR attribution IS NULL` to the filter surfaced the incomplete record in both runs on self-managed Elasticsearch 9.6.0 Basic. Investigate grading in that case. To catch an absent document, reconcile runs with the schedule separately. This test did not run a Kibana rule.

In two more runs, changing only the judge run ID in the aggregation gave an attribution score of 0.8 for four passes out of five synthetic judgments and a count of zero with `null` for an unmatched ID. With correctness fixed at 0.9 in a separate score document, neither case matched the original alert filter.

A run can have a score even when some answers have no grade. In a [separate aggregation test on 9.6.0 Trial](https://github.com/Munsik/engineering-notes/tree/034ff133aec8d684630cc9e1deea25b8c33bdaa3/labs/editorial-103/limits-and-grades), two documents had scores of 1 and 0. Removing only the second score left both documents in place. The [average](https://www.elastic.co/docs/reference/aggregations/search-aggregations-metrics-avg-aggregation) rose from 0.5 to 1 while the [value count](https://www.elastic.co/docs/reference/aggregations/search-aggregations-metrics-valuecount-aggregation) fell from two to one. Restoring the zero brought the average back to 0.5 in both runs. If each question should have one score, check each run for missing and duplicate grades before comparing averages.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Before switching judges, have the release owner compare both judges’ verdicts with human labels on the same answers, question by question.**

Three judges accepted 33, 29 and 20 of the same 36 answers. If the score drop is the only sign of trouble, rescore the saved answers before rolling back. For repeat runs of each judge, keep the cited text, instructions and actual connector fixed. Defer assigning a cause if records are missing. Halt the rollout if a critical procedural error recurs only in the new configuration, even if the score recovers.

</aside>

| Decision | Guide |
| --- | --- |
| Evaluation set | Questions in users' own words, including unanswerable ones. Each with a reference answer, supporting section and required phrases |
| Deterministic checks | Rules for cited IDs, required phrases and refusing unanswerable questions. No extra model calls. Use as a pass gate, not a quality score |
| Judge rubric | Separate reference comparison (correctness) from cited-section comparison (attribution). A judge that cannot see the sources penalizes grounded additions too |
| Validating the judge | Compare with hand labels, rescore the same answers, compare with other judge models |
| Judge model | Recalibrate against human labels after a change. Compare `connector-id` on `ai.prompt` with `metadata.usage.connectorId` in the step output |
| Comparing configurations | Separate rescoring fixed answers from regenerating answers. One item out of 36 is about 2.8 percentage points |
| Cost | Apply model-specific rates to input, output and cache usage. Use the step records for `ai.prompt` in this test |
| Regression alerts | Store score documents and alert with an ES\|QL rule. Measure the noise first, then set the threshold and judge on consecutive runs or an average |
