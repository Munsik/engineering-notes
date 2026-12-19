# Rehearsing a ledger restore

Run in this directory with Python 3.12.16 and SQLite 3.55.0. The script uses temporary files and the standard library. It creates all input data locally. No database path, production data or credentials are required.

```sh
out=$(mktemp -d)
python3 restore.py > "$out/one.csv"
python3 restore.py > "$out/two.csv"
cmp "$out/one.csv" "$out/two.csv"
cmp "$out/one.csv" restore1.csv
cmp "$out/two.csv" restore2.csv
```

The expected close is +100 and −20, with a stored balance of 80. After copying the database to a backup and restoring a staged copy to another file, compare ordered rows and the stored balance separately. Commit a debit of 5 and reopen the file to check the entry and the relative change. A successful new write can preserve a preexisting discrepancy. The script compares its observed flags with plan.json only after all trials finish. The separate [decision replay](../README.md) evaluates policies against those flags.

| Trial | Intervention |
| --- | --- |
| A | Back up after both transactions. |
| B | Commit the second transaction after the backup. |
| C | Store 81 before taking the backup, leaving the journal intact. |
| D | Restrict the posting connection with PRAGMA query_only. |
| E | Replace only the temporary staged bytes with an invalid file. Archive creation still succeeded. |
| F | Restore the original archive from E again. This is a retry of E. |

The two invocations start from fresh temporary directories. Six constructed trials per invocation cannot establish a recovery rate. They test a closed local workload and selected errors. No concurrent traffic, cloud failover, remote keys, business dependencies, recovery point or elapsed-time target were tested.

[Python Connection.backup](https://docs.python.org/3.12/library/sqlite3.html#sqlite3.Connection.backup) · [SQLite Online Backup API](https://www.sqlite.org/backup.html) · [SQLite query_only](https://www.sqlite.org/pragma.html#pragma_query_only)
