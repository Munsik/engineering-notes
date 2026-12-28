---
title: How this site works
description: Where Engineering Notes articles start, what they contain and how they are written.
translatedFrom: 173a1805ee70b5336b0f6504e2010d60a68820cc
sidebar:
  order: 2
---

I share what my tests show and what to check in your own environment.

## How I choose topics

Before I start a new article, I ask three questions.

1. What problem do people face in practice, and what decision do they need to make?
2. What did I test, under what conditions, and what did I find?
3. What should readers check before applying the results in their own environment?

New experiments that inform an existing decision belong in the same article. A new decision with its own evidence warrants a separate one.

## Organized by use case

Articles are not organized by product feature. Each one picks a problem and follows the decisions that come up along the way, in order.
Most articles try to answer these questions:

1. What business problem are we solving, and what outcome do we want?
2. Under what conditions does this technology fit, and what are its limits?
3. What has to be decided at design time?
4. How is it implemented and applied in a real environment?
5. How do we verify that we got the expected result?
6. What can go wrong in production, and how do we keep it running?

Not every article answers all six. Each one picks the questions that fit its scope and goes deep on those.
Series, which group related articles, work the same way.

Security covers controls and the evidence for their effectiveness. Elastic Stack covers implementation and operations. Both paths can lead to the same article.

## What goes into an article

- **Design decisions**: why this setup and these settings, and how they compare with the alternatives
- **How to apply it**: settings, APIs, queries, workflows and lab code you can follow as written
- **How to run it**: what can go wrong in production, and how to verify and respond

These are not article types. Each article includes as much of each as the topic needs.

## Writing rules

I try not to stop at "it depends on your data." Instead, I show what happened under which conditions, along with the settings that produced it.
The synthetic data generators and settings used in the experiments are in the repository's `labs/` folder, so you can run them yourself.

The articles are based on my field experience and judgment. Facts taken from the official documentation link to their source. Judgments and recommendations without a source are my own experience and opinion, and anything I could not confirm is marked "(unverified)".
When something was confirmed from source code or by running it, rather than from the documentation, the article says so.
I repeat comparisons under the same conditions whenever I can run them. I include the versions, inputs, procedure and results. When hardware or access limits prevent a test, I describe the constraint and what remains unverified. I distinguish fresh measurements from recounts of earlier runs and calculations used to illustrate a concept.

I list the product version I tested at the top of the article. For features that have yet to reach general availability, I include their status, such as technical preview.
Field experience is described only at the industry level, with nothing that could identify a specific environment.

If you spot a mistake, please open a GitHub issue. Corrections are kept in the repository history.

The Korean pages are the originals. The [English translation guide](https://github.com/Munsik/engineering-notes/blob/main/planning/en-style-guide.md) explains how translations are kept in sync.

## Reading the key takeaway

Each technical article identifies a decision, the evidence behind it, and what to check next. In the [ingestion example](../../ingest/05-count-reconciliation/#key-takeaway), matching send and storage counts hid missing events. Consider what you would need to know if the sender’s range were unknown.

## Attribution and reuse

Use “Copy citation” to copy the author, title, original URL and [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) link. Retain existing notices and indicate any changes. Check the terms of third-party material separately. Code and labs outside `src/content/` in this repository follow the [MIT license](https://github.com/Munsik/engineering-notes/blob/main/LICENSE).

A screenshot can include an interface or logo owned by someone else. Check the terms for those elements before reusing the image. See the [Elastic trademark guidelines](https://www.elastic.co/legal/trademarks) for names and marks.
