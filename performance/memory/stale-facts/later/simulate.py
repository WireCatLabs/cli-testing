#!/usr/bin/env python3
"""The first sketch of the rule, in Python over the simple check's records: the hits an agent read, with and without
`later`. It is looser than what shipped (one shared term held by up to 3 records, word pairs counted).

    python3 simulate.py <simple-check folder> <out folder>   # writes plain2.json and rich2.json
"""
import json,re,sys
from datetime import datetime,timedelta
sys.path.insert(0, sys.argv[1])
import check
OUT=sys.argv[2]
recs=sorted(check.corpus()+check.chain_records(),key=lambda r:r['timestamp'])
byid={r['id']:r for r in recs}
STOP=set("i the a an sms from to calendar event note dear mr mrs ms reply let sorry urgent sure okay ok brother honey got just yes no hi hello see meet take received can what we my your our it this that tonight today tomorrow yesterday been has have will with for and created".split())
MONTHS=set("january february march april may june july august september october november december monday tuesday wednesday thursday friday saturday sunday".split())
body=lambda r:r['text'].split('\n',1)[-1]
def toks(t):
  w=[x.lower() for x in re.findall(r"[A-Za-z][A-Za-z0-9]*|\d[\w]*",t)]
  return [x for x in w if x not in STOP|MONTHS and not re.fullmatch(r'\d{1,2}|20\d\d',x)]
def terms(t):
  w=toks(t); return set(x for x in w if len(x)>3 or any(c.isdigit() for c in x))|{a+' '+b for a,b in zip(w,w[1:])}
df={}
for r in recs:
  for w in terms(body(r)): df[w]=df.get(w,0)+1
def chat(r):
  m=re.match(r"SMS from (.+?) to (.+?) \(",r['text']); return frozenset(m.groups()) if m else None
ts=lambda r:datetime.fromisoformat(r['timestamp'].replace('Z','+00:00'))
def later(key, asked, skip):
  o=byid.get(key)
  if not o: return []
  rare={w for w in terms(body(o)) if df[w]<=3}
  out=[]; nchat=0
  for r in recs:
    if r['timestamp']<=o['timestamp'] or ts(r)-ts(o)>timedelta(days=30) or r['timestamp'][:10]>asked or r['id'] in skip: continue
    shared=terms(body(r))&rare; same=chat(o) and chat(r)==chat(o)
    if same and nchat<1: nchat+=1; out.append(r)
    elif shared and len(shared)>=1: out.append(r)
  return [{"timestamp":r['timestamp'],"excerpt":body(r)[:200]} for r in out[:2]]
w=check.store()
qs={q['id']:q for q in json.load(open('queries.json'))}
plain=[];rich=[]
ASK={'R4a':'2025-06-05','R10a':'2025-08-08','R8a':'2025-04-12','C3a':'2025-04-03','C8a':'2025-10-10'}
for qid in ASK:
  hits=w.raw(qs[qid]['text'],10)
  def fmt(h,extra):
    d={"kind":h['kind'],"title":h.get('title'),"timestamp":h['timestamp'],"excerpt":h.get('excerpt')}
    if extra and hits.index(h)<5:
      l=later(h['_key'],ASK[qid],{x['_key'] for x in hits})
      if l: d["later"]=l
    return d
  plain.append({"question":qs[qid]['text'],"hits":[fmt(h,False) for h in hits]})
  rich.append({"question":qs[qid]['text'],"hits":[fmt(h,True) for h in hits]})
  print(qid, qs[qid]['text'], 'later on', sum(1 for h in rich[-1]['hits'] if 'later' in h),'of 10 hits')
json.dump(plain,open(OUT+'/plain2.json','w'),ensure_ascii=False,indent=1)
json.dump(rich,open(OUT+'/rich2.json','w'),ensure_ascii=False,indent=1)
