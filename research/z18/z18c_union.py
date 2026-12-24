"""Z18c ADD2 (EXPLORATORY, post-result, decides nothing): union repairs of the universal surface classes on R1.7 s3.

usage: z18c_union.py DATA_DIR OUT_DIR   -> OUT_DIR/union.json (counts only)

E1 = repair of univ-plural ∪ univ-unmarked lines; E2 = repair of univ-plural ∪ univ-singular ∪ univ-unmarked lines; both compared
with the fact repair. A line is in a set only if it is not `clean`, as in PREREG_Z18C §5. Uses the frozen z18c_breaks.py unchanged;
the single-class recoveries are recomputed and must equal counts.json (a consistency check, reported).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18c_breaks as B   # noqa: E402

UNIONS = {
    "E1:univ-plural+univ-unmarked": ("univ-plural", "univ-unmarked"),
    "E2:all-universal": ("univ-plural", "univ-singular", "univ-unmarked"),
}
SINGLES = ("fact", "univ-plural", "univ-singular", "univ-unmarked")


def union_set(info, classes):
    return {r["i"] for r in info["lines"] if r.get("surface") in classes and r["fail"] != "clean"}


def recover_counts(items, gold, fol, golds_by_id, b):
    """-> counts over eligible items that are wrong before repair (W), for E1, E2 and the single classes."""
    r0 = {x["id"]: x for x in B.S.score_reader(items, gold, fol)}
    out = {"W": 0, **{k: 0 for k in UNIONS}, **{f"single:{s}": 0 for s in SINGLES}}
    for it in items:
        golds = golds_by_id[it["id"]]
        if any(g is None for g in golds) or r0[it["id"]]["correct"]:
            continue
        rows = [fol[s] for s in it["sentences"] + [it["statement"]]]
        info = B.classify_item(it, rows, golds, b)
        if any(r["gold"] != "ok" for r in info["lines"]):
            continue
        try:
            oracle = B.F.decide_ast(info["g_nodes"][:-1], info["g_nodes"][-1])
        except B.F.Failure:
            continue
        if oracle != gold[it["id"]]:
            continue
        out["W"] += 1
        for name, classes in UNIONS.items():
            L = union_set(info, classes)
            out[name] += bool(L) and B.repair(info, L)["label"] == gold[it["id"]]
        for s in SINGLES:
            L = union_set(info, (s,))
            out[f"single:{s}"] += bool(L) and B.repair(info, L)["label"] == gold[it["id"]]
    return out


def main(argv):
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    data, out = Path(argv[0]), Path(argv[1])
    counts = json.loads((out / "counts.json").read_text(encoding="utf-8"))
    rep = {"label": "EXPLORATORY, post-result, decides nothing (PREREG_Z18C_ADD2)", "run": "R1.7 s3", "benches": {}}
    for b in B.BENCHES:
        items, gold = B.load_items(data, b)
        src = B.gold_records(data, b)
        golds_by_id = {it["id"]: B.gold_lines(it, *(src[it["id"]] if it["id"] in src else ([], None)))[0] for it in items}
        res = recover_counts(items, gold, B.load_fol(data, "R1.7", 3), golds_by_id, b)
        ref = counts["benches"][b]["runs"]["R1.7 s3"]
        res["consistent_with_counts_json"] = (res["W"] == ref["wrong_eligible"] and all(
            res[f"single:{s}"] == ref["recovered"][f"surface:{s}"] for s in SINGLES))
        rep["benches"][b] = res
    (out / "union.json").write_text(json.dumps(rep, indent=2, sort_keys=True), encoding="utf-8")
    ok = all(v["consistent_with_counts_json"] for v in rep["benches"].values())
    print(json.dumps({"consistent_with_counts_json": ok}))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
