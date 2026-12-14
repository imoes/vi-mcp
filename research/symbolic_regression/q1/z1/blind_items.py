"""Z1 blind second annotation (PROTOCOL_Z1_blind.md): build the annotation items and score agreement.

The items are the coverage base sets of step 1 (58 facts, fresh5) and step 0b (42 facts, fresh4), both under step 0's definition
(stated_recall.stated: the object string occurs in the subject's paragraph, and neither greedy 0.6B reader has the fact).
  build W1 W0B DEV4 OUTDIR   -> OUTDIR/annotator/items.json (shuffled, seed 20261202; only item, subject, relation, object,
                                paragraph) and OUTDIR/key.json (item -> set, question id, s, p, o, covered_by; never shown to the
                                annotator). Asserts n = 58 and 42, and step 0b's teacher hits = 16 (RESULT_Z1_step0b).
  score KEY LABELS_A LABELS_B OUT.json
                             -> Cohen's kappa A vs B per set and pooled, on Y/I/N and on the binary split (Y or I) vs N,
                                with the confusion tables; coverage per cell / teacher under each annotator's Y+I.
W1 = step 1 work dir (dev_fresh5_400.json, reads, pref/groups.json, teacher files); W0B = step 0b result dir (t/r3r/base.jsonl)."""
import json
import random
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE))
from audit_coverage_step1 import facts as facts_step1  # noqa: E402
from eval_step0 import has, load  # noqa: E402
from stated_recall import norm, stated  # noqa: E402

SEED = 20261202


def facts_step0b(w0b, dev4):
    dev = {q["_id"]: q for q in json.load(open(dev4))}
    T, R, B = load(w0b / "t.jsonl"), load(w0b / "r3r.jsonl"), load(w0b / "base.jsonl")
    out = []
    for i in T:                                       # same loop and order as eval_step0b.py main()
        g_tr = [t for rd in R[i]["reads"] for t in rd["triples"]] + [t for rd in B[i]["reads"] for t in rd["triples"]]
        t_tr = [t for rd in T[i]["reads"] for t in rd["triples"]]
        ctx = {t: " ".join(x) for t, x in dev[i]["context"]}
        for s, p, o in dev[i]["evidences"]:
            para = next((v for t, v in ctx.items() if norm(t) == norm(s)), None)
            if para is None or not stated(o, para) or has(g_tr, s, p, o):
                continue
            out.append({"id": i, "s": s, "p": p, "o": o, "para": para, "covered_by": ["8B-0b"] if has(t_tr, s, p, o) else []})
    return out


def cmd_build(w1, w0b, dev4, outdir):
    from eval_step1 import para_of
    dev5 = {q["_id"]: q for q in json.load(open(w1 / "dev_fresh5_400.json"))}
    f1 = [{"set": "step1", "id": f["id"], "s": f["s"], "p": f["p"], "o": f["o"], "para": para_of(dev5[f["id"]], f["s"]),
           "covered_by": f["covered_by"]} for f in facts_step1(w1)]
    f0 = [{"set": "step0b", **f} for f in facts_step0b(w0b, dev4)]
    assert len(f1) == 58, len(f1)
    assert len(f0) == 42, len(f0)
    assert sum(bool(f["covered_by"]) for f in f0) == 16
    allf = f1 + f0
    random.Random(SEED).shuffle(allf)
    items, key = [], {}
    for n, f in enumerate(allf, 1):
        it = f"F{n:03d}"
        items.append({"item": it, "subject": f["s"], "relation": f["p"], "object": f["o"], "paragraph": f["para"]})
        key[it] = {k: f[k] for k in ("set", "id", "s", "p", "o", "covered_by")}
    (outdir / "annotator").mkdir(parents=True, exist_ok=True)
    json.dump(items, open(outdir / "annotator/items.json", "w"), ensure_ascii=False, indent=1)
    json.dump(key, open(outdir / "key.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps({"items": len(items), "by_set": Counter(f["set"] for f in allf)}))


def kappa(a, b, cats):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[c] * cb[c] for c in cats) / (n * n)
    return round((po - pe) / (1 - pe), 4) if pe < 1 else None, round(po, 4)


def cmd_score(key_p, la_p, lb_p, out_p):
    key = json.load(open(key_p))
    A = {x["item"]: x["label"] for x in json.load(open(la_p))}
    B = {x["item"]: x["label"] for x in json.load(open(lb_p))}
    assert set(A) == set(B) == set(key), "both label files must cover every item"
    assert all(v in "YIN" for v in list(A.values()) + list(B.values()))
    res = {}
    for name, sel in (("step1", "step1"), ("step0b", "step0b"), ("pooled", None)):
        its = sorted(k for k, v in key.items() if sel is None or v["set"] == sel)
        a, b = [A[i] for i in its], [B[i] for i in its]
        bin_ = lambda x: "S" if x in "YI" else "N"                                      # noqa: E731
        k3, p3 = kappa(a, b, "YIN"); k2, p2 = kappa([bin_(x) for x in a], [bin_(x) for x in b], "SN")
        conf = {f"{x}{y}": sum(1 for u, v in zip(a, b) if (u, v) == (x, y)) for x in "YIN" for y in "YIN"}
        cells = sorted({c for i in its for c in key[i]["covered_by"]} | ({"8-P0", "8-P1", "L-P0", "L-P1"} if sel == "step1" else set())
                       | ({"8B-0b"} if sel == "step0b" else set()))
        cov = {}
        for c in cells:
            cov[c] = {}
            for who, L in (("A", A), ("B", B)):
                yi = [i for i in its if L[i] in "YI"]
                hit = sum(c in key[i]["covered_by"] for i in yi)
                cov[c][who] = [hit, len(yi), round(hit / len(yi), 4) if yi else None]
            both = [i for i in its if A[i] in "YI" and B[i] in "YI"]
            hit = sum(c in key[i]["covered_by"] for i in both)
            cov[c]["both_YI"] = [hit, len(both), round(hit / len(both), 4) if both else None]
        res[name] = {"n": len(its), "kappa_YIN": k3, "agree_YIN": p3, "kappa_binary": k2, "agree_binary": p2,
                     "labels_A": dict(Counter(a)), "labels_B": dict(Counter(b)), "confusion_A_rows_B_cols": conf,
                     "coverage_of_YI": cov}
    json.dump(res, open(out_p, "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else ""
    if c == "build":
        cmd_build(*(Path(x) for x in sys.argv[2:6]))
    elif c == "score":
        cmd_score(*sys.argv[2:6])
    else:
        print(__doc__); sys.exit(2)
