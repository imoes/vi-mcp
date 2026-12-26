"""Exploratory counterexample after observing disagreements, from the training split."""
from balanced import train, test, flip, terms, tr, te
from induce import fit, predict, address, root, json
from study import catalog, lookup

def phrase(x):
    a,b,c = [g[i] for g,i in zip(terms,x)]
    return f'{a} {b} in {c}'

x = train[0]
example = f'ich möchte {phrase(x)} nicht {phrase(flip(x,True))}'
assert example not in {s for s,_,_ in tr+te}
rules, cost, n = fit(tr+[(example,x,6)])
assert cost == (0,1)
rows = []
for target in test:
    good, bad = phrase(target), phrase(flip(target,False))
    for j,s in enumerate([f'ich möchte {good} nicht {bad}',
                          f'{good} bitte nicht {bad}',
                          f'bitte {bad} ist falsch stattdessen {good}',
                          f'bitte {good} vermeiden stattdessen {bad}']):
        answer = target if j<3 else flip(target,False)
        guess = predict(s,rules)
        bound = lookup(guess+(0,),catalog) if guess is not None else None
        rows.append((j, 'skip' if bound is None else 'correct' if answer==bound else 'wrong'))
stats=[{k:rows.count((j,k)) for k in ('correct','wrong','skip')} for j in range(4)]
print(example,rules,stats)
(root/'counterexample.json').write_text(json.dumps(dict(rules=rules,stats=stats)))
