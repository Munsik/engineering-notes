"""Local field extraction and rule evaluation. No SIEM or pre-labelled hit flags."""
from contextlib import closing
import json
import sqlite3


def trial(folder, cases):
    lines = (folder / 'events.jsonl').read_text().splitlines()
    results = {}
    for key, (field,) in cases.items():
        parsed = [(e['id'], e.get(field)) for e in map(json.loads, lines)]
        with closing(sqlite3.connect(':memory:')) as db:
            db.execute('CREATE TABLE parsed(event_id TEXT PRIMARY KEY, destination TEXT)')
            db.executemany('INSERT INTO parsed VALUES(?,?)', parsed)
            hits = [r[0] for r in db.execute(
                "SELECT event_id FROM parsed WHERE destination = 'external' ORDER BY event_id")]
            missing = db.execute('SELECT count(*) FROM parsed WHERE destination IS NULL').fetchone()[0]
        results[key] = dict(parsed=parsed, alerts=hits, missing=missing)
    expected = json.loads((folder / 'alert-key.json').read_text())
    for row in results.values():
        row['before'] = int('N' not in row['alerts'])
        row['after'] = int(row['alerts'] == expected and row['missing'] == 0)
    return results
