"""qread3 stage 5, Amendment 1: the running pool of the training text during the Qwen4 writing. Reads files only; calls no model.

usage:
  pool_s5.py PKG_1_2_0.py WORLDS_DIR WRITER_DIR S2_TEXTS_DIR S2_AUDIT S3_TEXTS_DIR S4_TEXTS_DIR

Prints one JSON report:
- per source (Q, Q3) and rung: kept, failed, kept by attempt, and the fail-reason table (texts_*/failed_* of WRITER_DIR);
- per arm (Tq: Q, Q3, K; Tw: Q, Q3, K, Wspent): the sentence counts by facts after deduplication, both shares and whether both floors
  hold (`shares_hold`).
The arm counts are computed with build_kit_s5's own functions in build_kit_s5.build's order (checked, dedup, fact_counts, shares_hold).
There is one difference, which is forced: Q and Q3 have no Qwen4 audit yet, so their code-checked texts all count (checked(..., audit=None)).
K and Wspent are read with their pinned audits, exactly as in the build.
The audit can only remove Q and Q3 texts. A pool that holds the floors before the audit can therefore miss them after it.
Amendment 1 names this, and the kit build stays the deciding check."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_kit_s5 as BK  # noqa: E402
import s5_common as S5  # noqa: E402

C = S5.C


def rows_or_empty(p):
    return S5.rows(p) if Path(p).is_file() else []


def writer_table(wdir, tag):
    t, f = rows_or_empty(wdir / f"texts_{tag}.jsonl"), rows_or_empty(wdir / f"failed_{tag}.jsonl")
    out = defaultdict(lambda: {"kept": 0, "failed": 0, "kept_by_attempt": Counter(), "fail_reasons": Counter()})
    for x in t:
        out[x["rung"]]["kept"] += 1
        out[x["rung"]]["kept_by_attempt"][x["attempts"]] += 1
    for x in f:
        out[x["rung"]]["failed"] += 1
        out[x["rung"]]["fail_reasons"][x["why"]] += 1
    return {r: {"kept": v["kept"], "failed": v["failed"],
                "yield": round(v["kept"] / (v["kept"] + v["failed"]), 4) if v["kept"] + v["failed"] else None,
                "kept_by_attempt": dict(sorted(v["kept_by_attempt"].items())), "fail_reasons": dict(v["fail_reasons"].most_common())}
            for r, v in sorted(out.items())}


def shares(c):
    n = sum(c.values())
    return {"n": n, "two_or_three": round((c[2] + c[3]) / n, 4) if n else None, "three": round(c[3] / n, 4) if n else None,
            "floors_hold": S5.shares_hold(c)}


def pool(a):
    pkg_path, wdir, qdir, s2, s2_audit, s3, s4 = a[0], Path(a[1]), Path(a[2]), Path(a[3]), a[4], Path(a[5]), Path(a[6])
    C.load_pkg(pkg_path)
    tr = {w["id"]: w for w in BK.need(wdir / "worlds_train.jsonl")}
    srcs = {}
    for tag in ("Q", "Q3"):
        srcs[tag], _ = BK.checked(rows_or_empty(qdir / f"texts_{tag}.jsonl"), tr, None, tag)
    w2 = {w["id"]: w for w in BK.need(s2 / "worlds.jsonl", "s2_worlds")}
    srcs["K"], _ = BK.checked(BK.need(s2 / "texts_K.jsonl", "s2_texts_K"), w2, BK.audit_map(s2_audit, "K", "s2_audit"), "K")
    ws = []
    for d, wpin, tpin, apin, apath in ((s2, "s2_worlds", "s2_texts_W", "s2_audit", s2_audit),
                                       (s3, "s3_worlds", "s3_texts_W", "s3_audit", s3 / "audit.jsonl"),
                                       (s4, "s4_worlds", "s4_texts_W", "s4_audit", s4 / "audit.jsonl")):
        wmap = {w["id"]: w for w in BK.need(d / "worlds.jsonl", wpin)}
        got, _ = BK.checked(BK.need(d / "texts_W.jsonl", tpin), wmap, BK.audit_map(apath, "W", apin), "Wspent")
        ws += got
    srcs["Wspent"] = ws
    arms = {"Tq": ("Q", "Q3", "K"), "Tw": ("Q", "Q3", "K", "Wspent")}
    rep = {"writer": {tag: writer_table(qdir, tag) for tag in ("Q", "Q3")},
           "sources": {s: S5.fact_counts(srcs[s]) for s in srcs}, "test_counts": S5.TEST_COUNTS,
           "note": "Q and Q3 counted before Qwen4's audit (pre-audit pool)"}
    for arm, ss in arms.items():
        kept, dd = BK.dedup([r for s in ss for r in srcs[s]])
        c = S5.fact_counts(kept)
        rep[arm] = {"by_facts": c, "dedup": dd, **shares(c)}
    rep["both_arms_hold"] = rep["Tq"]["floors_hold"] and rep["Tw"]["floors_hold"]
    return rep


def main():
    if len(sys.argv) != 8:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    print(json.dumps(pool(sys.argv[1:]), indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
