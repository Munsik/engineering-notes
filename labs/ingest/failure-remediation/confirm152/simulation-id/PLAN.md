# Does a completed pipeline trace establish valid input?

[한국어](PLAN.ko.md) · [Capture and verify](compare.py) · [Earlier plan](../PLAN.md)

The previous four responses contained a document error that mentioned the ID. This follow-up tests a hypothesis derived from those responses. It cannot establish what was planned before the original experiment.

Use the pinned replay harness in the parent directory with the same local, single-node Trial environment. Run 9.5.5 and 9.6.0 twice each on fresh nodes. Replay the original setup, including the 300 generated documents and the rollover. Stop before reindexing. Submit the original simulation twice on each node, once as written and once adding only `_id: sample-1` to the simulated input document. Reverse the order in the second run on each version. Save both raw responses. Do not retry a failed comparison.

Expect HTTP 200 and the same restore and default pipelines, destination and transformed source in both responses. Expect a document-level parsing error mentioning the ID when it is omitted, no document error when supplied and 240 primary-stream documents after both calls. Reject that conclusion if any pair disagrees, the version or input differs, a cluster is reused or the evidence is incomplete. This checks one simulation path. It neither creates a document through simulation nor establishes a general ID requirement for writes.
