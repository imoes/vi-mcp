"""Z18 A1 development record: the normaliser on ProverQA-hard only (in-sample, descriptive, never evidence). Counts only.

usage: z18a_dev.py DATA_DIR ARM SEED     (ProverQA-hard; reads no other benchmark's items or gold)
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_fol as F          # noqa: E402
import z18a_norm as N        # noqa: E402
import z18c_breaks as B      # noqa: E402


def main(argv):
    data, arm, seed = Path(argv[0]), argv[1], int(argv[2])
    items, gold = B.load_items(data, "proverh")
    fol = B.load_fol(data, arm, seed)
    recs = B.gold_records(data, "proverh")
    c = Counter()
    for it in items:
        rows = [fol[s] for s in it["sentences"] + [it["statement"]]]
        if any(r["end"] == "runaway" for r in rows):
            base = norm = {"label": None, "failure": "runaway"}
            st = {"changed": False}
        else:
            lines = [r["raw"] for r in rows]
            base, _ = N.decide_lines(lines, norm=False)
            ref = F.decide(lines[:-1], lines[-1])
            c["baseline_equals_frozen_scorer"] += (base["label"], base["failure"]) == (ref["label"], ref["failure"])
            norm, st = N.decide_lines(lines, norm=True)
        g = gold[it["id"]]
        c["n"] += 1
        c["reader_changed"] += st["changed"]
        c["base_right"] += base["label"] == g
        c["norm_right"] += norm["label"] == g
        c["norm_only"] += norm["label"] == g and base["label"] != g
        c["base_only"] += base["label"] == g and norm["label"] != g
        pairs, stmt = recs[it["id"]]
        glines, _ = B.gold_lines(it, pairs, stmt)
        if all(isinstance(x, str) for x in glines):
            gb, _ = N.decide_lines(glines, norm=False)
            if gb["label"] == g:
                c["gold_eligible"] += 1
                gn, gst = N.decide_lines(glines, norm=True)
                c["gold_changed"] += gst["changed"]
                c["gold_flip"] += gn["label"] != g
    print(json.dumps(dict(sorted(c.items())), indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
