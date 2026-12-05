"""C8 scorer smoke test with stand-in items (kit40 L items as V, the same items with world numbers +1000 as T) and synthetic reader
answers built from gold. Seed A perfect; B drops the last fact of every 4th item everywhere; C perfect on V, drops it on T."""
import json, sys
k40, out = sys.argv[1], sys.argv[2]
L = [json.loads(l) for l in open(k40) if json.loads(l)["meta"]["subset"] == "L"]
V = L
T = [dict(x, id=x["id"].replace("kit40:", "kit40T:"), meta=dict(x["meta"], world=x["meta"]["world"] + 1000)) for x in L]
for name, items in (("V", V), ("T", T)):
    with open(f"{out}/items_{name}.jsonl", "w") as f:
        for x in items:
            f.write(json.dumps(x) + "\n")
def ans(x, drop):
    sents = [list(s["facts"]) for s in x["meta"]["sentences"]]
    if drop:
        sents[-1] = []
    return {"id": x["id"], "tuned": "Facts:\n" + "\n".join(f"[{i}] " + ("; ".join(s) or "unknown") for i, s in enumerate(sents, 1)) + "\n\nStatements: x", "tuned_finish": "block_end"}
for seed in "ABC":
    for name, items in (("V", V), ("T", T)):
        with open(f"{out}/ans_{seed}_{name}.jsonl", "w") as f:
            for k, x in enumerate(items):
                drop = (seed == "B" or (seed == "C" and name == "T")) and k % 4 == 0
                f.write(json.dumps(ans(x, drop)) + "\n")
