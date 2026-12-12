import json,sys,collections,re,unicodedata,difflib
d=json.load(open(sys.argv[1]))
al={}
for line in open(sys.argv[2]):
    o=json.loads(line); al[o['Q_id']]=o['aliases']
def norm(s):
    s=re.sub(r'\s*\([^)]*\)\s*$','',s)
    s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()
    return ' '.join(re.sub(r'[^a-z0-9 ]',' ',s).split())
c=collections.Counter()
for x in d:
    if x['type']!='compositional': continue
    c['n']+=1
    ev=x['evidences']; eid=x['evidences_id']; p1=ev[0][0]
    gold=list(dict.fromkeys(t for t,_ in x['supporting_facts']))
    if len(gold)!=2: continue
    a,b=gold
    ra=difflib.SequenceMatcher(None,norm(a),norm(p1)).ratio(); rb=difflib.SequenceMatcher(None,norm(b),norm(p1)).ratio()
    t1,t2=(a,b) if ra>=rb else (b,a)
    ctx={t:' '.join(s) for t,s in x['context']}
    p1txt=' '+norm(ctx[t1])+' '
    if ' '+norm(t2)+' ' in p1txt: c['p2title_in_p1']+=1; continue
    forms={norm(z) for z in al.get(eid[1][0],[])} - {''}
    if any(' '+f+' ' in p1txt for f in forms): c['p2alias_in_p1']+=1; continue
    toks=norm(t2).split()
    if toks and ' '+toks[-1]+' ' in p1txt: c['p2_lastname_only_in_p1']+=1; continue
    c['none']+=1
for k,v in c.items(): print(k,v,round(100*v/c['n'],1))
