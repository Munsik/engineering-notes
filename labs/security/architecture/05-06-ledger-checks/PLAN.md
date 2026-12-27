# Preregistered checks for stopping a payment and choosing a restored ledger

[Korean](PLAN.ko.md) · [Inputs](inputs.json) · [Predictions](expected.json) · [Runner](run.py)

Commit these five files together before running anything. All results below are predictions. Keep the original [05 decisions](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/20-intervene/plan.json), [06 restore attempts](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test) and [06 offsetting errors](https://github.com/Munsik/engineering-notes/tree/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/35) separate. Do not add these cases to the earlier denominators.

Use Python 3.10 or later and SQLite from its standard library. All payments are status markers and all entries are synthetic. There are no external services, accounts, customer records, network calls or real transfers. The author specified business targets separately from predicted observations. This is a single-author design.

## 05 · Can we count a stop request as a stopped payment?

### Uncertain stages in the decision diagram

The original seven cases all have a known payment stage. The three new inputs encode alert, ability to stop and violation, in that order. 1 means yes, 0 means no and ? means unknown. Outputs 1, 0 and ? mean reject now, no current rejection and defer. The first three characters are the original SQLite rules `signal`, `signal AND open_step` and `open_step AND violation`. The last is a Python translation of the diagram that checks an unknown stage against the ledger first, regardless of the violation flag. The diagram itself is not executed.

| ID | Input | Predicted outputs | Reason |
| --- | --- | --- | --- |
| H | 1?0 | 1?0? | No violation, but the next action still depends on the stage. |
| I | 1?1 | 1??? | A violation is confirmed. It may be too late to stop the payment. |
| J | 10? | 1000 | The transfer has settled. The investigation is unresolved. |

Do not treat 0 from the third rule in H as authorization to proceed. Revisit this explanation if the outputs or differences depart from the predictions.

### Payment ledger and enforcement

Each run replays 10 IDs, 12 decision requests and 38 events in the same order against `alert` and `checked`, each with its own fresh in-memory database. Each row specifies an ID, a related earlier payment or null, and an event list. Within an ID, order events by logical tick, breaking ties by list position. The simulation is sequential and measures no elapsed time. The two digits at `ask` specify alert and violation. Read the middle digit, the ability to stop, from the ledger at that point. The alert baseline uses the first rule. The checked policy uses the fourth.

`ask` queues a requested change. An existing stop is terminal. When a settled payment needs no current rejection, mark it for recovery review. Only an authorized `apply` can enforce a current request. Deny a direct attempt by an analyst but keep the request. `revise` increments the policy version. Discard stale requests and require another decision. `send` and `retry` mark the same ID as settled only while pending or ready. A pending payment can still settle. A late application after settlement creates a review marker and earns no stop credit.

| Inputs | Comparison and prediction |
| --- | --- |
| P1, P2 | Request at 10 and attempt to enforce at 12. Expect a stop if sent at 13 and a recovery review if sent at 11. The retry at 14 uses P1 again. |
| P3 | Settled at 1. Expect the alert policy to ask at 2 and discover late settlement at 4. The checked policy should route it at 2. |
| P4, P5 | Separate follow-ups to P3. P4 has a confirmed report without an alert. P5 is valid despite an alert. Both policies may stop one ID each while choosing opposite IDs. Relative to P1, the request flags differ only in alert or only in violation. |
| P6 | Hold while evidence is missing. After clearance at 14, release at 15 and allow the retry at 16. An immediate terminal rejection would prevent this path. |
| P7, P8 | Reverse only the order of settlement and enforcement at 12. A payment can settle before the review marker even when both have the same tick. |
| P9, P10 | The analyst in P9 must not stop the payment. After the version change at 11 in P10, discard the stale command and reassess at 13. |

The independent business targets are stops on P1, P2, P4, P7, P8 and P9, settlement on P5, P6 and P10, and review of the already settled P3. These targets fix the assumed authorizations and evidence. Missed stops are target IDs absent from actual stops. Wrong stops are the opposite set difference. In P2 and P8 the original stop objective and correct handling after settlement are distinct. Predict missed stops on P2, P4 and P8, wrong stops on P5, P6 and P10 and a missing review marker for P4 under the alert rule. Even the checked rule may be too late on P2 and P8. Equal counts cannot establish matching IDs. Do not close the issue on this rule alone if a required transfer is denied or a violation settles.

Each predicted trace in `expected.json` gives the input and four outputs at each request, all event outcomes, then the final ledger. The ledger lists status, effective stop tick, settlement tick and review tick. Null means no marker. `both` specifies the same prediction for both rules. `review` and `late` record local review markers only. Delivery to a team, fund recovery, delegation, further delegation, real authorization, other payment channels and corrections are out of scope.

## 06 · Can the tested copy itself be selected for reopening?

Create one archive and restore it into three new files. In the probe copy only, save entry 3 for −5 and its balance adjustment together. Reopen through a new connection. A separately specified statement expects entry 1 for +100, entry 2 for −20 and a balance of 80. Supply the statement separately from the source rows. Expect 75 after the test write. Vary statement availability, the presence of the probe entry and one transaction ID while keeping its amount.

| Check | Candidate and evidence | Prediction |
| --- | --- | --- |
| R1 | Clean copy, statement unavailable | unknown · defer decision |
| R2 | Same copy, statement available | review · eligible for authorization review |
| R3 | Tested copy, statement available | hold · extra entry and different balance |
| R4 | Change only ID 2 to 9 in another copy, statement available | hold · same count, balance and amounts, different ID |

These are four selection checks per run sharing one archive. R1 withholds evidence by input flag. File loss and recovery are untested. R4 deliberately renumbers one restored entry. Review eligibility requires an exact candidate match to the statement and a successful probe in the tested copy. Candidate write permissions, actual reopening, common errors in both statement and source, time and loss objectives and external settlement are out of scope. Withdraw the proposed check if a candidate reaches review without its statement or with the test entry still present.

## Execution and stopping conditions

After committing the plan, start two new processes from this directory. The output paths must be new.

```sh
python3 -I -B run.py capture run1
python3 -I -B run.py capture run2
python3 -I -B run.py verify run1 run2
```

Each `capture.json` retains OS, CPU architecture, Python and SQLite versions, inputs, decisions, committed ledger observations after each event, reopened rows and hashes of the five files. Delete temporary SQLite files on exit. Capture hashes the answer key after observations and parses no predictions. Verification parses the predictions. Stop and preserve both outputs if their bytes differ, hashes drift or any event order, version, ledger row, candidate or prediction differs. Register a separate plan for revisions. A matching prediction can include an intended failure. It cannot authorize deployment or estimate accuracy. Preserve a separate execution log because identical files alone do not prove independent runs.
