"""Check saved probes. Run with --capture in a copy without additional*.jsonl to rerun."""
import hashlib, sys, json
from pathlib import Path
LOG = Path(__file__).resolve().parent
sys.path.insert(0,str(LOG.parent/'reader'/'transfer'))
import evaluate as e
q=[
('Y','사전 변경 뒤 누락된 ID의 색인 기록과 현재 질의 분석 결과부터 확인해야 하나요?','After the dictionary change, should the operator first check the missing ID’s stored terms against the current query analysis?'),
('N','같은 구문 질의로 누락된 ID가 여전히 나오지 않아도 별칭을 전환해도 되나요?','Can I switch the alias if the same phrase query still fails to return the missing ID?'),
('U','색인 당시의 기록이 없습니다. 사전 변경이 누락 원인이었나요?','The original indexing records are missing. Was the dictionary change the cause of the miss?')]
original=e.tasks
def tasks(explain,holdout):
 for s,l,p,_,_ in original(explain,holdout):
  if s=='search/04-korean-analysis.md':
   for y,ko,en in q:
    prompt=p.rsplit('\n\n',1)[0]+'\n\n'+(ko if l=='ko' else en)
    yield s,l,prompt,hashlib.sha256(prompt.encode()).hexdigest(),y
e.tasks=tasks
for ex in (False,True):
 f=LOG/('additional'+str(ex)+'.jsonl')
 if sys.argv[1:]==['--capture']:
  if f.exists():raise FileExistsError(f)
  e.run(f,ex,False)
 for (s,l,p,h,y),line in zip(tasks(ex,False),f.read_text().splitlines(),strict=True):
  r=json.loads(line)
  assert r['hash']==h and r['slug']==s and r['lang']==l
  print(l,y,r['answer'],r.get('text',''),flush=True)
