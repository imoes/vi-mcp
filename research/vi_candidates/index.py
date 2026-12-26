"""Batch candidate retrieval over already authorized knowledge rows. No gold input."""
from collections import Counter, defaultdict
from math import log
from research.vi_roles.roles import words, actions, symbols, compile_rule

def retrieve(records, queries, limit=30):
    """records = iterable of (opaque ID, group, title text, content, tags).
    Build sparse postings only for terms in this query batch. Group after scoring.
    """
    if not queries or limit < 1:
        raise ValueError('queries and positive limit required')
    needs=[words(q) for q in queries]
    vocab=set.union(*needs)
    postings=defaultdict(list)
    meta=[]
    total=0
    import re
    tokenizer=re.compile(r'[^\W_]+')
    for oid,page,text,body,tags in records:
        raw=text+' '+body
        tokens=tokenizer.findall(raw.casefold())
        length=len(tokens)
        total+=length
        counts=Counter(t for t in tokens if t in vocab)
        entity,act,scope,topic,title,short=symbols(text,tags)
        features=(entity,scope,topic,title,short)
        terms=counts.keys() | (vocab & (entity|scope|topic))
        j=len(meta)
        meta.append((oid,page,length,act))
        for term in terms:
            postings[term].append((j,counts[term],*(term in group for group in features)))
    n=len(meta)
    average=total/max(n,1) or 1
    # Evaluate on all four truth assignments once via VI logic.
    order=compile_rule(('coverage','title'))
    def matched(flags):
        return order([frozenset(),flags])[0]==1
    truth={(a,b):matched(frozenset(k for k,v in [('coverage',a),('title',b)] if v))
           for a in (False,True) for b in (False,True)}
    for q in needs:
        bm=defaultdict(float)
        score=defaultdict(float)
        coverage=Counter()
        titles=set()
        verbs=actions(q)
        for word in sorted(q):
            rows=postings[word]
            df=sum(t[1]>0 for t in rows)
            idf=log((n+1)/(df+.5))
            role_idf=log((n+1)/(len(rows)+.5))
            for j,tf,e,s,t,h,short in rows:
                if tf:
                    bm[j]+=idf*tf*2.2/(tf+1.2*(.25+.75*meta[j][2]/average))
                score[j]+=role_idf*(1.2*e+.6*s+.6*t+.7*h)
                coverage[j]+=short
                if h:titles.add(j)
        for j in score:
            score[j]=(score[j]+bm.get(j,0))*(1+.1*bool(verbs & meta[j][3])
                          +.2*truth[2*coverage[j]>=len(q),j in titles])
        def top(values):
            hits={}
            for j in sorted(values,key=lambda i:(-values[i],meta[i][0])):
                oid,page=meta[j][:2]
                if values[j]>0:hits.setdefault(page,oid)
                if len(hits)>=limit:break
            return list(hits.items())
        yield top(bm),top(score)

def fuse(original, extra):
    """Both inputs are ordered lists of page IDs."""
    scores=defaultdict(float)
    for pages,w in [(original,1.),(extra,.5)]:
        for i,k in enumerate(dict.fromkeys(pages),1):
            scores[k]+=w/(10+i)
    return sorted(scores,key=lambda k:-scores[k])
