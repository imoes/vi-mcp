"""After the count: independent check of the programs (clingo, own translation) and structural overlap with the earlier sets."""
import json, re, random, itertools, collections, clingo
import sys
Z=sys.argv[1].rstrip('/')+'/'; R=Z+'l3_fresh_20270102/'  # usage: semantic_check.py DATA_DIR
def load(p):
    g={'__name__':'blind_tasks'}; exec(compile(open(p).read(),p,'exec'),g); return g
F=load(Z+'z2f_measure/tasks/blind_tasks.py'); T=F['TASKS']
def split(text):
    for l in text.strip().splitlines():
        l=l.strip()
        if l: h,_,b=l.partition('<='); yield h.strip(),[x.strip() for x in b.split('&')] if b else []
def atom(a):
    m=re.fullmatch(r'(\w+)\((.*)\)',a); assert m,a; return m[1],[x.strip() for x in m[2].split(',')]
def lp(text,tag):
    out=[]; heads={atom(h)[0] for h,_ in split(text)}
    def f(a): n,x=atom(a); return f"{tag+n if n in heads else n}(W,{','.join(x)})"
    for h,b in split(text):
        body=[]
        for l in b:
            m=re.fullmatch(r'\((.+) != (.+)\)',l)
            body.append(f'{m[1]}!={m[2]}' if m else 'not '+f(l[1:].strip()) if l[0]=='~' else f(l))
        out.append(f(h)+':-'+','.join(body)+'.')
    return '\n'.join(out)
def differ(t,prog,worlds):
    v=T[t]; facts=''.join(f'{n}({i},{",".join(x)}).' for i,w in enumerate(worlds) for n,x in map(atom,filter(None,w.splitlines())))
    ph={atom(h)[0] for h,_ in split(prog)}
    s=facts+'\n'+lp(v['REFERENCE'],'r_')+'\n'+lp(prog,'s_')+'\n'
    for a,n in v['answers'].items():
        assert a in ph; X=','.join(f'X{i}' for i in range(n)); s+=f'bad(W):-r_{a}(W,{X}),not s_{a}(W,{X}). bad(W):-s_{a}(W,{X}),not r_{a}(W,{X}).\n'
    c=clingo.Control(['--warn=none'],logger=lambda *a:None); c.add('base',[],s+'#show bad/1.'); c.ground([('base',[])])
    with c.solve(yield_=True) as h:
        m=[len(x.symbols(shown=True)) for x in h]; assert len(m)==1; return m[0]
rnd=random.Random(20270102); tot=collections.Counter(); wrong=[]
for t in T:
    allw=F['verify_worlds'](t); W=rnd.sample(allw,min(600,len(allw)))+[F['world_text'](t,rnd,True) for _ in range(150)]
    for arm in ('l3','p'):
        progs=collections.Counter()
        for d in range(10):
            try: r=json.load(open(f'{R}{arm}/z2f/{t}_{d}.json'))
            except FileNotFoundError: continue
            if r['solved'] and r['evals']<15100: progs[r['program']]+=1
        for p,c in progs.items():
            n=differ(t,p,W); tot[arm,'ok' if n==0 else 'WRONG']+=c; tot[arm,'distinct']+=1
            if n: wrong.append((arm,t,c,n,len(W),p))
print('solved runs checked',dict(tot)); print('wrong',wrong)
# positive control: a damaged program must be noticed
t='z2b01_atelier'; print('control (one literal dropped) differs on',differ(t,T[t]['REFERENCE'].split(' & ')[0],[F['world_text'](t,rnd,True) for _ in range(50)]),'of 50 worlds')
def canon(v):
    rules=[(atom(h),[(l[0]=='~',atom(l.lstrip('~').strip())) if l[0]!='(' else ('ne',re.findall(r'\w+',l)) for l in b]) for h,b in split(v['REFERENCE'])]
    pr={}
    for h,b in rules:
        for n,x in [h]+[l[1] for l in b if l[0]!='ne']: pr[n]=('a' if n in v['answers'] else 'i' if n in v['inputs'] else 'h',len(x))
    gr=collections.defaultdict(list); [gr[k].append(n) for n,k in sorted(pr.items())]; ks=sorted(gr); best=None
    for pm in itertools.product(*(itertools.permutations(gr[k]) for k in ks)):
        nm={n:f'{k[0]}{k[1]}_{i}' for k,g in zip(ks,pm) for i,n in enumerate(g)}; out=[]
        for h,b in rules:
            vs=sorted({x for n,a in [h]+[l[1] for l in b if l[0]!='ne'] for x in a if x[0].isupper()}|{x for l in b if l[0]=='ne' for x in l[1]})
            def one(q):
                m=dict(zip(vs,(f'V{i}' for i in q))); g=lambda a:tuple(m.get(x,'c') for x in a)
                return (nm[h[0]],g(h[1]),tuple(sorted(('!=',tuple(sorted(g(l[1])))) if l[0]=='ne' else (('~' if l[0] else '')+nm[l[1][0]],g(l[1][1])) for l in b)))
            out.append(min(one(q) for q in itertools.permutations(range(len(vs)))))
        o=tuple(sorted(out)); best=o if best is None or o<best else best
    return best
new={t:canon(v) for t,v in T.items()}; med=json.load(open(Z+'l3_fresh_score_20270102/l3_fresh.json'))['task_medians']['L3']
print('distinct structures inside z2f',len(set(new.values())),'of',len(new)); seen=set()
for nm,p in (('z2b','w2n_stage2_gp2'),('z2h','w2n_hard_gp2')):
    O=load(Z+p+'/blind_tasks.py')['TASKS']; old={}
    for t,v in O.items(): old.setdefault(canon(v),t)
    hit={t:old[c] for t,c in new.items() if c in old}; seen|=set(hit); print('same structure as a task of',nm,len(hit),'of 40; covered among them',sum(med[t]<15100 for t in hit)); print('  ',hit)
    print('   structures inside',nm,len(set(old)),'of',len(O))
print('in neither',40-len(seen),'covered',sum(med[t]<15100 for t in new if t not in seen),[ (t,med[t]<15100) for t in new if t not in seen])
