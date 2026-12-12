"""kit42, the prereg's descriptive "omissions per sentence" (the frozen scorer does not count them): gold sentences of T and kit40 H whose
line in the answer holds no atom, and gold atoms missing from their sentence's line, per run. Counts only.
usage: omissions_k42.py KIT42_DATA C8_ANSWERS_DIR KIT40_SCORES_DIR      -> JSON on stdout"""
import contextlib
import io
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
with contextlib.redirect_stdout(io.StringIO()):
    import spread_k42 as Z
out = {}
for run in ("s44", "s45", "s46", "r2s44", "k42s44", "k42s45", "k42s46", "k42r2s44"):
    for s in "TH":
        ans = {r["id"]: r for r in Z.S.load(Z.path(run, s))}
        n = empty = gold = missing = 0
        for x in Z.EV[s]:
            for r in Z.P.sentence_rows(x, ans[x["id"]].get("tuned", ""))[0]:
                n += 1
                empty += not r["pred"] and bool(r["gold"])
                gold += sum(r["gold"].values())
                missing += sum((r["gold"] - r["pred"]).values())
        out[f"{run} {s}"] = {"sentences": n, "line_empty": empty, "gold_atoms": gold, "missing_from_line": missing}
print(json.dumps(out, indent=1))
