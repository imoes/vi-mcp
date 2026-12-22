"""PREREG_CT_EI_A §4 hand-check set: per eligible seed and depth, if the start checkpoint solves 0 blind items at
that depth, list every blind item at that depth that a final model (a, a2, b, c) solves. Same classify as
ei_a1_score.py (verify_informative via PersistentVerifier, budget hit never correct)."""
import gzip, json, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import ei_verifier as V
blind_p, results, out = sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
blind = {(j := json.loads(x))["id"]: j for x in open(blind_p, encoding="utf-8")}
elig = json.loads((results / "precheck_e.json").read_text())["eligible"]
INF = {}
def jload(p):
    with gzip.open(p, "rt", encoding="utf-8") as f:
        return [json.loads(x) for x in f]
def ok(item, g, pv):
    if g["budget_hit"]:
        return False
    if item["id"] not in INF:
        INF[item["id"]] = V.informative_sets(item)
    return V.verify_informative(item, g["text"], runner=pv, sets_cache=INF[item["id"]])["accept"]
def main():
    rep = {"seeds": {}, "items": []}
    with V.PersistentVerifier() as pv:
        for s in elig:
            d = results / f"s{s}"
            start = {r["id"]: r["greedy"] for r in jload(d / "eval_start.jsonl.gz")}
            n_d, c_d = defaultdict(int), defaultdict(int)
            for i, g in start.items():
                dep = blind[i]["depth"]; n_d[dep] += 1; c_d[dep] += ok(blind[i], g, pv)
            zero = sorted(k for k in n_d if c_d[k] == 0)
            rep["seeds"][s] = {"start_correct_by_depth": {k: [c_d[k], n_d[k]] for k in sorted(n_d)}, "zero_depths": zero}
            if not zero:
                continue
            for arm in ("a", "a2", "b", "c"):
                for r in jload(d / f"eval_{arm}.jsonl.gz"):
                    it = blind[r["id"]]
                    if it["depth"] in zero and ok(it, r["greedy"], pv):
                        rep["items"].append({"seed": s, "arm": arm, "id": r["id"], "depth": it["depth"],
                                             "program": r["greedy"]["text"], "gold": it["G"]})
            print(s, rep["seeds"][s], flush=True)
    out.write_text(json.dumps(rep, indent=1))
    print("items", len(rep["items"]))


if __name__ == "__main__":
    main()
