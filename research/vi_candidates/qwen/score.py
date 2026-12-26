"""Recount anonymized, paired measurements. Uses only Python's standard library."""
from collections import Counter
import json
from pathlib import Path


def paired(rows, arm, k):
    changes = Counter()
    wins = losses = 0
    for r in rows:
        diff = int(r[arm] <= k) - int(r['baseline'] <= k)
        changes[r['group']] += diff
        wins += diff > 0
        losses += diff < 0
    distribution = Counter({0: 1})
    for change in changes.values():
        if change:
            counts = Counter()
            for s, n in distribution.items():
                counts[s + change] += n
                counts[s - change] += n
            distribution = counts
    extreme = sum(n for s, n in distribution.items() if abs(s) >= abs(wins - losses))
    return dict(wins=wins, losses=losses, p=extreme / sum(distribution.values()))


def summary(rows):
    assert all(r['baseline'] >= 1 and r['selected'] in (1, 2, 3, 4, 999)
               and r['keep3'] in (1, 2, 3, 4, 999) for r in rows)
    out = {'n': len(rows), 'groups': len({r['group'] for r in rows})}
    for arm in ['baseline', 'eligible', 'selected', 'keep3']:
        out[arm] = [sum(r[arm] <= k for r in rows) for k in (1, 4)]
    for arm in ['selected', 'keep3']:
        out[arm + '_vs_baseline'] = paired(rows, arm, 4)
    for key in ['prompt', 'completion', 'repair', 'in_pool', 'candidates']:
        out[key] = sum(r[key] for r in rows)
    return out


if __name__ == '__main__':
    rows = json.loads(Path(__file__).with_name('counts.json').read_text())
    assert len(rows) == 139 and summary(rows)['baseline'] == [101, 124]
    for part in ('all', 'question', 'keywords', 'missing', 'unrepaired'):
        subset = [r for r in rows if part == 'all' or r['style'] == part
                  or (part == 'missing' and r['baseline'] == 999)
                  or (part == 'unrepaired' and not r['repair'])]
        print(part, summary(subset))
