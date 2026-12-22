"""Z17 go/no-go before the sealed test set is opened (docs/Z17_GATE.md): fixed numbers on dev items, no judgement on the day.

  python -I scripts/z17_gate.py RESULTS.jsonl --ids IDS.txt [--c1-ids IDS.txt] --ledger research/z17/gate_ledger.jsonl

Every reading is written to the ledger (committed). Gate items serve at most MAX_USES times: each further try with changed instruments
would select on them. The same results file may be read again. Exit code 4 = used up, new dev items are needed.

RESULTS is results.jsonl of one z17_run.py run with parts g,m1,m2,jg,jn and c1 on the gate items (never used to shape a prompt). Every
instrument is read per language. What is missing is not measured, and not measured is a no-go. A call error, an item without a text
and a corrupted reply count as a failure of the instrument. Prints counts and verdicts only, no text; exit code 0 = go, 3 = no-go.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import z17_roundtrip as R  # noqa: E402

LANGS = ("de", "en")
MAX_USES = 2
G_ITEMS, G_MAX_FAIL = 250, 6       # reader on G texts, closed score: 2.4 %; the test bar is 20 of 600 (3.3 %)
C1_ITEMS, C1_MIN = 50, 48          # reader on a blind writer's texts; the test bar is 95 % of 100
M1_MIN, M1_N = 0.95, 100           # omission detected (test bar 95 %)
M2_MIN, M2_N = 0.95, 60            # negation kind recovered (the prereg names no number)
N_MIN, N_N = 0.92, 200             # planted errors found (test bar 90 %)
TYPE_MIN, TYPE_N = 0.80, 20        # ... and in every error type with at least TYPE_N cases
JG_MAX = 6                         # G texts flagged, of G_ITEMS (H4's test bar is 20 of 600)


def bad(r: dict) -> bool:
    return bool("error" in r or r.get("corrupt") or r.get("no_output"))


def closed_exact(r: dict) -> bool:
    if bad(r) or "bt_text" not in r:
        return False
    got = R.parse_bt(r["bt_text"])[0]
    return R.close(got) == (got - set(r["extra"])) | set(r["missing"])


def check(n_ok: int, n: int, need_n: int, ok: bool) -> dict:
    return {"ok": n_ok, "n": n, "pass": n >= need_n and ok, **({} if n >= need_n else {"not_measured": f"{n} of {need_n} needed"})}


def gate(rows: list[dict], ids: set, c1_ids: set) -> dict:
    out = {}
    for lang in LANGS:
        by = {}
        for r in rows:
            if r["lang"] != lang or r["id"] not in (c1_ids if r["part"] == "c1" else ids):
                continue
            d = by.setdefault(r["part"], {})
            if r["id"] in d:
                raise SystemExit(f"two rows for {r['part']} {lang}: a gate run is made once")
            d[r["id"]] = r
        p = lambda k: list(by.get(k, {}).values())
        g, c1, m1, m2, jn, jg = (p(k) for k in ("g", "c1", "m1", "m2", "jn", "jg"))
        ge, ce = sum(map(closed_exact, g)), sum(map(closed_exact, c1))
        md = sum(bool(r.get("detected")) and not bad(r) for r in m1)
        mr = sum(bool(r.get("recovered")) and not bad(r) for r in m2)
        found = lambda rs: sum(r.get("grammatical") is False and not bad(r) for r in rs)
        clean = sum(r.get("grammatical") is True and not bad(r) for r in jg)
        reader = {"g": check(ge, len(g), G_ITEMS, len(g) - ge <= G_MAX_FAIL), "c1": check(ce, len(c1), C1_ITEMS, ce >= C1_MIN),
                  "m1": check(md, len(m1), M1_N, md >= M1_MIN * len(m1)), "m2": check(mr, len(m2), M2_N, mr >= M2_MIN * len(m2))}
        judge = {"n": check(found(jn), len(jn), N_N, found(jn) >= N_MIN * len(jn)),
                 "g_clean": check(clean, len(jg), G_ITEMS, len(jg) - clean <= JG_MAX)}
        for t in sorted({r.get("error_type", "unknown") for r in jn}):
            rs = [r for r in jn if r.get("error_type", "unknown") == t]
            k = found(rs)
            judge["n_" + t] = {"ok": k, "n": len(rs), "pass": len(rs) < TYPE_N or k >= TYPE_MIN * len(rs),
                               **({} if len(rs) >= TYPE_N else {"not_gated": f"fewer than {TYPE_N}"})}
        out[lang] = {"reader": reader, "judge": judge, "reader_pass": all(x["pass"] for x in reader.values()),
                     "judge_pass": all(x["pass"] for x in judge.values())}
    rd, jd = {x: out[x]["reader_pass"] for x in LANGS}, {x: out[x]["judge_pass"] for x in LANGS}
    out["verdict"] = {"open_test_set": rd["de"] and rd["en"],
                      "judge_runs": {x: rd["de"] and rd["en"] and jd[x] for x in LANGS},
                      "measurable": {"H1": rd["de"], "H2": rd["en"], "H3": True, "H4": jd["de"] and jd["en"], "H5": jd["de"]}}
    return out


def uses(ledger: list[dict], ids: set, results_sha: str) -> int:
    """How many other results were already read on any of these items."""
    return len({x["results_sha256"] for x in ledger if ids & set(x["ids"])} - {results_sha})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("results")
    ap.add_argument("--ids", required=True, help="the gate items, one id per line, fixed before the run")
    ap.add_argument("--c1-ids", help="the items of the C1 texts; default: --ids")
    ap.add_argument("--ledger", required=True)
    a = ap.parse_args()
    ids = {x.strip() for x in open(a.ids, encoding="utf-8") if x.strip()}
    c1 = {x.strip() for x in open(a.c1_ids, encoding="utf-8") if x.strip()} if a.c1_ids else ids
    sha = hashlib.sha256(open(a.results, "rb").read()).hexdigest()
    ledger = [json.loads(x) for x in open(a.ledger, encoding="utf-8") if x.strip()] if os.path.exists(a.ledger) else []
    if uses(ledger, ids | c1, sha) >= MAX_USES:
        print(f"these gate items were already used {MAX_USES} times: new dev items are needed")
        sys.exit(4)
    res = gate([json.loads(x) for x in open(a.results, encoding="utf-8") if x.strip()], ids, c1)
    if not any(x["results_sha256"] == sha for x in ledger):
        with open(a.ledger, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "results_sha256": sha,
                                "verdict": res["verdict"], "ids": sorted(ids | c1)}) + "\n")
    print(json.dumps(res, indent=1))
    sys.exit(0 if res["verdict"]["open_test_set"] else 3)


if __name__ == "__main__":
    main()
