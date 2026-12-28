# Replaying failed documents

[한국어](README.ko.md)

Run `python3 -B verify_capture.py` here to check the [four captures](captures) offline. The original [plan](PLAN.md) froze five files, including the verifier. After collection the last command in the plan stopped at the historical comparison with `NameError: name 'LAB' is not defined`. The [entry point](verify_capture.py) supplies the missing path from [protocol.py](protocol.py) and runs the same checks. Use it in place of the plan’s last command. All five frozen files and the original responses remain unchanged. A different set of 30 documents contained a string where an object was expected. Their strings were searchable in `labels.response_raw`.

The four fresh Trial nodes, two per release (9.5.5 and 9.6.0), each received 300 documents. The first attempt indexed 240 and sent 60 to the failure store. Each of the 60 reindexed documents used the `_id` of its failure-store record. The target held 300 documents. The original 60 failures remained in the failure store. The expected user matched for 270 IDs. The other 30 records had no username in the input, so we checked the retained text.

The separate bulk test created 60 records with explicit IDs on another stream. Repeating that request returned 60 item conflicts and left the record count unchanged. Those item statuses belong to the separate bulk test. The reindex response reports aggregate counts. The four runs repeat the same input and cannot recover missing responses from earlier experiments.

## An HTTP 200 with a document error

The four original simulations listed both pipelines but also returned a document error for a missing ID. We checked recovery through the separate reindex, storage and search results. The [paired follow-up](simulation-id/README.md) isolates the ID in a simulation.
