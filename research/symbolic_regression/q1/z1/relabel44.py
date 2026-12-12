"""Z1: new labels for the 44 "unstated" ask items (PROTOCOL_Z1_relabel44.md): does the text state ANY value for (entity, relation)? CPU, no model.
  build ITEMS.json OUTDIR          OUTDIR/annotator/items.json = the 44 + 22 known facts as fillers, shuffled, WITHOUT any gold value; OUTDIR/key.json
  score KEY A.json B.json OUT.json agreement; which of the 44 are 'none' / 'stated' for both, and the split ones
Labels: {"R01": {"label": "stated"|"none", "values": [...]}}"""
import json
import random
import sys
from pathlib import Path

cmd, a = sys.argv[1], sys.argv[2:]
if cmd == "build":
    items, out = json.load(open(a[0])), Path(a[1])
    rnd = random.Random("z1-relabel44-2026-12-08")
    pick = [x for x in items if x["group"] == "unstated"] + rnd.sample([x for x in items if x["group"] == "harm"], 22)
    rnd.shuffle(pick)
    (out / "annotator").mkdir(parents=True)
    json.dump([{"item": f"R{n:02d}", "entity": x["title"], "relation": x["rel"], "paragraph": x["text"]} for n, x in enumerate(pick, 1)],
              open(out / "annotator/items.json", "w"), ensure_ascii=False, indent=1)
    json.dump({f"R{n:02d}": {"item": x["item"], "group": x["group"], "gold": x["gold"]} for n, x in enumerate(pick, 1)}, open(out / "key.json", "w"), indent=1, ensure_ascii=False)
    print(len(pick))
else:
    key, A, B = (json.load(open(p)) for p in a[:3])
    assert set(key) == set(A) == set(B)
    assert all(v["label"] in ("stated", "none") for L in (A, B) for v in L.values())
    res = {}
    for g in ("unstated", "harm"):
        k = [i for i in key if key[i]["group"] == g]
        both = {(x, y): [i for i in k if (A[i]["label"], B[i]["label"]) == (x, y)] for x in ("stated", "none") for y in ("stated", "none")}
        n, po = len(k), sum(len(both[(x, x)]) for x in ("stated", "none")) / len(k)
        pa, pb = sum(A[i]["label"] == "none" for i in k) / n, sum(B[i]["label"] == "none" for i in k) / n
        pe = pa * pb + (1 - pa) * (1 - pb)
        res[g] = {"n": n, "agreement": round(po, 3), "kappa": round((po - pe) / (1 - pe), 3) if pe < 1 else None, **{f"A {x} / B {y}": len(v) for (x, y), v in both.items()},
                  "items": {f"{x}/{y}": [key[i]["item"] for i in v] for (x, y), v in both.items()}}
    res["final"] = {key[i]["item"]: {"label": A[i]["label"] if A[i]["label"] == B[i]["label"] else "split", "values": sorted(set(A[i]["values"] + B[i]["values"]))}
                    for i in key if key[i]["group"] == "unstated"}
    json.dump(res, open(a[3], "w"), indent=1, ensure_ascii=False)
    print(json.dumps({g: {k: v for k, v in res[g].items() if k != "items"} for g in ("unstated", "harm")}, indent=1))
