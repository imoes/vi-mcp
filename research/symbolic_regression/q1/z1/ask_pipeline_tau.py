"""Z1, POST HOC on spent sets: configuration A when an asked value replaces a listed one only at a margin over "no answer" (untrained plan B reader, cached answers).
usage: ask_pipeline_tau.py DEV R3R BASE RT NAME MODEL_DIR CACHE OUT.json"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ask_pipeline as P  # noqa: E402

dev = {q["_id"]: q for q in json.load(open(P.DEVP))}
R, B = P.L.jl(P.RP), P.L.jl(P.BP)
order, rt, ask = list(R), P.L.Runtime(), P.Reader()
reads0 = P.L.merged(dev, R, B, None, order, P.F)
out = {"L": rt.score(reads0, order, P.F), "S": P.run(rt, dev, reads0, order, "S", ask)[0]}
for tau in (0, 6, 10, 12, 14, 16, 99):
    P.TAU_REPLACE = tau
    out[f"A{tau}"] = P.run(rt, dev, reads0, order, "A", ask)[0]
json.dump([{"id": i} | {c: [s[i]["pred"], int(s[i]["em_alias"] == 1)] for c, s in out.items()} for i in order], open(P.OUT, "w"))
