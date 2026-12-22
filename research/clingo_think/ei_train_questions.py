"""PREREG_CT_EI_DRAFT: the EI training-question pools of the selected bands (P3: stage A band A13, stage B band BF4), made by code
with tag "train", deduplicated against the students' data, the sealed blind sets and the P3 question samples.
Stage A: 1,000 questions of band A13 (depths 1-3 cycled, S1A library). Stage B: 2,000 questions, family 4, depths 5 and 7.
usage: ei_train_questions.py OUT_DIR --s1a-data DIR --s2-roots DIR[,DIR...] --blind DIR --p3 DIR"""
import argparse
import hashlib
import json
from pathlib import Path

import ei_blind as B
import ei_verifier as V


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--s1a-data", required=True); ap.add_argument("--s2-roots", required=True)
    ap.add_argument("--blind", required=True); ap.add_argument("--p3", required=True)
    ap.add_argument("--n-a", type=int, default=1000); ap.add_argument("--n-b", type=int, default=2000)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    extra = sorted(str(p) for p in Path(a.blind).glob("blind_A*.jsonl")) + [str(Path(a.p3) / "p3a_questions.jsonl")]
    sets_a, st_a = B.stage_a(a.n_a, a.s1a_data, tag="train", extra=extra, bands={"A13"})
    sets_b, st_b = B.stage_b(a.n_b, a.s2_roots.split(",") + [a.blind, a.p3], tag="train")
    rep = {"engine": V.check_engine(), "stats": {**st_a, **st_b}, "files": {}}
    for name, rows in (("train_A13.jsonl", [dict(r, band="A13") for r in sets_a["A13"]]),
                       ("train_BF4.jsonl", [dict(r, band="BF4") for r in sets_b["BF4"]])):
        p = out / name
        p.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows), encoding="utf-8")
        acc = sum(V.verify(r, r["G"])["accept"] for r in rows)
        rep["files"][name] = {"items": len(rows), "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                              "gold accepted by verify": f"{acc}/{len(rows)}"}
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
