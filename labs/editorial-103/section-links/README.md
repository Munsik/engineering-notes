# Section navigation and offline checks

Use Node 25.8.1, the repository dependencies, playwright-core on NODE_PATH and local Chrome (159.0.8154.113 here). See [the plan](plan.ko.md). From the repository root, build with npm run build. Serve dist at /engineering-notes/ on loopback. For example, create a temporary directory outside the checkout with a symlink named engineering-notes pointing to the absolute dist path, and serve that directory with Python's http.server bound to 127.0.0.1 on port 7266.

```sh
dir=labs/editorial-103/section-links
node "$dir/jump.cjs" http://127.0.0.1:7266 after
node "$dir/guards.cjs"
node "$dir/cases.cjs"
node "$dir/cases.cjs"
```

Use the same jump script with before against a separate build of 750baf6. The after build uses 239b498. [Before](before.jsonl) and [after](after.jsonl) each contain two runs of eight fresh page contexts. Top and bottom are viewport coordinates in CSS pixels. Only the two desktop search headings fell outside the viewport in both baseline runs. The after build includes prose edits. This is a navigation regression test, not a timing benchmark.

[Guards](guards.jsonl) exercise the built inline module twice in a synthetic document. A simulated diagram completion should request alignment for headings and the takeaway. It should leave the reader alone after a wheel event or a destination change. The test observes calls to scrollIntoView, not native scrolling distances. The real pages are measured separately.

[Case run 1](cases1.jsonl) and [case run 2](cases2.jsonl) replay the document substring test on synthetic citations and inspect the two YAML examples. Only guide#2 states the synthetic deadline. Only L2 is the intended device and it still needs approval. The gate result models the Boolean check only. Neither the workflow nor an external service ran. The two outputs are byte-identical.
