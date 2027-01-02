"""Unit tests of lever L3 (docs/PLAN_Z2_L3_GATE.md §2) on hand-made toy worlds only — never a blind set.
Run: python3 -I test_binder_g2_w2n_l3.py [--timing]   (exit 0 = all pass)

  1. combine encoding: minimal exact cover, tie-breaks (size, then clause count, then pool index), > MAX_CLAUSES refused, a bound
     entry needs its base;
  2. nogood: an inconsistent selection is never proposed again, nor any superset;
  3. charging: 1 per solver call, 1 per new proposal, 0 for a cached one, nothing at the cap, at most 2 * PROPOSALS per failure point;
  4. own derivation: the auxiliary rule changes neither the derived target atoms nor the count, and equals the clause's standalone
     derivation;
  5. pool coverage (the coordinating session's case): a wrong first clause overlaps the positives of the reference clauses; with own
     coverage combine chooses the reference pair, with "new positives only" it could not;
  6. S3 soundness on seeded random worlds: a clause without a target literal whose own derivation leaves gold stays inconsistent when
     a clause or a world is added; carry_key refuses target and answer-helper clauses; the helper assertion fires on a helper that
     uses the target;
  7. exactness of combine_search against exhaustive enumeration;
  9. end to end through solve() on a hand-made toy task: (a) clause limit -> combine finds -> verified, source combine, the count;
     (b) combine off fails as P; (c) the same through trigger (c); (d) a bound entry end to end is not tested (stated in the output);
  --timing: one solver call on a synthetic pool of 15,000 entries (plan review point: wall time of large pools).
"""
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import binder_g2_w2n_l3 as L  # noqa: E402

FAILS = []


def check(name, cond):
    if not cond:
        FAILS.append(name)
    print(("PASS " if cond else "FAIL ") + name)


P = lambda p, *a: ("+", (p, tuple(a)))  # noqa: E731
N = lambda p, *a: ("-", (p, tuple(a)))  # noqa: E731
H = ("t", ("A",))


def cl(*body):
    return (H, tuple(body))


class Voc:
    """the two members carry_key/clause_closure/combine use"""
    def __init__(self, helper_rules=None, answer_helpers=()):
        self.helper_rules = dict(helper_rules or {})
        self.answer_helpers = list(answer_helpers)

    def helper_closure(self, names):
        out, seen, todo = [], set(), list(names)
        while todo:
            n = todo.pop()
            if n in seen or n not in self.helper_rules:
                continue
            seen.add(n)
            for r in self.helper_rules[n]:
                out.append(r)
                todo += [l[1][0] for l in r[1] if l[0] != "!="]
        return out


class Task:
    def __init__(self, worlds):
        self.train = ["\n".join(f"{p}({','.join(a)})" for p, a in w) for w in worlds]


def pool_of(entries):
    pool = L.Pool()
    for clause, size, free, cov, base in entries:
        pool.add(clause, size, free, cov, base)
    return pool


# ── 1. + 2. encoding and nogood ─────────────────────────────────────────────────────────────────────────────────────────────────
def encoding_cases():
    pos = [(0, (str(k),)) for k in range(6)]
    a = lambda *ks: {(0, (str(k),)) for k in ks}  # noqa: E731
    pool = pool_of([(cl(P("w", "A")), 1, True, a(1, 2, 3, 4), ()),        # 0
                    (cl(P("r1", "A")), 1, True, a(0, 1, 2), ()),           # 1
                    (cl(P("r2", "A")), 1, True, a(3, 4, 5), ()),           # 2
                    (cl(P("x", "A"), P("y", "A")), 2, True, a(0, 1, 2, 3, 4, 5), ()),  # 3: one clause, size 2
                    (cl(P("z", "A")), 1, True, a(0, 5), ())])              # 4
    sel, opt, _, _ = L.combine_search(pool, pos, [])
    check("size first: {r1, r2} (2) and {x&y} (2) tie on size; fewer clauses wins -> {x&y}", sel == [3] and opt)
    sel, _, _, _ = L.combine_search(pool, pos, [[3]])
    check("after a nogood on {x&y}: {r1, r2}", sel == [1, 2])
    pool2 = pool_of([(cl(P("r1", "A")), 1, True, a(0, 1, 2), ()), (cl(P("r2", "A")), 1, True, a(3, 4, 5), ()),
                     (cl(P("q1", "A")), 1, True, a(0, 1, 2), ()), (cl(P("q2", "A")), 1, True, a(3, 4, 5), ())])
    sel, _, _, _ = L.combine_search(pool2, pos, [])
    check("equal size and count: the earlier pool entries win", sel == [0, 1])
    sel, _, _, _ = L.combine_search(pool2, pos, [[0, 1]])
    check("nogood {0,1}: next best is not {0,1}", sel is not None and sorted(sel) != [0, 1])
    sel, _, _, _ = L.combine_search(pool2, pos, [[0], [1]])
    check("nogoods {0},{1}: no superset of either", sel == [2, 3])
    five = pool_of([(cl(P(f"s{k}", "A")), 1, True, a(k), ()) for k in range(5)] + [(cl(P("s5", "A")), 1, True, a(5), ())])
    sel, _, _, _ = L.combine_search(five, pos, [])
    check("a cover needing 6 clauses is refused (MAX_CLAUSES 4)", sel is None)
    bound = pool_of([(cl(P("r1", "A")), 1, True, a(0, 1, 2), ()),
                     (cl(P("e", "A", "N0"), P("t", "N0")), 2, False, a(0, 1, 2, 3, 4, 5), (0,)),
                     (cl(P("big", "A")), 9, True, a(0, 1, 2, 3, 4, 5), ())])
    sel, _, _, _ = L.combine_search(bound, pos, [])
    check("a bound entry comes with its base: {0, 1} (size 3) beats {big} (size 9)", sel == [0, 1])
    bound2 = pool_of([(cl(P("e", "A", "N0"), P("t", "N0")), 2, False, a(0, 1, 2, 3, 4, 5), (1,)),
                      (cl(P("r1", "A")), 5, True, a(0, 1, 2), ()), (cl(P("big", "A")), 6, True, a(0, 1, 2, 3, 4, 5), ())])
    sel, _, _, _ = L.combine_search(bound2, pos, [])
    check("the bound entry is not selected without its base (base cost 5 + 2 > 6)", sel == [2])


# ── 3. charging ─────────────────────────────────────────────────────────────────────────────────────────────────────────────────
class StubEv:
    def __init__(self, evals, ders):
        self.evals, self.ders, self.cache = evals, list(ders), {}

    def derive(self, rules, show):
        key = L.gp.render(rules)
        if key in self.cache:
            return self.cache[key]
        self.evals += 1
        self.cache[key] = self.ders.pop(0)
        return self.cache[key]


def charging_cases():
    gold = [{("0",), ("1",)}]
    a = lambda *ks: {(0, (str(k),)) for k in ks}  # noqa: E731
    pool = pool_of([(cl(P("r1", "A")), 1, True, a(0), ()), (cl(P("r2", "A")), 1, True, a(1), ())])
    voc = Voc()
    st = L.L3State()
    ev = StubEv(100, [{0: {("0",), ("1",)}}])
    r = L.combine("a", pool, gold, 1, voc, ev, "t", 15000, st)
    check("found: 1 solver call + 1 proposal = 2 evaluations", r is not None and ev.evals == 102)
    st = L.L3State()
    ev = StubEv(100, [{0: {("0",), ("1",), ("9",)}}] * 20)
    ev.ders = [{0: {("0",), ("1",), ("9",)}}]  # the only proposal is inconsistent; the nogood leaves nothing
    r = L.combine("a", pool, gold, 1, voc, ev, "t", 15000, st)
    check("inconsistent proposal: nogood, then no model: 2 calls + 1 proposal = 3", r is None and ev.evals == 103
          and st.log["triggers"][-1]["calls"] == 2)
    st = L.L3State()
    ev = StubEv(15000, [])
    r = L.combine("c", pool, gold, 1, voc, ev, "t", 15000, st)
    check("at the cap: no call, no charge", r is None and ev.evals == 15000 and st.log["triggers"][-1]["calls"] == 0)
    st = L.L3State()
    ev = StubEv(14999, [{0: {("0",), ("1",)}}])
    r = L.combine("c", pool, gold, 1, voc, ev, "t", 15000, st)
    check("one below the cap: the call is charged, the proposal is not derived", r is None and ev.evals == 15000
          and st.log["triggers"][-1]["proposals"] == 0)
    # worst case: many single-clause pools, every proposal inconsistent
    many = pool_of([(cl(P(f"s{k}", "A")), 1, True, a(0, 1), ()) for k in range(30)])
    st = L.L3State()
    ev = StubEv(0, [{0: {("0",), ("1",), ("9",)}}] * 40)
    L.combine("a", many, gold, 1, voc, ev, "t", 15000, st)
    check(f"worst case per failure point <= {2 * L.PROPOSALS} = RESERVE", ev.evals <= 2 * L.PROPOSALS == L.RESERVE)
    # a cached proposal costs nothing
    st = L.L3State()
    ev = StubEv(0, [{0: {("0",), ("1",)}}])
    ev.cache[L.gp.render([pool.entries[0]["clause"], pool.entries[1]["clause"]])] = {0: {("0",), ("1",)}}
    L.combine("a", pool, gold, 1, voc, ev, "t", 15000, st)
    check("cached proposal: only the solver call is charged", ev.evals == 1)


# ── 4. + 5. own derivation and pool coverage, real clingo evaluation ────────────────────────────────────────────────────────────
def own_cases():
    facts = [("r1", ("n1",)), ("r1", ("n2",)), ("r1", ("n3",)), ("r2", ("n4",)), ("r2", ("n5",)), ("r2", ("n6",)),
             ("w", ("n2",)), ("w", ("n3",)), ("w", ("n4",)), ("w", ("n5",)), ("e", ("n6", "n1"))]
    task = Task([facts])
    ev = L.Evaluator.__new__(L.Evaluator)
    ev.t, ev.voc, ev.evals, ev.cache = task, None, 0, {}
    ev.rebuild()
    gold = [{(f"n{k}",) for k in range(1, 7)}]
    wrong, ref1, ref2 = cl(P("w", "A")), cl(P("r1", "A")), cl(P("r2", "A"))
    d_plain = ev.derive([wrong, ref1], "t")
    n1 = ev.evals
    ev2 = L.Evaluator.__new__(L.Evaluator)
    ev2.t, ev2.voc, ev2.evals, ev2.cache = task, None, 0, {}
    ev2.rebuild()
    d_own = ev2.derive([wrong, ref1], "t", own=ref1)
    key = (L.gp.render([wrong, ref1]), "t")
    check("own rule: same target atoms, same count", dict(d_plain) == dict(d_own) and n1 == ev2.evals == 1)
    check("own derivation of r1 = {n1, n2, n3}", ev2.own_cache[key][0] == {("n1",), ("n2",), ("n3",)})
    alone = ev2.derive([ref1], "t")
    check("own derivation equals the standalone derivation", ev2.own_cache[key][0] == alone[0])
    rec = cl(P("e", "A", "N0"), P("t", "N0"))
    ev2.derive([ref1, rec], "t", own=None)
    check("a recursive clause gets no own derivation", (L.gp.render([ref1, rec]), "t") not in ev2.own_cache)
    # pool coverage: wrong clause first, then the references (base = [wrong])
    ownw = ev2.derive([wrong], "t", own=wrong) and ev2.own_cache[(L.gp.render([wrong]), "t")]
    ev2.derive([wrong, ref2], "t", own=ref2)
    own1 = ev2.own_cache[key]
    own2 = ev2.own_cache[(L.gp.render([wrong, ref2]), "t")]
    cov = lambda d: {(0, a) for a in d[0]}  # noqa: E731
    pool = pool_of([(wrong, 1, True, cov(ownw), ()), (ref1, 1, True, cov(own1), ()), (ref2, 1, True, cov(own2), ())])
    pos = sorted((0, a) for a in gold[0])
    sel, _, _, _ = L.combine_search(pool, pos, [])
    check("own coverage: combine chooses the reference pair {r1, r2}", sel == [1, 2])
    new_only = pool_of([(wrong, 1, True, cov(ownw), ()), (ref1, 1, True, cov(own1) - cov(ownw), ()),
                        (ref2, 1, True, cov(own2) - cov(ownw), ())])
    sel, _, _, _ = L.combine_search(new_only, pos, [])
    check("'new positives only' would have needed the wrong clause (the reviewed defect)", sel == [0, 1, 2])


# ── 6. S3 soundness ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
def world(rng, n=6):
    nodes = [f"n{k}" for k in range(n)]
    f = []
    for p in ("a", "b", "c"):
        f += [(p, (x,)) for x in nodes if rng.random() < 0.4]
    f += [("e", (x, y)) for x in nodes for y in nodes if x != y and rng.random() < 0.2]
    return f


def s3_cases(n_seeds=20):
    rng = random.Random(7)
    bodies = [(P("a", "A"),), (P("b", "A"), N("c", "A")), (P("e", "A", "N0"), P("a", "N0")), (P("e", "N0", "A"), N("b", "N0"))]
    target_clause = cl(P("a", "A"))  # gold: t(X) :- a(X)
    violations = checked = 0
    for _ in range(n_seeds):
        worlds = [world(rng) for _ in range(3)]
        newer = worlds + [world(rng)]
        for body in bodies:
            c = cl(*body)
            for ws in (worlds,):
                task = Task(ws)
                ev = L.Evaluator.__new__(L.Evaluator)
                ev.t, ev.voc, ev.evals, ev.cache = task, None, 0, {}
                ev.rebuild()
                gold = ev.derive([target_clause], "t")
                ev.cache.clear()  # the gold program may share the candidate's text; a cached text carries no own derivation
                ev.derive([c], "t", own=c)
                own = ev.own_cache[(L.gp.render([c]), "t")]
                if not any(own.get(w, set()) - gold.get(w, set()) for w in range(len(ws))):
                    continue
                checked += 1
                # a clause and a world added: still inconsistent
                task2 = Task(newer)
                ev2 = L.Evaluator.__new__(L.Evaluator)
                ev2.t, ev2.voc, ev2.evals, ev2.cache = task2, None, 0, {}
                ev2.rebuild()
                gold2 = ev2.derive([target_clause], "t")
                for extra in ([], [cl(P("b", "A"))], [cl(P("e", "A", "N0"), P("t", "N0"))]):
                    der = ev2.derive(extra + [c], "t")
                    if all(der.get(w, set()) <= gold2.get(w, set()) for w in range(len(newer))):
                        violations += 1
    check(f"S3: {checked} proven-inconsistent cases stay inconsistent with a clause and a world added (0 violations)",
          checked > 0 and violations == 0)
    voc = Voc({"inv_ns_x": [(("inv_ns_x", ("A",)), (P("e", "A", "M"),))],
               "ans2": [(("ans2", ("A",)), (P("a", "A"),))]}, answer_helpers=["ans2"])
    check("carry_key: plain clause gets a key", L.carry_key(cl(P("a", "A")), voc, "t") is not None)
    check("carry_key: NEGSUB clause gets a key with its helper", "inv_ns_x" in (L.carry_key(cl(P("a", "A"), N("inv_ns_x", "A")),
                                                                                           voc, "t") or ""))
    check("carry_key: target literal refused", L.carry_key(cl(P("e", "A", "N0"), P("t", "N0")), voc, "t") is None)
    check("carry_key: answer helper refused", L.carry_key(cl(P("ans2", "A")), voc, "t") is None)
    bad = Voc({"inv_ns_y": [(("inv_ns_y", ("A",)), (P("e", "A", "M"), P("t", "M")))]})
    try:
        L.carry_key(cl(P("a", "A"), N("inv_ns_y", "A")), bad, "t")
        fired = False
    except AssertionError:
        fired = True
    check("assertion: a helper body that uses the target is refused loudly", fired)


# ── 9. end to end through solve(): trigger -> combine finds -> solve -> verify (review of cffe4c52, point 1) ─────────────────────
def toy_cover_world():
    """64 positives t(a1..a32, b1..b32). Reference: t(X) <= pa(X, Y) & sa(Y) | t(X) <= pb(X, Y) & sb(Y). Decoys d1..d5 cover 34, 16,
    8, 4, 2 of the positives in nested layers, so greedy covering takes d1..d4 (each covers more of what is left than a reference
    clause) and stops at the clause limit with a32, b32 uncovered. z1..z4 have pa and pb edges to nodes outside sa/sb (negatives)."""
    A = [f"a{i}" for i in range(1, 33)]
    B = [f"b{i}" for i in range(1, 33)]
    Z = [f"z{i}" for i in range(1, 5)]
    f = [("pa", (a, f"s{i % 4}")) for i, a in enumerate(A)] + [("sa", (f"s{j}",)) for j in range(4)]
    f += [("pb", (b, f"u{i % 4}")) for i, b in enumerate(B)] + [("sb", (f"u{j}",)) for j in range(4)]
    f += [("pa", (z, f"x{k}")) for k, z in enumerate(Z)] + [("pb", (z, f"x{k}")) for k, z in enumerate(Z)]
    for n, (lo, hi) in enumerate([(0, 17), (17, 25), (25, 29), (29, 31), (31, 32)], 1):
        f += [(f"d{n}", (x,)) for x in A[lo:hi] + B[lo:hi]]
    return "\n".join(sorted(f"{p}({', '.join(a)})" for p, a in set(f)))


def toy_solve(combine, carry, budget):
    import types
    T = types.ModuleType("toy_tasks")
    T.TASKS = {"cover": {"domain": "toy", "answers": {"t": 1}, "constants": [],
                         "inputs": {"pa": 2, "sa": 1, "pb": 2, "sb": 1, "d1": 1, "d2": 1, "d3": 1, "d4": 1, "d5": 1},
                         "REFERENCE": "t(X) <= pa(X, Y) & sa(Y)\nt(X) <= pb(X, Y) & sb(Y)"}}
    T.world_text = lambda name, rnd, big=False: toy_cover_world()
    T.verify_worlds = lambda name: [toy_cover_world()]
    L.gp.T, L.gp.TRAIN_N, L.gp.STRESS_N = T, 2, 1
    L.PRUNE, L.WINDOW, L.LOOK_EVALS = frozenset({"p1", "p2", "p3"}), "evals", 100
    L.COMBINE, L.CARRY = combine, carry
    try:
        return L.solve(L.gp.Task("cover", 0), budget)
    finally:
        L.COMBINE, L.CARRY = False, "off"


def end_to_end_cases():
    off = toy_solve(False, "off", 15000)
    check("e2e b: combine off fails at the clause limit, as P does", not off["solved"] and off["fail"] == {"t": "clause limit"}
          and len(off["accepted"]["t"]) == 4)
    on = toy_solve(True, "off", 15000)
    trig = on["l3"]["triggers"]
    n_clauses = len([l for l in (on["program"] or "").splitlines() if l.startswith("t(")])
    check("e2e a: trigger (a), combine finds, solve verifies: solved, source combine, <= 4 clauses",
          on["solved"] and on["l3"]["source"] == {"t": "combine"} and len(trig) == 1 and trig[0]["kind"] == "a"
          and trig[0]["found"] and n_clauses <= 4 and "t" not in on.get("fail", {}))
    check(f"e2e a: S1 acts only after P's pass 2 has failed: P's count {off['evals']} + 1 call + 1 proposal = {on['evals']}",
          trig[0]["evals_before"] == off["evals"] and trig[0]["evals_after"] - trig[0]["evals_before"] == 2
          and on["evals"] == trig[0]["evals_after"])
    both = toy_solve(True, "on", 15000)
    check("e2e a: with carry on as well: solved by combine", both["solved"] and both["l3"]["source"] == {"t": "combine"})
    cap = 250  # the reserve (cap - 20) is reached inside a round with no clause yet; a cap just below the clause-limit count
    # (e.g. 403) reaches it inside round 4 after a clause, so that run ends at trigger (a) instead (probed: caps 350 -> a; 300, 250,
    # 200 -> c)
    off_c = toy_solve(False, "off", cap)
    on_c = toy_solve(True, "off", cap)
    kinds = [(t["kind"], t["found"]) for t in on_c["l3"]["triggers"]]
    check(f"e2e c: budget {cap}: combine off fails; combine on solves through trigger (c) within the budget",
          not off_c["solved"] and on_c["solved"] and ("c", True) in kinds and on_c["evals"] <= cap)
    print(f"INFO e2e: off {off['evals']} evals (pass 1 ends at its clause limit, pass 2 searches wider and fails too); on {on['evals']}; "
          f"trigger (c) run {on_c['evals']} of {cap}; "
          f"chosen {trig[0].get('clauses')}")
    print("INFO e2e d: a bound entry with its base in the returned program is NOT tested end to end (no hand-made task built); "
          "its selection rule is tested in unit test 1")


def brute_force_cases(n_cases=300):
    """combine_search against exhaustive enumeration of every needs-closed subset of at most MAX_CLAUSES entries"""
    import itertools
    rng = random.Random(5)
    bad = 0
    for _ in range(n_cases):
        npos = rng.randint(2, 8)
        pos = [(0, (f"n{k}",)) for k in range(npos)]
        pool = L.Pool()
        for i in range(rng.randint(3, 11)):
            cov = set(rng.sample(pos, rng.randint(0, npos)))
            base = tuple(sorted(rng.sample(range(i), rng.randint(1, min(2, i))))) if i and rng.random() < 0.25 else ()
            pool.add(cl(P(f"p{i}", "A")), rng.randint(1, 4), not base, cov, base)
        nog = [sorted(rng.sample(range(len(pool.entries)), rng.randint(1, 2))) for _ in range(rng.randint(0, 2))]
        best = None
        for k in range(1, L.MAX_CLAUSES + 1):
            for S in itertools.combinations(range(len(pool.entries)), k):
                s_ = set(S)
                if any(not set(pool.entries[i]["needs"]) <= s_ for i in S) or any(set(n) <= s_ for n in nog):
                    continue
                if set(pos) <= set().union(*(pool.entries[i]["cov"] for i in S)):
                    c = (sum(pool.entries[i]["size"] for i in S), k, sum(i + 1 for i in S), S)
                    best = c if best is None or c < best else best
        sel, opt, _, _ = L.combine_search(pool, pos, nog)
        if (None if best is None else list(best[3])) != sel or not opt:
            bad += 1
    check(f"combine_search equals exhaustive enumeration on {n_cases} random pools (bases, nogoods)", bad == 0)


def timing():
    rng = random.Random(11)
    npos = 60
    pos = [(w, (f"n{k}",)) for w in range(3) for k in range(npos // 3)]
    pool = L.Pool()
    for i in range(15000):
        pool.add(cl(P(f"p{i}", "A")), rng.randint(1, 8), True, set(rng.sample(pos, rng.randint(1, 8))), ())
    sel, opt, secs, nodes = L.combine_search(pool, pos, [])
    print(f"TIMING random pool (uncoverable with 4 clauses): 15000 entries, {npos} positives: {secs:.2f} s, {nodes} nodes, "
          f"selected {sel}, optimal {opt}")
    planted = L.Pool()
    for e in pool.entries:
        planted.add(e["clause"], e["size"], True, set(e["cov"]), ())
    for q in range(4):
        planted.add(cl(P(f"ref{q}", "A")), 3, True, set(pos[q * 15:(q + 1) * 15]), ())
    sel, opt, secs, nodes = L.combine_search(planted, pos, [])
    print(f"TIMING planted cover: {secs:.2f} s, {nodes} nodes, selected {sel}, optimal {opt}")
    check("timing: the planted cover is found and proven optimal", sel == [15000, 15001, 15002, 15003] and opt)
    # adversarial for the bound: 15,000 entries each covering 40-70 % of 30 positives
    pos30 = pos[:30]
    wide = L.Pool()
    for i in range(15000):
        wide.add(cl(P(f"q{i}", "A")), rng.randint(2, 8), True, set(rng.sample(pos30, rng.randint(12, 21))), ())
    sel, opt, secs, nodes = L.combine_search(wide, pos30, [])
    print(f"TIMING wide pool: 15000 entries covering 40-70 % of 30 positives: {secs:.2f} s, {nodes} nodes, selected {sel}, "
          f"optimal {opt}")
    check("timing: wide pool returns a cover within the node limit", sel is not None)


if __name__ == "__main__":
    encoding_cases()
    charging_cases()
    own_cases()
    s3_cases()
    brute_force_cases()
    end_to_end_cases()
    if "--timing" in sys.argv:
        timing()
    print(f"{len(FAILS)} failed" if FAILS else "ALL PASS")
    sys.exit(1 if FAILS else 0)
