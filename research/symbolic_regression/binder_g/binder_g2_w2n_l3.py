"""binder-G2-W2N-L3 (docs/PLAN_Z2_L3_GATE.md): a copy of binder_g2_w2n_window.py (the frozen P learner, untouched) plus two
switches. With --combine off --carry off it must reproduce P's result files field for field (V0a).
  OWN   every candidate whose clause has no target literal (also not in its helpers) is evaluated with one auxiliary rule
        `l3own_(W, head) :- body.` in the SAME clingo call: the clause's own derivation. The cache key stays P's program text and the
        call is counted once, as in P (a convention, plan §1.1). The auxiliary atoms never feed back into the program.
  S1    --combine on: at a FINAL failure point of learn_target (a: clause limit with positives left, b: a round finds no clause —
        both in pass 2 only; c: the counted evaluations reach the call's cap minus RESERVE — in pass 2, or in a pass-1 call whose cap
        is the whole budget, after which solve() runs no pass 2) an exact search
        (combine_search: branch and bound, deterministic node limit) chooses a set of pool clauses (at most MAX_CLAUSES, a bound entry
        only with its base, no superset of a nogood) that covers every gold positive, minimising total size, then the number of
        clauses, then the pool ranks (after Combo, arXiv 2206.01614, Algorithm 3, which states this choice in ASP; an ASP encoding
        was tried first and found no model of a synthetic 15,000-entry pool within 100,000 conflicts, test --timing).
        Pool: a free entry (no target literal, also not through helpers) enters when its own derivation is consistent and covers at
        least one gold positive; its coverage is its own derivation. A bound entry (target literal) enters when the program was
        consistent, derived an uncovered positive and every base clause has a pool entry; its coverage is the whole program's
        derivation and it is selectable only with its base. A search call costs 1 evaluation (convention), a derived proposal 1
        (cached by text); a non-exact proposal becomes a nogood (sound: the target occurs only positively — asserted for every helper
        — so derivations are monotone). After (a) without a result, tentative rounds go on up to TENT_ROUNDS; a returned program never
        has more than MAX_CLAUSES. Outside a final failure point L3 behaves exactly like P (S3 aside).
  S3    --carry on: a candidate whose clause has no target literal and no answer helper, and whose own derivation contained an atom
        outside gold when it was evaluated, is inconsistent in every later program of the run (monotone; per-world derivation; old
        gold unchanged). Later in the run (other rounds, other counterexample episodes) such a candidate is skipped without
        evaluation if its stored own derivation meets the current uncovered positives on the stored worlds (so P would not have
        counted it dead), booked exactly as P books an evaluated inconsistent candidate (p2 list, look window +1, or +0 if P would
        have had it cached: a per-episode set of skipped texts stands in for the cache and bypasses the prune flags like a cached
        text). 0 counted evaluations, like P's prunes. --carry shadow evaluates such candidates as P does (counted), checks the
        claim and logs what S3 would have saved.
Extra output field: l3 (switches, triggers, sources, skips, shadow counters).
usage: binder_g2_w2n_l3.py TASKS_PY TASK SEED OUT.json [--budget 15000] [P's flags] [--combine on|off] [--carry on|off|shadow]
P's docstring follows.
binder-G2-W2N (docs/PREREG_Z2_W2N): binder_g2.py (sha256 de646b44…, unchanged) plus three sound "where not to search" prunes.
Each prune skips, inside one covering round of one answer predicate, an UNCACHED candidate that can never be accepted (accepted =
consistent on every training world and deriving at least one uncovered positive). State resets each round and at each restart.
  p1  specialisation (learning from failures; the rule of binder_g2_lff_shadow.py): the body is a superset (same variable names, a
      NEGSUB literal by its name) of a body evaluated earlier in the round that derived no uncovered positive.
  p2  polar generalisation (NOPI, Cerna & Cropper AAAI 2024, Def. 4): the candidate generalises a candidate evaluated earlier in the
      round that was inconsistent: its non-NEGSUB literals are a subset of that one's, and either it has no NEGSUB literal, or both have
      one with the same arguments and the candidate's NEGSUB helper body is a superset of the other's (a larger core holds less often,
      so its negation holds more often). Not applied when a NEGSUB helper body uses an answer learned earlier (counted).
  p3  property bans (Disco, Cropper & Hocquette AAAI 2023), on the clause's positive literals over input predicates: irreflexive
      p(X,X); asymmetric p(X,Y)+p(Y,X); mutually exclusive q(V)+r(V); functional p(X,Y)+p(X,Z)+Y!=Z. Properties are computed from the
      input facts of all current training worlds, so a banned positive part derives nothing there.
--prune none reproduces binder_g2.py exactly. --shadow evaluates every flagged candidate anyway (the search is then exactly binder-G2)
and counts a violation when a flagged candidate's claim fails (p1/p3: it derived an uncovered positive; p2: it was consistent).
Extra output field: w2n (counters per prune, violations, examples).
usage: binder_g2_w2n.py TASKS_PY TASK SEED OUT.json [--budget 15000] [--prune p1,p2,p3|none] [--shadow]
Original docstring follows.
binder-G2 (attempt 2; binder_g.py stays frozen for PREREG_binder_g8d): changes, all decided from the gaps of attempt 1 on the
development tasks (33 G8b-1 + the 40 G8d-1 tasks, now development) — MAX_NEW 3, MAX_SIZE 8; a derived helper costs its rules in the
clause size (description length: against spurious small helper clauses, class vi); new helper templates: undirected reach, reach with a
negated guard (forward/backward), closure over the union of two same-typed binary predicates; negated sub-conjunctions with a second new
variable and a third literal tying both (or their inequality); answers learned earlier usable in later answers' bodies, two passes.
Attempt-1 docstring follows.
binder-G — the data-ranked binder (binder_rank.py / binder_cover.py) generalised to gp2's task format, so that the symbolic engine
can be compared with gp2 on the same tasks, the same training worlds and the same notion of "exact".

What carries over from the binder (unchanged idea): candidate clauses are ordered by MARGINAL data shares — for every body literal,
the share of (still uncovered) positive answer tuples whose head-variable values (and constants) occur at the literal's argument
positions of that predicate (negated literal: do NOT occur) — computed from facts and positives only, no candidate evaluated; a
clause's score is the geometric mean of its informative literals' shares. Candidates are checked smallest first (size = literals +
constants, a negated sub-conjunction counts its core; a constant costs as much as a literal — description length), within one size
by that score (ties: fewer new variables, then generation order) — (FOIL-style
sequential covering, as binder_cover.py): a clause is accepted when, together with the clauses already accepted for that answer
predicate, it derives at least one uncovered positive and no atom outside the gold answers on any training world (closed world).

What is new (needed by gp2's format; decided on the 33 DEVELOPMENT tasks only, research/blind_tasks/blind_tasks.py):
- answer predicates of arity 1–3, several answer predicates per task (learned one after another, independently);
- typed variables (gp2's own type inference, gp2.Task.type_of) and constants at value positions (gp2.Task.consts);
- clause grammar: 1–MAX_POS positive literals, 0–MAX_NEG negated literals (no new variables), 0–1 inequality, at most MAX_NEW
  variables beyond the head's, every literal connected to the variables before it, safe;
- recursion: the answer predicate itself may appear once in a body (FOIL: its extension for ranking = the gold positives);
- derived helper predicates (background built from the task's own input predicates by fixed templates, never from the target):
    TC     inv_tc_P(X, Y)     transitive closure of a binary P whose two positions share a type
    REACH  inv_rf_U_P(Y)      reachable from U along P (forward)       / inv_rb_U_P(Y) (backward, P(Y, X))
    GREACH inv_gf_U_G_P(Y)    reachable from U along P, stepping only from G nodes (forward) / inv_gb_… (backward)
- negated sub-conjunction (NEGSUB): ~inv_ns_k(args) where inv_ns_k is 1–2 positive literals (+ at most one negated literal) with
  exactly one new variable; its unbound arguments are bound by the clause's own positive literals that bind them (safety).

Counting (identical to gp2's "evals"): one evaluation = one candidate program (accepted clauses of the answer predicate + candidate
+ the helpers it uses) evaluated on ALL current training worlds; cached by program text. The program found is checked like gp2:
exact on every training world, then the exhaustive verification domain and the 200 stress worlds (gp2.Search._verify, uncounted
as in gp2); a failing world joins the training worlds (counterexample-guided) and the search restarts with the evaluation count kept.
Ranking statistics and the derived helpers' extensions are computed from the data in Python and are not counted (as in the binder).

usage: binder_g.py TASKS_PY TASK SEED OUT.json [--budget 15000] [--rank pos]"""
import argparse
import hashlib
import importlib.util
import itertools
import json
import math
import os
import sys
import time
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "g8b"))
sys.path.insert(0, os.path.join(HERE, "..", "g8"))
import clingo  # noqa: E402
import gp2 as gp  # noqa: E402

MAX_POS, MAX_NEG, MAX_NEW, MAX_CLAUSES, MAX_SIZE = 3, 2, 3, 4, 8
LOOK_SIZES, LOOK_EVALS, LOOK_HALF = 2, 100, False
CENSOR = 15100
# L3 (docs/PLAN_Z2_L3_GATE.md)
COMBINE, CARRY = False, "off"
RESERVE, TENT_ROUNDS, PROPOSALS, NODE_LIMIT = 20, 8, 10, 1000000
OWN = "l3own_"


# ── data ─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def parse_atom(s):
    s = s.replace(" ", "")
    p, rest = s.split("(", 1)
    return p, tuple(rest.rstrip(")").split(","))


class Data:
    """facts and gold answers of the current training worlds, as tuples; derived helper extensions"""

    def __init__(self, task):
        self.t = task
        self.facts = []  # per world: pred -> set of tuples
        for w in task.train:
            d = defaultdict(set)
            for line in w.splitlines():
                if line.strip():
                    p, a = parse_atom(line)
                    d[p].add(a)
            self.facts.append(d)
        self.gold = []
        for g in task.gold:
            d = defaultdict(set)
            for atom in g:
                p, a = parse_atom(atom)
                d[p].add(a)
            self.gold.append(d)
        self.ext = [dict(f) for f in self.facts]  # extensions of every body predicate, per world (inputs + derived helpers)
        self.proj_cache = {}

    def add_ext(self, name, fn):
        for i, f in enumerate(self.facts):
            self.ext[i][name] = fn(f)

    def proj(self, w, pred, positions):
        k = (w, pred, positions)
        if k not in self.proj_cache:
            self.proj_cache[k] = {tuple(t[i] for i in positions) for t in self.ext[w].get(pred, ())}
        return self.proj_cache[k]


def closure(pairs):
    out = set(pairs)
    succ = defaultdict(set)
    for a, b in pairs:
        succ[a].add(b)
    changed = True
    while changed:
        changed = False
        for a, b in list(out):
            for c in succ.get(b, ()):
                if (a, c) not in out:
                    out.add((a, c)); changed = True
    return out


def reach(starts, pairs, guard=None, backward=False):
    seen = set(starts)
    edges = defaultdict(set)
    for a, b in pairs:
        if backward:
            a, b = b, a
        edges[a].add(b)
    todo = list(seen)
    while todo:
        x = todo.pop()
        if guard is not None and x not in guard:
            continue
        for y in edges.get(x, ()):
            if y not in seen:
                seen.add(y); todo.append(y)
    return {(y,) for y in seen}


def reach_neg(starts, pairs, blocked, backward=False):
    """reach from starts, stepping only FROM nodes not in blocked"""
    seen = set(starts)
    edges = defaultdict(set)
    for a, b in pairs:
        if backward:
            a, b = b, a
        edges[a].add(b)
    todo = list(seen)
    while todo:
        x = todo.pop()
        if x in blocked:
            continue
        for y in edges.get(x, ()):
            if y not in seen:
                seen.add(y); todo.append(y)
    return {(y,) for y in seen}


# ── the vocabulary: input predicates, derived helpers, types ─────────────────────────────────────────────────────────────────────
class Vocab:
    def __init__(self, task, data):
        self.t, self.d = task, data
        self.arity = dict(task.inputs)
        self.types = {p: tuple(task.type_of.get((p, i), ("untyped", p, i)) for i in range(n)) for p, n in task.inputs.items()}
        for p, n in task.answers.items():
            self.types[p] = tuple(task.type_of.get((p, i), ("untyped", p, i)) for i in range(n))
        self.helper_rules = {}  # helper name -> list of rule tuples (gp2 representation)
        bins = [p for p, n in task.inputs.items() if n == 2 and self.types[p][0] == self.types[p][1]]
        uns = [p for p, n in task.inputs.items() if n == 1]
        X, Y, Z = "X", "Y", "Z"
        for p in bins:
            name = f"inv_tc_{p}"
            self.helper_rules[name] = [((name, (X, Y)), (("+", (p, (X, Y))),)),
                                       ((name, (X, Z)), (("+", (p, (X, Y))), ("+", (name, (Y, Z)))))]
            self.arity[name] = 2; self.types[name] = self.types[p]
            data.add_ext(name, lambda f, p=p: closure(f.get(p, set())))
            for u in uns:
                if self.types[u][0] != self.types[p][0]:
                    continue
                for back in (False, True):
                    name = f"inv_r{'b' if back else 'f'}_{u}_{p}"
                    step = (p, (Y, X)) if back else (p, (X, Y))
                    self.helper_rules[name] = [((name, (Y,)), (("+", (u, (Y,))),)),
                                               ((name, (Y,)), (("+", (name, (X,))), ("+", step)))]
                    self.arity[name] = 1; self.types[name] = self.types[u]
                    data.add_ext(name, lambda f, u=u, p=p, back=back: reach({a[0] for a in f.get(u, ())}, f.get(p, set()), None, back))
                    for g in uns:
                        if self.types[g][0] != self.types[p][0]:
                            continue
                        name = f"inv_g{'b' if back else 'f'}_{u}_{g}_{p}"
                        self.helper_rules[name] = [((name, (Y,)), (("+", (u, (Y,))),)),
                                                   ((name, (Y,)), (("+", (name, (X,))), ("+", (g, (X,))), ("+", step)))]
                        self.arity[name] = 1; self.types[name] = self.types[u]
                        data.add_ext(name, lambda f, u=u, g=g, p=p, back=back: reach({a[0] for a in f.get(u, ())}, f.get(p, set()),
                                                                                     {a[0] for a in f.get(g, ())}, back))
        # binder-G2 templates (gaps of attempt 1, docs/SR_BINDER_G8D.md, class iii)
        for u in uns:
            for p in bins:
                if self.types[u][0] != self.types[p][0]:
                    continue
                name = f"inv_ru_{u}_{p}"  # undirected reach
                self.helper_rules[name] = [((name, (Y,)), (("+", (u, (Y,))),)),
                                           ((name, (Y,)), (("+", (name, (X,))), ("+", (p, (X, Y))))),
                                           ((name, (Y,)), (("+", (name, (X,))), ("+", (p, (Y, X)))))]
                self.arity[name] = 1; self.types[name] = self.types[u]
                data.add_ext(name, lambda f, u=u, p=p: reach({a[0] for a in f.get(u, ())}, f.get(p, set()) | {(b, a) for a, b in f.get(p, set())}))
                for g in uns:
                    if self.types[g][0] != self.types[p][0]:
                        continue
                    for back in (False, True):  # reach stepping only from nodes NOT in g (negated guard)
                        name = f"inv_n{'b' if back else 'f'}_{u}_{g}_{p}"
                        step = (p, (Y, X)) if back else (p, (X, Y))
                        self.helper_rules[name] = [((name, (Y,)), (("+", (u, (Y,))),)),
                                                   ((name, (Y,)), (("+", (name, (X,))), ("-", (g, (X,))), ("+", step)))]
                        self.arity[name] = 1; self.types[name] = self.types[u]
                        data.add_ext(name, lambda f, u=u, g=g, p=p, back=back: reach_neg({a[0] for a in f.get(u, ())}, f.get(p, set()),
                                                                                        {a[0] for a in f.get(g, ())}, back))
        for i, p in enumerate(bins):  # closure over the union of two same-typed binary predicates
            for q in bins[i + 1:]:
                if self.types[p] != self.types[q]:
                    continue
                name = f"inv_tu_{p}_{q}"
                self.helper_rules[name] = [((name, (X, Y)), (("+", (p, (X, Y))),)), ((name, (X, Y)), (("+", (q, (X, Y))),)),
                                           ((name, (X, Z)), (("+", (name, (X, Y))), ("+", (name, (Y, Z)))))]
                self.arity[name] = 2; self.types[name] = self.types[p]
                data.add_ext(name, lambda f, p=p, q=q: closure(f.get(p, set()) | f.get(q, set())))
        self.body_preds = list(task.inputs) + list(self.helper_rules)
        self.answer_helpers = []  # answers learned earlier in this task, usable in later answers' bodies (gap: negation of another answer)

    def add_answer(self, name, rules, data):
        """an answer predicate learned earlier becomes a body predicate for the later ones (its rules are part of the program anyway);
        ranking extension = its gold atoms (FOIL), its size cost = 0 (no new rules)"""
        self.helper_rules[name] = list(rules)
        for i, g in enumerate(data.gold):
            data.ext[i][name] = set(g.get(name, set()))
        data.proj_cache.clear()
        if name not in self.body_preds:
            self.body_preds.append(name)
        self.answer_helpers.append(name)

    def consts(self, p, i):
        return self.t.consts.get((p, i), [])

    def helper_closure(self, names):
        """the helper rules a program needs (helpers may use other helpers: NEGSUB over a derived helper)"""
        out, todo, seen = [], list(names), set()
        while todo:
            n = todo.pop()
            if n in seen or n not in self.helper_rules:
                continue
            seen.add(n)
            for r in self.helper_rules[n]:
                out.append(r)
                todo += [l[1][0] for l in r[1] if l[0] != "!=" and l[1][0].startswith("inv")]
        return out


# ── candidate clauses ────────────────────────────────────────────────────────────────────────────────────────────────────────────
HEADV = ["A", "B", "C"]


def is_var(a):
    return a[:1].isupper()


def literal_options(pred, voc, vtypes, n_new, max_new, need_link=True):
    """argument tuples for pred: existing variable of the same type, one new variable (named in order), or a constant"""
    n = voc.arity[pred]; tys = voc.types[pred]
    per = []
    for i in range(n):
        o = [v for v, ty in vtypes.items() if ty == tys[i]]
        o += [("NEW", i)]
        o += voc.consts(pred, i)
        per.append(o)
    for combo in itertools.product(*per):
        args, new, k = [], {}, n_new
        ok = True
        for i, a in enumerate(combo):
            if isinstance(a, tuple):
                if k >= max_new:
                    ok = False; break
                v = f"N{k}"; k += 1; new[v] = tys[i]; args.append(v)
            else:
                args.append(a)
        if not ok:
            continue
        if need_link and not any(a in vtypes for a in args):
            continue
        yield tuple(args), new, k


class Candidates:
    """every clause of the grammar for one answer predicate, built once; scored per covering round"""

    def __init__(self, voc, data, target):
        self.voc, self.d, self.target = voc, data, target
        n = voc.t.answers[target]
        self.head = (target, tuple(HEADV[:n]))
        self.htypes = {HEADV[i]: voc.types[target][i] for i in range(n)}
        voc.arity.setdefault(target, n)
        self.negsub = {}  # name -> (args, core literals)
        self.neg_cache = {}
        self.lits_cache = {}
        self.cores_cache = {}
        self.pos_by_len = {}
        for body, vtypes, n_new in self._positives():
            self.pos_by_len.setdefault(len(body), []).append((body, vtypes, n_new))

    def _positives(self):
        preds = self.voc.body_preds + [self.target]
        out, seen = [], set()

        def rec(body, vtypes, n_new, rec_used):
            if body:
                bound = {a for l in body for a in l[1][1] if is_var(a)}
                if all(v in bound for v in self.head[1]) and any(l[1][0] != self.target for l in body):
                    key = tuple(sorted(str(l) for l in body))
                    if key not in seen:
                        seen.add(key); out.append((tuple(body), dict(vtypes), n_new))
            if len(body) >= MAX_POS:
                return
            for p in preds:
                if p == self.target and rec_used:
                    continue
                for args, new, k in literal_options(p, self.voc, vtypes, n_new, MAX_NEW):
                    lit = ("+", (p, args))
                    if lit in body or (p == self.target and args == self.head[1]):
                        continue
                    rec(body + [lit], {**vtypes, **new}, k, rec_used or p == self.target)
        rec([], dict(self.htypes), 0, False)
        return out

    def _neg_options(self, vtypes, pos_body):
        """negated literals over existing variables (and constants), and negated sub-conjunctions with one new variable"""
        opts = []
        for p in self.voc.body_preds:
            for args, new, _k in literal_options(p, self.voc, vtypes, 0, 0):
                if ("+", (p, args)) not in pos_body:
                    opts.append(("-", (p, args)))
        # NEGSUB: core = 1-2 positive literals (+ <= 1 negated) introducing exactly one new variable M (G2: or M, M2 + a tying literal)
        vkey = tuple(sorted(vtypes.items(), key=str))
        if vkey not in self.cores_cache:
            self.cores_cache[vkey] = self._negsub_cores(vtypes)
        for core in self.cores_cache[vkey]:
            args = tuple(sorted({a for l in core if l[0] != "!=" for a in l[1][1] if is_var(a) and a not in ("M", "M2")}))
            if not args:
                continue
            binders = []
            pos_bound = {a for l in core if l[0] == "+" for a in l[1][1]}
            for v in args:
                if v not in pos_bound:
                    b = next((l for l in pos_body if v in l[1][1] and l[1][0] != self.target), None)
                    if b is None:
                        break
                    if b not in binders:
                        binders.append(b)
            else:
                body = tuple(binders) + tuple(core)
                rule = ((None, args), body)
                if not gp.safe((("x", args), body)):
                    continue
                txt = gp.render([(("h", args), body)])
                name = "inv_ns_" + hashlib.sha256(txt.encode()).hexdigest()[:8]
                self.negsub[name] = (args, tuple(core), [((name, args), body)])
                self.voc.helper_rules[name] = [((name, args), body)]
                self.voc.arity[name] = len(args)
                self.voc.types[name] = tuple(vtypes[a] for a in args)
                opts.append(("-", (name, args)))
        return opts

    def _negsub_cores(self, vtypes):
        cores = []
        vt1 = dict(vtypes)
        for p in self.voc.body_preds:
            for args, new, k in literal_options(p, self.voc, vt1, 0, 1):
                if not new:
                    continue
                m = list(new)[0]
                a1 = tuple("M" if a == m else a for a in args)
                l1 = ("+", (p, a1)); vt2 = {**vt1, "M": new[m]}
                cores.append((l1,))
                for q in self.voc.body_preds:
                    for args2, new2, _ in literal_options(q, self.voc, {"M": new[m], **{v: t for v, t in vt1.items()}}, 0, 0):
                        if "M" not in args2:
                            continue
                        l2 = ("+", (q, args2))
                        if l2 != l1:
                            cores.append((l1, l2))
                        cores.append((l1, ("-", (q, args2))))
                # binder-G2: a second new variable M2 and a third literal tying M and M2 (a literal over both, or M != M2)
                for q in self.voc.body_preds:
                    for args2, new2, _ in literal_options(q, self.voc, vt2, 0, 1):
                        if not new2:
                            continue
                        m2 = list(new2)[0]
                        a2 = tuple("M2" if a == m2 else a for a in args2)
                        l2 = ("+", (q, a2)); vt3 = {**vt2, "M2": new2[m2]}
                        if vt3["M"] == vt3["M2"]:
                            cores.append((l1, l2, ("!=", "M", "M2")))
                        for r in self.voc.body_preds:
                            for args3, _n3, _ in literal_options(r, self.voc, vt3, 0, 0):
                                if "M" in args3 and "M2" in args3:
                                    cores.append((l1, l2, ("+", (r, args3))))
        return cores

    def _negs(self, vtypes, body):
        k = (tuple(sorted(vtypes.items(), key=str)), body)
        if k not in self.neg_cache:
            opts = self._neg_options(vtypes, body) if MAX_NEG else []
            self.neg_cache[k] = sorted(((o, self._cost_lit(o) + self._hcost((o,))) for o in opts), key=lambda x: x[1])
        return self.neg_cache[k]

    def _hcost(self, body):
        """binder-G2: a derived helper (closure / reach template) costs its rules — description length of the whole program; a
        negated sub-conjunction already counts its core, an answer learned earlier costs nothing (its rules are in the program)"""
        names = {l[1][0] for l in body if l[0] != "!=" and l[1][0].startswith("inv_") and not l[1][0].startswith("inv_ns_")}
        return sum(len(self.voc.helper_rules[n]) for n in names)

    def _cost_lit(self, l):
        if l[0] == "!=":
            return 1
        p, args = l[1]
        if p.startswith("inv_ns_"):
            core = self.negsub[p][1]
            return len(core) + sum(1 for c in core if c[0] != "!=" for a in c[1][1] if not is_var(a))
        return 1 + sum(1 for a in args if not is_var(a))

    def body_cost(self, body):
        """size = literals + constants (a negated sub-conjunction counts its core) + the rules of every derived helper used"""
        return sum(self._cost_lit(l) for l in body) + self._hcost(body)

    def of_size(self, s):
        """every clause body of size s (body_cost), generated with the cost bound instead of filtered afterwards (binder-G2)"""
        seen = set()
        for p in range(1, MAX_POS + 1):
            for body, vtypes, _n in self.pos_by_len.get(p, []):
                body = tuple(body)
                base = self.body_cost(body)
                if base > s:
                    continue
                if base == s:
                    yield body
                    continue
                r = s - base
                negs = [(o, c) for o, c in self._negs(vtypes, body) if c <= r]
                neqs = [("!=", a, b) for a, b in itertools.combinations(list(vtypes), 2) if vtypes[a] == vtypes[b]]
                for q in (0, 1):
                    if q and not neqs:
                        continue
                    rn = r - q
                    if rn == 0:
                        for nq in neqs:
                            full = body + (nq,)
                            if self.body_cost(full) == s:
                                yield full
                        continue
                    for k in range(1, MAX_NEG + 1):
                        for nl in itertools.combinations(negs, k):
                            if sum(c for _o, c in nl) < rn or sum(c for _o, c in nl) > rn + 2 * k:
                                continue
                            if sum(1 for o, _c in nl if o[1][0].startswith("inv_ns_")) > 1:
                                continue
                            lits = tuple(o for o, _c in nl)
                            for nq in (neqs if q else [None]):
                                full = body + lits + ((nq,) if nq else ())
                                if full not in seen and self.body_cost(full) == s:
                                    seen.add(full)
                                    yield full

    def _nconst(self, body):
        n = 0
        for l in body:
            if l[0] == "!=":
                continue
            p, args = l[1]
            if p.startswith("inv_ns_"):
                n += sum(1 for c in self.negsub[p][1] if c[0] != "!=" for a in c[1][1] if not is_var(a))
            else:
                n += sum(1 for a in args if not is_var(a))
        return n

    def _of_lits(self, s):
        if s in self.lits_cache:
            return self.lits_cache[s]
        self.lits_cache[s] = list(self._gen_lits(s))
        return self.lits_cache[s]

    def _gen_lits(self, s):
        for p in range(1, min(MAX_POS, s) + 1):
            for body, vtypes, _n in self.pos_by_len.get(p, []):
                r = s - p
                if r == 0:
                    yield tuple(body); continue
                negs = self._negs(vtypes, tuple(body))
                neqs = [("!=", a, b) for a, b in itertools.combinations(list(vtypes), 2) if vtypes[a] == vtypes[b]]
                for q in (0, 1):
                    if q and not neqs:
                        continue
                    rn = r - q
                    for k in range(0, MAX_NEG + 1):
                        if (k == 0) != (rn == 0):
                            continue
                        for nl in itertools.combinations(negs, k):
                            if sum(c for _o, c in nl) != rn or sum(1 for o, _c in nl if o[1][0].startswith("inv_ns_")) > 1:
                                continue
                            lits = tuple(o for o, _c in nl)
                            for nq in (neqs if q else [None]):
                                yield tuple(body) + lits + ((nq,) if nq else ())


# ── ranking (the binder's marginal shares) ───────────────────────────────────────────────────────────────────────────────────────
def literal_share(data, voc, target, head, lit, uncovered):
    """share of uncovered (world, positive) pairs that agree with the literal at its head-variable / constant positions;
    None when the literal touches neither a head variable nor a constant (uninformative)"""
    if lit[0] == "!=":
        return None
    sign, (p, args) = lit
    if p.startswith("inv_ns_"):
        _args, core, _rules = voc_negsub(voc, p)
    pos = [i for i, a in enumerate(args) if a in head[1] or not is_var(a)]
    if not pos:
        return None
    hits = tot = 0
    for w, ps in enumerate(uncovered):
        if not ps:
            continue
        if p == target:
            ext = {tuple(t[i] for i in pos) for t in data.gold[w].get(target, ())}
        elif p.startswith("inv_ns_"):
            ext = negsub_proj(data, voc, p, w, pos)
        else:
            ext = data.proj(w, p, tuple(pos))
        hidx = {a: head[1].index(a) for a in head[1]}
        for t in ps:
            key = tuple(t[hidx[args[i]]] if is_var(args[i]) else args[i] for i in pos)
            h = key in ext
            hits += (not h) if sign == "-" else h
            tot += 1
    return hits / tot if tot else None


_NEGSUB = {}


def voc_negsub(voc, name):
    return _NEGSUB[name]


def negsub_proj(data, voc, name, w, pos):
    """extension of a NEGSUB core (binders ignored) projected to the given argument positions — a small join in Python"""
    k = ("ns", name, w, tuple(pos))
    if k in data.proj_cache:
        return data.proj_cache[k]
    args, core, _ = _NEGSUB[name]
    sols = [{}]
    neqs = [l for l in core if l[0] == "!="]
    for l in sorted([l for l in core if l[0] != "!="], key=lambda l: l[0] != "+"):
        sign, (p, a) = l
        ext = data.ext[w].get(p, set())
        nxt = []
        for s in sols:
            if sign == "+":
                for t in ext:
                    s2 = dict(s); ok = True
                    for x, v in zip(a, t):
                        if is_var(x):
                            if s2.setdefault(x, v) != v:
                                ok = False; break
                        elif x != v:
                            ok = False; break
                    if ok:
                        nxt.append(s2)
            else:
                if all(x in s or not is_var(x) for x in a):
                    if tuple(s.get(x, x) for x in a) not in ext:
                        nxt.append(s)
                else:
                    nxt.append(s)  # an unbound negated literal cannot be checked here; kept (ranking only)
        sols = nxt
    sols = [s for s in sols if all(s.get(x) != s.get(y) for _o, x, y in neqs)]
    res = {tuple(s.get(args[i], None) for i in pos) for s in sols}
    data.proj_cache[k] = res
    return res


RANK = "pos"  # "pos": the binder's positive shares only; "contrast": times (1 - product of the literals' shares on non-answers)


def negatives(data, voc, target, head):
    """per world: head tuples of the right types (values seen at positions of that type in the world's facts) that are not answers"""
    out = []
    tys = voc.types[target]
    for w, f in enumerate(data.facts):
        dom = defaultdict(set)
        for p, ts in f.items():
            if p not in voc.types:
                continue
            for t in ts:
                for i, v in enumerate(t):
                    dom[voc.types[p][i]].add(v)
        g = data.gold[w].get(target, set())
        out.append({t for t in itertools.product(*[sorted(dom[ty]) for ty in tys]) if t not in g})
    return out


def clause_score(data, voc, target, head, body, uncovered, cache, negs=None, ncache=None):
    shares, nshares = [], []
    for lit in body:
        if lit not in cache:
            cache[lit] = literal_share(data, voc, target, head, lit, uncovered)
        s = cache[lit]
        if s is None:
            continue
        if s == 0:
            return 0.0
        shares.append(s)
        if RANK == "contrast":
            if lit not in ncache:
                ncache[lit] = literal_share(data, voc, target, head, lit, negs)
            nshares.append(1.0 if ncache[lit] is None else ncache[lit])
    if not shares:
        return 0.0
    pos = math.exp(sum(math.log(s) for s in shares) / len(shares))
    if RANK == "contrast":
        return pos * (1.0 - math.prod(nshares)) + 1e-9 * pos  # a clause with no contrast keeps its positive order at the end
    return pos


def tie_contrast(data, voc, target, head, body, negs, ncache):
    """binder-G2 tie-breaker (only orders candidates whose positive-share score is equal): 1 - product of the informative literals'
    shares on non-answer head tuples = how many non-answers the literals jointly exclude, under independence"""
    prod, k = 1.0, 0
    for lit in body:
        if lit not in ncache:
            ncache[lit] = literal_share(data, voc, target, head, lit, negs)
        v = ncache[lit]
        if v is None:
            continue
        prod *= v; k += 1
    return (1.0 - prod) if k else 0.0


# ── evaluation (counted) ─────────────────────────────────────────────────────────────────────────────────────────────────────────
class Evaluator:
    def __init__(self, task, voc):
        self.t, self.voc = task, voc
        self.evals = 0
        self.cache = {}
        self.rebuild()

    def rebuild(self):
        lines = []
        for w, txt in enumerate(self.t.train):
            for line in txt.splitlines():
                if line.strip():
                    p, a = parse_atom(line)
                    lines.append(f"{p}({w},{','.join(a)}).")
        self.base = "\n".join(lines)
        self.cache.clear()
        self.own_cache = {}  # L3: (program text, show) -> {world: own derivation of the candidate clause}, same key as the cache

    @staticmethod
    def asp_rule(rule):
        (hp, ha), body = rule
        def atom(p, a):
            return f"{p}(WW_,{','.join(a)})"
        lits = []
        for l in body:
            if l[0] == "!=":
                lits.append(f"{l[1]}!={l[2]}")
            elif l[0] == "-":
                lits.append("not " + atom(*l[1]))
            else:
                lits.append(atom(*l[1]))
        return f"{atom(hp, ha)} :- {', '.join(lits)}."

    def derive(self, rules, show, own=None):
        """rules (gp2 tuples) -> {world: set of tuples of `show`}; one counted evaluation per distinct program.
        L3: own = a clause without a target literal -> its own derivation is computed in the same call through one auxiliary rule
        (head OWN, same body) and kept in own_cache under the same key; the key, the count and `out` are as without it."""
        key = (gp.render(rules), show)
        if key in self.cache:
            return self.cache[key]
        self.evals += 1
        ctl = clingo.Control(["--warn=none"])
        prog = self.base + "\n" + "\n".join(self.asp_rule(r) for r in rules)
        if own is not None:
            prog += "\n" + self.asp_rule(((OWN, own[0][1]), own[1]))
        ctl.add("base", [], prog)
        ctl.ground([("base", [])])
        out = defaultdict(set)
        mine = defaultdict(set)
        with ctl.solve(yield_=True) as h:
            for m in h:
                for s in m.symbols(atoms=True):
                    if s.name == show:
                        args = [str(a) for a in s.arguments]
                        out[int(args[0])].add(tuple(args[1:]))
                    elif own is not None and s.name == OWN:
                        args = [str(a) for a in s.arguments]
                        mine[int(args[0])].add(tuple(args[1:]))
                break
        self.cache[key] = out
        if own is not None:
            self.own_cache[key] = mine
        return out


# ── W2N prunes (pure functions; tested in test_binder_g2_w2n.py) ─────────────────────────────────────────────────────────────────
PRUNE = frozenset()  # subset of {"p1", "p2", "p3"}
SHADOW = False
WINDOW = "evals"  # window-test copy: "evals" (frozen behaviour) or "seen" (one per ranked candidate reached)


def w2n_props(facts, arity, types):
    """properties of the INPUT predicates over all training worlds (facts: per world pred -> set of tuples)"""
    preds = sorted({p for f in facts for p in f})
    irrefl, asym, func, excl = set(), set(), set(), set()
    for p in preds:
        if arity.get(p) != 2:
            continue
        ts = [f.get(p, set()) for f in facts]
        if types.get(p, (None, None))[0] == types.get(p, (None, None))[1]:
            if all(a != b for t in ts for a, b in t):
                irrefl.add(p)
            if all((b, a) not in t for t in ts for a, b in t):
                asym.add(p)
        ok = True
        for t in ts:
            seen = {}
            for a, b in t:
                if seen.setdefault(a, b) != b:
                    ok = False; break
            if not ok:
                break
        if ok:
            func.add(p)
    for i, q in enumerate(preds):
        for r in preds[i + 1:]:
            if arity.get(q) != arity.get(r) or types.get(q) != types.get(r):
                continue
            if all(not (f.get(q, set()) & f.get(r, set())) for f in facts):
                excl.add((q, r)); excl.add((r, q))
    return {"irrefl": irrefl, "asym": asym, "func": func, "excl": excl}


def p3_unsat(body, props):
    """True when the body's positive literals over input predicates cannot hold together on any training world"""
    pos = [l[1] for l in body if l[0] == "+"]
    neqs = {frozenset((l[1], l[2])) for l in body if l[0] == "!="}
    for p, a in pos:
        if p in props["irrefl"] and len(a) == 2 and a[0] == a[1]:
            return True
    for i, (p, a) in enumerate(pos):
        for q, b in pos[i + 1:]:
            if p == q and p in props["asym"] and len(a) == 2 and a == (b[1], b[0]) and a[0] != a[1]:
                return True
            if p != q and a == b and (p, q) in props["excl"]:
                return True
            if p == q and p in props["func"] and len(a) == 2 and a[0] == b[0] and a[1] != b[1] and frozenset((a[1], b[1])) in neqs:
                return True
    return False


def p2_key(body, helper_rules, answer_helpers):
    """(non-NEGSUB literals, NEGSUB info or None, excluded) for the polar generalisation test"""
    nonns, ns, excluded = [], None, False
    for l in body:
        if l[0] == "-" and l[1][0].startswith("inv_ns_"):
            name, args = l[1]
            hb = frozenset(helper_rules[name][0][1])
            if any(x[0] != "!=" and x[1][0] in answer_helpers for x in hb):
                excluded = True
            ns = (tuple(args), hb)
        else:
            nonns.append(l)
    return frozenset(nonns), ns, excluded


def p2_generalises(cand, earlier):
    """cand, earlier: p2_key results. True when cand derives a superset of what earlier derives (so earlier inconsistent => cand too)"""
    c_non, c_ns, _ = cand
    e_non, e_ns, _ = earlier
    if not c_non <= e_non:
        return False
    if c_ns is None:
        return True
    return e_ns is not None and c_ns[0] == e_ns[0] and c_ns[1] >= e_ns[1]


def p1_specialises(fb, dead):
    return any(d <= fb for d in dead)


# ── L3: own derivation, carry (S3), pool and combine (S1) ────────────────────────────────────────────────────────────────────────
class L3State:
    """per run: S3's store survives counterexample episodes; the rest is per episode or per learn_target call"""
    def __init__(self):
        self.carry = {}  # carry key -> (episode, {world: frozenset own derivation}) of a proven-inconsistent clause
        self.virtual = set()  # (program text, target) skipped by S3 in this episode: stands in for P's cache
        self.episode = 0
        self.log = {"combine": COMBINE, "carry": CARRY, "triggers": [], "source": {}, "carry_stored": 0, "carry_skips": 0,
                    "carry_skips_cross_episode": 0, "shadow_checked": 0, "shadow_violations": 0, "shadow_would_save": 0,
                    "own_missing": 0, "pool_max": 0}

    def new_episode(self):
        self.episode += 1
        self.virtual = set()


def _names(body):
    return [l[1][0] for l in body if l[0] != "!="]


def clause_closure(clause, voc, target):
    """(no target literal in the clause or its helpers, helper rules, helper names). Asserts that no helper body (NEGSUB cores
    included) uses the target: the monotonicity that S1's nogoods and S3's carry rely on."""
    names = _names(clause[1])
    helpers = voc.helper_closure(names)
    for (hh, hb) in helpers:
        assert all(l[0] == "!=" or l[1][0] != target for l in hb), f"helper {hh[0]} uses the target {target}"
    hnames = {h[0][0] for h in helpers}
    return target not in names, helpers, hnames


def carry_key(clause, voc, target):
    """S3 key: the rendered clause with its helper rules; None if the clause uses the target or an answer learned earlier"""
    free, helpers, hnames = clause_closure(clause, voc, target)
    if not free or (hnames | set(_names(clause[1]))) & set(voc.answer_helpers):
        return None
    return gp.render([clause] + helpers)


def _cov_left(own, left):
    return any(own.get(w, frozenset()) & left[w] for w in own if w < len(left))


class Pool:
    """consistent candidates of one learn_target call (one target, one counterexample episode)"""
    def __init__(self):
        self.entries = []  # dicts: clause, text, size, free, cov (set of (w, atom)), needs (entry ids)
        self.index = {}  # free: clause text -> id; bound: (clause text, base ids) -> id

    def add(self, clause, size, free, cov, base_ids):
        text = gp.render([clause])
        key = text if free else (text, tuple(base_ids))
        if key in self.index:
            return self.index[key]
        i = len(self.entries)
        self.entries.append({"clause": clause, "text": text, "size": size, "free": free, "cov": frozenset(cov),
                             "needs": () if free else tuple(base_ids)})
        self.index[key] = i
        return i


class _Stop(Exception):
    pass


def combine_search(pool, positives, nogoods, limit=None):
    """S1's choice, exact and deterministic: the set of pool entries (at most MAX_CLAUSES, a bound entry only with its base) that
    covers every positive, minimising (total size, number of clauses, sum of pool ranks) lexicographically, no superset of a nogood.
    Depth-first branch and bound: branch on the uncovered positive with the fewest covering items (each item is an entry with its
    base), items in (size, clauses, ranks) order; prune on size, on clause count, and when k more items cannot cover what is left.
    Free entries with identical positive coverage that occur in no nogood: only the best one by (size, rank) is kept (exact: any
    selection with a dropped one is no better than the same selection with the kept one, and no nogood mentions either). Returns (selected ids or None, optimal, seconds, nodes)."""
    t0 = time.time()
    limit = NODE_LIMIT if limit is None else limit
    ent = pool.entries
    pid = {p: k for k, p in enumerate(positives)}
    full = (1 << len(positives)) - 1

    def closure(i):
        ids, todo = {i}, [i]
        while todo:
            for n in ent[todo.pop()]["needs"]:
                if n not in ids:
                    ids.add(n); todo.append(n)
        return frozenset(ids)

    items, by_mask = [], {}
    in_nog = {i for n in nogoods for i in n}
    for i, e in enumerate(ent):
        ids = closure(i)
        if len(ids) > MAX_CLAUSES:
            continue
        mask = 0
        for j in ids:
            for p in ent[j]["cov"]:
                if p in pid:
                    mask |= 1 << pid[p]
        if not mask:
            continue
        it = (sum(ent[j]["size"] for j in ids), len(ids), sum(j + 1 for j in ids), i, ids, mask)
        if ent[i]["free"] and i not in in_nog:
            if mask in by_mask and by_mask[mask][:3] <= it[:3]:
                continue
            by_mask[mask] = it
        items.append(it)
    items = [it for it in items if not (ent[it[3]]["free"] and it[3] not in in_nog) or by_mask[it[5]] is it]
    items.sort()
    by_pos = [[] for _ in positives]
    for it in items:
        m = it[5]
        while m:
            b = m & -m
            by_pos[b.bit_length() - 1].append(it)
            m ^= b
    maxcov = max((it[5].bit_count() for it in items), default=0)
    nog = [frozenset(n) for n in nogoods]
    best = [None]
    nodes = [0]

    def rec(unc, chosen, size):
        nodes[0] += 1
        if nodes[0] > limit:
            raise _Stop
        if not unc:
            cand = (size, len(chosen), sum(j + 1 for j in chosen), tuple(sorted(chosen)))
            if best[0] is None or cand < best[0]:
                best[0] = cand
            return
        k_left = MAX_CLAUSES - len(chosen)
        if k_left <= 0 or unc.bit_count() > k_left * maxcov:
            return
        if best[0] is not None and size + 1 > best[0][0]:
            return
        bits = []
        m = unc
        while m:
            b = m & -m
            bits.append(b.bit_length() - 1)
            m ^= b
        k = min(bits, key=lambda x: (len(by_pos[x]), x))
        for it in by_pos[k]:
            new = it[4] - chosen
            nsize = size + sum(ent[j]["size"] for j in new)
            if best[0] is not None and nsize > best[0][0]:
                continue
            nch = chosen | new
            if len(nch) > MAX_CLAUSES or any(n <= nch for n in nog):
                continue
            rest = unc & ~it[5]
            if rest and best[0] is not None and nsize + 1 > best[0][0]:
                continue  # one more clause costs at least 1
            rec(rest, nch, nsize)

    optimal = True
    try:
        rec(full, frozenset(), 0)
    except _Stop:
        optimal = False
    sel = list(best[0][3]) if best[0] is not None else None
    return sel, optimal, round(time.time() - t0, 3), nodes[0]


def combine(kind, pool, gold, nw, voc, ev, target, budget, st):
    """S1 at a failure point; returns the clauses of an exact program or None. Charges 1 per solver call, 1 per new proposal."""
    rec = {"target": target, "kind": kind, "pool": len(pool.entries), "calls": 0, "proposals": 0, "found": False,
           "optimal": [], "seconds": 0.0, "evals_before": ev.evals}
    st.log["triggers"].append(rec)
    positives = sorted((w, a) for w in range(nw) for a in gold[w])
    nogoods = []
    for _ in range(PROPOSALS):
        if ev.evals >= budget:
            break
        ev.evals += 1  # convention: a solver call costs one evaluation
        rec["calls"] += 1
        sel, opt, secs, nodes = combine_search(pool, positives, nogoods)
        rec["optimal"].append(opt); rec["seconds"] = round(rec["seconds"] + secs, 3)
        rec.setdefault("nodes", []).append(nodes)
        if sel is None or ev.evals >= budget:
            break
        clauses = [pool.entries[i]["clause"] for i in sel]
        helpers = voc.helper_closure([n for c in clauses for n in _names(c[1])])
        rec["proposals"] += 1
        der = ev.derive(clauses + helpers, target)
        if all(der.get(w, set()) == gold[w] for w in range(nw)):
            rec["found"] = True; rec["clauses"] = [pool.entries[i]["text"] for i in sel]
            break
        nogoods.append(sel)
    rec["evals_after"] = ev.evals
    return clauses if rec["found"] else None


# ── covering per answer predicate ────────────────────────────────────────────────────────────────────────────────────────────────
def learn_target(task, data, voc, ev, target, budget, log, st=None, final=True, final_budget=True):
    """L3: S1 acts only where a failure is P's final failure at this answer.
    final (triggers a, b, tentative rounds): pass 2 only. In pass 1 P retries a failed answer in pass 2 — with the other answers as
      helpers (blind_g8d1 faction_ally seed 9: combining in pass 1 spent ~700 evaluations that pass 2 made pointless), and even with
      a single answer, since the cached evaluations of pass 1 do not count in pass 2's look-ahead window, so pass 2 searches wider
      (toy test 9: 404 evaluations at pass 1's clause limit, 643 after pass 2).
    final_budget (trigger c): pass 2, or a pass-1 call whose cap is the whole budget — when it is used up, solve() runs no pass 2."""
    st = st if st is not None else L3State()
    combine_here = COMBINE and final
    combine_c = COMBINE and final_budget
    cands = Candidates(voc, data, target)
    head = cands.head
    nw = len(task.train)
    gold = [set(data.gold[w].get(target, ())) for w in range(nw)]
    left = [set(g) for g in gold]
    accepted = []
    accepted_ids = []  # L3: pool entry of each accepted clause
    pool = Pool()
    soft_cap = budget - RESERVE if combine_c else budget  # L3 trigger (c)
    gen = log["candidates"].setdefault(target, {})
    if not any(left):
        return []

    def finish(kind):
        r = combine(kind, pool, gold, nw, voc, ev, target, budget, st) if (combine_c if kind == "c" else combine_here) else None
        st.log["pool_max"] = max(st.log["pool_max"], len(pool.entries))
        if r is not None:
            st.log["source"][target] = "combine"
            log.setdefault("fail", {}).pop(target, None)
        return r

    levels = {}
    negs = negatives(data, voc, target, head)  # binder-G2: always — the tie-breaker below
    w2 = log.setdefault("w2n", {"prune": sorted(PRUNE), "shadow": SHADOW, "skipped": {"p1": 0, "p2": 0, "p3": 0},
                                "flagged": {"p1": 0, "p2": 0, "p3": 0}, "violations": {"p1": 0, "p2": 0, "p3": 0},
                                "p2_excluded": 0, "examples": []})
    props = w2n_props(data.facts, voc.arity, voc.types) if "p3" in PRUNE else None
    for _round in range(TENT_ROUNDS if combine_here else MAX_CLAUSES):
        dead, incons = [], []  # W2N: bodies of this round that derived no uncovered positive (p1) / were inconsistent (p2)
        # binder-G2 look-ahead: the first consistent clause is accepted at once when it covers at least half of the uncovered
        # positives; otherwise the search goes on for up to LOOK_SIZES more size levels / LOOK_EVALS evaluations and accepts the
        # consistent clause that covers the most (ties: the earlier = smaller one) — against small partial clauses (class vi)
        best, stop_size, look, total = None, None, 0, sum(len(x) for x in left)
        done = False
        for size in range(1, MAX_SIZE + 1):
            if done or (stop_size is not None and size > stop_size):
                break
            if size not in levels:
                levels[size] = list(cands.of_size(size))
                for name, v in cands.negsub.items():
                    _NEGSUB[name] = v
                gen[size] = len(levels[size])
            cache, ncache = {}, {}
            scored = []
            for i, body in enumerate(levels[size]):
                sc = clause_score(data, voc, target, head, body, left, cache, negs, ncache)
                if sc > 0:
                    nnew = len({a for l in body if l[0] != "!=" for a in l[1][1] if is_var(a)} - set(head[1]))
                    scored.append((-round(sc, 9), -tie_contrast(data, voc, target, head, body, negs, ncache), nnew, i))
            scored.sort()
            for *key, i in scored:
                if ev.evals >= soft_cap:
                    log["budget_stops"] = log.get("budget_stops", 0) + 1  # window-test copy: instrumentation only
                    if best is None:
                        if combine_c:
                            return finish("c")
                        return None
                    done = True; break
                if best is not None and look >= LOOK_EVALS:
                    done = True; break
                if best is not None and tuple(key[:2]) > best_key:
                    break  # look-ahead: only candidates ranked at least as well as the partial clause (score, contrast)
                if best is not None and WINDOW == "seen":
                    look += 1  # window-test copy: the window counts every ranked candidate reached, evaluated or not
                clause = (head, levels[size][i])
                if not gp.safe(clause):
                    continue
                helpers = voc.helper_closure([l[1][0] for c in accepted + [clause] for l in c[1] if l[0] != "!="])
                rules = accepted + [clause] + helpers
                body = levels[size][i]
                fb = frozenset(body)
                flags = []
                k2 = None
                tkey = (gp.render(rules), target)
                if PRUNE and tkey not in ev.cache and tkey not in st.virtual:
                    if "p3" in PRUNE and p3_unsat(body, props):
                        flags.append("p3")
                    if "p1" in PRUNE and p1_specialises(fb, dead):
                        flags.append("p1")
                    if "p2" in PRUNE:
                        k2 = p2_key(body, voc.helper_rules, voc.answer_helpers)
                        hit = [e for e in incons if p2_generalises(k2, e)]
                        if hit:
                            if k2[2] or any(e[2] for e in hit):
                                w2["p2_excluded"] += 1
                            else:
                                flags.append("p2")
                    for f in flags:
                        w2["flagged"][f] += 1
                    if flags and not SHADOW:
                        w2["skipped"][flags[0]] += 1
                        continue
                # L3 S3: replay of a proven inconsistency, booked as P books an evaluated inconsistent candidate
                ck = carry_key(clause, voc, target) if CARRY != "off" else None
                stored = st.carry.get(ck) if ck is not None and tkey not in ev.cache else None
                replay = stored is not None and _cov_left(stored[1], left)
                if replay and CARRY == "on":
                    if best is not None and WINDOW == "evals" and tkey not in st.virtual:
                        look += 1  # P would have evaluated it (one count) — or found it cached (none)
                    st.virtual.add(tkey)
                    st.log["carry_skips"] += 1
                    if stored[0] != st.episode:
                        st.log["carry_skips_cross_episode"] += 1
                    if "p2" in PRUNE:
                        incons.append(k2 if k2 is not None else p2_key(body, voc.helper_rules, voc.answer_helpers))
                    continue
                free, _h, _n = clause_closure(clause, voc, target)
                before = ev.evals
                der = ev.derive(rules, target, own=clause if free else None)
                own = ev.own_cache.get(tkey) if free else None
                if free and own is None:
                    st.log["own_missing"] += 1  # the program text was cached by a combine proposal: no own derivation
                cov_now = sum(len(der.get(w, set()) & left[w]) for w in range(nw))
                consistent = all(der.get(w, set()) <= gold[w] for w in range(nw))
                if replay:  # --carry shadow: the claim is checked on the evaluated candidate
                    st.log["shadow_checked"] += 1
                    st.log["shadow_would_save"] += ev.evals - before
                    if consistent or not cov_now:
                        st.log["shadow_violations"] += 1
                if ck is not None and own is not None and ck not in st.carry and any(own.get(w, set()) - gold[w] for w in range(nw)):
                    st.carry[ck] = (st.episode, {w: frozenset(own.get(w, set())) for w in range(nw)})
                    st.log["carry_stored"] += 1
                # L3 S1 pool. Free entry: its own derivation is consistent and covers a positive (any positive, not only uncovered
                # ones: a reference clause whose positives a wrong base already covers stays in). Bound entry: the program is
                # consistent, derives an uncovered positive, and every base clause has a pool entry.
                if free and own is not None:
                    if all(own.get(w, set()) <= gold[w] for w in range(nw)) and any(own.get(w, set()) for w in range(nw)):
                        pool.add(clause, size, True, {(w, a) for w in range(nw) for a in own.get(w, set())}, ())
                elif not free and consistent and cov_now and None not in accepted_ids:
                        pool.add(clause, size, False, {(w, a) for w in range(nw) for a in der.get(w, set()) & gold[w]},
                                 accepted_ids)
                if PRUNE:
                    for f in flags:  # shadow: check each prune's claim on the evaluated candidate
                        if (f in ("p1", "p3") and cov_now) or (f == "p2" and consistent):
                            w2["violations"][f] += 1
                            if len(w2["examples"]) < 20:
                                w2["examples"].append({"prune": f, "target": target, "clause": gp.render([clause])})
                    if "p1" in PRUNE and not cov_now:
                        dead.append(fb)
                    if "p2" in PRUNE and not consistent:
                        incons.append(k2 if k2 is not None else p2_key(body, voc.helper_rules, voc.answer_helpers))
                if best is not None and WINDOW == "evals":
                    look += ev.evals - before
                if consistent:
                    cov = sum(len(der.get(w, set()) & left[w]) for w in range(nw))
                    if cov and (best is None or cov > best[0]):
                        first = best is None
                        best = (cov, clause, der, size)
                        if first:
                            best_key = tuple(key[:2])
                        if cov == total or (first and LOOK_HALF and 2 * cov >= total):
                            done = True; break
                        if first:
                            stop_size = size + LOOK_SIZES
        if best is not None:
            _cov, clause, der, bsize = best
            free, _h, _n = clause_closure(clause, voc, target)
            text = gp.render([clause])
            bid = pool.index.get(text if free else (text, tuple(accepted_ids)))
            accepted.append(clause)
            accepted_ids.append(bid)
            left = [gold[w] - der.get(w, set()) for w in range(nw)]
        log.setdefault("accepted", {})[target] = [gp.render([c]) for c in accepted]
        if best is None:
            log.setdefault("fail", {})[target] = f"no clause in round {_round + 1}"
            return finish("b") if combine_here else None
        if not any(left):
            if len(accepted) <= MAX_CLAUSES:
                st.log["source"][target] = "greedy"
                return accepted
            r = finish("a")  # a tentative round completed the program with more clauses than allowed
            if r is None:  # reporting only (review of cffe4c52, point 2)
                log.setdefault("fail", {})[target] = f"tentative program of {len(accepted)} clauses, no combination"
            return r
        if combine_here and len(accepted) >= MAX_CLAUSES:
            r = finish("a")
            if r is not None:
                log.setdefault("fail", {}).pop(target, None)
                return r
    log.setdefault("fail", {})[target] = "clause limit"
    return None


def solve(task, budget):
    log = {"candidates": {}, "cex": 0, "restarts": []}
    st = L3State()
    ev = None
    while True:
        data = Data(task)
        voc = Vocab(task, data)
        if ev is None:
            ev = Evaluator(task, voc)
        else:
            ev.voc = voc; ev.rebuild()
            st.new_episode()
        prog = []
        # binder-G2: answers in two passes — a learned answer becomes a body predicate for the others; in pass 1 each answer gets an
        # equal share of the remaining budget, so one answer that needs another cannot use up everything first
        pending = list(task.answers)
        for _pass in range(2):
            still = []
            for i, target in enumerate(pending):
                cap = budget if _pass == 1 else min(budget, ev.evals + max(1, (budget - ev.evals) // (len(pending) - i)))
                r = learn_target(task, data, voc, ev, target, cap, log, st, final=_pass == 1, final_budget=_pass == 1 or cap >= budget)
                if r is None:
                    still.append(target); continue
                prog += r
                voc.add_answer(target, r, data)
            pending = still
            if not pending or ev.evals >= budget:
                break
        if pending:
            return {"solved": False, "evals": ev.evals, "program": None, **log, "l3": st.log}
        helpers = voc.helper_closure([l[1][0] for _h, b in prog for l in b if l[0] != "!="])
        full = prog + helpers
        text = gp.render(full)
        # exact on the training worlds under gp2's own evaluator; counted as one evaluation when it is a NEW program (several answer
        # predicates: the union was never evaluated); with one answer predicate it is the program the covering evaluated last
        if len(task.answers) > 1:
            ev.evals += 1
        if any(gp.E.answers(text, w, task.answers) != g for w, g in zip(task.train, task.gold)):
            return {"solved": False, "evals": ev.evals, "program": text, "mismatch": True, **log, "l3": st.log}
        cex = gp.Search._verify(type("S", (), {"t": task})(), text)
        if cex is None:
            return {"solved": True, "evals": ev.evals, "program": text, **log, "l3": st.log}
        task.train.append(cex); task.gold.append(gp.E.answers(task.ref, cex, task.answers))
        log["cex"] += 1; log["restarts"].append(ev.evals)
        if ev.evals >= budget:
            return {"solved": False, "evals": ev.evals, "program": text, **log, "l3": st.log}


def load_tasks(path):
    spec = importlib.util.spec_from_file_location("blind_tasks", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    sys.modules["blind_tasks"] = mod
    return mod


def main():
    global RANK, WINDOW, LOOK_EVALS
    ap = argparse.ArgumentParser()
    ap.add_argument("tasks_py"); ap.add_argument("task"); ap.add_argument("seed", type=int); ap.add_argument("out")
    ap.add_argument("--budget", type=int, default=15000)
    ap.add_argument("--rank", choices=("pos", "contrast"), default=RANK)
    ap.add_argument("--prune", default="p1,p2,p3", help="comma list of p1,p2,p3, or none")
    ap.add_argument("--shadow", action="store_true")
    ap.add_argument("--window", choices=("evals", "seen"), default="evals")
    ap.add_argument("--look", type=int, default=LOOK_EVALS)
    ap.add_argument("--combine", choices=("on", "off"), default="off")
    ap.add_argument("--carry", choices=("on", "off", "shadow"), default="off")
    a = ap.parse_args()
    global PRUNE, SHADOW, COMBINE, CARRY
    COMBINE, CARRY = a.combine == "on", a.carry
    PRUNE = frozenset() if a.prune == "none" else frozenset(x for x in a.prune.split(",") if x)
    if not PRUNE <= {"p1", "p2", "p3"}:
        ap.error(f"unknown prune in {a.prune!r}")
    SHADOW = a.shadow
    WINDOW, LOOK_EVALS = a.window, a.look
    gp.T = load_tasks(a.tasks_py)
    t0 = time.time()
    task = gp.Task(a.task, a.seed)
    RANK = a.rank
    res = solve(task, a.budget)
    res.update({"task": a.task, "seed": a.seed, "budget": a.budget, "seconds": round(time.time() - t0, 1),
                "value": res["evals"] if res["solved"] else CENSOR, "rank": RANK,
                "window": WINDOW, "look": LOOK_EVALS, "budget_stops": res.get("budget_stops", 0)})
    with open(a.out, "w") as f:
        json.dump(res, f)
    print(json.dumps({k: res[k] for k in ("task", "seed", "solved", "evals", "seconds")} | {"cand": res["candidates"]}))


if __name__ == "__main__":
    main()
