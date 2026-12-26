"""Post-hoc control using symmetric alternatives and an extra phrasing."""
from pathlib import Path
import json
from collections import Counter
import torch as t
from torch import nn
import study as base
from study import terms, train, test, literal, objects, root

def flip(x, training):
    a,b,c=x
    step=1 if a%2==0 else -1
    return (a^1,(b+step*(1 if training else 4))%6,(c+step)%3)

def examples(split, training):
    for x in split:
        a, b, c = [words[i] for words,i in zip(terms,x)]
        # Keep the decoy in the same split, with no role in common.
        y = flip(x, training)
        assert y in split and flip(y, training)==x and all(i!=j for i,j in zip(x,y))
        d, e, f = [words[i] for words,i in zip(terms,y)]
        pos, neg = f'{a} {b} in {c}', f'{d} {e} in {f}'
        familiar = f'bitte {pos}'
        sentences = [
            familiar, f'in {c} bitte {a} {b}', f'wie kann ich {pos}',
            f'ich möchte {pos}', f'nicht {neg} sondern {pos}',
            f'{pos} und nicht {neg}',
        ] if training else [
            familiar, f'ich möchte in {c} {a} {b}',
            f'bitte nicht {neg} sondern {pos}', f'bitte {pos} und nicht {neg}', f'ich möchte {pos} nicht {neg}',
        ]
        for j,s in enumerate(sentences):
            yield s, x, j


def grammar(s):
    if 'sondern' in s:
        s=s.split('sondern')[1]
    elif 'nicht' in s:
        s=s.split('nicht')[0]
    return literal(s)

def report(pred):
    ok={ (x,j):base.lookup(tuple(a)+(0,),base.catalog)==x if a is not None else False
         for a,(_,x,j) in zip(pred,te) }
    assert len(ok)==len(te)==len(pred)
    counts=[sum(ok[x,j] for x in test) for j in range(5)]
    pairs=[sum(ok[x,j] and ok[flip(x,False),j] for x in test if x<flip(x,False)) for j in range(2,5)]
    return dict(by_template=counts,new=sum(counts[1:4]),pairs=pairs,predicted=pred)

tr=list(examples(train,True))
te=list(examples(test,False))
assert tr[0][1] in train and len(tr)==576
for split,training in [(train,True),(test,False)]:
    assert Counter(flip(x,training) for x in split)==Counter(split)
assert set(train).isdisjoint(test)
assert not {s for s,_,_ in tr} & {s for s,_,_ in te}
vocab = {w:i+2 for i,w in enumerate(sorted(set(' '.join(s for s,_,_ in tr).split())))}
tokens = nn.utils.rnn.pad_sequence([t.tensor([vocab[w] for w in s.split()] + [1])
                                    for s,_,_ in tr+te], batch_first=True)
y=t.tensor([x for _,x,_ in tr+te])
labels=t.tensor([objects.index(x) for _,x,_ in tr+te])
def run(seed, kind):
    t.manual_seed(seed)
    dims = [144] if kind=='id' else base.sizes
    model = base.GPT(len(vocab)+2, layers=3)
    model.head = nn.Linear(64, sum(dims))
    if kind=='bow':
        model=nn.Linear(len(vocab)+2,sum(dims))
        counts=nn.functional.one_hot(tokens,len(vocab)+2).float().sum(1)
        counts[:,0]=0
    def score(i):
        if kind=='bow':return model(counts[i]).split(dims,1)
        ids=tokens[i]
        mask=ids!=0
        out=model(ids,t.arange(ids.size(1)).expand_as(ids),mask)
        return out[t.arange(len(i)),mask.sum(1)-1].split(dims,1)
    opt=t.optim.AdamW(model.parameters(),lr=.002)
    for epoch in range(30):
        for i in t.randperm(len(tr)).split(48):
            targets=[labels[i]] if kind=='id' else y[i].T
            loss=sum(nn.functional.cross_entropy(h,b) for h,b in zip(score(i),targets))
            opt.zero_grad()
            loss.backward()
            opt.step()
    with t.no_grad():
        heads=score(t.arange(len(tr)+len(te)))
        pred=list(zip(*(h.argmax(1).tolist() for h in heads)))
        if kind=='id':pred=[objects[k] for (k,) in pred]
    if kind=='roles':
        t.save(dict(state=model.state_dict(),vocab=vocab,terms=terms,rule=base.rule),
               root/f'roles-{seed}.pt')
    row=report(pred[len(tr):])
    row['training']=sum(a==b for a,(_,b,_) in zip(pred,tr))
    return row


if __name__=='__main__':
    out={}
    for fn in (literal,grammar):
        out[fn.__name__]=report([fn(s) for s,_,_ in te])
    assert out['grammar']['by_template']==[48]*5
    for seed in range(3):
        for kind in ('bow','roles','id'):
            row=run(seed,kind)
            out[f'{kind}{seed}']=row
            print(seed,kind,row['training'],row['by_template'],row['new'],row['pairs'],flush=True)
    (root/'balanced.json').write_text(json.dumps(out))
