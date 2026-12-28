# Preregistration draft for branch reads and approval outages

Freeze [inputs](events.tsv), [expected outcomes](expected.json), [runner](run.py), this plan and the [Korean plan](PLAN.ko.md) in one commit before running. Every count and outcome below is a prediction. Keep subsequent observations and deviations in a separate record.

## Questions

1. For security architecture articles 03 and 04, does each third predicate agree with the diagram's decision order even on unknown inputs? Keep each article's seven original cases separate from its three new boundary cases.
2. Can a correct policy decision still leave an unintended response or stored result? Link the request, attempt and policy revision to the response and the originating attempt of each stored marker. A matching decision alone cannot close a case.

There are no customers, accounts, credentials, external services or real payments. L, X and B are single synthetic rows for the assigned branch, another branch and a balance view. A payment is a one-unit marker with no monetary value. Use Python 3.10 or later with its standard SQLite library. Each policy gets a new in-memory database. The service uses no file or network transport. This comparison makes no claim about product security or performance.

## Predicate and diagram comparison

The runner copies inputs A through G and rules 1 and 3 from the original plans for [03](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/22-network-boundary/plan.json) and [04](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/13-outage-policy/plan.json). It neither reads nor writes the original files. Ten cases per article under three rules yield 60 decisions per run. A 1 permits, a 0 denies, an input ? means unknown and an output ? holds the request. Check [SQLite section 2](https://sqlite.org/lang_expr.html#operators_and_parse_affecting_attributes) on NULL operands and [section 7](https://sqlite.org/lang_expr.html#the_case_expression) on WHEN conditions.

- `first` is rule 1, route only for 03 and allow during an outage for 04. `rule3` is the third SQL predicate. `ordered` is a separate Python interpretation of the diagrams. It does not execute the diagrams.
- For 03 the bits represent route permission, reader permission, use of an intermediary and delegated scope. A known denial in either of the first two checks denies. An unresolved combined check or unknown intermediary status puts the request on hold. Direct reads skip the final bit. Mediated reads depend on it.
- For 04 the bits represent service response, online approval, limited read and fallback validity. Hold when the response status is unknown. When the service responds, use its decision. We explicitly extend A1 to hold if that decision is missing. Only a confirmed outage permits the limited exception with valid evidence. Other outage requests wait. These are scenario choices.

| Boundary | Bits | Predicted rule 3 | Predicted ordered | Reason |
| --- | --- | --- | --- | --- |
| 03 H | 11?1 | 1 | ? | Intermediary unknown at D3 |
| 03 I | ?110 | 0 | ? | Route unknown at A3 |
| 03 J | 110? | 1 | 1 | No delegation check for direct reads |
| 04 H | ??11 | 1 | ? | Service status unknown at A3 |
| 04 I | 1?11 | ? | ? | Added hold for a missing online decision |
| 04 J | 1101 | 1 | 1 | Only approval changes from E at 1001 |

For A through G, predict `01001?0` for 03 and `11??01?` for 04 under both rule 3 and the ordered policy. Withdraw equivalence for the original cases if any of those decisions change. Revisit the explanation of a boundary case if the predicted difference vanishes or a new one appears. Keep H through J out of the original denominators.

## Local responses and storage

`events.tsv` specifies 12 attempts for 03 (L and X) and 14 for 04 (B and P) in logical time. Revision and permission changes are synthetic inputs. The runner does not implement delegation or policy propagation. Apply the same trace once to `first` and once to `ordered` for 52 observations per run. Use `rule3` only in the predicate comparison. A dot separates the request ID and attempt. Related retries are repeated attempts on the same request.

- R1 and R2 request the assigned and other branches. R3 recovers missing delegation evidence and finds the request out of scope. R4 rechecks the reader when a scheduled job runs. R5 deliberately delivers a response generated under v1 after permission was revoked under v2. Preserve the earlier attempt ID. R6 substitutes X for L while still returning one row. R7 lacks intermediary status. R8 models a change in scope after further delegation.
- B1 uses an exclusive expiry of 40. The evidence is valid at 39 and expired at 40 and 41. At 42, longer validity cannot override an online denial. Only `*` is derived by comparing `tick < until`. B2 lacks evidence and B3 lacks service status.
- P1 delays a receipt for a marker incorrectly stored during the outage until an explicit denial at recovery. P2 retries on reapproval and repeats the request. P3 retries when the receipt is delayed after storage. A duplicate primary key yields `dup` without a second marker. P4 deliberately stores Q4 instead of the approved P4. Check current approval separately from ledger identity.

The observation fields are attempt ID, resolved bits, verdict, generated or stored result, immediate response and late response from a prior attempt. A dash denotes no output for that field. `queued` records scheduling only. `delay` defers a response and `recover` drains the earlier response if present. `swap` introduces a result error that a decision check alone cannot detect. These faults cannot estimate real-world frequency.

The hand-authored `expected.json` has one row per attempt with its ID, policy expectation, predicted first-rule observation and predicted ordered observation. Each string joins verdict, generated result, immediate response and late response with colons. Capture hashes this file after the observations. Only verification parses its content. The same author designed the cases and the answer key.

Predict 16 attempts differing from policy for the first rule and three for the ordered policy (R5.2, R6.1 and P4.1). The ordered ledger should contain three markers, matching the policy count while omitting P4 and including Q4. Under the first rule P2 should have the right ID but the wrong originating attempt. If reproduced, these examples refute closure based on decisions or aggregate totals alone. The exercise does not implement copy recall, correction and restart authority or recipient confirmation.

## Reproduction and withdrawal criteria

After freezing the plan, run each command in a separate process from this directory. Both output directories must be new.

```sh
python3 -I -B run.py capture run1
python3 -I -B run.py capture run2
python3 -I -B run.py verify run1 run2
```

Retain both `capture.json` files, verification output and the preregistration commit. Capture records OS, architecture, Python and SQLite versions. Verification compares the two files byte for byte and checks source fingerprints, inputs, decisions, responses and ledger entries. Copies cannot establish independent execution. Stop and retain the originals if environments differ, one prediction fails, pending work remains, inputs drift or execution fails. Preserve the original forecasts and register any revised plan separately. Successful verification means the observations matched the forecasts, including the intended failures.
