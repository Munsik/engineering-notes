from pathlib import Path
import sys, json
sys.path.insert(0, str(Path(__file__).resolve().parent.parent/'forecast-and-limits'))
import trial

def sequence(call, run):
    call('GET','')
    call('GET','_license')
    call('PUT','events',{'mappings':{'properties':{
        '@timestamp':{'type':'date'},'log.level':{'type':'keyword'},
        'user':{'type':'integer'}}}})
    rows=[('00:00:00','ERROR',1),('00:14:59','INFO',2),
          ('00:15:00','ERROR',3),('00:15:01','ERROR',4)]
    def bulk(ids, bad):
        lines=[]
        for i in ids:
            time,level,user=rows[i]
            lines.extend([{'index':{'_id':str(i)}},
                          {'@timestamp':'2026-01-01T'+time+'Z','log.level':level,
                           'user':'pending' if i==1 and bad else user}])
        call('POST','events/_bulk?refresh=true',''.join(json.dumps(x)+'\n' for x in lines))
    bulk(range(4),True)
    query='FROM events | WHERE @timestamp >= "2026-01-01T00:00:00Z"'
    for retry in (False,True):
        if retry:
            bulk([1],False)
        call('POST','events/_search',{'query':{'match_all':{}},'size':10})
        for upper in ('',' AND @timestamp < "2026-01-01T00:15:00Z"'):
            call('POST','_query',{'query':query+upper+' | STATS total = COUNT(*), errors = COUNT(*) WHERE log.level == "ERROR"'})

def check(data,n):
    expected=[]
    sequence(lambda *args:expected.append(list(args)),n)
    calls=data['calls']
    assert data['run']==n and len(calls)==len(expected)
    for c,a in zip(calls,expected):
        assert c[:len(a)]==a and c[4]==200
    r=[c[-1] for c in calls]
    assert r[0]['version']['number']=='9.6.0' and r[1]['license']['type']=='trial'
    for j,ids in [(3,[0,1,2,3]),(7,[1])]:
        assert r[j]['errors']==(j==3)
        assert [(int(x['index']['_id']),x['index']['status']) for x in r[j]['items']]==[(i,400 if j==3 and i==1 else 201) for i in ids]
    for j,ids in [(4,[0,2,3]),(8,[0,1,2,3])]:
        assert not r[j]['_shards']['failed']
        assert sorted((int(h['_id']),h['_source']['user']) for h in r[j]['hits']['hits'])==[(i,i+1) for i in ids]
    for j,pair in [(5,[3,3]),(6,[1,1]),(9,[4,3]),(10,[2,1])]:
        assert r[j]['is_partial'] is False and r[j]['values']==[pair],r[j]
    print(n,[r[i]['values'] for i in [5,6,9,10]])

if __name__=='__main__':
    assert sys.argv[1:] in ([],['--capture'])
    trial.sequence=sequence
    trial.DATA='Synthetic UTC events in the bulk request bodies'
    for n in [1,2]:
        path=Path(__file__).with_name(f'run{n}.json')
        if sys.argv[1:]:
            data=trial.capture(n)
            with path.open('x') as f:
                print(json.dumps(data,indent=2),file=f)
        check(json.loads(path.read_text()),n)
