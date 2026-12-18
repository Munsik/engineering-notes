# Approval checks at export · 반출 승인 재검사

[Plan before execution](PLAN.md) · [Inputs](cases.csv) · [Sender and receiver](run.py) · [Scorer](verify.py) · [Review](../../../../planning/reviews/09-01.md)

2026-12-19 KST. Debian 13 Linux x86_64 sandbox, AMD EPYC 9V74 reported by guest, 10,206,448 kB visible RAM, temporary SQLite database, Python 3.12.16, SQLite 3.55.0. Standard library only. No Elastic cluster or vendor-specific auth system. No throughput or timing claims. All fixtures are invented. Times are logical minutes.

From this directory, without Python optimization, use two **new** output directories. Each run starts a separate HTTP receiver on an ephemeral 127.0.0.1 port. It commits test identifiers and version labels only. No documents leave the machine.

```sh
python3 run.py fresh1
python3 run.py fresh2
python3 verify.py fresh1 fresh2
diff -ru run1 fresh1
diff -ru run2 fresh2
python3 verify.py
```

The last command checks archived outputs and the public JSON without rerunning transfers. Only use `python3 verify.py --export` to regenerate the shared replay after reviewing the two archived runs. Browser checks use the built site and the same Playwright setup as labs/security-detection (port 4719, /engineering-notes/). Run `node browser.cjs` with playwright-core on NODE_PATH and Chrome or CHROME_PATH available.

| Run | Sender | Receiver | Runtime |
|---|---|---|---|
| 1 | [77 attempts](run1/sender.csv) | [48 rows](run1/receiver.csv) | [stdout](run1.log) |
| 2 | [77 attempts](run2/sender.csv) | [48 rows](run2/receiver.csv) | [stdout](run2.log) |

No byte differences between respective CSVs or stdout. Repetition checks reproducibility, not statistical confidence. One run has 54 placement attempts (9 × 6), 6 timing, 8 recovery, 4 lost-response and 5 outage attempts. Never pool these to estimate prevalence or detection rate.

## Reading the traces

- trial isolates configurations. D desk and B batch use shared dispatch. P direct is separate. D3 expires at intake. check is the candidate early check time, dispatch is scheduled even for rejected jobs. gate is the actual recheck minute/version, intake rejection, injected outage or no recheck (-). The request and extraction lookups are available. online flags availability at dispatch only. Every grant covers v1. Version equality is a model assumption, not a content integrity test.
- decision is the sender's action. http unknown means a deliberately closed connection after commit. ack is the returned receipt number. Compare with the receiver's number, trial, job, route, minute and version. 201 creates a receipt and 200 returns an existing one. The receiver uses a SQLite unique constraint on (trial, token). R tests identical work across routes with route-local vs shared keys. Colliding job IDs or changed payloads need separate checks.
- Cases H, R and outage have explicit retry overrides in experiment(). H is held at 8 and retried at 9 or 10. R changes B to P. The outage blocks D and B before dispatch and restores at 11. E and V change time or version after the early check. X is an explicit, longer grant. Only the expiry and version snapshot at dispatch is modeled, not distributed revocation or an atomic check and send.
- The scorer owns the policy labels and checks regression expectations against persisted receipts. It was written after the runs. Its first order assertion put D3 before B3/P3. The label order was corrected to the fixture order without changing labels or output. Same author and host, no independent external validation. Replayed results are fixed synthetic observations. Treating P2 as unacceptable is a separate decision exercise.

## 기본 9건의 판정

정상 D1·B1·P1은 전송, 만료 D2·B2·P2·D3는 거절, 전송 시 승인 조회 불가 B3·P3는 보류한다. 접수만 검사하거나 2분에 원장에서 다시 검사하면 만료 3건과 조회 불가 2건이 수신됐다. 공통 서비스만 검사하면 P2·P3, 직접 연동만 검사하면 D2·B2·B3가 남았다. 두 전송 지점에서 검사한 경우 정상 3건만 수신됐다. 수신 기록은 열람이나 피해를 입증하지 않는다. 상용 DB와 전송 서비스의 보안 수준을 비교하지 않았다.
