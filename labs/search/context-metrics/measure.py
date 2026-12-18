"""Run on a disposable, isolated local lab node. No production access."""
import json
import re
import sys
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
from models import verify

ROOT = Path(__file__).resolve().parent
INDEX = 'lab-context-metrics-12'
URL = 'http://127.0.0.1:19279/'
corpus = json.loads((ROOT / '../retrieval-layer/corpus.json').read_text())
sections = {f"{s['doc_id']}#{s['section']}": s for s in corpus['sections']}
texts = {key: '\n'.join(s[k] for k in ('title','heading','text')) for key,s in sections.items()}
questions = [{'id':f's{i:02}', 'q':row['q'], 'labels':row['relevant']}
             for i,row in enumerate(corpus['queries'], 1)]
questions += [{'id':row['qid'], 'q':row['question'], 'labels':row['relevant'], 'must':row['must']}
              for row in json.loads((ROOT / '../rag-eval/questions.json').read_text())]


def es(path, body=None, method='POST'):
    data = None if body is None else json.dumps(body).encode()
    req = Request(URL+path, data, {'Content-Type':'application/json'}, method=method)
    try:
        with urlopen(req, timeout=90) as response:
            return json.load(response)
    except HTTPError as err:
        raise RuntimeError(err.read().decode()[:1400]) from err


class Model:
    def __init__(self, path):
        self.tok = Tokenizer.from_file(str(path/'tokenizer.json'))
        self.tok.enable_padding(pad_id=self.tok.token_to_id('<pad>'), pad_token='<pad>')
        options = ort.SessionOptions()
        options.intra_op_num_threads = 3
        self.session = ort.InferenceSession(str(path/'model.onnx'), options, providers=['CPUExecutionProvider'])

    def predict(self, batch):
        tokens = self.tok.encode_batch(batch)
        ids = np.array([t.ids for t in tokens], dtype=np.int64)
        if ids.shape[1] > 512:
            raise ValueError('Check token budget')
        mask = np.array([t.attention_mask for t in tokens], dtype=np.int64)
        feeds = dict(input_ids=ids, attention_mask=mask, token_type_ids=np.zeros_like(ids))
        out = self.session.run(None, {x.name:feeds[x.name] for x in self.session.get_inputs()})[0]
        if out.ndim == 2:
            return out[:,0]
        pooled = (out*mask[:,:,None]).sum(axis=1)/mask.sum(axis=1)[:,None]
        return (pooled/np.linalg.norm(pooled,axis=1,keepdims=True)).tolist()


def setup(vectors):
    es(INDEX, {'settings':{'number_of_shards':1,'number_of_replicas':0,'refresh_interval':'-1'},
               'mappings':{'properties':{'body':{'type':'text','analyzer':'nori'},
                                          'vector':{'type':'dense_vector','dims':384,'index':False}}}}, 'PUT')
    for key,vec in zip(texts,vectors,strict=True):
        es(INDEX+'/_create/'+key.replace('#','%23'),{'body':texts[key],'vector':vec},'PUT')
    es(INDEX+'/_refresh')
    assert es(INDEX+'/_count',method='GET')['count'] == len(texts)


def search(request):
    r = es(INDEX+'/_search', dict(size=10, _source=False, **request))
    assert not r['timed_out'] and not r['_shards']['failed']
    return [h['_id'] for h in r['hits']['hits']]


def lexical(q):
    return {'query': {'match': {'body': q['q']}}}


def rank_eval():
    requests = [{'id':q['id'],'request':lexical(q),
                 'ratings':[{'_index':INDEX,'_id':k,'rating':int(k in q['labels'])} for k in texts]}
                for q in questions if q['id'].startswith('s')]
    output = {}
    for metric in ['precision','recall','mean_reciprocal_rank','dcg']:
        params = {'k':3, 'normalize':True} if metric=='dcg' else {'k':3,'relevant_rating_threshold':1}
        res = es(INDEX+'/_rank_eval', {'requests':requests,'metric':{metric:params}})
        assert not res.get('failures') and len(res['details']) == len(requests)
        output[metric] = res['metric_score']
    return output


def measure(encoder, reranker):
    passages = ['passage: '+t for t in texts.values()]
    vectors = [v for i in range(0,len(passages),8) for v in encoder.predict(passages[i:i+8])]
    setup(vectors)
    try:
        rankings = {}
        for q in questions:
            vec = encoder.predict(['query: '+q['q']])[0]
            dense = {'query':{'script_score':{'query':{'match_all':{}},'script':{
                'source':"cosineSimilarity(params.q, 'vector') + 1.0",'params':{'q':vec}}}}}
            rrf = {'retriever':{'rrf':{'rank_constant':60,'rank_window_size':10,
                                      'retrievers':[{'standard':lexical(q)},{'standard':dense}]}}}
            orders = [search(r) for r in (lexical(q),dense,rrf)]
            pool = orders[-1]
            logits = reranker.predict([(q['q'],texts[x]) for x in pool])
            orders.append([pool[i] for i in np.argsort(-logits,kind='stable')])
            rankings[q['id']] = orders
        return {'rankings':rankings, 'rank_eval':rank_eval()}
    finally:
        es(INDEX,method='DELETE')


if __name__ == '__main__':
    root = Path(sys.argv[1])
    info = es('',method='GET')
    if info['cluster_name'] != 'notes-context-local':
        raise RuntimeError('Use only the named disposable lab cluster')
    verify(root)
    models = Model(root/'e5'), Model(root/'mm')
    for rep in [1,2]:
        result = measure(*models)
        result['version'] = info['version']['number']
        path = Path(f'run{rep}.json')
        path.write_text(json.dumps(result,ensure_ascii=False,indent=1)+'\n')
        print('Finished',path,result['rank_eval'],flush=True)
