"""Z18 Gate 0 recount (after the coordinator's first count): recomputes every bar of PREREG §7 revision 2 from the per-item lines,
without z18_gate0.py's summary code, and compares with gate0_summary.json.

usage: z18_gate0_recount.py GATE0_DIR
"""
import json
import sys
from collections import Counter
from pathlib import Path


def lines(path):
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]


def main(argv=None):
    d = Path((sys.argv[1:] if argv is None else argv)[0])
    summary = json.loads((d / "gate0_summary.json").read_text(encoding="utf-8"))
    pw = lines(d / "gate0_pw.jsonl")
    decided = [r for r in pw if r["gold"] in ("True", "False") and r["failure"] != "inconsistent"]
    miss = [r for r in decided if r["label"] != r["gold"]]
    agree = sum(r["label"] == r["gold"] for r in pw)
    stronger = sum(r["gold"] == "Uncertain" and r["label"] in ("True", "False") for r in pw)
    inconsistent = sum(r["failure"] == "inconsistent" for r in pw)
    flips = sum(r["label"] != r["label_d2"] for r in pw)
    swaps = sum({r["gold"], r["label"]} == {"True", "False"} for r in pw)
    pq = lines(d / "gate0_pq.jsonl")
    pq_agree = sum(r["fol"] == r["tt"] for r in pq)
    fo = lines(d / "gate0_fo.jsonl")
    fo_ok = sum(bool(r["ok"]) for r in fo)
    mine = {
        "G0-PW": {"n": len(pw), "decided": len(decided), "decided_agree": len(decided) - len(miss), "pass": bool(decided) and not miss,
                  "agree": agree, "classically_stronger": stronger, "inconsistent": inconsistent, "d2_flips": flips,
                  "true_false_swaps": swaps, "classes": dict(Counter(r["failure"] or "label" for r in pw))},
        "G0-PQ": {"problems": len(pq), "agree": pq_agree, "agree_pass": pq_agree == len(pq) == 2000,
                  "labels": dict(Counter(r["fol"] for r in pq)), "parsed_from_summary": summary["G0-PQ"]["parsed"],
                  "formulas_from_summary": summary["G0-PQ"]["formulas"]},
        "G0-FO": {"stories": len(fo), "ok": fo_ok, "rate": fo_ok / len(fo) if fo else 0.0, "pass": len(fo) == 340 and fo_ok / 340 >= 0.90,
                  "classes": dict(Counter(r["failure"] or "consistent" for r in fo))},
    }
    checks = {
        "PW decided/agree/pass": (summary["G0-PW"]["decided"], summary["G0-PW"]["decided_agree"], summary["G0-PW"]["pass"]) ==
                                 (mine["G0-PW"]["decided"], mine["G0-PW"]["decided_agree"], mine["G0-PW"]["pass"]),
        "PW agree/stronger/inconsistent/flips": (summary["G0-PW"]["agree"], summary["G0-PW"]["classically_stronger"],
                                                 summary["G0-PW"]["inconsistent"], summary["G0-PW"]["d2_flips"]) ==
                                                (agree, stronger, inconsistent, flips),
        "PQ agree": summary["G0-PQ"]["agree"] == pq_agree,
        "FO ok": summary["G0-FO"]["ok"] == fo_ok,
    }
    print(json.dumps({"recount": mine, "summary_matches": checks}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
