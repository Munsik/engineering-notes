"""Illustrate missing-value arithmetic on one synthetic conversation in SQLite."""
import json
import platform
import sqlite3

base = [(60000,10000),(40000,5000)]
cases = [
    ("complete", base, (2,2,115000,115000)),
    ("missing_output", [base[0],(40000,None)], (2,1,70000,110000)),
    ("zero", [base[0],(40000,0)], (2,2,110000,110000)),
    ("one", [base[0],(40000,1)], (2,2,110001,110001)),
    ("at_threshold", [base[0],(30000,0)], (2,2,100000,100000)),
    ("restored", base, (2,2,115000,115000)),
    ("missing_call", base[:1], (1,1,70000,70000)),
]
print(json.dumps(dict(python=platform.python_version(),sqlite=sqlite3.sqlite_version)))
for label, rows, expected in cases:
    db = sqlite3.connect(":memory:")
    db.execute("create table chat(i integer, o integer)")
    db.executemany("insert into chat values (?,?)",rows)
    found = db.execute("select count(*),count(i+o),sum(i+o),sum(i)+sum(o) from chat").fetchone()
    db.close()
    if found != expected:
        raise ValueError((label,found,expected))
    n, full, paired, separate = found
    print(json.dumps(dict(case=label, rows=rows, observed=n, complete=full, paired=paired,
                          separate=separate, paired_over=paired>100000, separate_over=separate>100000)))
