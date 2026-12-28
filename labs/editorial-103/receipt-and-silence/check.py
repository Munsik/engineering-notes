"""Offline check by default. Use --capture in a fresh directory with no run files."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'ids-and-source'))
import trial

trial.DATA = {'stored': [1,2,2,3], 'ledgers': {'short': [1,2,3], 'long': [1,2,3,4]},
              'latest': {'early':'12:00', 'boundary':'12:30', 'active':'13:00'}}
CANDIDATES = """FROM pauses
| WHERE action_type IN ("ack", "unack", "snooze", "unsnooze")
| EVAL indef_at = CASE(action_type == "snooze" AND expiry IS NULL, @timestamp, NULL)
| STATS acks = COUNT(*) WHERE action_type == "ack",
        unacks = COUNT(*) WHERE action_type == "unack",
        snooze_until = MAX(expiry) WHERE action_type == "snooze",
        last_snooze = MAX(@timestamp) WHERE action_type == "snooze",
        last_unsnooze = MAX(@timestamp) WHERE action_type == "unsnooze",
        last_indef = MAX(indef_at)
  BY group_hash, rule_id
| EVAL snoozed = last_snooze > COALESCE(last_unsnooze, TO_DATETIME("1970-01-01T00:00:00Z"))
    AND (last_indef == last_snooze OR snooze_until > TO_DATETIME("2026-12-01T12:30:00Z"))
| WHERE acks > unacks OR snoozed
| LIMIT 50"""
COUNT = 'FROM receipts | STATS copies = COUNT(*) BY seq | SORT seq'
AT = '2026-12-01T12:30:00.000Z'


def sequence(request, run):
    def create(name, fields):
        request('PUT', name, {'settings': {'number_of_replicas': 0},
            'mappings': {'properties': {k:{'type':v} for k,v in fields.items()}}})

    def query(expr, tag):
        request('POST', '_query', {'query':expr}, tag)

    request('GET','')
    create('receipts', {'seq':'integer'})
    for i, seq in enumerate(trial.DATA['stored']+[4]):
        request('PUT', f'receipts/_doc/{i}', {'seq':seq})
        if i in (3,4):
            request('POST','receipts/_refresh')
            query(COUNT, 'initial' if i==3 else 'late')
    create('pauses', {'rule_id':'keyword','group_hash':'keyword','action_type':'keyword',
                      '@timestamp':'date','expiry':'date'})
    for name, end in trial.DATA['latest'].items():
        for minute, action, expiry in [('00','snooze','13:00'),('10','unsnooze',None),('20','snooze',end)]:
            request('PUT', 'pauses/_doc/'+name+minute, {'rule_id':'r','group_hash':name,
                    '@timestamp':f'2026-12-01T11:{minute}:00Z','action_type':action,
                    'expiry':f'2026-12-01T{expiry}:00Z' if expiry else None})
    request('POST','pauses/_refresh')
    query(CANDIDATES,'candidates')
    for name in trial.DATA['latest']:
        query(f'FROM pauses | WHERE rule_id == "r" AND group_hash == "{name}" '
              '| SORT @timestamp DESC | KEEP action_type, expiry | LIMIT 1', name)


def verify(record, run):
    calls=[]
    sequence(lambda *x: calls.append(list(x)),run)
    assert record['input']==trial.DATA and record['run']==run
    assert record['calls'][0][-1]['version']['number']=='9.6.0'
    for actual, want in zip(record['calls'],calls,strict=True):
        _, route, _, tag, status, result=actual
        assert actual[:4]==want+[None]*(4-len(want))
        assert status in (200,201), (route,result)
        assert not result.get('_shards',{}).get('failed') and not result.get('is_partial')
        if not tag:
            continue
        rows=[dict(zip([c['name'] for c in result['columns']],v,strict=True)) for v in result['values']]
        if tag in ('initial','late'):
            counts={r['seq']:r['copies'] for r in rows}
            assert counts==({1:1,2:2,3:1} if tag=='initial' else {1:1,2:2,3:1,4:1})
            for key, sent in trial.DATA['ledgers'].items():
                if tag=='late' and key=='short':
                    continue
                missing=sorted(set(sent)-counts.keys())
                assert missing==([4] if tag=='initial' and key=='long' else [])
                print(run,tag,key,missing,len(sent),sum(counts.values())-len(counts))
        elif tag=='candidates':
            assert sorted(r['group_hash'] for r in rows)==['active','boundary','early']
            assert all(r['snooze_until']=='2026-12-01T13:00:00.000Z' for r in rows)
            print(run,tag,len(rows))
        else:
            row,=rows
            assert row['action_type']=='snooze'
            assert row['expiry']==f"2026-12-01T{trial.DATA['latest'][tag]}:00.000Z"
            assert (row['expiry']>AT)==(tag=='active')
            print(run,tag,row['expiry'],row['expiry']>AT)


if __name__ == '__main__':
    if not __debug__ or sys.argv[1:] not in ([],['--capture']):
        raise SystemExit(__doc__)
    trial.sequence = sequence
    for run in (1,2):
        path = HERE / f'run{run}.json'
        if sys.argv[1:]:
            with path.open('x') as out:
                json.dump(trial.capture(run),out,ensure_ascii=False,indent=2)
                out.write('\n')
        verify(json.loads(path.read_text()),run)
