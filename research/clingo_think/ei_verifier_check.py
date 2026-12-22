"""PREREG_CT_EI_DRAFT §3 check of the hardened verifier against data that already exists (no model runs, no new outputs read:
the eval files used here were recounted and published long ago).
1. Every gold program of the test files passes verify() and audit() (else the verifier would refuse right programs).
2. On stored first-try programs of an eval file, verify() is compared with the stored first-try flag 'none' (s2_score.semantic):
   every disagreement is listed with its refusal class. A hardened verifier may only refuse MORE, never accept what semantic
   refused (that would be a new loophole).
usage: ei_verifier_check.py DATA_DIR EVAL_JSON [SET ...]  -> JSON on stdout"""
import collections
import hashlib
import json
import sys
from pathlib import Path

import ei_verifier as V


def main():
    data, ev = Path(sys.argv[1]), json.load(open(sys.argv[2], encoding="utf-8"))
    sets = sys.argv[3:] or ["testI", "testT7", "testD7"]
    ev_path = Path(sys.argv[2])
    out = {"engine": V.check_engine(), "eval": "/".join(ev_path.parts[-2:]),  # no home path in a public repo file
           "eval_sha256": hashlib.sha256(ev_path.read_bytes()).hexdigest(), "sets": {}}
    for name in sets:
        items = {(j := json.loads(x))["id"]: j for x in open(data / f"{name}.jsonl", encoding="utf-8")}
        gold_v = sum(V.verify(it, it["G"])["accept"] for it in items.values())
        gold_a = sum(V.audit(it, it["G"], k=50)["accept"] for it in items.values())
        cmp = collections.Counter()
        refused = collections.Counter()
        accepted_not_semantic = []
        for r in ev["sets"][name]["items"]:
            sem = str(r["none"]) == "True"
            v = V.verify(items[r["id"]], r.get("gen") or "")
            cmp[(sem, v["accept"])] += 1
            if sem and not v["accept"]:
                refused[v["reason"].split(" (")[0].split(" on ")[0]] += 1
            if v["accept"] and not sem:
                accepted_not_semantic.append(r["id"])
        out["sets"][name] = {
            "items": len(items), "gold accepted by verify": gold_v, "gold accepted by audit (k=50)": gold_a,
            "semantic/verify": {f"semantic={a} verify={b}": n for (a, b), n in sorted(cmp.items())},
            "semantic-right but refused, by class": dict(refused),
            "accepted but not semantic (must be 0)": accepted_not_semantic}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
