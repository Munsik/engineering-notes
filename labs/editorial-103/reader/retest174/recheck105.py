"""Repeat only the questions whose source passage changed. Reuse requires an identical prompt."""
import json
import sys
from pathlib import Path
import passages

HERE=Path(__file__).resolve().parent
SOURCE="5cb1982d409cdab756e31f6e0a2eebfbe4c9bb65"

def revised():
    original=list(passages.inputs())
    assert len(original)==24
    old=passages.REVISION
    title=passages.QUESTIONS[4][1]
    try:
        passages.REVISION=SOURCE
        passages.QUESTIONS[4]=(passages.QUESTIONS[4][0],("persistent queue(PQ)의 디스크 용량",title[1]),passages.QUESTIONS[4][2])
        current=list(passages.inputs())
    finally:
        passages.REVISION=old
        passages.QUESTIONS[4]=(passages.QUESTIONS[4][0],title,passages.QUESTIONS[4][2])
    return [(idx,b) for idx,(a,b) in enumerate(zip(original,current,strict=True)) if a[3]!=b[3]]

def main():
    delta=revised()
    print("Changed questions",len(delta),[i for i,_ in delta])
    if sys.argv[1:]==['--count']:
        return
    for n in (1,2):
        out=HERE/f'clarification-{n}.ndjson'
        if sys.argv[1:]==['--collect']:
            passages.collect(out,[x for _,x in delta])
        old=[json.loads(t) for t in (HERE/f'passages-{n}.ndjson').read_text().splitlines()]
        for (i,(slug,lang,_,h,answer)),raw in zip(delta,out.read_text().splitlines(),strict=True):
            r=json.loads(raw)
            assert (r['slug'],r['lang'],r['prompt_sha256'])==(slug,lang,h)
            assert r['model_digest']==old[i]['model_digest'] and r['stop']=='stop'
            print(n,i,lang,answer,r['answer'].splitlines()[-1].strip(' .-*'))
    print('identical', (HERE/'clarification-1.ndjson').read_bytes()==(HERE/'clarification-2.ndjson').read_bytes())

if __name__=='__main__':
    main()
