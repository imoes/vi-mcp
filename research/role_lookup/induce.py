"""Enumerate a small grammar over symbol occurrences. No calls to the live VI."""
import itertools
import json
from balanced import tr, te, terms, report, root
from study import catalog, lookup
from vi_mcp.vil import parse

# Leaves choose first or last mentions of each role. Missing roles cause abstention.
def extract(text):
    words = text.split()
    mentions = [[(i, group.index(w)) for i,w in enumerate(words) if w in group]
                for group in terms]
    if not all(mentions):
        return None
    lo = min(g[0][0] for g in mentions)
    hi = max(g[-1][0] for g in mentions)
    features = {('before' if i < lo else 'after' if i > hi else 'inside', w)
                for i,w in enumerate(words) if not any(w in group for group in terms)}
    first, last = [tuple(g[i][1] for g in mentions) for i in (0,-1)]
    return features, (first, last)

def choose(data, rule):
    if data is None:
        return None
    flags, choices = data
    feature, yes, no = rule
    return choices[yes if feature in flags else no]

def fit(examples):
    rows = [(extract(s), x) for s,x,_ in examples]
    features = sorted(set.union(*(data[0] for data,_ in rows)))
    rules = [(None,0,0), (None,1,1)]
    rules.extend((f,i,1-i) for f,i in itertools.product(features,range(2)))
    def cost(rule):
        return sum(choose(d, rule) != x for d,x in rows), int(rule[0] is not None)
    best = min(map(cost,rules))
    return [r for r in rules if cost(r)==best], best, len(rules)

def predict(s, rules):
    choices = {choose(extract(s), r) for r in rules}
    return choices.pop() if len(choices)==1 else None

def address(x):
    return 'ask ' + ' '.join(f'{key}:{group[i]}' for key,group,i in
                             zip(('entity','action','environment'),terms,x))

if __name__ == '__main__':
    rules, cost, n = fit(tr)
    pred = [predict(s,rules) for s,_,_ in te]
    result = report(pred)
    result.update(rules=rules, cost=cost, candidates=n,
                  abstentions=sum(x is None for x in pred))
    for x in catalog:
        line = address(x)
        assert parse(line).filter == line[4:]
    assert predict('bitte konto prüfen',rules) is None
    print({k:v for k,v in result.items() if k!='predicted'})
    for r in rules:
        print(r, report([choose(extract(s),r) for s,_,_ in te])['by_template'])
    (root/'induced.json').write_text(json.dumps(result))
