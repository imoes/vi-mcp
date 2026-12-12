"""Z1: the form chooser (form_choice.py, learned on TRAIN) applied to stored predictions of spent sets (PLAN_Z1_form.md). CPU, no reader.
Only compositional and inference questions. The relation is the goal's last hop. The answer is looked up letter for letter in the question's supporting
paragraphs, first in one whose read facts hold it as a value of that relation; not found, or not a natural form: unchanged.
usage: form_apply.py MODEL.pt RT W_ANY OUT.json NAME=DEV.json:R3R.jsonl:PRED.json:CONF[,CONF] ..."""
import collections
import json
import re
import sys
from pathlib import Path

MODEL, RTD, W, OUT, SETS = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.argv = ["askback.py", W, RTD, "x", OUT]
import askback as AB  # noqa: E402
import form_choice as FC  # noqa: E402
L, Q, GT, S = AB.L, AB.Q, AB.GT, AB.S
ch = FC.Chooser.load(MODEL)
rt = L.Runtime()


def last_relation(x):
    mg = rt.matcher(x["question"])
    if not mg or x["type"] not in ("compositional", "inference") or mg[0][0] != x["type"]:
        return None
    if x["type"] == "inference":
        rel = next((k for k in Q.KIN if k in x["question"].lower()), None)
        if rel:
            return AB.kin_chains(rt.kin[rel])[0][1] if rel in rt.kin else None
        return mg[0][2][-1]
    return mg[0][1][-1]


def reform(x, reads, p):
    r = last_relation(x)
    if not p or r is None or x["type"] not in ("compositional", "inference") or r.startswith(FC.SKIP_REL):
        return p, 0.0
    ctx = {t: " ".join(s) for t, s in x["context"]}
    sup = list(dict.fromkeys(t for t, _ in x["supporting_facts"]))
    holds = [rd["title"] for rd in reads for _s, q, o in rd["triples"] if q == r and Q.norm(o) == Q.norm(p)]
    for t in dict.fromkeys([t for t in holds if t in ctx] + [t for t in sup if t in ctx]):
        m = re.search(r"(?<!\w)" + re.escape(p) + r"(?!\w)", ctx[t])
        if m:
            f, gain = ch.choose(ctx[t], m.start(), m.end(), r)
            return f, gain
    return p, 0.0


em = lambda i, p: max(float(S.normalize_answer(p) == S.normalize_answer(g)) for g in rt.golds[i]) == 1 and bool(p)  # noqa: E731
tot, rows = collections.defaultdict(collections.Counter), []
for spec in SETS:
    name, rest = spec.split("=")
    devp, r3r, predp, confs = rest.split(":")
    dev = {q["_id"]: q for q in json.load(open(devp))}
    R = L.jl(r3r)
    for q in json.load(open(predp))["questions"]:
        x = dev[q["id"]]
        for c in confs.split(","):
            p, ok = q[c]
            f, gain = reform(x, R[q["id"]]["reads"], p)
            now = em(q["id"], f) if f != p else bool(ok)
            k = tot[(name, c)]
            k["right before"] += ok; k["right after"] += now; k["changed"] += f != p; k["gained"] += now and not ok; k["lost"] += bool(ok) and not now; k["n"] += 1
            if f != p:
                rows.append({"set": name, "conf": c, "id": q["id"], "type": x["type"], "rel": last_relation(x), "gold": q["gold"], "from": p, "to": f, "gain": round(gain, 3), "right_before": ok, "right_after": int(now)})
for (name, c), k in tot.items():
    print(name, c, dict(k))
for c in sorted({c for _n, c in tot}):
    s = sum((k for (n, d), k in tot.items() if d == c), collections.Counter())
    print("ALL", c, dict(s))
json.dump(rows, open(OUT, "w"), indent=1, ensure_ascii=False)
