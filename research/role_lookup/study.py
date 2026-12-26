"""Reproduce with gpt.py from the llm-from-scratch study on PYTHONPATH."""
from pathlib import Path
import itertools as it
import json
import torch as t
from torch import nn
from gpt import GPT

t.set_num_threads(3)
root = Path(__file__).parent
terms = [
    'konto profil zertifikat schlüssel token protokoll archiv projekt'.split(),
    'prüfen löschen exportieren kopieren sperren erneuern'.split(),
    'entwicklung test produktion'.split(),
]
sizes = list(map(len, terms))
objects = list(it.product(*map(range, sizes)))
train = [x for x in objects if sum(x) % 3]
test = [x for x in objects if x not in train]
assert (len(train), len(test)) == (96, 48)
assert all({x[k] for x in train} == set(range(n)) for k, n in enumerate(sizes))
# Extra metadata deliberately varies between query and object.
catalog = {x: x + (j % 2,) for j, x in enumerate(objects)}

def learn_rule():
    def cost(mask):
        errors = sum(all(q[i] == catalog[o][i] for i in mask) != (x == o)
                     for x in train for q in (x + (0,), x + (1,)) for o in train)
        return errors, len(mask), mask
    return min(cost(mask) for n in range(5) for mask in it.combinations(range(4), n))

errors, _, rule = learn_rule()

def lookup(q, records):
    hits = [key for key, fields in records.items() if all(q[i] == fields[i] for i in rule)]
    return hits[0] if len(hits) == 1 else None

for x in objects:
    for bit in (0, 1):
        q = x + (bit,)
        assert lookup(q, dict(reversed(list(catalog.items())))) == x
        assert lookup(q, {k:v for k,v in catalog.items() if k != x}) is None
        assert lookup(q, dict(catalog, duplicate=catalog[x])) is None
        assert all(all(q[i] == catalog[o][i] for i in rule) == (x == o) for o in objects)

def examples(split, training):
    for x in split:
        a, b, c = [words[i] for words,i in zip(terms,x)]
        # Keep the decoy in the same split, with no role in common.
        y = next(z for z in split if all(i != j for i,j in zip(x,z)))
        d, e, f = [words[i] for words,i in zip(terms,y)]
        pos, neg = f'{a} {b} in {c}', f'{d} {e} in {f}'
        familiar = f'bitte {pos}'
        sentences = [
            familiar, f'in {c} bitte {a} {b}', f'wie kann ich {pos}',
            f'ich möchte {pos}', f'nicht {neg} sondern {pos}',
            f'{pos} und nicht {neg}',
        ] if training else [
            familiar, f'ich möchte in {c} {a} {b}',
            f'bitte nicht {neg} sondern {pos}', f'bitte {pos} und nicht {neg}',
        ]
        for j,s in enumerate(sentences):
            yield s, x, j

tr = list(examples(train, True))
te = list(examples(test, False))
assert not {s for s,_,_ in tr} & {s for s,_,_ in te}
vocab = {w:i+2 for i,w in enumerate(sorted(set(' '.join(s for s,_,_ in tr).split())))}
tokens = nn.utils.rnn.pad_sequence([t.tensor([vocab[w] for w in s.split()] + [1])
                                    for s,_,_ in tr+te], batch_first=True)
y = t.tensor([x for _,x,_ in tr+te])
labels = t.tensor([objects.index(x) for _,x,_ in tr+te])
def report(pred):
    ok = [lookup(x+(0,),catalog) == row[1] if x is not None else False
          for x,row in zip(pred,te)]
    counts = [sum(ok[j::4]) for j in range(4)]
    return dict(by_template=counts, new=sum(counts[1:]), predicted=pred)

def literal(s):
    out=[]
    for words in terms:
        hits=[i for i,w in enumerate(words) if w in s.split()]
        if len(hits)!=1:return None
        out.append(hits[0])
    return tuple(out)

def run(seed, kind):
    t.manual_seed(seed)
    dims = [144] if kind=='id' else sizes
    model = GPT(len(vocab)+2, layers=3)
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
    row=report(pred[len(tr):])
    row['training']=sum(a==b for a,(_,b,_) in zip(pred,tr))
    return row

if __name__=='__main__':
    results={'rule':rule,'errors':errors,'literal':report([literal(s) for s,_,_ in te])}
    print('rule',rule,errors,'literal',results['literal']['by_template'],flush=True)
    for seed in range(3):
        for kind in ('bow','roles','id'):
            row=run(seed,kind)
            results[f'{kind}{seed}']=row
            print(seed,kind,row['training'],row['by_template'],row['new'],flush=True)
    (root/'results.json').write_text(json.dumps(results))
