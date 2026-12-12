"""Z1 plan B through the pipeline, POST HOC (after PLAN_Z1_askpipe's outcome, spent sets): S with the bridge rule, and A without questions about countries
(the extractive reader cannot turn "Swedish" into "Sweden"; named as a limit in PREREG_Z1_ask_planb.md). Uses the cached answers; a new question loads the model.
usage: ask_pipeline_post.py DEV.json R3R.jsonl BASE.jsonl RT NAME MODEL_DIR CACHE.jsonl OUT.json"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ask_pipeline as P  # noqa: E402

dev = {q["_id"]: q for q in json.load(open(P.DEVP))}
R, B = P.L.jl(P.RP), P.L.jl(P.BP)
order, rt, ask = list(R), P.L.Runtime(), P.Reader()
reads0 = P.L.merged(dev, R, B, None, order, P.F)
pred = {"L": rt.score(reads0, order, P.F)}
pred["S"], _n, _d, fin = P.run(rt, dev, reads0, order, "S", ask)
pred["S+b"] = P.bridged(rt, dev, fin, pred["S"], order)
P.ASK = {k: v for k, v in P.ASK.items() if not k.startswith("country")}
pred["A-c"], _n, _d, fin = P.run(rt, dev, reads0, order, "A", ask)
pred["A-c+b"] = P.bridged(rt, dev, fin, pred["A-c"], order)
json.dump([{"id": i, "type": dev[i]["type"]} | {c: [pred[c][i]["pred"], int(pred[c][i]["em_alias"] == 1)] for c in pred} for i in order], open(P.OUT, "w"))
