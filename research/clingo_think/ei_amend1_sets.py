"""PREREG_CT_EI_A_AMEND1 (draft): the new sealed blind set (band A13, 1,000; tag "blind2") and the seed-eligibility set (band
A13, 200; tag "elig"), made by code and deduplicated against the S1A data, every earlier EI set (blind, P3, training pool) and each
other. Prints only counts and hashes; nobody reads the blind set before the rerun ends.
usage: ei_amend1_sets.py OUT_DIR --s1a-data DIR --ei-root DIR"""
import argparse
import hashlib
import json
from pathlib import Path

import ei_blind as B
import ei_verifier as V


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--s1a-data", required=True); ap.add_argument("--ei-root", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    root = Path(a.ei_root)
    extra = sorted(str(p) for p in (root / "blind").glob("blind_A*.jsonl")) + [str(root / "p3" / "p3a_questions.jsonl"),
                                                                              str(root / "train" / "train_A13.jsonl")]
    blind, st_b = B.stage_a(1000, a.s1a_data, tag="blind2", extra=extra, bands={"A13"})
    p_b = out / "blind2_A13.jsonl"
    p_b.write_text("".join(json.dumps(dict(r, band="A13"), sort_keys=True) + "\n" for r in blind["A13"]), encoding="utf-8")
    elig, st_e = B.stage_a(200, a.s1a_data, tag="elig", extra=extra + [str(p_b)], bands={"A13"})
    p_e = out / "elig_A13.jsonl"
    p_e.write_text("".join(json.dumps(dict(r, band="A13"), sort_keys=True) + "\n" for r in elig["A13"]), encoding="utf-8")
    rep = {"engine": V.check_engine(), "stats": {"blind2": st_b, "elig": st_e}, "files": {}}
    for p in (p_b, p_e):
        rows = [json.loads(x) for x in open(p, encoding="utf-8")]
        rep["files"][p.name] = {"items": len(rows), "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                                "gold accepted by verify_informative": f"{sum(V.verify_informative(r, r['G'])['accept'] for r in rows)}/{len(rows)}"}
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
