"""Unit tests for build_kit37 (PREREG_kit37): every template on fixed facts gives exactly the listed sentence, and the facts behind
every rendering equal the gold. usage: test_build_kit37.py SEED_PKG.py  (kollektiv 1.2.0)"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import build_kit37 as b  # noqa: E402

PKG = b.load_pkg(sys.argv[1])
W = [("author", "s1", "x"), ("line", "s1", "pos", "fam_a", "x"), ("line", "s1", "pos", "fam_b", "y"), ("closed", "s1"),
     ("author", "s2", "x"), ("line", "s2", "neg", "fam_b", "z"), ("closed", "s2"), ("source", "s2", "pos", "url_a", "web")]
fails = []


def check(name, cond, detail=""):
    if not cond:
        fails.append(f"{name}: {detail}")


def stated(items):
    return sorted(b.ftxt(f) for _s, ff in items for f in ff)


GOLD = sorted(b.ftxt(f) for f in W)

# B3 sentences, exact
check("b3 closed", b.b3_sentence("closed", [("closed", "s1"), ("closed", "s2")]) == "The evidence about s1 and s2 is complete.")
check("b3 closed3", b.b3_sentence("closed", [("closed", "s1"), ("closed", "s2"), ("closed", "s3")]) ==
      "The evidence about s1, s2 and s3 is complete.")
check("b3 author", b.b3_sentence("author", [W[0], W[4]]) == "Instance x is the author of statements s1 and s2.")
check("b3 line resp", b.b3_sentence("line", [W[1], W[2]]) ==
      "Instances x and y give evidence for statement s1, from origins fam_a and fam_b respectively.")
check("b3 line same inst", b.b3_sentence("line", [("line", "s1", "neg", "fam_a", "w"), ("line", "s1", "neg", "fam_c", "w")]) ==
      "Instance w gives evidence against statement s1, from origins fam_a and fam_c.")
check("b3 line same origin", b.b3_sentence("line", [("line", "s1", "pos", "fam_a", "v"), ("line", "s1", "pos", "fam_a", "w")]) ==
      "Instances v and w give evidence for statement s1, from origin fam_a.")
check("b3 peer", b.b3_sentence("peer_offers", [("peer_offers", "s1"), ("peer_offers", "s3")]) ==
      "Another member offers knowledge about s1 and s3.")
check("b3 groups", sorted(p for p, _g in b.b3_groups(W)) == ["author", "closed", "line"], b.b3_groups(W))

# B1 join
check("join", b.join("Statement s1 was made by instance x.", "The evidence about s1 is complete.") ==
      "Statement s1 was made by instance x, and the evidence about s1 is complete.")
check("join name", b.join("The evidence about s1 is complete.", "x wrote statement s1.") ==
      "The evidence about s1 is complete, and x wrote statement s1.")

# B2 references
check("ref stmt", b._ref_statement("Statement s1 was made by instance x.", "s1") == "That statement was made by instance x.")
check("ref stmt mid", b._ref_statement("From origin fam_a, instance x reports evidence for s1.", "s1") ==
      "From origin fam_a, instance x reports evidence for that statement.")
check("ref stmt s12", b._ref_statement("The evidence about s12 is complete.", "s1") == "The evidence about s12 is complete.")
check("ref inst", b._ref_instance("Instance x gives evidence for that statement, from origin fam_a.", "x") ==
      "The same instance gives evidence for that statement, from origin fam_a.")
check("ref inst bare", b._ref_instance("x brings a line for that statement (origin fam_a).", "x") ==
      "The same instance brings a line for that statement (origin fam_a).")

check("ref keeps name lower", b._ref_statement("w brings a line for s2 (origin fam_d).", "s2") ==
      "w brings a line for that statement (origin fam_d).")
check("ref cap start", b._ref_statement("s2 is foreign knowledge.", "s2") == "That statement is foreign knowledge.")

# B6 candidates and sentences
c6 = b.b6_candidates(W)
check("b6 author chain", ("author", W[4], W[0]) in c6, c6)
check("b6 origin chain", ("origin", W[5], W[2]) in c6, c6)   # z's fam_b line on s2 through y's only line on s1

# every rendering states exactly the gold (many seeds)
for seed in range(200):
    rnd, crnd = random.Random(seed), random.Random(seed + 1)
    for name, fn in (("C", lambda: b.r_control(PKG, W, rnd)), ("B1", lambda: b.r_merge(PKG, W, rnd)),
                     ("B2", lambda: b.r_anaphora(PKG, W, rnd)), ("B3", lambda: b.r_aggregate(PKG, W, rnd)),
                     ("B4", lambda: b.r_distract(PKG, W, rnd, crnd)), ("B5", lambda: b.r_split(PKG, W, rnd, crnd)),
                     ("B6", lambda: b.r_chain(PKG, W, rnd, crnd))):
        items, meta = fn()
        check(f"gold {name} seed {seed}", stated(items) == GOLD, stated(items))
        if name == "B1":
            check("B1 merged", meta["merged"] >= 1, meta)
            check("B1 fewer sentences", len(items) < len(W), len(items))
        if name == "B2":
            check("B2 refs", meta["statement_refs"] >= 1, meta)
            check("B2 no s1 after first", sum("s1" in s for s, ff in items if ff and b.subj(ff[0]) == "s1") == 1,
                  [s for s, _ in items])
        if name == "B4":
            near = [s for s, ff in items if not ff]
            check("B4 two", len(near) == 2, near)
            check("B4 no author named as not-author", not any("x is not the author of s1" in s or "x is not the author of s2" in s
                                                              for s in near), near)
        if name == "B5":
            k = [n for n, (s, ff) in enumerate(items) if not ff]
            check("B5 adjacent", len(k) == 1 and items[k[0] + 1][1], [s for s, _ in items])
        if name == "B6":
            check("B6 one chain", sum("the same instance that made" in s or "from the same origin as" in s for s, _ in items) == 1)
            ci = next(n for n, (s, _f) in enumerate(items) if "the same instance that made" in s or "from the same origin as" in s)
            ri = next(n for n, (_s, ff) in enumerate(items) if b.ftxt(ff[0]) == meta["through"]) if True else None
            check(f"B6 antecedent first seed {seed}", ri < ci, (ri, ci, [s for s, _ in items]))

# R: removal changes the verdict
for f in b.r_candidates(PKG, W):
    rest = [g for g in W if g != f]
    check("R changes", b.verdict_key(b.pt.verdict(PKG, rest)) != b.verdict_key(b.pt.verdict(PKG, W)), f)

# B4 templates are not in the training FILLER list
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from clingo_object import philosophy_recipe as rec  # noqa: E402
check("near-miss not filler", not set(b.NEAR_MISS) & set(rec.FILLER))

print("ALL OK" if not fails else "FAIL\n" + "\n".join(fails[:20]))
sys.exit(1 if fails else 0)
