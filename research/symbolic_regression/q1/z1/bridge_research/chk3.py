import json,sys,collections,re,unicodedata,random
d=json.load(open(sys.argv[1]))
al={}
for line in open(sys.argv[2]):
    o=json.loads(line); al[o['Q_id']]=o['aliases']
def norm(s):
    s=re.sub(r'\s*\([^)]*\)\s*$','',s)
    s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()
    return re.sub(r'[^a-z0-9 ]','',s).strip()
c=collections.Counter(); miss=[]
for x in d:
    if x['type']!='compositional': continue
    c['n']+=1
    ev=x['evidences']; eid=x['evidences_id']
    bridge=ev[0][2]; p1=ev[0][0]
    gold=list(dict.fromkeys(t for t,_ in x['supporting_facts']))
    if len(gold)!=2: c['gold_not_2']+=1; continue
    a,b=gold
    import difflib
    ra=difflib.SequenceMatcher(None,norm(a),norm(p1)).ratio(); rb=difflib.SequenceMatcher(None,norm(b),norm(p1)).ratio()
    t2 = b if ra>=rb else a
    if ra==rb: c['tie']+=1
    if bridge==t2: c['exact']+=1; continue
    if norm(bridge)==norm(t2): c['norm']+=1; continue
    names={norm(a) for a in al.get(eid[0][2],[])}
    if norm(t2) in names: c['alias_of_bridgeQID']+=1; continue
    c['nomatch']+=1; miss.append((bridge,t2))
for k,v in c.items(): print(k,v,round(100*v/c['n'],1))
random.seed(0)
for m in random.sample(miss,min(15,len(miss))): print(m)
