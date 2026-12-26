"""Validate saved role comparisons or use --capture in a copy without access*.json."""
import secrets
from check import trial, HERE, json, sys, docker

trial.DATA = {'a': ['a1','a2'], 'b': ['b1','b2']}
marker = 'EPHEMERAL_VALUE'
keys = {}


def as_reader(*args, **kw):
    # Only the curl input stream contains the generated password.
    if args[0] == 'exec' and 'input' in kw:
        url = args[-1]
        if '/_security/user/' in url:
            user = url.split('/')[-1]
            keys[user] = secrets.token_hex(24)
            kw['input'] = kw['input'].replace(marker, keys[user])
        if '/shared/_search' in url:
            user = url.split('=')[-1]
            kw['input'] = f'user = "{user}:{keys[user]}"\n'
    return docker(*args, **kw)


def sequence(request, run):
    request('GET', '')
    request('PUT', 'shared', {'settings': {'number_of_replicas': 0},
                             'mappings': {'properties': {'tenant': {'type': 'keyword'}}}})
    for tenant, ids in trial.DATA.items():
        for key in ids:
            request('PUT', 'shared/_doc/'+key, {'tenant': tenant})
    request('POST', 'shared/_refresh')
    for name in ('a','b','all'):
        rule = {'names': ['shared'], 'privileges': ['read']}
        if name != 'all':
            rule['query'] = {'term': {'tenant': name}}
        request('PUT', '_security/role/scope-'+name, {'indices': [rule]})
    for tag, name, roles in [('a','a',['a']), ('b','b',['b']),
                             ('extra','a',['a','all']), ('fixed','a',['a'])]:
        user = 'reader-'+name
        request('PUT', '_security/user/'+user,
                {'password': marker, 'roles': ['scope-'+s for s in roles]})
        request('GET', 'shared/_search?preference='+user, None, tag)


def verify(data, run):
    expected = []
    sequence(lambda *a: expected.append(list(a)), run)
    assert data['run'] == run and data['input'] == trial.DATA
    assert data['calls'][0][-1]['version']['number'] == '9.6.0'
    for call, want in zip(data['calls'], expected, strict=True):
        method, route, body, tag, status, result = call
        assert call[:4] == want+[None]*(4-len(want))
        assert status in (200, 201), (route, status, result)
        assert not result.get('_shards', {}).get('failed') and not result.get('timed_out')
        if tag:
            hits = result['hits']
            ids = sorted(h['_id'] for h in hits['hits'])
            assert hits['total'] == {'value': len(ids), 'relation': 'eq'}
            assert all(h['_source']['tenant'] == h['_id'][0] for h in hits['hits'])
            print(run, tag, ids)
            assert ids == (['a1','a2','b1','b2'] if tag=='extra' else
                           ['b1','b2'] if tag=='b' else ['a1','a2'])


trial.docker = as_reader
if __name__ == '__main__':
    if not __debug__ or sys.argv[1:] not in ([],['--capture']):
        raise SystemExit(__doc__)
    trial.sequence = sequence
    for run in (1,2):
        path = HERE / f'access{run}.json'
        if sys.argv[1:]:
            with path.open('x') as out:
                json.dump(trial.capture(run),out,ensure_ascii=False,indent=2)
                out.write('\n')
        verify(json.loads(path.read_text()),run)
