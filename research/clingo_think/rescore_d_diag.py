"""Rescore the D rows of TASK-CT-S2A-DIAG (results/ct-s2a-diag-3060, afdf593): s2a_diag_3060.py of b9355ec did not compute
"valid" for arm D (its 0 meant "not computed"). This scores the stored D generations with s2_score.check_trace, the scoring of
s2a_eval.py, per item. usage: rescore_d_diag.py REPO OUTDIR   (REPO = a clone of the exchange repo)"""
import gzip
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s2_score as SC  # noqa: E402

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
src = {"train100": repo / "ct-s2a-diag" / "data" / "train100.jsonl.gz", "calI100": repo / "ct-s2a-cal" / "data" / "calI.jsonl.gz"}
items = {k: {it["id"]: it for it in map(json.loads, gzip.open(p, "rt", encoding="utf-8"))} for k, p in src.items()}
res = {"source": "results/ct-s2a-diag-3060 (afdf593)", "scoring": "s2_score.check_trace on the stored gen; budget_hit counts as invalid",
       "models": {}}
for m in ("D_k5_s90", "D_k20_s90", "D_k5_s91", "D_k20_s91"):
    r = json.load(gzip.open(repo / "results" / "ct-s2a-diag-3060" / f"{m}.json.gz"))
    res["models"][m] = {}
    for s in ("train100", "calI100"):
        per = []
        for rec in r["sets"][s]["items"]:
            c = SC.check_trace(items[s][rec["id"]], rec["gen"])
            per.append({"id": rec["id"], "valid": (not rec["budget_hit"]) and c["valid"],
                        "answer_ok": (not rec["budget_hit"]) and c["answer_ok"], "first_bad": c["first_bad"]})
        res["models"][m][s] = {"n": len(per), "valid": sum(p["valid"] for p in per), "answer_ok": sum(p["answer_ok"] for p in per),
                               "items": per}
        print(m, s, res["models"][m][s]["valid"], res["models"][m][s]["answer_ok"])
(out / "D_rescored.json").write_text(json.dumps(res), encoding="utf-8")
(out / "rescore_d_diag.py").write_bytes(Path(__file__).read_bytes())
files = sorted(p for p in out.iterdir() if p.is_file() and p.name != "SHA256SUMS")
(out / "SHA256SUMS").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in files), newline="\n")
