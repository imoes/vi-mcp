"""POST HOC, descriptive only (decides nothing): does C7's H2 survive without the looping items? Asked by the coordinator after the
recount of 07.12.2026, because s46 shows a degeneration sign on M (dup_atoms 573, 24 budget + 6 stop finishes). Not in
PREREG_kit41_c7; written after the C7 scores were read.

A "looping" item: in either arm (C7 or control) the answer did not end at its block (tuned_finish != "block_end"), or its reader
block writes an atom again on a sentence's own line(s) (dedupe_c7 dup_atoms > 0). Two exclusions are reported: by finish only, and by
finish or duplicate. Per exclusion and seed: the H2 sign-flip (score_c7's sign_flip and omissions, unchanged) and H1's McNemar
(score_c7's paired) on the remaining M items.

usage: posthoc_c7_loops.py SEED_PKG EVAL_M.jsonl SEED=C7_M,CTRL_M [...]   -> JSON on stdout, no timings"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import score_c7 as C  # noqa: E402

D, S = C.D, C.S


def flags(items, answers):
    out = {}
    for x in items:
        a = answers.get(x["id"]) or {}
        text = a.get("tuned", "")
        out[x["id"]] = {"finish": a.get("tuned_finish") != "block_end", "dup": D.dedup(x, text)[2] > 0}
    return out


def h2(items, m7, mc):
    o7 = [sum(o for _, o in C.omissions(x, m7[x["id"]]["text"])) for x in items]
    oc = [sum(o for _, o in C.omissions(x, mc[x["id"]]["text"])) for x in items]
    d = [c - s for c, s in zip(oc, o7)]
    nz, tot = sum(1 for v in d if v), sum(d)
    p = C.sign_flip(d)
    return {"n": len(items), "c7_omitted": sum(o7), "control_omitted": sum(oc), "sum_d": tot, "nonzero_items": nz, "p": p,
            "verdict_if_rule_applied": C.verdict(nz, tot > 0, tot < 0, p)}


def main():
    pkg = S.K36.load_pkg(sys.argv[1])
    M = list(S.load(sys.argv[2]))
    out = {}
    for arg in sys.argv[3:]:
        name, paths = arg.split("=", 1)
        ld = [{r["id"]: r for r in S.load(q)} for q in paths.split(",")]
        m7, _ = C.arm(pkg, M, ld[0], "M/C7", name)
        mc, _ = C.arm(pkg, M, ld[1], "M/control", name)
        f7, fc = flags(M, ld[0]), flags(M, ld[1])
        res = {"looping_counts": {
            "c7_finish": sum(v["finish"] for v in f7.values()), "c7_dup": sum(v["dup"] for v in f7.values()),
            "control_finish": sum(v["finish"] for v in fc.values()), "control_dup": sum(v["dup"] for v in fc.values())}}
        for tag, bad in (("all_items", lambda i: False),
                         ("without_finish", lambda i: f7[i]["finish"] or fc[i]["finish"]),
                         ("without_finish_or_dup", lambda i: f7[i]["finish"] or fc[i]["finish"] or f7[i]["dup"] or fc[i]["dup"])):
            keep = [x for x in M if not bad(x["id"])]
            res[tag] = {"H2": h2(keep, m7, mc), "H1": C.paired(keep, m7, mc)}
        out[name] = res
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
