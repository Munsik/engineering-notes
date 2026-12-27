# Comparing second-control decisions with a local receipt ledger

Pre-execution plan, December 27, 2026 KST. Every count and receipt number below is an expectation. Freeze both plans, inputs, expected results, sender, receiver and verifier in one revision before running. Do not cite an outcome until both runs have been checked.

## Question and scope

For each of the two exercises in Security Architecture 02, will a transfer that passes the modeled controls reach a separate receiver and persist in its local ledger? Count additional violations stopped separately from legitimate work interrupted. In follow-up cases C and F the two controls see identical signals. Policy requires blocking C and allowing F.

The [initial eight cases](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/21-second-control) and the [additional eight cases](https://github.com/Munsik/engineering-notes/tree/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/21) have separate IDs and denominators. The original exercises recorded SQLite predicate outputs from device matches and a shared outage. The initial answer key predicts combined behavior. Policy requires blocking all eight initial transfers. The additional answer key gives business requirements. The receipt ledgers from other exercises and the approval expiry and retry checks in Architecture 01 did not observe this combination of controls.

This educational model reuses the earlier inputs. Device matches, permissions and outages are synthetic. There are no live devices, production events, credentials, products or external systems. These checks cannot measure device accuracy, subsequent access or sharing, outage probability, throughput, cost or loss reduction.

## Method and independent expectations

1. The three [input fields](inputs.json) represent the first match, second match and shared outage, in that order. Process A through H in their original order. The initial exercise tests the first control alone, the second alone and both together. The additional exercise tests the first alone and both together. An outage disables both controls and lets requests pass. Otherwise, a match on any selected control blocks the request.
2. The [expected results](expected.json) specify business requirements, the rule output predicted from earlier observations, and an independently enumerated list of new receipt IDs. Expected storage describes what the model should do, including cases where it violates policy. Neither the [sender](run.py) nor the [receiver](receiver.py) reads that file. Policy and control signals never reach the receiver. The author knew the earlier observations, so this is not an external evaluation.
3. A missing device log does not establish whether a request passed, was blocked or arrived. In initial G and additional H, compare two possible completions of the missing second signal, 0 for no match and 1 for a match. Within each configuration, keep all other signals, job IDs, versions and payloads fixed. The `visible` column retains the gap. The `signals` column shows the complete hypothetical input. Neither completion recovers the original record. Check the ledger in each world and leave the original outcome unresolved where the two worlds differ. Replaying the same eight cases in two worlds does not double the denominator.
4. Only allowed messages reach a separate local process through private standard I/O pipes. The experiment opens no network port and requires no network. The key includes the comparison scope, job ID and version. A changed payload under the same key stops the receiver. Use one empty SQLite database per run, with logical separation by scope. Capture decisions, submitted messages, acknowledgements and persisted records separately. After the receiver exits, open a new read-only connection, check integrity, read every row and remove the temporary database.
5. The [verifier](verify.py) compares every record in both runs with the independent expected results. Even at equal totals, a different ID, version, payload, order, attempt or receipt number fails the check. In the additional combined case, blocking both C and F while storing D and E would reproduce a weakness of the model. Passing verification therefore does not imply policy compliance.

| Exercise | Controls | New receipts if the missing signal is 0 | New receipts if the missing signal is 1 |
| --- | --- | --- | --- |
| Initial | First | DEFGH | DEFGH |
| Initial | Second | CEFGH | CEFH |
| Initial | Either | EFGH | EFH |
| Additional | First | CDEFGH | CDEFGH |
| Additional | Either | DEGH | DEG |

In the first exercise A and B overlap and D should be the single confirmed additional block. With both controls, expect four blocks, three confirmed receipts and one unresolved case, G. In the additional exercise, the six required blocks should split into A, B and C blocked, D and E stored, and H unresolved. Of the two legitimate jobs, F should be blocked in error and G should arrive. The alternatives for H must lead to different outcomes. Reopen its original status if the missing record becomes available.

## Separate recovery checks

These supplementary scenarios derive from the second exercise. Use both controls and keep business requirements fixed. Queue all attempts in order for one local replay. Retry is a preset input, so this does not test automatic handling of missing acknowledgements.

| Job | First attempt | Follow-on attempt for the same job | Expected persistence |
| --- | --- | --- | --- |
| E | Shared outage allows delivery | Clear only the outage, then block | Incorrect receipt 46 remains |
| F | Second match blocks legitimate work | Clear only the second match, then allow | One receipt, 47 |
| G | Store a legitimate transfer and omit its reply | Repeat with the same key and payload | Return existing receipt 48, one stored row |

Recovery does not recall E. The correction for F is hypothetical. The initial storage of G cannot be inferred from its missing reply. Check the receiver ledger. This comparison does not test independent destinations or concurrent writes.

Each run should contain 5 configurations × 2 completions × 8 requests and 6 recovery attempts, or 86 decisions. Expect 49 submitted messages, 37 blocks, 48 replies and 48 new receipts. Reply and storage counts match because the first reply for G is missing and the retry returns the existing number. The 49 submissions are not the denominator for either policy exercise.

## Collection and withdrawal criteria

Use Python 3.12 or later with the standard library and SQLite. From this directory, choose a new output directory for each run. Replace the final argument below with the local checkout’s existing `labs/security` directory. If those source files are unavailable, omit the optional flag. The verifier reports whether it compared the original plans.

```sh
python3 -B run.py run1
python3 -B run.py run2
python3 -B verify.py run1 run2 --security-root /path/to/labs/security
```

Each `start.json` records the UTC start, Python, SQLite, operating system, architecture and SHA-256 of the collection inputs and code. The four logs are `decisions.jsonl`, `requests.jsonl`, `replies.jsonl` and `receipts.jsonl`, respectively recording decisions, submissions, actual replies and all committed rows read back from SQLite. The `complete.json` manifest contains the finish time, integrity finding and output digests. The optional source check compares pinned digests and actual inputs with the initial plan, additional plan and additional business reference.

Start two fresh processes with separate empty databases. Withdraw the affected claim if the receiver takes more than 60 seconds, attempts, replies or receipts differ from the expected records, the single expected missing acknowledgement or recovery state differs, input hashes change, or the environment or any of the four logs differs between runs. Preserve failed outputs separately, report the cause and recheck in new directories. Incomplete attempts do not count as successful repetitions. Production use would require independent approval and receipt evidence for the actual transfers.
