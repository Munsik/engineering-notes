"""Independent synthetic decision cases. No Elastic requests."""
import json
from collections import Counter

def trace(case, expected, observed, **details):
    print(json.dumps(dict(case=case, expected=expected, observed=observed, **details), sort_keys=True))
    assert observed == expected, case

base = [('r','h','f',1,'new'), ('r','h','f',2,'new')]
for name, run, rows, expected in (
    ('normal','r',base,'proceed'),
    ('old','r',base[:1]+[('r','h','f',2,'old')],'mismatch'),
    ('absent-id','r',base[:1]+[('r','h','f',2,None)],'unknown'),
    ('retry','r',base+base[1:],'duplicate'),
    ('late-at-cutoff','r',base[:1],'gap'),
    ('recheck','s',base[:1]+[('s','h','f',i,'new') for i in (1,2)],'proceed'),
):
    seen = [(n,c) for r,h,f,n,c in rows if (r,h,f)==(run,'h','f')]
    counts = Counter(n for n,c in seen)
    verdict = ('duplicate' if any(k>1 for k in counts.values()) else
               'gap' if set(counts)!={1,2} else
               'unknown' if any(c is None for n,c in seen) else
               'mismatch' if any(c!='new' for n,c in seen) else 'proceed')
    trace(name,expected,verdict,rows=rows,run=run,sequence_only=counts=={1:1,2:1},
          confirmed_unique=len({n for n,c in seen if c=='new'}))

start = [('09:33','A','open'),('09:34','A','ack')]
recur = start+[('09:40','A','close'),('09:43','B','open')]
both = recur+[('09:43:10','B','ack')]
for name, history, complete, expected in (
    ('same',start,True,'ack'),
    ('new',recur,True,'no-ack'),
    ('no-id',recur[:-1]+[('09:43',None,'open')],True,'unknown'),
    ('second-ack',both,True,'ack'),
    ('cleared',both+[('09:43:20','B','unack')],True,'no-ack'),
    ('partial',recur,False,'unknown'),
    ('order',both+[('09:43:10','B','unack')],True,'unknown'),
):
    supplied_complete = complete
    current = None
    count = Counter()
    state = {}
    last = ''
    for t, key, op in history:
        if t > '09:44:00': continue
        complete &= bool(key) and last < t
        last = t
        count[op]+=1
        if op=='open': current=key
        if op=='close' and key==current: current=None
        if op in ('ack','unack'): state[key]=op
    verdict = ('unknown' if not complete or not current else
               'ack' if state.get(current)=='ack' else 'no-ack')
    trace(name,expected,verdict,history=history,group_candidate=count['ack']>count['unack'],
          current=current,supplied_complete=supplied_complete,receipt='untested')
