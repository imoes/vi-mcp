"""Z1: why the form rule almost never fires (RESULT_Z1_form.md): the form errors of configuration S and the chooser's probabilities. Post hoc, spent sets. usage: form_diag.py"""
import sys,os,json,re,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
Z=os.path.expanduser('~/Dev/data/z1/')
sys.argv=['form_apply.py',Z+'form/form.pt',Z+'step1/rt/kin',Z,'/dev/null']
import form_apply as A
FC,Q=A.FC,A.Q
c=collections.Counter(); ex=[]
for n,d,pr in (('fresh3','f3/dev_fresh3_400.json','fresh3'),('fresh4','r3m4-3060/dev_fresh4_400.json','fresh4'),('fresh5','step1/dev_fresh5_400.json','fresh5'),('fresh6','fresh6/dev_fresh6_400.json','fresh6')):
    dev={q['_id']:q for q in json.load(open(Z+d))}
    for q in json.load(open(Z+f'askpipe/{pr}.json'))['questions']:
        x=dev[q['id']]; p,ok=q['S']
        if x['type'] not in('compositional','inference') or not p: continue
        g='right' if ok else 'wrong'
        r=A.last_relation(x)
        if r is None: c[(g,'no relation')]+=1; continue
        if r.startswith(FC.SKIP_REL): c[(g,'date/country/occupation')]+=1; continue
        ctx={t:' '.join(s) for t,s in x['context']}
        m=None
        for t in dict.fromkeys(t for t,_ in x['supporting_facts']):
            if t in ctx:
                m=re.search(r"(?<!\w)"+re.escape(p)+r"(?!\w)",ctx[t])
                if m: break
        tg=[set(Q.norm(v).split()) for v in A.rt.golds[q['id']]]; tp=set(Q.norm(p).split())
        form=(not ok) and any(a and tp and (a<=tp or tp<=a) for a in tg)
        if form: g='form error'
        if not m: c[(g,'not verbatim')]+=1; st='not verbatim'
        else:
            f=FC.family(ctx[t],m.start(),m.end())
            st='one form' if len(f)==1 else 'not a natural form' if not f else 'several forms'
            c[(g,st)]+=1
        if form:
            extra=''
            if st=='several forms':
                pr_=A.ch.prob(ctx[t],f,r); extra=[(a[0],round(b,2)) for a,b in zip(f,pr_)]
            ex.append((n,r,'gold',q['gold'],'| p',p,'|',st,extra))
for k,v in sorted(c.items()): print(v,k)
for e in ex: print(*e)
