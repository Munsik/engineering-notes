"""Compare an independent order list with decisions, a closed ledger and a policy table."""
from contextlib import closing
import sqlite3


def trial(folder, cases):
    with closing(sqlite3.connect(':memory:')) as db:
        db.executescript("""
            CREATE TABLE orders(id TEXT PRIMARY KEY, amount INTEGER);
            CREATE TABLE policy(id TEXT PRIMARY KEY, valid INTEGER, ceiling INTEGER);
            CREATE TABLE decisions(id TEXT PRIMARY KEY, allowed INTEGER);
            CREATE TABLE ledger(id TEXT PRIMARY KEY, saved INTEGER);
        """)
        for key, (amount, verdict, saved, valid, missing, exception) in cases.items():
            db.execute('INSERT INTO orders VALUES(?,?)', (key, amount))
            db.execute('INSERT INTO policy VALUES(?,?,?)', (key, valid, 150 if exception else 100))
            if not missing:
                db.execute('INSERT INTO decisions VALUES(?,?)', (key, verdict))
            db.execute('INSERT INTO ledger VALUES(?,?)', (key, saved))
        result = {}
        for key, limit, expected, allowed, saved, old, new in db.execute("""
            SELECT id, ceiling, amount<=ceiling, allowed, saved,
                   valid AND allowed=saved,
                   valid AND (amount<=ceiling)=allowed AND allowed=saved
            FROM orders JOIN policy USING(id)
            LEFT JOIN decisions USING(id) LEFT JOIN ledger USING(id) ORDER BY id
        """):
            result[key] = dict(ceiling=limit, expected=expected, actual=allowed, saved=saved,
                               before=old, after=new)
        return result
