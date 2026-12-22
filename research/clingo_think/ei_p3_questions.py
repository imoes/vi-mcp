"""PREREG_CT_EI_DRAFT P3: the training-question samples for the hit-rate pre-check, made by code with their own seed tag ("p3"),
deduplicated against everything the students saw AND against the sealed blind sets (which are read only as dedup keys).
Stage A: 100 questions per candidate band (A13 = depths 1-3 cycled, A4, A5), S1A library "ct:lib:s1".
Stage B: 200 questions, family-4 wording, depths 5 and 7 (100 each), held-out templates.
Same generators as ei_blind.py (tag "blind" there reproduces the sealed sets; checked 2026-12-09).
usage: ei_p3_questions.py OUT_DIR --s1a-data DIR --s2-roots DIR[,DIR...] --blind DIR [--n-a 100] [--n-b 200]"""
import argparse
import hashlib
import json
from pathlib import Path

import ei_blind as B
import ei_verifier as V


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--s1a-data", required=True); ap.add_argument("--s2-roots", required=True)
    ap.add_argument("--blind", required=True); ap.add_argument("--n-a", type=int, default=100); ap.add_argument("--n-b", type=int, default=200)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    blind_a = sorted(str(p) for p in Path(a.blind).glob("blind_A*.jsonl"))
    sets_a, st_a = B.stage_a(a.n_a, a.s1a_data, tag="p3", extra=blind_a)
    sets_b, st_b = B.stage_b(a.n_b, a.s2_roots.split(",") + [a.blind], tag="p3")
    rep = {"engine": V.check_engine(), "stats": {**st_a, **st_b}, "files": {}}
    rows_a = [dict(r, band=band) for band, rows in sets_a.items() for r in rows]
    rows_b = [dict(r, band="BF4") for r in sets_b["BF4"]]
    for name, rows in (("p3a_questions.jsonl", rows_a), ("p3b_questions.jsonl", rows_b)):
        p = out / name
        p.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows), encoding="utf-8")
        acc = sum(V.verify(r, r["G"])["accept"] for r in rows)
        rep["files"][name] = {"items": len(rows), "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                              "gold accepted by verify": f"{acc}/{len(rows)}"}
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
