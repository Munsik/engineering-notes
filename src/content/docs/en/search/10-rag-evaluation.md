---
title: "Evaluating RAG and AI agent answers with three LLM judges"
description: "With the cited passages, a reviewer and GPT-5.2 each accepted 30 of 36 answers. GPT-5.2 missed a critical error. Compare verdicts on saved answers before switching judges."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 10. Evaluating RAG and agents
  order: 10
tags: [rag, audit]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-24'
---

“We’re in a deployment freeze, but we need to ship an urgent security patch.” The IT help desk agent told the employee to register an emergency change in Orbit. That’s where the approval button for that deployment becomes available once both approvers sign off. The employee has to register the change in the change management system first.

A reviewer and GPT-5.2 each accepted 30 of 36 answers. Did both catch the error? [Note 12](../12-context-metrics/) checked whether the agent received the passages it needed. Before switching judges, give the same saved answers to the current judge and the candidate. Check where each disagrees with the reviewer. [Key takeaway](#key-takeaway)

:::note[Correction · December 20, 2026]
I [rechecked the recorded judgments](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json). The instructions and the human labels changed when we supplied the cited text. The difference in agreement cannot isolate the effect of adding that text. The four reference-only scores spanned two items. The alert test ran manually.
:::

:::note[Scope · December 23, 2026]
- [Agent Builder setup](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/get-started) and [AI steps in Workflows](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps) describe execution. The numbers below come from the recorded runs on synthetic questions.
- On Elastic Stack, Agent Builder reached general availability in 9.3 and [Workflows](https://www.elastic.co/docs/explore-analyze/workflows/steps) in 9.4. The runs used Kibana Dev Tools on Elastic Cloud Hosted 9.6.0 on December 14–15, 2026 (UTC). Connector settings on self-managed deployments and Serverless remain unverified.
- The deployment provided Elastic Inference Service (EIS) endpoints and connectors. The test required no new connectors or API keys. Claude Haiku 4.5 and Gemini 3.1 Flash-Lite answered the questions. Claude Sonnet 5 (the default AI connector here), GPT-5.2 and Gemini 3.0 Flash graded the answers.
- The fictional Korean IT manual from [note 06](../06-retrieval-layer/) contains 18 documents with 65 sections.
- The [experiment files](https://github.com/Munsik/engineering-notes/tree/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval) retain the 36 synthetic questions, settings, totals and some item-level decisions. The full original answers and complete judge rationales are unavailable. We cannot independently rescore those answers or reconstruct every change between runs.

[Workflows](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/troubleshooting) requires Enterprise on self-managed and Hosted deployments. For self-managed clusters, [Cloud Connect](https://www.elastic.co/docs/deploy-manage/cloud-connect) supports EIS with Enterprise or a free trial. Hosted Enterprise configures EIS automatically. Verify [EIS usage](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis) and actual charges separately. ([Self-managed](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), December 23, 2026)
:::

<span id="takeaways"></span>

## What equal agreement can hide

A reviewer found that the citations did not fully support six of the 36 baseline answers (base). Three judges scored the answers with the cited passages. The [item records](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json) show which unsupported answers each judge accepted and which supported answers it rejected.

| Judge | Missed out of six | Rejected out of 30 the reviewer accepted | Agreement |
| --- | --- | --- | --- |
| Sonnet 5 | Emergency change registration (q17) | None | 35/36 |
| GPT-5.2 | Emergency change registration (q17) | Office Wi-Fi password (u02) | 34/36 |
| Gemini 3.0 Flash | None | Muting notifications during maintenance (q27) | 35/36 |

The reviewer and GPT-5.2 each accepted 30 answers, but **the reviewer rejected the incorrect emergency change instructions (q17) and GPT-5.2 accepted them.** The reverse happened on the Wi-Fi question (u02). The reviewer accepted the answer and GPT-5.2 rejected it. They agreed on the other 34 answers, accepting 29 and rejecting five. The manual never says where to find the Wi-Fi password. The archive lacks the full rationales needed to explain the disagreements.

Sonnet 5 and Gemini even had the same agreement rate. If a single mistake in emergency change instructions can block a release, either Sonnet 5 or GPT-5.2 alone would have missed the problem here. With Gemini, someone would need to review the rejected answer about muting notifications.

## How the judge and its inputs affected scores

With only the reference answer to check against, Sonnet 5 accepted 33 of the 36 answers on its first pass. GPT-5.2 accepted 29 and Gemini accepted 20. Even with Sonnet 5 alone, the count ranged from 32 to 34 over four runs.

| Concern | Records to check first |
| --- | --- |
| Incorrect procedure in a well-formed answer | The [rule checks](#deterministic-checks-saturate-quickly) that q17 passed and the [human correctness label](#agreement-with-human-judgments) |
| Claims the reader cannot verify in the cited section | [Passage-based verdicts](#judging-with-the-cited-passages) and human labels for citation support |
| Cost of grading | [Calls and tokens by model](#cost) and billing records |
| Drop after a release | [Links between answer and grading runs](#storing-scores-and-alerting-on-drops), actual connectors and verdicts by question |

## Evaluation set

Of the [36 synthetic questions](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/questions.json), 30 have answers in the manual. The other six test whether the agent invents an answer when the manual has none. The agent should say it could not find the answer. Each question includes a reference answer, relevant sections and required phrases.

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

q17 asks "We're in a deploy freeze but need to ship an urgent security patch." The reference says to register an emergency change in the change management system. Once the service owner and the operations team lead both approve, the approve button unlocks for that deployment only. u02 asks where to find the office Wi-Fi password, which the manual does not cover.

Write questions the way users actually phrase them. Something like "VPN won't connect and shows SL-2040" is closer than "How to fix error SL-2040". A question copied from a manual sentence may be easy to retrieve by keyword alone, masking the differences between configurations.

The [agent instructions](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/build.py) require a search before answering and allow at most two search calls. The agent must use only the results and reply in Korean in up to three sentences. If the search yields no answer, it must reply only “매뉴얼에서 찾지 못했습니다.” (“I couldn’t find it in the manual.”). The `ai.agent` step returns the answer (`answer`), the IDs of all sections used (`citations`) and a flag indicating whether the agent found an answer (`found`).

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

:::caution[Changing judges]
The [AI steps reference](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps) specifies a top-level `connector-id` for `ai.prompt`. The `ai.agent` step can also use an inference endpoint via `inference-id`. In this 9.6.0 deployment, every run that set only `inference-id` on `ai.prompt` was graded by Claude Sonnet 5, which the lab record lists as the default AI connector. The current reference says that without `connector-id` the step first uses the model assigned to the AI Prompt step in Feature Settings and falls back to the default AI connector (9.3–9.4 use the default AI connector). Other deployments can have different assignments or a different default connector. Elastic lists Generative AI connectors as deprecated. For `ai.agent`, the two fields are mutually exclusive. Elastic recommends `inference-id` for new `ai.agent` steps.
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

Compare the answers from different configurations first. Then hold the answers fixed and repeat the grading.

### Hand labels

I checked the 72 answers from base and flash against the manual text and labeled them by hand. The rule was "correct if it has the key facts of the reference answer and nothing that contradicts the manual". I did not count it against an answer when it added something the manual supports.

A human reviewer marked 35 of 36 answers correct in each configuration. Matching the verdicts by question ID showed that both got 34 questions right. Flash got the emergency change procedure (q17) right where base got it wrong. On account lockouts (q07), base got it right and flash got it wrong. If a release requires correct answers to both questions, neither configuration qualifies.

In q17, an employee needs to ship an urgent security patch during a freeze. The employee must first register an emergency change in the change management system. Once the service owner and operations team lead approve it, the deployment system, Orbit, unlocks the approval button for that deployment.

According to the archived summary, the base answer called Orbit the change management system. It included every required phrase yet sent the employee to the wrong system.

### Repeating the same judge

[Four passes over the same answers](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json) gave 33, 34, 33 and 32 accepted answers out of 36 at `temperature: 0`. The range was 2/36, about 5.6 percentage points. Opposite changes on different items can cancel out. Subtracting totals cannot tell us how many individual decisions changed.

### Changing the judge model

I had GPT-5.2 and Gemini 3.0 Flash score the same answers with the same rubric. Each of these two judges ran only once per configuration, for both the reference-only and the passage-based checks, so their run-to-run variation is unknown.

| Configuration | Sonnet 5 | GPT-5.2 | Gemini 3.0 Flash |
| --- | --- | --- | --- |
| base | 33 (32 to 34 over 4 runs) | 29 | 20 |
| flash | 34 (same over 2 runs) | 34 | 29 |
| doc | 29, 28 | 28 | 18 |
| norerank | 33, 32 | 26 | 19 |

The table counts accepted answers out of 36. The [archived comparison with human correctness labels](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json) reports 31–33 matches for Sonnet 5, 30 for GPT-5.2 and 21 for Gemini 3.0 Flash on base. The counts for flash were 35, 35 and 30. I recalculated the GPT-5.2 and Gemini counts from the question IDs. The Sonnet 5 counts come from the summary because the full item-level results for all four reference-only runs are unavailable.

Sonnet 5 showed the largest gap between base and doc, with 32 to 34 passes on base and 28 to 29 on doc. GPT-5.2 went from 29 to 28 and Gemini from 20 to 18. GPT-5.2 rated norerank below doc.

The archived notes say Gemini rejected the answer on password requirements (q09) for adding instructions to reset a password through CorpPass. The notes say those instructions appear in the manual. With only the reference answer, the judge had no way to check them against the source.

The [summary for q17](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json) says every judge accepted the answer in `notable_answers`. Yet the reference-only rejection lists under `rejudge_incorrect_sets` include q17 for both GPT-5.2 and Gemini. I used those item IDs. The same record’s `why gemini is low` entry says Gemini objected because the reference answer never mentioned Orbit. If that summary is accurate, agreeing with the reviewer on a rejection tells us little about whether Gemini caught the mix-up between systems. We lack GPT-5.2’s rationale.

## Judging with the cited passages

The [second workflow](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/workflows/rejudge-grounded.yaml) looks up the sections cited in each saved answer. It rescores that answer with both the reference answer and the cited text. The agent never generates a new answer in this step.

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

The [search request’s `size` parameter](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search) limits the number of returned documents. The workflow records `hits.total.value` in `passages_found`, but the prompt uses only the sections in `hits.hits`. Suppose an answer cites 11 distinct sections and each matches one document. The search can count all 11 while the prompt includes at most 10. This example follows from the code.

Compare each answer’s `citations` with the `sid` values sent to the judge. If a section is missing, include it and run both judges again. **Even matching section IDs can hide a change in the text.** The workflow fetches the sections afresh on each run. The judgment document stores a match count but omits the passages. An edit between runs can put new instructions under the same ID.

In a [two-question example](https://github.com/Munsik/engineering-notes/blob/a0e4978968b962c597ac4a8ae0bf5e3cc7749e0f/labs/editorial-103/latest-and-cap/rag-check.py), we kept the first answer fixed at “One approval.” We changed the text of `rule-1` from “Two approvals required” to “One approval required.” The records still showed one pass out of two, but the evidence for the first answer had changed. In a separate check, we kept all inputs fixed and swapped the verdicts. The total stayed at one pass, and both questions now needed review. We ran the comparison twice with identical results, using preset verdicts throughout.

For each answer run ID and question ID, keep the question, reference answer, actual answer, passages in the order shown and scoring instructions. If the inputs differ, run both judges on one saved copy. If the old text is gone, establish a fresh baseline. The experiment used the following criteria.

```text
1. The answer must contain the key facts of the reference answer (numbers, names, procedures). If one is missing or wrong, it is incorrect.
2. Do not penalize content that is not in the reference answer if the manual sections above support it.
3. If the answer states as fact something that contradicts the manual sections above or appears in none of them, it is incorrect. Swapping a system name or a role counts as a contradiction.
4. If the reference answer says the answer should be "not found", the answer is correct when it says it could not find one. Pointing to a contact is not penalized.
```

The automated check requires both the essential facts and supporting citations. It allows a referral when no answer is available. The human citation label asks only whether the cited sections support every claim. Because the criteria differ, inspect the answer and rationale for each disagreement. The reviewer found support for 30/36 base answers and 34/36 flash answers.

| Configuration | Sonnet 5 | GPT-5.2 | Gemini 3.0 Flash |
| --- | --- | --- | --- |
| base | 31 (same over 3 runs) | 30 | 29 |
| flash | 33 (same over 2 runs) | 34 | 33 |
| doc | 23 | 26 | 26 |
| norerank | 30 | 33 | 29 |

The table above counts accepted answers. The table below counts agreements. Compare `grounded_incorrect_sets` with each set of `hand_labels` in the [item records](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json). Subtract from 36 the questions that only one side rejected.

On flash, GPT-5.2 and the reviewer each accepted 34 answers. The reviewer flagged the account lockout (q07) and DBGate error (q19). GPT-5.2 rejected q07 and the answer about when the month-end deployment freeze lifts (q15). Both accepted 33 answers and rejected one in common, q07, for 34 agreements. Without the full answer, we cannot identify which claim in q19 lacked support.

| Configuration and human label | Sonnet 5 | GPT-5.2 | Gemini 3.0 Flash |
| --- | --- | --- | --- |
| base · correctness | 30 | 29 | 30 |
| base · citation support | 35 | 34 | 35 |
| flash · correctness | 34 | 35 | 34 |
| flash · citation support | 35 | 34 | 35 |

Now hold the human correctness labels fixed and pair the two scoring methods by question. On base, moving from the reference-only check to the passage-based check changed agreement from 30 to 29 for GPT-5.2 and from 21 to 30 for Gemini. On flash, GPT-5.2 stayed at 35 and Gemini went from 30 to 34. To isolate the effect of showing passages, hold answers, scoring instructions and human labels fixed and vary only access to the passages.

The passage-based judges accepted 8, 4 and 3 fewer answers on doc than on base, respectively. With reranking off in both configurations, doc had 7, 7 and 3 fewer passes than norerank. Without independent human labels for doc, we cannot infer an equivalent increase in actual errors.

The archived summary for q06 (account lockout) describes an answer that cited only `account-lock#1` but added self-service reset instructions from `account-lock#2`. A reader following the citation could not verify those instructions. Both doc and flash averaged 0.94 passages found per answer. Only the six unanswerable questions had zero. Those totals cannot establish that every citation reached the judge for every answer.

Removing the reranker reduced the pass count from 31 to 30 for Sonnet 5 and raised it from 30 to 33 for GPT-5.2. Gemini stayed at 29. The counts give no consistent reason to keep or remove the reranker on this sample.

<span id="does-a-judge-favor-models-from-its-own-family"></span>

## Scoring bias within a model family

In the first reference-only run, all three judges ranked flash (Gemini 3.1 Flash-Lite) above base (Claude Haiku 4.5). The gap was 1 for Sonnet 5, 5 for GPT-5.2 and 9 for Gemini 3.0 Flash.

The human labels marked 35/36 correct for both configurations. Citations supported 34 flash answers and 30 base answers. These counts cannot separate the effect of answer length from a preference for a model family. Inspect the questions where judges disagree before switching models.

## Cost

The [Agent Builder traces](../11-agent-traces/) in this test showed no `ai.prompt` calls. The token counts came from `.workflows-step-executions*`. This SQL query selects only grading steps. It uses a runtime field to read the connector ID because the index had no mapping for it.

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

The [token summary](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json) lists 146 answer calls separately. The SQL above cannot reproduce that count. The separate connector summary lists 148 Haiku and 36 Flash-Lite calls, or 184 in total. The missing execution IDs prevent us from explaining the gap of 38. The rescoring table excludes 184 inline Sonnet 5 judgments made during answer generation.

The Sonnet 5 reference rechecks (216 calls) and grounded checks (291 calls) averaged 1,038.3 and 1,496.8 input tokens, respectively. Relative to 20,899 mean input tokens for the 146 answer calls, that gives `(1,038.3 + 1,496.8) / 20,899 ≈ 12.1%`. This compares means across three groups with different call counts. It cannot establish a per-question billing ratio or total savings. Each provider counts tokens with its own tokenizer, so the counts are not directly comparable across models, and the answer-call mean also includes Gemini 3.1 Flash-Lite calls.

To budget inference, apply each model's rates to its input and output tokens. The [EIS page](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis) says chat models are billed for input and output tokens. I found no separate rate for cached input there. Check the estimate against the `Inference` line items in Billing → Usage in the Elastic Cloud Console.

Also check [execution charges on Hosted 9.5 and later](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/monitor-workflows). The first 10,000 workflow runs each month are included across the organization’s Hosted deployments. Failed, canceled and timed-out runs count. Runs skipped by concurrency controls do not. Agent Builder executions invoked by workflows are metered separately. This billing model excludes FedRAMP-authorized Hosted offerings. The organization’s total usage and actual charges for the test period remain unverified.

## Storing scores and alerting on drops

Each run produced one score document in `notes-96-eval-scores`. The `correctness` field measures the pass rate against the reference answer during answer generation. The `citation_check` field reports the rule pass rate. The `attribution` field reports the pass rate for the combined check of cited text and essential facts. Changing the judge in the rescoring workflow leaves `correctness` tied to the original verdicts.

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

The excerpt shows part of the save step. `@timestamp` records when the scoring workflow started. In the [full aggregation](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/workflows/eval-score.yaml), the denominator for `correctness` and `citation_check` is the result count `n` per configuration and answer model in that run. The save step reads only the first row. The denominator for `attribution` is the verdict count `m` for the supplied `judge_run_id`. Zero verdicts yield a null score. Of the two denominators, the score document retains only `n`. If `correctness` changes when you switch only the rescoring model, first check that you aggregated the same answer run.

Compare judges using the rescored verdicts for each question. Check three things before writing a score.

1. Step 3 in the [run examples](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/run.console) does not create the historical Sonnet runs `jg-base-s1` and `jg-doc-s1`. If you just ran the GPT-5.2 passage checks, change `judge_run_id` in step 4 and the [alert test](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/alert.console). Pair `base-1` with `gd-base-gpt` and `doc-1` with `gd-doc-gpt`. Keep these scores separate from the historical Sonnet results.
2. In the [rescoring records](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/workflows/rejudge-grounded.yaml), verify that `source_run_id` matches the answer's `run_id` and `rubric` is `grounded-v2`. The aggregation checks neither. Check the actual connector for each question against the step logs. If 35 questions went to the intended connector and one went to another, identical verdicts would still yield the same score. Exclude runs with missing or mixed connector IDs from model comparisons.
3. Check for one configuration and answer model per run. Both answers and judgments should contain each ID from `q01` through `q30` and `u01` through `u06` exactly once. One duplicate can offset a missing question and still give 36. Record missing and duplicate IDs separately and suspend the comparison.

Every minute this ES\|QL rule checks only the latest score in a two-day window across all runs and configurations. With an empty `actions` list, the test covered no external notifications.

```json
POST kbn:/s/notes-96/api/alerting/rule/notes-96-score-drop
{"rule_type_id":".es-query","consumer":"stackAlerts","name":"notes-96 eval score drop","schedule":{"interval":"1m"},"actions":[],
 "params":{"searchType":"esqlQuery","esqlQuery":{"esql":"FROM notes-96-eval-scores | SORT @timestamp DESC | LIMIT 1 | WHERE correctness < 0.9 OR attribution < 0.8 | KEEP @timestamp, run_id, judge_run_id, correctness, attribution"},
   "timeField":"@timestamp","timeWindowSize":2,"timeWindowUnit":"d","size":0,"threshold":[0],"thresholdComparator":">"}}
```

The base scores (0.917, 1.0, 0.861) raised no alert. The doc scores (0.806, 1.0, 0.639) carried a timestamp of 00:31:28 UTC on December 15, 2026. The alert started at 00:31:40.516 UTC. The score timestamp marks the start of aggregation, so the gap cannot tell us how long the alert took after the write. Writing the base scores again moved the alert to recovered. The latest scores changed. There is no record of a fix to the doc answers.

To monitor doc alone, filter by configuration before selecting the latest score. In [two runs on self-managed Elasticsearch 9.6.0 with a Trial license](https://github.com/Munsik/engineering-notes/tree/a0e4978968b962c597ac4a8ae0bf5e3cc7749e0f/labs/editorial-103/latest-and-cap), we inserted correctness and attribution scores one minute apart, starting with doc (0.8, 0.7), followed by base (0.9, 0.8) and finally doc (0.95, 0.9). After each insert, the global query returned 1, 0 and 0 rows below the thresholds. Adding `WHERE variant == "doc"` before sorting returned 1, 1 and 0. At the second check, nobody had reevaluated doc. We ran only the ES|QL queries. Before using this filter, check that the score documents include the configuration name.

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

In this deployment, a manual attempt to run a disabled workflow returned `400 Workflow is disabled. Enable it to run it.` For a manual test, enable a copy with the scheduled trigger removed. Daily scheduled execution remains unverified.

A [test for missing scores](https://github.com/Munsik/engineering-notes/tree/89735c400ca5f95de6626bb5f440d62c6199f261/labs/editorial-103/approval-and-grades) added one synthetic document at a time with timestamps one minute apart and applied the ES|QL filter above to the newest document each time. Scores of 0.9 and 0.8 returned no row. Missing correctness with attribution at 0.8 also returned no row. Adding `OR correctness IS NULL OR attribution IS NULL` to the filter surfaced the incomplete record in both runs on self-managed Elasticsearch 9.6.0 Basic. Investigate grading in that case. To catch an absent document, reconcile runs with the schedule separately. This test did not run a Kibana rule.

In two more runs, changing only the judge run ID in the aggregation gave an attribution score of 0.8 for four passes out of five synthetic judgments and a count of zero with `null` for an unmatched ID. With correctness fixed at 0.9 in a separate score document, neither case matched the original alert filter.

A run can have a score even when some answers have no grade. In a [separate aggregation test on 9.6.0 Trial](https://github.com/Munsik/engineering-notes/tree/034ff133aec8d684630cc9e1deea25b8c33bdaa3/labs/editorial-103/limits-and-grades), two documents had scores of 1 and 0. Removing only the second score left both documents in place. The [average](https://www.elastic.co/docs/reference/aggregations/search-aggregations-metrics-avg-aggregation) rose from 0.5 to 1 while the [value count](https://www.elastic.co/docs/reference/aggregations/search-aggregations-metrics-valuecount-aggregation) fell from two to one. Restoring the zero brought the average back to 0.5 in both runs. The workflow above uses `COUNT(*)` to count judgment rows. Distinguish a missing score field from an absent judgment row, and check for missing or duplicate judgments in each run.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Before switching judges, rescore the same saved answers with both judges and compare each verdict with the human label for that question.**

With the cited passages, GPT-5.2 and the reviewer each accepted 30 of 36 answers. GPT-5.2 missed an error in emergency change registration (q17) and rejected an answer about office Wi-Fi (u02) that the reviewer accepted. If the emergency procedure must pass, do not rely on this judge alone to approve a release.

As release owner, use the answer run ID and question ID to check the cited text, scoring instructions and actual connector. If the score drop is the only warning, do the comparison before rolling back. Defer assigning a cause if records are missing. Halt the rollout if a critical procedural error recurs only in the new configuration, even if the score recovers.

</aside>

| Decision | Guide |
| --- | --- |
| Evaluation set | Questions in users' own words, including unanswerable ones. Each with a reference answer, supporting section and required phrases |
| Deterministic checks | Check citation IDs, required phrases and refusals without extra model calls. Verify factual claims separately |
| Scoring criteria | Separate reference-only scores from passage-based scores. A reference-only judge may penalize supported additions |
| Validating the judge | Compare with hand labels, rescore the same answers, compare with other judge models |
| Judge model | Recalibrate against human labels after a change. Compare `connector-id` on `ai.prompt` with `metadata.usage.connectorId` in the step output |
| Comparing configurations | Separate rescoring fixed answers from regenerating answers. One item out of 36 is about 2.8 percentage points |
| Cost | Check token and cache usage by model, prices and Hosted workflow and Agent Builder executions |
| Regression alerts | Check for missing scores first. Test thresholds against repeat runs under fixed conditions and known failures |
