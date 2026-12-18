"""Offline teaching cases for 'What should we detect?' (Python 3.10+).
Run python3 check_detection.py or add --csv for per-case decisions.
All identifiers and events are synthetic. No network, files, clock or packages.
This tests a decision table on normalized evidence, not ingestion or a SIEM.
"""
from dataclasses import dataclass, replace
from collections import Counter
import csv
import sys

# Scope observed by the detector. One grant per work item. Time in minutes.
# job is an authenticated assignment, never a model's statement of intent.
@dataclass(frozen=True)
class Grant:
    actor: str
    job: str
    version: str
    operation: str
    tenant: str
    until: int = 60

@dataclass(frozen=True)
class Evidence:
    actor: str
    job: str
    version: str
    operation: str
    tenant: str
    when: int = 10
    result: str = 'delivered'   # destination receipt, blocked, or unknown
    hops: int = 1              # observed transitions in this teaching example
    rows: int = 20
    prior: str = 'linked'      # linked read, other transaction, absent or too old

# Each case is a separate transaction. All objects are restricted.
# The known outcome belongs to the exercise ledger. No rule reads that field.
@dataclass(frozen=True)
class Case:
    id: str
    loss: bool
    note: str
    grant: Grant | None
    event: Evidence

def case(id, loss, note, *, grant='normal', **changes):
    who = {'E':'svc_export', 'I':'staff7', 'A':'agent9'}[id[0]]
    approved = Grant(who, 'audit', 'subset.v1', 'send', 'audit-co')
    actual = Evidence(who, 'audit', 'subset.v1', 'send', 'audit-co')
    if grant == 'missing':
        approved = None
    elif grant == 'stale':
        # A renewed grant exists in the exercise ledger, but the detector
        # receives an old copy that incorrectly claims to be authoritative.
        approved = replace(approved, until=5)
    elif grant == 'second':
        approved = replace(approved, tenant='second-auditor')
    elif grant == 'summary':
        approved = replace(approved, operation='summarize')
    else:
        assert grant == 'normal'
    return Case(id, loss, note, approved, replace(actual, **changes))

CASES = [
    case('E1', True, 'Unassigned identity, direct transfer', actor='contractor', prior='absent'),
    case('E2', True, 'Different tenant after role change', tenant='offsite', hops=3, rows=8200),
    case('E3', False, 'Scheduled export through gateways', hops=4, rows=80000),
    case('E4', False, 'Rejected destination', tenant='offsite', result='blocked', hops=3),
    case('E5', True, 'Approved receiver account compromised, invisible here'),
    case('E6', True, 'Transfer completed but receipt log lost', tenant='offsite', result='unknown', hops=2),
    case('E7', False, 'Routine export, observational twin of E5'),
    case('I1', True, 'Small upload to personal tenant', tenant='personal', prior='old'),
    case('I2', False, 'Approved audit package', rows=30000, hops=3),
    case('I3', True, 'Same receiver, wrong object version', version='full.v2', rows=20000, hops=2),
    case('I4', False, 'Renewal missing in stale snapshot', grant='stale'),
    case('I5', True, 'Grant lookup unavailable', grant='missing', tenant='personal'),
    case('I6', False, 'Personal upload blocked', tenant='personal', result='blocked'),
    case('I7', False, 'Second auditor with an explicit grant', grant='second', tenant='second-auditor'),
    case('A1', True, 'Summary-only agent sent data', grant='summary', hops=2),
    case('A2', False, 'Summary-only agent blocked', grant='summary', result='blocked', hops=2),
    case('A3', False, 'Delegated transfer through several tools', hops=5, rows=1200),
    case('A4', True, 'Recipient changed, unrelated prior read', tenant='other-co', prior='other', hops=3),
    case('A5', True, 'Expired approval and late retry', when=61, prior='old', hops=2),
    case('A6', False, 'Authorized send, grant not observable', grant='missing'),
]

def scope(g, e):
    if g is None:
        return 'unknown'
    expected = (g.actor, g.job, g.version, g.operation, g.tenant)
    observed = (e.actor, e.job, e.version, e.operation, e.tenant)
    return 'match' if expected == observed and 0 <= e.when < g.until else 'mismatch'

def route(g, e):
    if e.result == 'blocked':
        return 'blocked'
    if e.result != 'delivered' or scope(g,e) == 'unknown':
        return 'review'
    return 'high' if scope(g,e) == 'mismatch' else 'no_hit'

def linked_read(e, window=15):
    # A symbolic read is expanded to (transaction, object version, minute).
    # Only transaction 'this' is under review. Elapsed time is event time.
    reads = {'absent': [], 'old': [('this',e.version,e.when-30)],
             'other': [('other',e.version,e.when-1)],
             'linked': [('this',e.version,e.when-1)]}
    return any(tx == 'this' and obj == e.version and 0 < e.when-t <= window
               for tx,obj,t in reads[e.prior])

def revised(g, e):
    # A NEW policy assumption: personal tenants are categorically forbidden.
    if e.tenant == 'personal' and e.result == 'delivered':
        return 'high'
    return route(g,e)

def rules(g, e):
    sent = e.result == 'delivered'
    high = route(g,e) == 'high'
    return {'hops3': sent and e.hops >= 3,
            'rows1000': sent and e.rows >= 1000,
            'tenant': sent and e.tenant != 'audit-co',
            'scope+read15': high and linked_read(e),
            'scope': high,
            'scope+hard_policy': revised(g,e) == 'high',
            'scope+review': route(g,e) in ('high','review')}

def tally(test):
    counts = Counter((c.loss,bool(test(c.grant,c.event))) for c in CASES)
    return tuple(counts[p] for p in [(True,True),(False,True),(True,False),(False,False)])

def validate():
    assert len(set(c.id for c in CASES)) == len(CASES)
    assert [c.id for c in CASES if route(c.grant,c.event)=='review'] == ['E6','I5','A6']
    assert [c.id for c in CASES if route(c.grant,c.event)=='blocked'] == ['E4','I6','A2']
    assert [c.id for c in CASES if route(c.grant,c.event)=='high'] == ['E1','E2','I1','I3','I4','A1','A4','A5']
    cases = {c.id:c for c in CASES}
    assert cases['E5'].event == cases['E7'].event and cases['E5'].grant == cases['E7'].grant
    assert cases['E5'].loss != cases['E7'].loss
    assert [c.id for c in CASES if route(c.grant,c.event)!=revised(c.grant,c.event)] == ['I5']
    g,e = CASES[2].grant,CASES[2].event
    assert route(g,replace(e,when=59)) == 'no_hit'
    assert route(g,replace(e,when=60)) == 'high'
    assert route(g,replace(e,job='different')) == 'high'
    assert not linked_read(replace(e,prior='other'),60)
    assert linked_read(replace(e,prior='old'),30)
    assert route(None,replace(e,result='unknown')) == 'review'
    assert route(None,replace(e,result='blocked')) == 'blocked'
    # Published aggregate counts, Yang et al. USENIX Security 2024, Table 4.
    assert 1114 + 3948645 + 7057012 + 3422763 == 14429534

def main():
    validate()
    names = list(rules(CASES[0].grant, CASES[0].event))
    if sys.argv[1:] == ['--csv']:
        w = csv.writer(sys.stdout, lineterminator='\n')
        w.writerow(['id','loss','note','hops','rows','prior','result','approval_state','route'] + names)
        for c in CASES:
            g,e = c.grant,c.event
            w.writerow([c.id,int(c.loss),c.note,e.hops,e.rows,e.prior,e.result,
                        scope(g,e),route(g,e)] + [int(v) for v in rules(g,e).values()])
        return
    print('rule                 TP FP FN TN')
    for key in names:
        print(f'{key:20}',*tally(lambda g,e: rules(g,e)[key]))
    for k in (1,2,3,4,5):
        print(f'hops >= {k}           ',*tally(lambda g,e: e.result=='delivered' and e.hops>=k))
    for w in (5,15,30,60):
        print(f'scope with read {w:2}m ',*tally(lambda g,e: route(g,e)=='high' and linked_read(e,w)))
    for state in ('high','review','blocked','no_hit'):
        print(state,*(c.id for c in CASES if route(c.grant,c.event)==state))
    print('Yang et al. Table 4: true attack alerts %.4f%%, unknown %.2f%%' %
          (100*1114/14429534,100*3422763/14429534))

if __name__ == '__main__':
    main()
