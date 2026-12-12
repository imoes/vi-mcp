"""Z1 plan B: the lines L, S, S1, A1 on one spent set, for planb_gate.py. usage: planb_gate_lines.py DEV R3R BASE RT MODEL CACHE TRAINED CACHE2 TAU|none OUT.json"""
import json
import sys

import fresh7 as F

a = sys.argv[1:]
tau = 1e9 if a[8] == "none" else float(a[8])                  # NO-TAU: A1 is computed as filling only, and the gate does not accept it
pred, dev, reads, _n, _mc = F.lines(*a[:6], a[6], a[7], tau)
assert min(reads.values()) == 1.0
json.dump([{"id": i} | {c: pred[c][i] for c in pred} for i in dev], open(a[9], "w"))
print({c: sum(v[1] for v in pred[c].values()) for c in pred})
