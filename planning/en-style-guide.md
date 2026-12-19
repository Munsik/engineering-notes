# English translation guide

The Korean pages are the source. English pages under `src/content/docs/en/` translate them one to one: same file name, same sections, same tables, same code. If the two ever disagree, the Korean page wins.

## Workflow

1. Translate from the latest `main`. Put the commit of the Korean source in frontmatter: `translatedFrom: <full commit hash>`.
2. Keep `sidebar.order` the same as the Korean page. Translate `title`, `description` and `sidebar.label` (keep the `01.` prefix).
3. Links between pages stay relative. Anchors change because headings are translated, so fix every `#anchor` to the English heading slug (lowercase, spaces to `-`, punctuation dropped).
4. Images point to the same files in `src/assets/`. Translate the alt text.
5. Run `npm run build`, `npm run check:links` and `npm run check:translations`.
6. When the Korean page changes later, `check:translations` lists the translation as outdated and the English page shows a notice. Update the translation and move `translatedFrom` to the new commit.

Review is by glossary and samples (2026-11-29 decision): the owner reviews `planning/en-glossary.md` and a few sample pages per collection, not every sentence.

## Voice

- Plain, direct English for engineers. Short sentences, one point each.
- Same rules as the Korean style guide: no preview sentences ("In this article we will..."), no filler ("key", "robust", "seamless", "leverage", "crucial", "delve"), no em dashes, no bold scattered through sentences, no question headings.
- Avoid stock lead-ins that read as machine-written: "Three things stand out", "It is worth noting", "Let's take a look", "In summary". Let the list or the next sentence carry the point.
- Translate the meaning, not the Korean sentence shape. Korean often stacks noun phrases ("측정 결과의 해석 기준"); in English, use a verb and a subject ("how to read the results"). Prefer "I measured" or "In the test" over long passive chains when a passive sentence gets hard to follow.
- Read the paragraph aloud once. If a sentence needs a second read, split it.
- First person only for judgment, as in Korean: "This is the order I use." Do not add "(my interpretation)" or similar labels.
- Mark what was not verified with "(unverified)". Measured values keep the wording "measured" and the source of a claim stays next to it ("Elasticsearch 9.5.5 source, `MergePolicyConfig.java`").
- Headings in sentence case. Keep technical terms and product names exactly as in the Korean page (`refresh_interval`, data stream, frozen tier).
- US spelling. Numbers with commas (300,000), units with a space (8 GB is fine as `8GB` when it was written that way in a table copied from output; follow the Korean page).

## Security articles

Use the [security vocabulary](en-glossary.md#security-vocabulary) and [editorial examples](SECURITY.md#보안-실무자가-읽는-한국어와-영어). Keep the page structure and evidence aligned. Write the English passage from the facts, then compare it with the Korean version. Readers should reach the same decision even when the sentence order differs.

- Give the reader a concrete choice under **Key takeaway**. This fixed label is intentional. Keep the explicit `#key-takeaway` anchor in both languages. Link to it from the introduction and exercise results.
- Name the actor or address the reader directly. Replace “Ensure the effectiveness of the control” with a check the reader can perform. For example, “Match each order to the limit in effect when it was approved.” Explain the observation that supports the choice and the condition that would change it.
- Preserve the strength of the advice and the limits of the evidence. “No alert fired” requires different evidence from “We couldn't verify whether an alert fired.” Check the time boundary, denominator and exceptions on both pages, including the exercise feedback.
- Read adjacent introductions and takeaways together. Cut repeated lead-ins, unsupported claims of impact and summaries that merely echo a table. Keep shared UI labels consistent. Check each article during editing even when the owner reviews only a sample.

## Korea-specific context

Translate the meaning, not the local term. Add half a sentence of context when a reader outside Korea would not know the practice. Examples are in the glossary (air-gapped networks, data export review).

## Code and diagrams

- Code blocks stay identical, except human-readable strings that are Korean (job `description`, `detector_description`, comments, Mermaid labels). Translate those.
- Do not change values, field names, IDs or numbers.
- Screenshots stay the same. If a screenshot shows Korean text that matters, say so in the alt text; recapture later.
