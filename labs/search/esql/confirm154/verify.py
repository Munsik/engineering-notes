"""Verify request bytes and independently check outcomes. No Docker or network access."""
import argparse
from collections import Counter
import gzip
from itertools import zip_longest
import json
from pathlib import Path
import re
from math import isfinite

from protocol import (HERE, META, RUNS, VERSIONS, check, compact, digest, inspect_environment,
                      protocol, provenance, status_for)


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def trace(folder, version):
    rows, elapsed, warnings = {}, {}, []
    with gzip.open(folder / 'http.jsonl.gz', 'rt', encoding='utf-8') as f:
        for n, (line, item) in enumerate(zip_longest(f, protocol(version)), 1):
            check(line is not None and item is not None, ('trace length', n))
            tag, method, path, body = item
            sample = json.loads(line)
            raw = isinstance(body, str)
            kind = 'application/x-ndjson' if raw else 'application/json'
            wire = body if raw or body is None else compact(body)
            check(tag not in rows and (sample['n'], sample['tag'], sample['method'], sample['path'],
                  sample['kind'], sample['body']) == (n, tag, method, path, kind, wire), ('request', tag))
            check(sample['end_ns'] >= sample['start_ns'] and sample['utc'], ('clock', tag))
            elapsed[tag] = sample['end_ns'] - sample['start_ns']
            check(sample['status'] == status_for(tag, version), ('status', tag))
            if sample['warning']:
                warnings.append(tag)
            r = rows[tag] = json.loads(sample['response'])
            if sample['status'] == 400:
                err = r.get('error', {})
                boundary = 'LIMIT' if tag.endswith('after_limit') else 'STATS'
                reason = str(err.get('reason','')).upper()
                check(err.get('type') == 'verification_exception' and 'MATCH' in reason
                      and boundary in reason, ('wrong rejection',tag,reason))
                continue
            check(not any(r.get(k) for k in ('error', 'errors', 'timed_out')), ('failed', tag))
            check(r.get('acknowledged', True) and r.get('_shards', {}).get('failed', 0) == 0, tag)
            if path.split('?')[0].endswith('/_search'):
                check(r['timed_out'] is False and r['_shards']['total'] == r['_shards']['successful'] == 1
                      and r['took'] >= 0, ('incomplete search', tag))
            if raw:
                items = r['items']
                check(len(items) == len(body.splitlines()) // 2 and r['errors'] is False and
                      all(v['create']['status'] == 201 for v in items), ('bulk', tag))
            if path.startswith('/_query'):
                check(r.get('is_partial') is False and r['took'] >= 0, ('partial or unknown',tag))
                names = [c['name'] for c in r['columns']]
                check(names and len(names)==len(set(names)) and
                      all(len(a)==len(names) for a in r['values']), ('shape',tag))
    return rows, elapsed, warnings


def columns(rows, tag):
    result=rows[tag]
    names=[c['name'] for c in result['columns']]
    return [dict(zip(names,row)) for row in result['values']]


def total(rows, tag):
    values=columns(rows, tag)
    check(len(values)==1 and set(values[0])=={'n'} and type(values[0]['n']) is int, tag)
    return values[0]['n']


def exact(rows, tag, index, expected, scores=False):
    records=columns(rows,tag)
    ids=[r['_id'] for r in records]
    check(Counter(ids)==Counter(expected) and len(ids)<200, ('membership',tag,ids))
    check(all(r['_index']==index for r in records),('index',tag))
    if scores:
        check(all(isfinite(r['_score']) and r['_score']>0 for r in records),('score',tag))
    return sorted(ids)


def types(rows):
    for prefix,index,typ in [('only','esql154-matchonly','match_only_text'),
                             ('text','esql154-text','text')]:
        mapping=rows[prefix+'.mapping'][index]['mappings']['properties']
        check(mapping['message']['type']==typ and
              mapping['host']['properties']['name']['type']=='text',('mapping',prefix))
        if typ=='text':
            check(mapping['message']['fields']['keyword']['ignore_above']==256, 'dynamic keyword')
    for prefix,index in [('runtime','esql154-runtime'),('scope','esql154-scope')]:
        mapping=rows[prefix+'.mapping'][index]['mappings']['properties']
        svc=mapping['svc'] if prefix=='runtime' else mapping['service']['properties']['name']
        check(mapping['message']['type']=='text' and svc['type']=='keyword',prefix)


def semantic(rows):
    types(rows)
    decisions={}
    for tag,ids in [('message','BC'), ('replace','AC'), ('restore','BC'), ('add','C'),
                    ('reset','BC'), ('combined','ABC'), ('prefilter','AC'), ('unfiltered','ABC')]:
        decisions[tag]=exact(rows,'scope.'+tag,'esql154-scope',ids)
        check(total(rows,'count.'+tag)==len(ids),('aggregate',tag))
    for name,index in [('text','esql154-text'),('only','esql154-matchonly')]:
        for label,ids in [('like','a'),('and','abcd'),('phrase','ac'),('restore','a')]:
            exact(rows,'a.'+name+'.'+label,index,ids)
        for label in ('plain','score','eval'):
            exact(rows,'f.'+name+'.'+label,index,'abcde',label=='score')
    for label,ids in [('partial',''),('full','a'),('upper',''),('lower','a')]:
        exact(rows,'f.'+label,'esql154-text',ids)
    for label,n in [('indexed',1),('keyword',0),('entire',1),('text',1),('negative',0),('restore',0)]:
        check(total(rows,'h.'+label)==n,('runtime',label))
    return decisions


def operators(rows):
    evidence={}
    for label,ids in [('raw','ae'),('level','acd'),('range','ac'),('cidr','ab'),
                      ('prefix','ace'),('lower','abe'),('concat','ae'),('restore','ae')]:
        exact(rows,'b.ids.'+label,'esql154-filter',ids)
        a,b='b.count.'+label,'b.profile.'+label
        check(total(rows,a)==total(rows,b)==len(ids),('profile count',label))
        ops={x['operator'].split('[')[0] for driver in rows[b]['profile']['drivers']
                                      for x in driver['operators']}
        check(ops,('empty plan',label))
        evidence[label]=sorted(ops)
    return evidence


def window(rows):
    # Independent ledger. No query construction helper is used to calculate expected outcomes.
    sizes={'h01':1,'h02':2,'h03':3,'h04':3,'h05':4,'h06':5,'h07':6,'h08':7,
           'h09':8,'h10':9,'h11':10,'h12':11,'h13':12}
    ids={f'{host}-{j:02d}' for host,n in sizes.items() for j in range(n)}
    check(len(ids)==81,'ledger')
    exact(rows,'d.ids','esql154-facts',ids|{'p','c','i','m'})
    keep=['row_key','@timestamp','host.name','log.level']
    expected=[(f'h13-{j:02d}',f'2026-11-29T10:00:00.{j+70:03d}Z','h13','ERROR')
              for j in range(11,1,-1)]
    sizes_bytes={}
    for key in ('full','four','five','restore'):
        tag='c.'+key
        values=columns(rows,tag)
        want=expected[:5] if key=='five' else expected
        check([tuple(row[k] for k in keep) for row in values]==want,('projection',key))
        fields=set(values[0])
        check(fields>set(keep) if key=='full' else fields==set(keep),('columns',key))
        sizes_bytes[key]=len(json.dumps(rows[tag],ensure_ascii=False).encode('utf-8'))
    for key in ('case','where','restore'):
        a=columns(rows,'d.'+key)
        groups=[(r['service.name'],r['total'],r['errors'],r['warns']) for r in a]
        check(groups==[('auth',2,0,0),('cart',38,37,1),('payment',45,44,1)],('groups',key,groups))
    result={}
    for key in ('closed_open','drop_start','add_end','restore'):
        current=ids.copy()
        counts=sizes.copy()
        if key=='drop_start':
            current.remove('h03-00')
            counts['h03']-=1
        if key=='add_end':
            current.add('upper')
            counts['other']=1
        order=sorted(counts.items(),key=lambda x:(-x[1],x[0]))
        exact(rows,'e.ids.'+key,'esql154-facts',current)
        response=rows['e.dsl.'+key]
        matches=response['hits']
        check(matches['total']=={'value':len(current),'relation':'eq'},key)
        check(Counter(h['_id'] for h in matches['hits'])==Counter(current)
              and all(h['_index']=='esql154-facts' for h in matches['hits']),('dsl hits',key))
        agg=response['aggregations']['by_host']
        check(agg['doc_count_error_upper_bound']==0 and
              agg['sum_other_doc_count']==sum(n for h,n in order[10:]),('terms tail',key))
        dsl=[(b['key'],b['doc_count']) for b in agg['buckets']]
        esql=[(r['host.name'],r['c']) for r in columns(rows,'e.rank.'+key)]
        check(dsl==esql==order[:10],('ordered groups',key,dsl,esql))
        result[key]=[len(current),esql]
    return sizes_bytes,result


def parsing(rows):
    ok=('GET','/p','200','31','uma')
    fail=('POST','/cart','503','7','jin')
    bad=('GET','/p','BAD','31','uma')
    empty=(None,)*5
    for label in ('dissect','grok','restore'):
        values=columns(rows,'g.fields.'+label)
        fields={r['row_key']:tuple(r[k] for k in ('verb','path','st','dur','u')) for r in values}
        check(len(values)==4 and fields=={'ok':ok,'fail':fail,'bad':empty if label=='grok' else bad,
                                         'other':empty},('parse',label,fields))
        check(total(rows,'g.count.'+label)==(2 if label=='grok' else 3),label)


def plural(rows,version):
    if version!='9.6.0':
        return {}
    observed={}
    for analyzer,token in [('standard','pools'),('english','pool')]:
        tokens=[x['token'] for x in rows['i.tokens.'+analyzer]['tokens']]
        check(tokens==[token],('analyze',analyzer,tokens))
        for case in ('literal','field','same'):
            for term in ('pool','pools'):
                tag='i.'+case+'.'+analyzer+'.'+term
                value=total(rows,tag)
                check(value in (0,1),('analyzer result',tag))
                observed[tag]=value
    return observed


def verify_one(folder, version, seq, image):
    meta = read(folder / 'node.json')
    check(meta['image'] == image and meta['version'] == version and meta['run'] == seq, 'run metadata')
    check({'--pull=never', '--cpus=1', '--memory=2600m', '127.0.0.1::9200',
           'cluster.name=' + meta['cluster']} <= set(meta['opts']), 'container settings')
    check(read(folder / 'removed.json')['removed'] is True, 'missing cleanup')
    ready = [json.loads(x) for x in (folder / 'ready.jsonl').read_text().splitlines()]
    check(ready[-1][1:] == [200, True] and all(r[2] is False for r in ready[:-1]), 'initialization')
    rows, elapsed, warnings = trace(folder, version)
    first, last = [{k: rows[stage + '.' + k] for k in META} for stage in ('start', 'end')]
    uid = inspect_environment(first, version, meta['cluster'])
    check(uid == inspect_environment(last, version, meta['cluster']), 'identity')
    check(first['version']['version'] == last['version']['version'], 'build identity')
    return uid, {'file': folder.name, 'build': first['version']['version']['build_hash'],
                 'startup_attempts': len(ready), 'http_records': len(rows), 'warnings': warnings,
                 'ids':semantic(rows), 'operators':operators(rows), 'analyzer':plural(rows,version),
                 'parsing':parsing(rows) or 'checked', 'projection_bytes_and_ranks':window(rows),
                 'plain_ms':{tag:[r['took'],round(elapsed[tag]/1e6,6)] for tag,r in rows.items()
                        if 'took' in r and tag.startswith(('b.count.','c.','d.','e.','g.'))}}


def verify(root):
    start = read(root / 'start.json')
    check(provenance() == start['pins'], 'protocol or source digest changed')
    wanted = read(root / 'manifest.json')['sha256']
    files = {p.relative_to(root).as_posix(): digest(p) for p in sorted(root.rglob('*'))
             if p.is_file() and p != root / 'manifest.json'}
    check(files == wanted, 'artifact manifest')
    ids, outcomes = set(), {}
    for v, n in RUNS:
        meta = start['images'][v]
        check(meta['tag'] == 'docker.elastic.co/elasticsearch/elasticsearch:' + v and
              re.fullmatch(r'sha256:[0-9a-f]{64}', meta['id']), 'image tag or ID')
        uid, current = verify_one(root / f'{v}-{n}', v, n, meta['id'])
        check(uid not in ids, 'cluster reused')
        ids.add(uid)
        outcomes[v, n] = current
        print(json.dumps(current, indent=2))
    for v in VERSIONS:
        a, b = outcomes[v, 1], outcomes[v, 2]
        for key in ('build','http_records','ids','analyzer','parsing'):
            check(a[key]==b[key],('different outcomes, hold',v,key))
        check(a['projection_bytes_and_ranks'][1]==b['projection_bytes_and_ranks'][1],('rank',v))
        print(json.dumps({'version':v, 'same_operators':a['operators']==b['operators'],
              'bytes_B_minus_A':{k:b['projection_bytes_and_ranks'][0][k]-n
                  for k,n in a['projection_bytes_and_ranks'][0].items()},
              'server_client_ms_B_minus_A':{k:[round(y-x,6) for x,y in zip(t,b['plain_ms'][k])]
                  for k,t in a['plain_ms'].items()}},sort_keys=True))
    check(outcomes['9.5.7',1]['ids']==outcomes['9.6.0',1]['ids'],'scope')
    print('Four distinct nodes checked. Review warnings, analyzer results, operator changes and scope.')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=HERE/'captures')
    verify(parser.parse_args().output)
