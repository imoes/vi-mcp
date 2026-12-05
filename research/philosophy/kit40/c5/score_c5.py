"""kit40 C5 scorer (PREREG_kit40_c5; exploratory, in-sample): reader+solver (arm 2) on the split H prompts vs the stored kit40
reader answers on the unsplit H prompts.

usage: score_c5.py SEED_PKG EVAL_KIT40.jsonl EVAL_C5.jsonl NAME=KIT40_READER.jsonl,C5_READER.jsonl [...]   -> JSON on stdout

Refuses (exit 2) when clingo cannot be imported, and (exit 3) when every scored item of one arm of one adapter is a solver error
(the failure mode of the frozen kit40 scorer without clingo). An unchanged item (no sentence split) is scored from its kit40
reader answer in both arms. arm 2 = score_k40.arm2, unchanged. The output has no timings."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

try:
    import clingo  # noqa: F401  - checked first: without it every verdict would fail silently
except ImportError:
    sys.stderr.write("refused: clingo cannot be imported\n")
    sys.exit(2)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import score_k40 as K  # noqa: E402

S = K.S
FAMILIES = ("F1", "F2", "F3", "F4")
MIN_DISCORDANT = 10
LINE = re.compile(r"^\s*\[(\d+)\]\s*(.*)$")


def piece_rows(item, text):
    """per ORIGINAL sentence: gold Counter and the atoms on the lines of its pieces (split items) or its own line (unsplit)"""
    lines = {}
    for raw in text.split("Statements:")[0].splitlines():
        m = LINE.match(raw)
        if m:
            c = lines.setdefault(int(m.group(1)), Counter())
            c.update(f"{a.group(1)}({re.sub(r'\s', '', a.group(2))})" for a in S.ATOM.finditer(m.group(2)))
    sents = item["meta"]["sentences"]
    owner = {j: p["orig"] for j, p in enumerate(item["meta"]["pieces"], 1)} if "pieces" in item["meta"] else {i: i for i in range(1, len(sents) + 1)}
    pred = {}
    for j, c in lines.items():
        if j in owner:
            pred.setdefault(owner[j], Counter()).update(c)
    return [(len(s["facts"]), Counter(re.sub(r"\s", "", f) for f in s["facts"]), pred.get(i, Counter())) for i, s in enumerate(sents, 1)]


def verdict(b, c):
    n = b + c
    if n < MIN_DISCORDANT:
        return "not decided"
    p = K.mcnemar(b, c)
    return "holds" if c > b and p < K.ALPHA else ("worse" if b > c and p < K.ALPHA else "no effect")


def main():
    pkg, base = S.K36.load_pkg(sys.argv[1]), [x for x in S.load(sys.argv[2]) if x["meta"]["subset"] == "H"]
    split = {x["meta"]["orig_id"]: x for x in S.load(sys.argv[3])}
    runs = {}
    for arg in sys.argv[4:]:
        name, paths = arg.split("=", 1)
        p40, p5 = paths.split(",")
        r40 = {r["id"]: r for r in S.load(p40)}
        r5 = {r["id"]: r for r in S.load(p5)}
        recs, err = [], Counter()
        for x in base:
            gold, a40 = x["meta"]["gold"], r40.get(x["id"], {})
            u, ue, _ = K.arm2(pkg, gold, a40) if a40 else (False, False, 0.0)
            sx = split.get(x["id"])
            if sx is None:
                s, se, item, ans = u, ue, x, a40
            else:
                ans = r5.get(sx["id"], {})
                s, se, _ = K.arm2(pkg, gold, ans) if ans else (False, False, 0.0)
                item = sx
            err["unsplit"] += ue
            err["split"] += se
            world = S.gold_atoms(x["meta"]["facts"])
            recs.append({"family": x["meta"]["family"], "changed": sx is not None, "unsplit": u, "split": s,
                         "split_missing": sx is not None and not ans,
                         "facts_exact_unsplit": S.atoms_of(a40.get("tuned", "")) == world,
                         "facts_exact_split": S.atoms_of(ans.get("tuned", "")) == world,
                         "rows": piece_rows(item, ans.get("tuned", "")), "rows_unsplit": piece_rows(x, a40.get("tuned", ""))})
        if err["split"] == len(recs) or err["unsplit"] == len(recs):
            sys.stderr.write(f"refused: every item of an arm of {name} is a solver error\n")
            sys.exit(3)
        fam = {}
        for f in FAMILIES:
            rr = [r for r in recs if r["family"] == f]
            b = sum(1 for r in rr if r["unsplit"] and not r["split"])
            c = sum(1 for r in rr if r["split"] and not r["unsplit"])
            om = {}
            for key in ("rows_unsplit", "rows"):
                acc = {}
                for r in rr:
                    for k, g, p in r[key]:
                        d = acc.setdefault(str(k), [0, 0])
                        d[0] += sum((g - p).values())
                        d[1] += k
                om["unsplit" if key == "rows_unsplit" else "split"] = {k: {"omitted": v[0], "gold_facts": v[1]} for k, v in sorted(acc.items())}
            fam[f] = {"n": len(rr), "changed": sum(r["changed"] for r in rr), "split_missing": sum(r["split_missing"] for r in rr),
                      "unsplit": sum(r["unsplit"] for r in rr), "split": sum(r["split"] for r in rr),
                      "unsplit_only": b, "split_only": c, "p": K.mcnemar(b, c),
                      "facts_exact_unsplit": sum(r["facts_exact_unsplit"] for r in rr),
                      "facts_exact_split": sum(r["facts_exact_split"] for r in rr), "omissions_by_k": om}
        fam["F2"]["H1"] = verdict(fam["F2"]["unsplit_only"], fam["F2"]["split_only"])
        others = ("F1", "F3", "F4")
        for f, a in zip(others, K.holm([fam[f]["p"] for f in others])):
            fam[f]["p_holm"] = a
            fam[f]["harm"] = fam[f]["unsplit_only"] > fam[f]["split_only"] and a < K.ALPHA
        runs[name] = {"families": fam, "solver_error": dict(err), "unchanged_items": sum(not r["changed"] for r in recs)}
    out = {"runs": runs}
    if len(runs) == 5:
        k = sum(r["families"]["F2"]["H1"] == "holds" for r in runs.values())
        decided = sum(r["families"]["F2"]["H1"] != "not decided" for r in runs.values())
        out["H1"] = ("holds" if k >= 4 else "seed-dependent" if k >= 2
                     else "does not hold" if decided >= 4 else "not decided")
        out["H1_counts"] = dict(Counter(r["families"]["F2"]["H1"] for r in runs.values()))
        out["no_harm"] = "holds" if not any(r["families"][f]["harm"] for r in runs.values() for f in ("F1", "F3", "F4")) else "violated"
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
