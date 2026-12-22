"""binder-G3-prior (PREREG_L1S3, arm HB): binder-G2 (binder_g2.py, sha de646b44, frozen and unchanged) with a learned prior as an
ORDERING, never a filter of the final stage:
  - sort-and-add over input predicates (DeepCoder arXiv 1611.01989 §4.4): the active set starts with the k0 input predicates of
    highest prior share, binder-G2 runs over the active set (body predicates = active inputs + the derived helpers built only from
    active inputs + answers learned earlier); when a stage fails before the budget, the next input predicate is added; the last stage
    is the full set, so the arm is complete within binder-G2's grammar. One Evaluator is shared by all stages: an evaluation is
    cached by program text and never counted twice; counterexample worlds found in a stage stay.
  - within one clause size, the clause classes (derived helper yes/no, recursion yes/no, negation yes/no) are tried in the order of
    their prior probability (product of smoothed Bernoulli shares); inside a class binder-G2's order (score, contrast, new
    variables, generation order) is kept.
  With no prior (--prior none) there is one stage with the full set and no class key: identical to binder-G2 (the reproduction
  check of PREREG_L1S3 §8).
binder-G2 docstring follows.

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
ACTIVE = None      # None = every input predicate (binder-G2); else the set of active input predicates of the current stage
CLASS_RANK = None  # None = no class key (binder-G2); else {target: {(helper, rec, neg): rank}}
STAGE_SHARE = 0.5  # the stages before the last (full) one share at most this part of the budget (PREREG_L1S3 §3, fixed)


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
        if ACTIVE is not None:  # binder-G3-prior: only active inputs and the helpers built from active inputs only
            self.body_preds = [p for p in self.body_preds if self.base_inputs(p) <= ACTIVE]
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

    def base_inputs(self, p):
        """the task's input predicates a body predicate is built from (an input: itself; a derived helper: the inputs of its rules)"""
        if p in self.t.inputs:
            return {p}
        out, todo, seen = set(), [p], set()
        while todo:
            n = todo.pop()
            if n in seen:
                continue
            seen.add(n)
            for _h, body in self.helper_rules.get(n, []):
                for l in body:
                    if l[0] == "!=":
                        continue
                    q = l[1][0]
                    if q in self.t.inputs:
                        out.add(q)
                    elif q in self.helper_rules:
                        todo.append(q)
        return out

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
        self.nworlds = len(self.t.train)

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

    def derive(self, rules, show):
        """rules (gp2 tuples) -> {world: set of tuples of `show`}; one counted evaluation per distinct program"""
        key = (gp.render(rules), show)
        if key in self.cache:
            return self.cache[key]
        self.evals += 1
        ctl = clingo.Control(["--warn=none"])
        prog = self.base + "\n" + "\n".join(self.asp_rule(r) for r in rules)
        ctl.add("base", [], prog)
        ctl.ground([("base", [])])
        out = defaultdict(set)
        with ctl.solve(yield_=True) as h:
            for m in h:
                for s in m.symbols(atoms=True):
                    if s.name == show:
                        args = [str(a) for a in s.arguments]
                        out[int(args[0])].add(tuple(args[1:]))
                break
        self.cache[key] = out
        return out


def clause_class(body, target, voc):
    """(derived helper, recursion, negation) of a clause body, in the model's class terms (PREREG_L1S2 structure class):
    helper = a derived template helper (inv_*, not a negated sub-conjunction); recursion = the target in the body or a derived helper
    (every template helper is a closure / reach, i.e. recursive); negation = a negated literal (incl. a negated sub-conjunction)"""
    helper = rec = neg = 0
    for l in body:
        if l[0] == "!=":
            continue
        p = l[1][0]
        if l[0] == "-":
            neg = 1
        if p == target:
            rec = 1
        elif p.startswith("inv_") and not p.startswith("inv_ns_") and p not in voc.answer_helpers:
            helper = rec = 1
    return (helper, rec, neg)


# ── covering per answer predicate ────────────────────────────────────────────────────────────────────────────────────────────────
def learn_target(task, data, voc, ev, target, budget, log):
    cands = Candidates(voc, data, target)
    head = cands.head
    nw = len(task.train)
    gold = [set(data.gold[w].get(target, ())) for w in range(nw)]
    left = [set(g) for g in gold]
    accepted = []
    gen = log["candidates"].setdefault(target, {})
    if not any(left):
        return []
    levels = {}
    negs = negatives(data, voc, target, head)  # binder-G2: always — the tie-breaker below
    for _round in range(MAX_CLAUSES):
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
            if CLASS_RANK is not None:  # binder-G3-prior: clause class first (prior order), binder-G2's key inside a class
                rank = CLASS_RANK.get(target, {})
                scored = [(rank.get(clause_class(body, target, voc), 0),) + s for s in scored]
                scored.sort()
                scored = [s[1:] for s in scored]
            else:
                scored.sort()
            for *key, i in scored:
                if ev.evals >= budget:
                    if best is None:
                        return None
                    done = True; break
                if best is not None and look >= LOOK_EVALS:
                    done = True; break
                if best is not None and tuple(key[:2]) > best_key:
                    if CLASS_RANK is not None:
                        continue  # binder-G3-prior: the order is class-major, so a later class may still hold better-ranked clauses
                    break  # look-ahead: only candidates ranked at least as well as the partial clause (score, contrast)
                clause = (head, levels[size][i])
                if not gp.safe(clause):
                    continue
                helpers = voc.helper_closure([l[1][0] for c in accepted + [clause] for l in c[1] if l[0] != "!="])
                rules = accepted + [clause] + helpers
                before = ev.evals
                der = ev.derive(rules, target)
                if best is not None:
                    look += ev.evals - before
                if all(der.get(w, set()) <= gold[w] for w in range(nw)):
                    cov = sum(len(der.get(w, set()) & left[w]) for w in range(nw))
                    if cov and (best is None or cov > best[0]):
                        first = best is None
                        best = (cov, clause, der)
                        if first:
                            best_key = tuple(key[:2])
                        if cov == total or (first and LOOK_HALF and 2 * cov >= total):
                            done = True; break
                        if first:
                            stop_size = size + LOOK_SIZES
        if best is not None:
            _cov, clause, der = best
            accepted.append(clause)
            left = [gold[w] - der.get(w, set()) for w in range(nw)]
        log.setdefault("accepted", {})[target] = [gp.render([c]) for c in accepted]
        if best is None:
            log.setdefault("fail", {})[target] = f"no clause in round {_round + 1}"
            return None
        if not any(left):
            return accepted
    log.setdefault("fail", {})[target] = "clause limit"
    return None


def solve(task, budget, ev=None, log=None):
    """binder-G2's solve; binder-G3-prior passes the Evaluator (and log) of the earlier stages in, so evaluations are shared"""
    if log is None:
        log = {"candidates": {}, "cex": 0, "restarts": []}
    while True:
        data = Data(task)
        voc = Vocab(task, data)
        if ev is None:
            ev = Evaluator(task, voc)
        else:
            ev.voc = voc
            if ev.nworlds != len(task.train):  # binder-G2 rebuilds after every counterexample (the worlds changed); a new stage
                ev.rebuild()                   # with the same worlds keeps the cache, so no program is counted twice
        prog = []
        # binder-G2: answers in two passes — a learned answer becomes a body predicate for the others; in pass 1 each answer gets an
        # equal share of the remaining budget, so one answer that needs another cannot use up everything first
        pending = list(task.answers)
        for _pass in range(2):
            still = []
            for i, target in enumerate(pending):
                cap = budget if _pass == 1 else min(budget, ev.evals + max(1, (budget - ev.evals) // (len(pending) - i)))
                r = learn_target(task, data, voc, ev, target, cap, log)
                if r is None:
                    still.append(target); continue
                prog += r
                voc.add_answer(target, r, data)
            pending = still
            if not pending or ev.evals >= budget:
                break
        if pending:
            return {"solved": False, "evals": ev.evals, "program": None, **log, "_ev": ev}
        helpers = voc.helper_closure([l[1][0] for _h, b in prog for l in b if l[0] != "!="])
        full = prog + helpers
        text = gp.render(full)
        # exact on the training worlds under gp2's own evaluator; counted as one evaluation when it is a NEW program (several answer
        # predicates: the union was never evaluated); with one answer predicate it is the program the covering evaluated last
        if len(task.answers) > 1:
            ev.evals += 1
        if any(gp.E.answers(text, w, task.answers) != g for w, g in zip(task.train, task.gold)):
            return {"solved": False, "evals": ev.evals, "program": text, "mismatch": True, **log, "_ev": ev}
        cex = gp.Search._verify(type("S", (), {"t": task})(), text)
        if cex is None:
            return {"solved": True, "evals": ev.evals, "program": text, **log, "_ev": ev}
        task.train.append(cex); task.gold.append(gp.E.answers(task.ref, cex, task.answers))
        log["cex"] += 1; log["restarts"].append(ev.evals)
        if ev.evals >= budget:
            return {"solved": False, "evals": ev.evals, "program": text, **log, "_ev": ev}


def class_ranks(prior):
    """{target: {(h, r, n): rank}} from the prior's class shares (smoothed Bernoulli product; rank 0 = most probable; ties broken by
    the class tuple, so the order is deterministic)"""
    out = {}
    for target, a in prior["answers"].items():
        k = a["n"]  # parsed samples that define this answer predicate
        sh = {b: (a["cls"][b] * k + 1) / (k + 2) for b in ("helper", "rec", "neg")}  # Laplace smoothing; k = 0 gives 1/2
        probs = {}
        for c in itertools.product((0, 1), repeat=3):
            h, r, n = c
            if h and not r:
                continue  # every derived template helper is recursive (clause_class)
            ph = sh["helper"] if h else 1 - sh["helper"]
            pr = sh["rec"] if r else 1 - sh["rec"]
            pn = sh["neg"] if n else 1 - sh["neg"]
            probs[c] = ph * pr * pn
        order = sorted(probs, key=lambda c: (-probs[c], c))
        out[target] = {c: i for i, c in enumerate(order)}
    return out


def stages(task, prior, k0):
    """active input sets: top-k0 by prior share, then one more at a time, the last = every input (sort and add)"""
    ins = list(task.inputs)
    if prior is None:
        return [None]
    share = {p: max(prior["pred_share"].get(p, {}).get(s, 0.0) for s in ("+", "-")) for p in ins}
    # PREREG_Z2_HY arm TF (binary surrogate, HySynth §4.1 ablation 3): ONE stage, the inputs with a non-zero share; absent inputs are
    # excluded for good (no final full-vocabulary stage). k0 is not used. This is the only change against binder_g3_prior.py.
    return [{p for p in ins if share[p] > 0}]


def solve_staged(task, budget, prior, k0):
    global ACTIVE, CLASS_RANK
    CLASS_RANK = class_ranks(prior) if prior is not None else None
    ev, log, res, st = None, {"candidates": {}, "cex": 0, "restarts": []}, None, stages(task, prior, k0)
    log["stages"] = []
    for si, act in enumerate(st):
        ACTIVE = act
        cap = budget  # the last (full) stage may use everything left
        if si < len(st) - 1:  # the earlier stages share at most STAGE_SHARE of the budget, in equal parts
            cap = min(budget, (ev.evals if ev is not None else 0) + int(budget * STAGE_SHARE / (len(st) - 1)))
        res = solve(task, cap, ev, log)
        ev = res.pop("_ev")
        log["stages"].append({"stage": si, "active": sorted(act) if act is not None else "all", "evals_after": ev.evals,
                              "solved": res["solved"]})
        if res["solved"] or ev.evals >= budget:
            break
    ACTIVE = None
    res["stage_solved"] = len(log["stages"]) - 1 if res["solved"] else None
    res["final_stage_only"] = bool(res["solved"] and len(st) > 1 and res["stage_solved"] == len(st) - 1)
    return res


def load_tasks(path):
    spec = importlib.util.spec_from_file_location("blind_tasks", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    sys.modules["blind_tasks"] = mod
    return mod


def main():
    global RANK
    ap = argparse.ArgumentParser()
    ap.add_argument("tasks_py"); ap.add_argument("task"); ap.add_argument("seed", type=int); ap.add_argument("out")
    ap.add_argument("--budget", type=int, default=15000)
    ap.add_argument("--rank", choices=("pos", "contrast"), default=RANK)
    ap.add_argument("--prior", required=True, help="prior JSON of prior_s3.py for this (task, seed), or 'none' (= binder-G2)")
    ap.add_argument("--k0", type=int, default=2)
    a = ap.parse_args()
    gp.T = load_tasks(a.tasks_py)
    t0 = time.time()
    task = gp.Task(a.task, a.seed)
    RANK = a.rank
    prior = None if a.prior == "none" else json.load(open(a.prior))
    if prior is not None:
        assert prior["task"] == a.task and prior["seed"] == a.seed, "prior file is for another (task, seed)"
    res = solve_staged(task, a.budget, prior, a.k0)
    res.update({"task": a.task, "seed": a.seed, "budget": a.budget, "seconds": round(time.time() - t0, 1),
                "value": res["evals"] if res["solved"] else CENSOR, "rank": RANK, "prior": a.prior, "k0": a.k0})
    with open(a.out, "w") as f:
        json.dump(res, f)
    print(json.dumps({k: res[k] for k in ("task", "seed", "solved", "evals", "seconds")} | {"cand": res["candidates"]}))


if __name__ == "__main__":
    main()
