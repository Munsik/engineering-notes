# Confirm search and recovery boundaries on fresh nodes

Before capture, pin expectations for the remaining 9.6.0 search checks. Repeat each on two independent, empty, single-node 9.6.0 Basic clusters. Refresh every write. No timing claims. Compare the actual IDs, sources, field names and counts. Each set below refers only to the named synthetic inputs.

- A limit of one with x predeclared rejects x+y (400). When overflow is ignored, expect 201 for old, with both in source and y ignored. After raising the limit to two, searching y=7 finds no IDs. After adding new, find new only. Rewriting old should return both.
- A limit of four accepts three documents with one different string key each. Search for the third key. Expect no match with dynamic text and keyword, and ID 3 when a template maps each string only as keyword.
- For keyword code with ignore_above 3, write short, long, null, missing and a mixed two-value array. Expect exists for short and array, ignored code for long and array, abc for short and array, and no abcd term hits. Count each ID once.
- Write old before adding title.raw and new after. Exact Red Cup should match new only with zero ignored paths. Updating only old by query should update one document with no conflicts and return both.
- Copy a and b (abc and abcd) from an index with ignore_above 3 to a fresh one with 4. Repeat with code omitted from stored source. Both targets should have two successful copies. Only the full-source target should find a for abc and b for abcd.

Abort for any partial search, unexpected ID, wrong version or failed write. Preserve failed runs and withhold the affected conclusion. This confirms observable behavior independently of the earlier trial and Basic records, without assigning these predictions to them.
