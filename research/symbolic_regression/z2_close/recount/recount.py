"""Own recount of the closing measurement on blind_z2f from the raw files. No import from the project's scorer or wrapper.
Written before any result was opened. usage: recount.py RUN GP2_RUNS SET REPORT_JSON|- 
Refuses to open a result file as long as REPORT_JSON (written by df's one wrapper run) does not exist; '-' is for development data."""
import json, os, re, sys, collections
from statistics import median
run, gdir, S, rep = sys.argv[1:5]
if rep != '-' and not os.path.isfile(rep): sys.exit('refused: the wrapper report does not exist yet')
CEN, R = 15100, range(10)
lab, n = {}, collections.Counter()
for l in open(f'{run}/exits.txt'):
    w = l.split(); k = (w[0], w[1], w[2], int(w[3])); lab[k] = w[4]; n[k] += 1
jobs = {(w[0], w[1], w[2], int(w[3])) for w in map(str.split, open(f'{run}/jobs.txt'))}
T = sorted({k[2] for k in jobs if k[1] == S and k[0] == 'l3'})
print('tasks', len(T), 'jobs', len(jobs), 'labels', len(lab), 'same set', jobs == set(lab), 'relabelled', sum(c > 1 for c in n.values()))
print('labels', dict(collections.Counter((k[0], v) for k, v in lab.items() if k[1] == S)))
def rd(p): return json.load(open(p)) if os.path.isfile(p) and os.path.getsize(p) else None
raw = {a: {(t, d): rd(f'{run}/{a}/{S}/{t}_{d}.json') for t in T for d in R} for a in ('l3', 'p')}
rec = {a: {k: (r if lab.get((a, S) + k) == 'ok' else None) for k, r in raw[a].items()} for a in raw}
G = {}
for root, _, fs in os.walk(gdir):
    for f in fs:
        m = re.fullmatch(r'(.+)_(\d+)_U\.json', f)
        if m and m[1] in T: G[m[1], int(m[2])] = rd(os.path.join(root, f))
print('result files', {a: sum(r is not None for r in raw[a].values()) for a in raw}, 'gp2', len(G))
print('file without ok label', sum(raw[a][k] is not None and rec[a][k] is None for a in raw for k in raw[a]),
      'ok label without file', sum(raw[a][k] is None and lab.get((a, S) + k) == 'ok' for a in raw for k in raw[a]))
print('record does not match its name or budget', sum(1 for a in rec for (t, d), r in rec[a].items() if r and (r.get('task') != t or r.get('seed') != d or r.get('budget') != 15000)))
print('L3 files without both switches', sum(1 for r in rec['l3'].values() if r and not (r.get('l3', {}).get('combine') is True and r['l3'].get('carry') == 'on')),
      'P files with an l3 block', sum(1 for r in rec['p'].values() if r and 'l3' in r))
def b(r): return r['evals'] if r and r.get('solved') and r['evals'] < CEN else CEN
def g(r): return r['first_solution']['evals'] if r and r.get('solved') and r.get('first_solution') else CEN
V = {'L3': {k: b(r) for k, r in rec['l3'].items()}, 'P': {k: b(r) for k, r in rec['p'].items()}, 'G': {(t, d): g(G.get((t, d))) for t in T for d in R}}
M = {a: {t: median(V[a][t, d] for d in R) for t in T} for a in V}
N = {a: {t: sum(V[a][t, d] < CEN for d in R) for t in T} for a in V}
C = {a: sum(M[a][t] < CEN for t in T) for a in V}
print('COVERAGE', C, 'of', len(T), '->', 'MET' if C['L3'] >= 35 else 'NOT MET', '(criterion L3 >= 35)')
print('at least 6 of 10', {a: sum(N[a][t] >= 6 for t in T) for a in V}, 'covered with exactly 5', {a: sum(N[a][t] == 5 and M[a][t] < CEN for t in T) for a in V})
print('pairs solved', {a: sum(N[a].values()) for a in V})
for x in ('G', 'P'): print('W/L/T L3 vs', x, [sum(M['L3'][t] < M[x][t] for t in T), sum(M['L3'][t] > M[x][t] for t in T), sum(M['L3'][t] == M[x][t] for t in T)])
L, P = ({t for t in T if M[a][t] < CEN} for a in ('L3', 'P')); print('gained over P', len(L - P), 'lost', len(P - L))
print('seeds solved by L3, histogram', dict(sorted(collections.Counter(N['L3'].values()).items())))
for a, A in (('L3', 'l3'), ('P', 'p')):
    s = [r['seconds'] for r in rec[A].values() if r]; w = sum(v == 'wall' for k, v in lab.items() if k[:2] == (A, S))
    print('median seconds', a, median(s) if s else None, 'with wall stops as 3600', median(s + [3600.] * w) if s else None)
if rep != '-':
    j = json.load(open(rep)); q = j['reported']; m = j['task_medians']
    chk = {'C_L3': j['criterion']['C_L3'] == C['L3'], 'C_P': q['C_P'] == C['P'], 'C_G': q['C_G'] == C['G'], 'six': q['C_at_least_6_of_10'] == {a: sum(N[a][t] >= 6 for t in T) for a in ('L3', 'P')},
           'pairs': q['pairs_solved'] == {a: sum(N[a].values()) for a in ('L3', 'P')}, 'medians': all(m[a] == M[a] for a in M), 'verdict': j['criterion']['met'] == (C['L3'] >= 35)}
    print('AGREES WITH THE WRAPPER', all(chk.values()), chk)
