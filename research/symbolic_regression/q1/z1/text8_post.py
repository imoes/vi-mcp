"""POST HOC, exploratory (coordinator's request 10.12.2026): for the 96 text-class misses of A1, is each fact the judge called
not stated (in the 2 gold paragraphs) stated in one of the other 8 paragraphs of the question's 2Wiki context? Code match only."""
import collections, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import miss_gate as MG
D = Path(sys.argv[2]).resolve()
P, rt = MG.runtime(str(D / "step1/rt/kin"), str(D / "planb/out/model"))
norm = P.S.normalize_answer
K = json.load(open(D / "miss_gate/key.json")); J = {r["n"]: r for r in json.load(open(D / "miss_gate/judge.json"))}
E = collections.defaultdict(list)
for n, v in sorted(K["judge"].items()):
    E[v["id"]].append((n, v["role"]))
rows = [r for r in json.load(open(D / "miss_gate_mine/miss_gate.json"))["rows"]["A1"] if r["cls"] == "text"]
items = {i["id"]: i for i in json.load(open(D / "qread/items_gate.json"))}
def has(s, t):
    return bool(norm(s)) and f" {norm(s)} " in f" {norm(t)} "
lab_vals = collections.Counter(); per_q = collections.Counter(); per_f = collections.Counter(); ex = []
for r in rows:
    i = r["id"]; d = rt.dev[i]
    lab = MG.labels_for(i, "A1", E, J); facts = (lab or {}).get("facts") or []
    lab_vals.update(facts)
    gold_t = {t for t, _ in items[i]["paras"]}
    other = [(t, " ".join(s)) for t, s in d["context"] if t not in gold_t]
    gold = " ".join(x for _, x in items[i]["paras"])
    miss = [k for k, f in enumerate(facts) if f not in ("stated", "read", "inferable")]
    found_q = {"o": False, "o+s": False}
    for k in miss:
        s, rel, o = d["evidences"][k]
        o_any = [t for t, x in other if has(o, x)]
        os_ = [t for t, x in other if has(o, x) and (has(s, x) or has(s, t) or norm(t) == norm(s))]
        per_f[("object in another paragraph" if o_any else "object in no other paragraph", "with subject there" if os_ else "-", "object in gold paras" if has(o, gold) else "object not in gold paras")] += 1
        found_q["o"] |= bool(o_any); found_q["o+s"] |= bool(os_)
        if os_ and len(ex) < 8:
            ex.append((i[:8], d["question"], (s, rel, o), os_[:2]))
    per_q[("some missing fact's object in another paragraph" if found_q["o"] else "none", "with subject" if found_q["o+s"] else "-")] += 1
print("text-class questions", len(rows)); print("fact labels", dict(lab_vals))
print("per question:"); [print(" ", n, x) for x, n in per_q.most_common()]
print("per missing fact:"); [print(" ", n, x) for x, n in per_f.most_common()]
for e in ex: print("EX", e)
