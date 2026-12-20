"""Check each search against the decimal input, independently of Painless."""
from decimal import Decimal, ROUND_HALF_UP
from math import isclose
from pathlib import Path
import json

if not __debug__:
    raise RuntimeError('Run with assertions enabled')

# Independent fixture expectations for positive ratios. Decimal input is deliberate.
CASES = ('0.8123','0.8132','0.8144','0.8145','0.8149','0.8150','0.819',None)


def whole(v):
    return int(v.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def verify(result, run):
    assert result['run']==run
    calls=result['calls']
    assert len(calls)==12 and all(row[4] in (200,201) for row in calls)
    assert calls[0][-1]['version']['number']=='9.6.0'
    assert calls[1][2]['mappings']['properties']['scaled']=={'type':'scaled_float','scaling_factor':1000}
    assert calls[1][2]['mappings']['properties']['raw']=={'type':'double'}
    assert calls[10][-1]['_shards']['failed']==0
    last=calls[-1][-1]
    assert last['hits']['total']=={'value':8,'relation':'eq'} and len(last['hits']['hits'])==8
    assert not last['timed_out'] and last['_shards']['failed']==0
    assert last['aggregations']=={'scaled_pct':{'value':7},'raw_pct':{'value':7}}
    print('run', run, 'input, scaled doc value, rounded raw, rounded scaled')
    for i,(text,hit) in enumerate(zip(CASES,last['hits']['hits'])):
        fields=hit['fields']
        expected={'position':i}
        assert fields['position']==[i] and calls[2+i][-1]['result']=='created'
        if text is not None:
            value=Decimal(text)
            expected.update(raw=float(value),scaled=float(value))
            scaled=value.quantize(Decimal('0.001'),rounding=ROUND_HALF_UP)
            assert fields['raw']==[float(value)]
            assert isclose(fields['scaled'][0],float(scaled),abs_tol=1e-15,rel_tol=0)
            assert fields['raw_pct']==[whole(value*100)]
            assert fields['scaled_pct']==[whole(scaled*100)]
            print(text, scaled, fields['raw_pct'][0], fields['scaled_pct'][0])
        else:
            assert fields=={'position':[i]}
        assert calls[2+i][2]==expected


if __name__=='__main__':
    for run in (1,2):
        verify(json.loads(Path(__file__).with_name(f'run{run}.json').read_text()),run)
