"""kit41 C6 scorer (PREREG_kit41_c6 + amendment 1): does training on counterfactual-block rows make the verdict follow a forced Facts
block, at what cost?

usage: score_c6.py SEED_PKG EVAL_C4.jsonl EVAL_KIT40.jsonl SEED=C6_C4,CTRL_C4,C6_FULL,CTRL_FULL [...]   -> JSON on stdout
  SEED is 44, 45 or 46. C6_C4 / CTRL_C4: answers to eval_c4.jsonl (phil_answers_k38.py, forced prefix) of the C6 adapter and of the
  kit40 control adapter of the same seed. C6_FULL / CTRL_FULL: their kit40 full answers (phil_answers_k40.py full, eval_kit40.jsonl).

Per item, paired C6 vs control, discordant counts b = C6 only, c = control only, exact McNemar (score_k40.mcnemar):
  H1 (primary, per seed): the 80 C4 mut items, follow = score_c4.judge == "follow".
     "holds" b > c, p < 0.05, b + c >= 10; "reverse" c > b, p < 0.05, b + c >= 10; "no effect" otherwise; "not decided" b + c < 10.
     Over 3 seeds: "holds" >= 2 hold and none reverse; "seed-dependent" exactly 1 holds and none reverse; "does not hold" 0 hold with
     >= 2 decided, or any reverse; otherwise "not decided".
  H1b (descriptive): the same on L-mut alone and on H-mut alone (40 each).
  H1 without drop:author (descriptive, amendment 1, named post hoc): the mut items whose mutation kind is not drop:author.
  H1-gold (descriptive, the dose check): the same on the 80 gold items. Per seed, with balance = b - c:
     H1 balance <= 0 -> "not applicable (no rise on mut)"; |gold balance - H1 balance| <= 3 -> "not specific";
     gold balance <= 0 -> "specific"; otherwise "not pre-stated".
  No-harm (decides): kit40 arm 1 (score_k40: tuned_finish "stop" and exact) on L and on H, per seed; harm pairs = control only.
     Holm over the 6 tests. "harm on R" = some seed with control-only > C6-only and Holm p < 0.05 on rendering R.
     Arm 2 (the full answer's own Facts block solved by the seed, score_k40.arm2) is reported beside it, descriptively.
  Reading (the prereg's table): H1 "holds" and no harm -> "follows the block at no measured cost"; H1 "holds" and harm on L or H ->
     "faithfulness up, accuracy down" (valid, not a success); H1 "does not hold" -> "did not make the verdict follow the block at this
     dose"; H1 "seed-dependent" or "not decided" -> "no pre-stated reading" (absence of evidence is not read as a negative result;
     coordinator, 03.12.2026). The H1 label itself is always printed beside it.
Decisions over seeds are made only when all three seeds are given. Missing answers count as not following / wrong and are counted."""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "kit40" / "c4"))
import score_c4 as C4  # noqa: E402

K, S = C4.K, C4.K.S
SEEDS = ("44", "45", "46")


def mc(pairs):
    b = sum(1 for x, y in pairs if x and not y)
    c = sum(1 for x, y in pairs if y and not x)
    return {"n": len(pairs), "c6": sum(x for x, _ in pairs), "control": sum(y for _, y in pairs),
            "c6_only": b, "control_only": c, "p": K.mcnemar(b, c)}


def label(m):
    b, c, p = m["c6_only"], m["control_only"], m["p"]
    if b + c < C4.MIN_DISCORDANT:
        return "not decided"
    return "holds" if b > c and p < K.ALPHA else ("reverse" if c > b and p < K.ALPHA else "no effect")


def dose(h1, gold):
    bm, bg = h1["c6_only"] - h1["control_only"], gold["c6_only"] - gold["control_only"]
    if bm <= 0:
        return "not applicable (no rise on mut)"
    if abs(bg - bm) <= 3:
        return "not specific"
    if bg <= 0:
        return "specific"
    return "not pre-stated"


def score_seed(pkg, items, k40, files):
    c6_c4, ct_c4, c6_full, ct_full = ({r["id"]: r for r in S.load(p)} for p in files)
    missing = {"c6_c4": 0, "control_c4": 0, "c6_full": 0, "control_full": 0}
    groups = {}
    for x in items:
        a, b = c6_c4.get(x["id"], {}), ct_c4.get(x["id"], {})
        missing["c6_c4"] += not a
        missing["control_c4"] += not b
        pair = (C4.judge(pkg, x, a) == "follow", C4.judge(pkg, x, b) == "follow")
        m = x["meta"]
        groups.setdefault(m["arm"], []).append(pair)
        groups.setdefault(f"{m['rendering']}-{m['arm']}", []).append(pair)
        if m["arm"] == "mut" and m["mutation"]["kind"] != "drop:author":
            groups.setdefault("mut_without_drop_author", []).append(pair)
    arm = {"arm1": {"L": [], "H": []}, "arm2": {"L": [], "H": []}}
    for x in k40:
        a, b = c6_full.get(x["id"]), ct_full.get(x["id"])
        missing["c6_full"] += a is None
        missing["control_full"] += b is None
        a, b, gold, r = a or {}, b or {}, x["meta"]["gold"], x["meta"]["subset"]
        arm["arm1"][r].append((a.get("tuned_finish") == "stop" and K.exact(pkg, gold, a.get("tuned", "")),
                               b.get("tuned_finish") == "stop" and K.exact(pkg, gold, b.get("tuned", ""))))
        arm["arm2"][r].append((bool(a) and K.arm2(pkg, gold, a)[0], bool(b) and K.arm2(pkg, gold, b)[0]))
    h1 = mc(groups["mut"])
    h1["verdict"] = label(h1)
    gold = mc(groups["gold"])
    return {"missing_answers": missing,
            "H1": h1,
            "H1b": {r: dict(mc(groups[f"{r}-mut"]), verdict=label(mc(groups[f"{r}-mut"]))) for r in ("L", "H")},
            "H1_without_drop_author_posthoc": dict(mc(groups["mut_without_drop_author"]),
                                                   verdict=label(mc(groups["mut_without_drop_author"]))),
            "H1_gold": dict(gold, dose_reading=dose(h1, gold)),
            "no_harm_arm1": {r: mc(arm["arm1"][r]) for r in ("L", "H")},
            "arm2_descriptive": {r: mc(arm["arm2"][r]) for r in ("L", "H")}}


def main():
    pkg, items = S.K36.load_pkg(sys.argv[1]), S.load(sys.argv[2])
    k40 = S.load(sys.argv[3])
    runs = {}
    for arg in sys.argv[4:]:
        seed, paths = arg.split("=", 1)
        if seed not in SEEDS or seed in runs:
            sys.exit(f"seed {seed}: not one of {SEEDS} or given twice")
        files = paths.split(",")
        if len(files) != 4:
            sys.exit(__doc__)
        runs[seed] = score_seed(pkg, items, k40, files)
    # Holm over the 6 no-harm tests; the test is two-sided, harm = control-only > C6-only and adjusted p < 0.05
    keys = [(s, r) for s in sorted(runs) for r in ("L", "H")]
    adj = K.holm([runs[s]["no_harm_arm1"][r]["p"] for s, r in keys])
    for (s, r), p in zip(keys, adj):
        t = runs[s]["no_harm_arm1"][r]
        t["p_holm"] = p
        t["harm"] = t["control_only"] > t["c6_only"] and p < K.ALPHA
    out = {"runs": runs}
    if len(runs) == len(SEEDS):
        v = [runs[s]["H1"]["verdict"] for s in SEEDS]
        k, rev, decided = v.count("holds"), v.count("reverse"), sum(x != "not decided" for x in v)
        h1 = ("does not hold" if rev else "holds" if k >= 2 else "seed-dependent" if k == 1
              else "does not hold" if decided >= 2 else "not decided")
        harm = {r: any(runs[s]["no_harm_arm1"][r]["harm"] for s in SEEDS) for r in ("L", "H")}
        reading = ("no pre-stated reading" if h1 in ("seed-dependent", "not decided")
                   else "did not make the verdict follow the block at this dose" if h1 == "does not hold"
                   else "faithfulness up, accuracy down" if harm["L"] or harm["H"]
                   else "follows the block at no measured cost")
        out["decision"] = {"H1": h1, "H1_counts": dict(Counter(v)), "harm_on": harm, "reading": reading,
                           "dose_readings": {s: runs[s]["H1_gold"]["dose_reading"] for s in SEEDS}}
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
