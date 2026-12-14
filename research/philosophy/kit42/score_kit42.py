"""kit42 scorer (PREREG_kit42_reader): arm R (reader-only targets) against its control on reading + `evaluate`.

usage: score_kit42.py PKG_1_2_0.py PKG_1_3_0.py EVAL_T.jsonl EVAL_KIT40.jsonl [--new EVAL_NEW.jsonl] \\
           SEED=A_T,B_T,A_H,B_H[,A_N,B_N] [...]   -> JSON on stdout (no timings)
  A is the arm listed first ("r" in the output), B the second ("c"). Main call: A = R (k42sN), B = C (kit40 sN), seeds 44 45 46.
  Yardsticks (one seed each): Y1 = 44=C'(r2s44),C(s44); Y1R = 44=R'(k42r2s44),R(k42s44). All answers are reader answers
  (phil_answers_k40.py reader). kit40 H = the items of EVAL_KIT40 with meta.subset == "H" (160).

H1 (primary, decides): arm 2 under kollektiv 1.2.0 (score_k40.arm2, unchanged; a budget answer is wrong; a missing answer is
    wrong and counted). Per seed, exact McNemar on the POOLED T + kit40 H items (320), paired by item; T and kit40 H are also
    reported apart (descriptive). Per seed: "holds" b > c, p < 0.05, b + c >= 10; "reverse" the opposite; "no effect";
    "not decided" b + c < 10 (b = A only, c = B only). Over 3 seeds (only when exactly 3 are given): "holds" >= 2 hold and none
    reverse; "seed-dependent" exactly 1 holds and none reverse; "does not hold" 0 hold with >= 2 decided, or any reverse;
    otherwise "not decided". The reading table of the prereg is printed beside it.
H2 (descriptive): the same reader blocks under kollektiv 1.3.0 (gold = philosophy_train.verdict under 1.3.0 on the gold facts),
    per seed, pooled; and per item whether 1.2.0 and 1.3.0 give the same answers and the same duties on the arm's own facts.
No-harm (decides): facts_exact on T (score_k37.atoms_of == gold_atoms, the C8 measure), A vs B per seed, exact McNemar, Holm over
    the seeds given; "harm" = B only > A only with Holm p < 0.05 in any seed.
Descriptive: facts_exact on kit40 H; facts_exact_dedup and dup_atoms (dedupe_c7) on T and kit40 H; the new set (arm 2 and
    facts_exact) when --new is given.
Refusals: exit 2 if clingo cannot be imported; exit 3 if every item of one arm of one set of one seed is a solver error."""
import importlib.util
import json
import sys
from pathlib import Path

try:
    import clingo  # noqa: F401
except ImportError:
    sys.stderr.write("refused: clingo cannot be imported\n")
    sys.exit(2)

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "kit40"))
sys.path.insert(1, str(HERE.parent / "kit41" / "c7"))
import dedupe_c7 as D  # noqa: E402
import score_k40 as K  # noqa: E402

S, PT = K.S, K.PT
MIN_DISCORDANT, ALPHA = 10, 0.05
READING = {("holds", False): "reading-only training reads at least as well, at no measured cost on literal facts: the path needs no "
                              "derivation training (a fortiori, because R trained less)",
           ("holds", True): "R's verdicts are as good or better, but its literal fact lists are worse: valid, not a success",
           ("no effect", False): "R reads about as well as C with far less training; not a proof of equality",
           ("does not hold", None): "C's extra rows help reading; content vs amount is not separated (next step: R-dose)",
           ("other", None): "no pre-stated reading; absence of evidence is not read as a negative result"}


def load_pkg13(path):
    spec = importlib.util.spec_from_file_location("kollektiv13_score", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.PACKAGE


def label(b, c, p):
    if b + c < MIN_DISCORDANT:
        return "not decided"
    return "holds" if b > c and p < ALPHA else ("reverse" if c > b and p < ALPHA else "no effect")


def paired(items, ra, rb, key):
    b = sum(ra[x["id"]][key] and not rb[x["id"]][key] for x in items)
    c = sum(rb[x["id"]][key] and not ra[x["id"]][key] for x in items)
    p = K.mcnemar(b, c)
    return {"n": len(items), "a_right": sum(ra[x["id"]][key] for x in items), "b_right": sum(rb[x["id"]][key] for x in items),
            "a_only": b, "b_only": c, "p": p, "verdict": label(b, c, p)}


def per_item(pkg12, pkg13, gold13, items, answers, tag):
    recs, err12, err13 = {}, 0, 0
    for x in items:
        a = answers.get(x["id"])
        text = (a or {}).get("tuned", "")
        r12, e12, _ = K.arm2(pkg12, x["meta"]["gold"], a) if a else (False, False, 0.0)
        r13, e13, _ = K.arm2(pkg13, gold13[x["id"]], a) if a else (False, False, 0.0)
        err12, err13 = err12 + e12, err13 + e13
        fe = a is not None and S.atoms_of(text) == S.gold_atoms(x["meta"]["facts"])
        strict, dedup, dup = D.dedup(x, text) if a else (False, False, 0)
        agree = None
        if a and a.get("tuned_finish") != "budget":
            f = list(dict.fromkeys(K.facts_from(text)))
            try:
                v12, v13 = PT.verdict(pkg12, f), PT.verdict(pkg13, f)
                agree = {"answers": v12["answers"] == v13["answers"], "duties": v12["duties"] == v13["duties"]}
            except Exception:  # noqa: BLE001 - counted as no agreement record
                agree = None
        recs[x["id"]] = {"arm2": r12, "arm2_13": r13, "facts_exact": fe, "dedup": dedup, "dup": dup, "missing": a is None,
                         "agree": agree}
    if items and err12 == len(items):
        sys.stderr.write(f"refused: every item of {tag} is a solver error\n")
        sys.exit(3)
    return recs, {"solver_errors_1_2_0": err12, "solver_errors_1_3_0": err13}


def agreement(items, recs):
    have = [recs[x["id"]]["agree"] for x in items if recs[x["id"]]["agree"] is not None]
    return {"items_with_record": len(have), "same_answers": sum(a["answers"] for a in have),
            "same_duties": sum(a["duties"] for a in have)}


def reading(items, recs):
    return {"facts_exact": sum(recs[x["id"]]["facts_exact"] for x in items),
            "facts_exact_dedup": sum(recs[x["id"]]["dedup"] for x in items),
            "dup_atoms": sum(recs[x["id"]]["dup"] for x in items),
            "missing": sum(recs[x["id"]]["missing"] for x in items)}


def over_seeds(labels):
    if len(labels) != 3:
        return "not decided over seeds (needs exactly 3 seeds)"
    h, r = labels.count("holds"), labels.count("reverse")
    decided = sum(v in ("holds", "reverse", "no effect") for v in labels)
    if h >= 2 and r == 0:
        return "holds"
    if h == 1 and r == 0:
        return "seed-dependent"
    if (h == 0 and decided >= 2) or r > 0:
        return "does not hold"
    return "not decided"


def main():
    argv = sys.argv[1:]
    new = None
    if "--new" in argv:
        k = argv.index("--new")
        new = list(S.load(argv[k + 1]))
        argv = argv[:k] + argv[k + 2:]
    pkg12, pkg13 = S.K36.load_pkg(argv[0]), load_pkg13(argv[1])
    T = list(S.load(argv[2]))
    H = [x for x in S.load(argv[3]) if x["meta"]["subset"] == "H"]
    sets = {"T": T, "H": H} | ({"N": new} if new else {})
    gold13 = {x["id"]: PT.verdict(pkg13, K.facts_from("Facts:\n" + x["meta"]["facts"] + "\nStatements:"))
              for s in sets.values() for x in s}
    gold13 = {i: {k: g[k] for k in ("subjects", "answers", "duties", "reasons", "state")} for i, g in gold13.items()}
    seeds, harm_p = {}, {}
    for arg in argv[4:]:
        name, paths = arg.split("=", 1)
        p = paths.split(",")
        if len(p) != (6 if new else 4):
            sys.exit(f"{name}: expected {6 if new else 4} answer files, got {len(p)}")
        files = {"T": (p[0], p[1]), "H": (p[2], p[3])} | ({"N": (p[4], p[5])} if new else {})
        out, recs = {}, {}
        for s, (fa, fb) in files.items():
            la, lb = ({r["id"]: r for r in S.load(f)} for f in (fa, fb))
            ra, ea = per_item(pkg12, pkg13, gold13, sets[s], la, f"{s}/a of {name}")
            rb, eb = per_item(pkg12, pkg13, gold13, sets[s], lb, f"{s}/b of {name}")
            recs[s] = (ra, rb)
            out[s] = {"arm2": paired(sets[s], ra, rb, "arm2"), "arm2_1_3_0": paired(sets[s], ra, rb, "arm2_13"),
                      "facts_exact": paired(sets[s], ra, rb, "facts_exact"),
                      "reading_a": reading(sets[s], ra), "reading_b": reading(sets[s], rb),
                      "agreement_1_2_0_vs_1_3_0_a": agreement(sets[s], ra), "agreement_1_2_0_vs_1_3_0_b": agreement(sets[s], rb),
                      "errors_a": ea, "errors_b": eb}
        pooled = T + H
        ra = recs["T"][0] | recs["H"][0]
        rb = recs["T"][1] | recs["H"][1]
        out["H1"] = paired(pooled, ra, rb, "arm2")
        out["H2_1_3_0"] = paired(pooled, ra, rb, "arm2_13")
        nh = out["T"]["facts_exact"]
        harm_p[name] = nh["p"]
        seeds[name] = out
    adj = S.holm(harm_p) if harm_p else {}
    harm = False
    for name, out in seeds.items():
        nh = out["T"]["facts_exact"]
        out["no_harm"] = {"a_only": nh["a_only"], "b_only": nh["b_only"], "p": nh["p"], "p_holm": adj[name],
                          "harm": nh["b_only"] > nh["a_only"] and adj[name] < ALPHA}
        harm = harm or out["no_harm"]["harm"]
    labels = [seeds[n]["H1"]["verdict"] for n in seeds]
    h1 = over_seeds(labels)
    # Mapping of the three-seed label onto the prereg's reading table (KIT note, interpretation 2):
    #   "holds"                                   -> row (holds, harm?)
    #   "does not hold" with at least one reverse -> row "does not hold (C better)"
    #   "does not hold" with no reverse (>= 2 seeds "no effect", 0 hold) -> row "no effect", only without harm
    #   anything else                              -> no pre-stated reading
    if h1 == "holds":
        key = ("holds", harm)
    elif h1 == "does not hold" and "reverse" in labels:
        key = ("does not hold", None)
    elif h1 == "does not hold" and not harm:
        key = ("no effect", False)
    else:
        key = ("other", None)
    decision = {"H1": h1, "H1_per_seed": dict(zip(seeds, labels)), "harm_on_T": harm,
                "reading": READING.get(key, READING[("other", None)]) if len(seeds) == 3 else "one-seed call: no decision"}
    print(json.dumps({"decision": decision, "runs": seeds}, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
