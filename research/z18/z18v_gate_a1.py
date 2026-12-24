"""Z18 stage 1, Amendment 1 gate (PREREG_Z18V.md §11), CPU. It runs before the frozen scorer's verdict counts and can only turn it
into NOT TESTABLE; it never changes a count.

usage: z18v_gate_a1.py A1_OUT B_BUILD OUT.json [RUN1_OUT]
  A1_OUT    the Amendment 1 slot's out/: lstar.json, vocab_V_s*.jsonl, inv_W_s*.jsonl, inv_Wother_s*.jsonl
  B_BUILD   Z18 B's build (items_inv_{proverh,folio}.jsonl: the testable items)
  RUN1_OUT  optional, the first slot's out/: the descriptive agreement of rows that ran without OOM in both runs

L* = the smallest total length (prompt + generated tokens) at which the preflight's batch-1 generation ran out of memory; if no
preflight repeat ran out of memory, L* = the context length it reached. A batch-1 OOM row with oom_total_len >= 0.9 L* is `long`: a
genuine runaway, wrong as frozen. Any other OOM row is `infra`: an infrastructure failure.
Gate: NOT TESTABLE if the preflight is missing or has no repeat, or if on any seed more than MAX_INFRA testable ProverQA-hard items
are touched by an `infra` row of vocab_V_s<i> or inv_W_s<i> (the union). Otherwise TESTABLE, and the frozen scorer's verdict stands
(its counts include every OOM row as wrong). W-other (sanity control) and FOLIO (descriptive) are reported, never gated.
"""
import json
import sys
from pathlib import Path

SEEDS = (1, 2, 3)
BENCHES = ("proverh", "folio")
LONG_SHARE = 0.9
MAX_INFRA = 5                  # 1 % of the 500 ProverQA-hard items


def load(path):
    p = Path(path)
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else None


def lstar(path):
    p = Path(path)
    if not p.exists():
        return None
    runs = json.loads(p.read_text(encoding="utf-8")).get("runs") or []
    if not runs:
        return None
    ooms = [r["total_len"] for r in runs if r["oom"]]
    return {"L_star": min(ooms) if ooms else min(r["total_len"] for r in runs), "any_oom": bool(ooms), "repeats": len(runs),
            "total_lens": [r["total_len"] for r in runs]}


def oom_class(row, threshold):
    if not row.get("oom"):
        return None
    return "long" if row.get("oom_total_len", 0) >= threshold else "infra"


def item_of(key):
    return str(key).split("#", 1)[0]


def touched(rows, testable, threshold):
    """-> {class: set of testable item ids} for the OOM classes, plus genuine runaways without OOM."""
    out = {"long": set(), "infra": set(), "runaway_no_oom": set()}
    for r in rows or []:
        i = item_of(r["key"])
        if i not in testable:
            continue
        c = oom_class(r, threshold)
        if c:
            out[c].add(i)
        elif r.get("end") == "runaway":
            out["runaway_no_oom"].add(i)
    return out


def agreement(rows1, rows2):
    if rows1 is None or rows2 is None:
        return None
    a = {str(r["key"]): r for r in rows1 if not r.get("oom")}
    b = {str(r["key"]): r for r in rows2 if not r.get("oom")}
    both = sorted(set(a) & set(b))
    same = sum(1 for k in both if a[k]["raw"] == b[k]["raw"] and a[k]["end"] == b[k]["end"])
    return {"both_without_oom": len(both), "identical": same, "share": same / len(both) if both else None}


def gate(a1_out, b_build, run1_out=None):
    a1_out = Path(a1_out)
    testable = {}
    for b in BENCHES:
        rows = load(Path(b_build) / f"items_inv_{b}.jsonl")
        testable[b] = {str(it["id"]) for it in rows if it["testable"]}
    ls = lstar(a1_out / "lstar.json")
    res = {"lstar": ls, "long_share": LONG_SHARE, "max_infra": MAX_INFRA, "seeds": {}, "reasons": []}
    if ls is None:
        res["gate"] = "NOT TESTABLE"
        res["reasons"].append("preflight L* missing")
        return res
    threshold = LONG_SHARE * ls["L_star"]
    res["threshold_total_len"] = threshold
    for s in SEEDS:
        blk = {}
        for name in (f"vocab_V_s{s}", f"inv_W_s{s}", f"inv_Wother_s{s}"):
            rows = load(a1_out / f"{name}.jsonl")
            blk[name] = {"missing": rows is None}
            for b in BENCHES:
                t = touched(rows, testable[b], threshold)
                blk[name][b] = {k: len(v) for k, v in t.items()}
                blk[name][b]["_infra_ids"] = t["infra"]
            if run1_out is not None:
                blk[name]["agreement_with_run1"] = agreement(load(Path(run1_out) / f"{name}.jsonl"), rows)
        union = blk[f"vocab_V_s{s}"]["proverh"]["_infra_ids"] | blk[f"inv_W_s{s}"]["proverh"]["_infra_ids"]
        blk["gate_infra_proverh_items"] = len(union)
        if blk[f"vocab_V_s{s}"]["missing"] or blk[f"inv_W_s{s}"]["missing"]:
            res["reasons"].append(f"seed {s}: an output file is missing")
        if len(union) > MAX_INFRA:
            res["reasons"].append(f"seed {s}: {len(union)} ProverQA-hard items touched by infrastructure OOM (> {MAX_INFRA})")
        for name in (f"vocab_V_s{s}", f"inv_W_s{s}", f"inv_Wother_s{s}"):
            for b in BENCHES:
                blk[name][b].pop("_infra_ids")
        res["seeds"][str(s)] = blk
    res["gate"] = "NOT TESTABLE" if res["reasons"] else "TESTABLE"
    return res


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) not in (3, 4):
        raise SystemExit(__doc__)
    res = gate(argv[0], argv[1], argv[3] if len(argv) == 4 else None)
    Path(argv[2]).write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"gate": res["gate"], "reasons": res["reasons"], "lstar": res["lstar"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
