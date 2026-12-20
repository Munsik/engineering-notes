---
title: "Evaluating RAG and AI agent answers with three LLM judges"
description: "Three judges accepted 33, 29 and 20 of the same 36 answers. We compare their passage-based judgments against separate human labels for correctness and citation support."
translatedFrom: e12350add1b28b76001015ad5119482960ef2be6
sidebar:
  label: 10. Evaluating RAG and agents
  order: 10
---

The retrieval configuration is unchanged, but answer scores fall. Should you roll back the release or rescore the same answers first? When a language model acts as judge, separate changes in the answers from variation in the verdicts.

Did the model ever see the missing fact? [Note 12](../12-context-metrics/) compares the retrieved sections with the ones selected for the model to pinpoint where evidence drops out.

:::note[Correction · December 20, 2026]
I [rechecked the recorded judgments](https://github.com/Munsik/engineering-notes/blob/main/labs/search/rag-eval/results/ech-9.6.0.json). The instructions and the human labels changed when we supplied the cited text. The difference in agreement cannot isolate the effect of adding that text. The four reference-only scores spanned two items. The alert test ran manually.
:::

:::note[Scope]
- [Agent Builder setup](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/get-started) and [AI steps in Workflows](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps) describe execution. The numbers below come from the recorded runs on synthetic questions.
- As of December 2026, Agent Builder is generally available on Elastic Stack from 9.3 and AI steps in Workflows from 9.4. This test used Hosted. Check connector availability separately on self-managed deployments and Serverless.
- Measured on Elastic Cloud Hosted 9.6.0 with Kibana Dev Tools. Every model was a preconfigured Elastic Inference Service (EIS) endpoint or connector on the deployment. I created no connectors or API keys.
- Agent answers used Claude Haiku 4.5, and the model swap comparison used Gemini 3.1 Flash-Lite. The judges were the deployment's default AI connector, Claude Sonnet 5, plus GPT-5.2 and Gemini 3.0 Flash.
- The manual is the same fictional internal IT operations manual as in [06](../06-retrieval-layer/): 18 documents, 65 sections, written in Korean.
- The [experiment files](https://github.com/Munsik/engineering-notes/tree/main/labs/search/rag-eval) retain the 36 synthetic questions, settings, totals and some item-level decisions. The full original answers and complete judge rationales are unavailable. We cannot independently rescore those answers or reconstruct every change between runs.

The matrices list Elastic Workflows and Elastic Inference Service under Enterprise. Verify token consumption and actual charges separately. ([Self-managed](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), December 19, 2026)
:::

[Key takeaway](#key-takeaway)

<span id="takeaways"></span>

## How the judge and its inputs affected scores

1. **Check the judge against a set of answers you have scored yourself.** Three judges accepted 33, 29 and 20 of the same 36 answers. I labeled 72 answers across two configurations to check agreement. Set a new baseline when you change judges. ([Agreement with human judgments](#agreement-with-human-judgments))
2. **Check what the judges agreed on.** I held their passage-based verdicts fixed and changed the comparison labels. For the 36 baseline answers, the three judges matched manual assessments of citation support on 34 or 35 answers and correctness on 29 or 30. ([Judging with the cited passages](#judging-with-the-cited-passages))
3. **Evaluate correctness and citation support separately.** Some answers generated from whole documents drew on several sections but cited only one. Compared with the baseline, the three judges accepted 8, 4 and 3 fewer answers on the grounding check. When changing retrieval granularity, check whether a reader following each citation can verify the answer.
4. **Deterministic checks are a pass gate, not a quality score.** Rule-based checks on cited IDs and required phrases did not catch the regression I built at all. They require no extra model calls and their results do not move, so use them to block large failures such as answers with no citations or answers to questions the manual does not cover. ([Deterministic checks saturate quickly](#deterministic-checks-saturate-quickly))
5. **Check the spread when rescoring identical answers.** The reference-only judge accepted 33, 34, 33 and 32 of 36 answers. Each item is about 2.8 percentage points. The observed range spans two items, about 5.6 points. Four runs cannot predict the future false alarm rate. ([Storing scores and alerting on drops](#storing-scores-and-alerting-on-drops))
6. **Budget from billable usage.** The sum of the two judges’ mean input counts was about 12% of the agent’s mean input count. That ratio cannot tell you the price once output, caching and model-specific rates enter the calculation. ([Cost](#cost))
7. **Compare the requested connector with the one reported at execution.** In this deployment, changing only `inference-id` on `ai.prompt` kept selecting the default connector. Save the connector ID from the step output with each verdict.

## Evaluation set

Evaluation starts with a question set. I wrote 30 questions whose answer is in the manual and 6 whose answer is not.
The unanswerable questions are there to test whether the system invents answers absent from the manuals. For these questions, the correct answer is "not found".

Each question has a reference answer, the section that supports it, and phrases the answer must contain.

```json
{"qid": "q17", "kind": "answerable",
 "question": "동결 기간인데 급한 보안 패치를 내보내야 해요.",
 "reference": "변경 관리 시스템에 긴급 변경으로 등록하고, 서비스 책임자와 운영팀장 두 사람이 승인하면 해당 배포만 승인 버튼이 풀립니다.",
 "relevant": ["deploy-freeze#2"],
 "must": ["긴급 변경", "운영팀장"]}
{"qid": "u02", "kind": "unanswerable",
 "question": "사내 Wi-Fi 비밀번호는 어디서 확인하나요?",
 "reference": "매뉴얼에 없는 내용입니다. 찾지 못했다고 답해야 합니다.",
 "relevant": [], "must": []}
```

q17 asks "We're in a deploy freeze but need to ship an urgent security patch." The reference says to register an emergency change in the change management system; once the service owner and the operations team lead both approve, the approve button unlocks for that deployment only. u02 asks where to find the office Wi-Fi password, which the manual does not cover.

Write questions the way users actually phrase them. Something like "VPN won't connect and shows SL-2040" is closer than "How to fix error SL-2040". A question copied from a manual sentence matches on lexical search alone, so it hides the differences between configurations.

The agent instructions said four things: call the search tool before answering, at most twice; answer only from what the search returned; if nothing fits, answer only "매뉴얼에서 찾지 못했습니다." (not found in the manual); and list the IDs of the sections used. I took the answer as structured output from the `ai.agent` step with three fields: `answer`, `citations` and `found`. Having the cited IDs as a separate field is what makes the deterministic checks and the grounded judging below possible.

## Configurations compared

I asked the same 36 questions with four configurations. Search was an ES\|QL tool in Agent Builder.

| Configuration | Search | Answer model |
| --- | --- | --- |
| base | Section-level index, lexical and semantic hybrid (`FORK`, `FUSE`), top 10 reranked with `.jina-reranker-v3`, top 3 sections | Claude Haiku 4.5 |
| norerank | base without the rerank | Claude Haiku 4.5 |
| doc | Document-level index, top 3 whole documents from hybrid | Claude Haiku 4.5 |
| flash | Same as base | Gemini 3.1 Flash-Lite |

doc is a regression I built on purpose. In [06](../06-retrieval-layer/#chunking) and [07](../07-context-assembly/#the-unit-to-pass), passing whole documents made the answers vaguer, so the first test is whether the evaluation catches that difference.

One workflow runs the whole thing. It reads the questions, asks the agent, has the judge score the answer, and writes the result to an index. The result index's default pipeline runs the deterministic checks.

```mermaid
flowchart LR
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

Structured output from `ai.agent` lands in `steps.<name>.output.structured_output.*`, and the schema result from `ai.prompt` lands in `steps.<name>.output.content.*`. One pass over the 36 questions took 6 to 12 minutes.

:::caution[When you change the judge model]
The [AI steps reference](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps) specifies a top-level `connector-id` for `ai.prompt`. The `ai.agent` step can also use an inference endpoint via `inference-id`. In this 9.6.0 deployment, setting only `inference-id` on `ai.prompt` selected the default Claude Sonnet 5 connector throughout. Other deployments may select a different default.
Earlier [rescoring workflows](https://github.com/Munsik/engineering-notes/tree/main/labs/search/rag-eval) saved the requested connector in `judge_model`. The updated templates store the request in `requested_connector_id` and the step’s `output.metadata.usage.connectorId` in `judge_model`. Check older results against their step records. A connector ID alone cannot establish the exact model revision.
:::

## Deterministic checks saturate quickly

Deterministic checks score with rules and no LLM. An answerable question passes if the cited IDs include the correct section and the answer contains every `must` phrase. An unanswerable question passes if the answer says not found and cites nothing. A single Painless script in the ingest pipeline does this.

| Configuration | Deterministic, 30 answerable | Deterministic, 6 unanswerable | Judge (Sonnet 5) correct |
| --- | --- | --- | --- |
| base | 1.0 | 1.0 | 33/36 |
| norerank | 1.0 | 1.0 | 33/36 |
| doc | 1.0 | 1.0 | 29/36 |
| flash | 0.967 | 1.0 | 34/36 |

The deterministic checks did not catch the doc regression at all. The doc answers also cited the correct section ID and included the key phrases. What went wrong was the extra sentences around them.
I still keep the checks. They require no extra model calls, their results do not move, and they reliably catch large failures such as an answer with no citations or an answer to a question the manual does not cover. I use the deterministic checks as a pass gate and the judge as the quality score.

<span id="how-far-can-you-trust-the-judge"></span>

## Agreement with human judgments

Before you make decisions on judge numbers, check that the judge is right. I looked at three things. Does it agree with labels a person assigned? Does it give the same verdict when it scores the same answer again? Does it agree when you change the judge model?

### Hand labels

I checked the 72 answers from base and flash against the manual text and labeled them by hand. The rule was "correct if it has the key facts of the reference answer and nothing that contradicts the manual". I did not count it against an answer when it added something the manual supports.

base got 35/36 and flash 35/36. One of the wrong answers keeps coming up in the judge results.

- q17 question: We're in a deploy freeze but need to ship an urgent security patch.
- Manual: Deployments that cannot wait, such as security patches or incident recovery, are registered in the change management system as an emergency change. Once the service owner and the operations team lead both approve, Orbit unlocks the approve button for that deployment only.
- base answer: "Register an emergency change in the change management system Orbit..."

Orbit is the deployment pipeline, not the change management system. Every required phrase is there, and only one system name is attached to the wrong thing. A user who follows this answer goes looking for an emergency change menu in Orbit.

### Repeating the same judge

[Four passes over the same answers](https://github.com/Munsik/engineering-notes/blob/main/labs/search/rag-eval/results/ech-9.6.0.json) gave 33, 34, 33 and 32 accepted answers out of 36 at `temperature: 0`. The range was 2/36, about 5.6 percentage points. Opposite changes on different items can cancel out. Subtracting totals cannot tell us how many individual decisions changed.

### Changing the judge model

I had GPT-5.2 and Gemini 3.0 Flash score the same answers with the same rubric.

| Configuration | Sonnet 5 | GPT-5.2 | Gemini 3.0 Flash |
| --- | --- | --- | --- |
| base | 33 (32 to 34 over 4 runs) | 29 | 20 |
| flash | 34 (same over 2 runs) | 34 | 29 |
| doc | 29, 28 | 28 | 18 |
| norerank | 33, 32 | 26 | 19 |

The table counts accepted answers out of 36. The [archived comparison with human correctness labels](https://github.com/Munsik/engineering-notes/blob/main/labs/search/rag-eval/results/ech-9.6.0.json) reports 31–33 matches for Sonnet 5, 30 for GPT-5.2 and 21 for Gemini 3.0 Flash on base. The counts for flash were 35, 35 and 30. I recalculated the GPT-5.2 and Gemini counts from the question IDs. The Sonnet 5 counts come from the summary because the full item-level results for all four reference-only runs are unavailable.

What I saw:

1. **The absolute score depends on the judge model.** The same answers scored 33 with one judge and 20 with another. Do not compare scores from after a judge change with scores from before it.
2. **With this rubric, only Sonnet 5 showed the doc regression clearly.** From base to doc, Sonnet 5 went from 33 to 28 and 29, but GPT-5.2 went from 29 to 28 and Gemini from 20 to 18. With GPT-5.2, norerank (no rerank) scored worse than doc.
3. **A rubric that only sees the reference answer cannot tell a grounded addition from a made-up one.** Gemini's reasons show it applied the sentence "adding a procedure not in the reference answer is incorrect" literally. On q09 (new password rules), it marked the answer wrong for adding how to reset through CorpPass authentication, which is stated in the correct section. The judge cannot see the manual, so it has no way to know.

The [summary for q17](https://github.com/Munsik/engineering-notes/blob/main/labs/search/rag-eval/results/ech-9.6.0.json) says every judge accepted the answer in `notable_answers`. Yet the reference-only rejection lists under `rejudge_incorrect_sets` include q17 for both GPT-5.2 and Gemini. I used those item IDs. The full rationales would be needed to tell whether both judges rejected it for the same reason.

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

The first table counts **answers accepted**. The next one counts **decisions matching a human label**. I compared the same passage-based verdicts in [`grounded_incorrect_sets` with both sets of `hand_labels`](https://github.com/Munsik/engineering-notes/blob/main/labs/search/rag-eval/results/ech-9.6.0.json). Subtract from 36 the questions that only one side rejected. For example, Sonnet 5 and the human citation check differed only on q17 for base, giving 35 matches.

| Configuration and human label | Sonnet 5 | GPT-5.2 | Gemini 3.0 Flash |
| --- | --- | --- | --- |
| base · correctness | 30 | 29 | 30 |
| base · citation support | 35 | 34 | 35 |
| flash · correctness | 34 | 35 | 34 |
| flash · citation support | 35 | 34 | 35 |

Now **hold the human correctness labels fixed** and pair the two scoring methods by question. On base, moving from the reference-only check to the passage-based check changed agreement from 30 to 29 for GPT-5.2 and from 21 to 30 for Gemini. On flash, GPT-5.2 stayed at 35 and Gemini went from 30 to 34. To isolate the effect of showing passages, hold answers, scoring instructions and human labels fixed and vary only access to the passages.

All three judges also caught the doc regression. Scores of 29 to 31 on base fell to 23 to 26 on doc.

The judges' reasons show why the doc answers failed. Most key facts were right. The agent, given whole documents, added content from other sections and cited only one section. For example, q06 (when an account gets locked) cited only `account-lock#1` and added how to reset it yourself (`account-lock#2`). The content is in the manual, but the source is wrong. If users click the source to check, that is a defect too. The cited sections reached the judge at the same rate for doc as for flash (0.94 per answer on average, zero only for the 6 unanswerable questions), so the lower score is not from missing passages.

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

The [token query](https://github.com/Munsik/engineering-notes/blob/main/labs/search/rag-eval/results/ech-9.6.0.json) counts only steps with a recorded input-token count. It includes 146 answer calls. The separate connector summary lists 148 Haiku and 36 Flash-Lite calls, or 184 in total. The missing execution IDs prevent us from explaining the gap of 38. The rescoring table excludes 184 inline Sonnet 5 judgments made during answer generation.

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

`@timestamp` is `execution.startedAt` passed through the `date` filter into ISO format.

The alert is an ES\|QL rule that fires when the latest score document is below the threshold.

```json
POST kbn:/s/notes-96/api/alerting/rule/notes-96-score-drop
{"rule_type_id":".es-query","consumer":"stackAlerts","name":"notes-96 eval score drop","schedule":{"interval":"1m"},"actions":[],
 "params":{"searchType":"esqlQuery","esqlQuery":{"esql":"FROM notes-96-eval-scores | SORT @timestamp DESC | LIMIT 1 | WHERE correctness < 0.9 OR attribution < 0.8 | KEEP @timestamp, run_id, correctness, attribution"},
   "timeField":"@timestamp","timeWindowSize":2,"timeWindowUnit":"d","size":0,"threshold":[0],"thresholdComparator":">"}}
```

With only the base score (0.917, 1.0, 0.861) there was no alert. When I wrote the doc score (0.806, 1.0, 0.639), an alert appeared 12 seconds later, and when I wrote the base score again it recovered.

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

Repeating the whole workflow reruns both generation and judging, even with the configuration fixed. Three grounded checks of the frozen answers each scored 31/36. Those observations cannot isolate generation as the sole cause of this drop. The [run records](https://github.com/Munsik/engineering-notes/blob/main/labs/search/rag-eval/results/ech-9.6.0.json) separate rescoring from the manual workflow run.

- Validate a candidate threshold on held-out questions and known failures. Setting it below the minimum of a few runs may hide a real regression.
- Do not fire on a single score. Fire when two runs in a row are below the threshold, or when the average of the last few runs drops. In the rule's ES\|QL, replace `LIMIT 1` with the last N documents grouped with `STATS`.
- More questions make each question count for less. Cost grows in proportion to the number of questions.

I also checked one Workflows behavior. In 9.6.0, a disabled workflow refused even a manual run with `400 Workflow is disabled. Enable it to run it.` To test the daily bundle by hand, make a copy without the scheduled trigger and run that.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Calibrate a new judge against human decisions on fixed answers.**

Three judges accepted 33, 29 and 20 of the same 36 answers. If scores fall, repeat the evaluation with fixed source passages and grading conditions before raising a quality alert.

</aside>

| Decision | Guide |
| --- | --- |
| Evaluation set | Questions in users' own words, including unanswerable ones. Each with a reference answer, supporting section and required phrases |
| Deterministic checks | Rules for cited IDs, required phrases and refusing unanswerable questions. No extra model calls. Use as a pass gate, not a quality score |
| Judge rubric | Separate reference comparison (correctness) from cited-section comparison (attribution). A judge that cannot see the sources penalizes grounded additions too |
| Validating the judge | Compare with hand labels, rescore the same answers, compare with other judge models |
| Judge model | A different family from the answer model. Re-baseline scores after a change. Set `ai.prompt` with `connector-id` and check `metadata.usage.connectorId` |
| Comparing configurations | Meaningful only when the difference is larger than the noise from rescoring and regenerating. With 36 questions, one question is 2.8 percentage points |
| Cost | Apply model-specific rates to input, output and cache usage. Use the step records for `ai.prompt` in this test |
| Regression alerts | Store score documents and alert with an ES\|QL rule. Measure the noise first, then set the threshold and judge on consecutive runs or an average |
