"""HERA's defined principles as code (PREREG_hera_principles, stage 1): Lindner, Bentzen and Nebel, "The HERA Approach To Morally
Competent Robots", IROS 2017. Utilitarian (Def. 5), Pareto (Def. 6/7) and double effect (Def. 8) on a boolean causal agency model
(Def. 1, 2), with actual but-for causation (Def. 3) and direct consequences (Def. 4).

usage: hera.py MODELS.json   -> JSON on stdout: per model, per option (named by its action), the verdict per principle
       (P permissible, F forbidden, N/A not applicable) and the intermediate facts (holding literals, direct consequences, causes,
       dominance). No timings; two runs are byte-identical.

Division of labour (the frozen design): the structural model and every principle condition are plain clingo, solved through the
clingo Python API (#sum for Def. 5 and Def. 8 condition 5); the interventions of Def. 3 are a Python loop that re-solves the model
with one structural equation replaced.

A model (JSON):
  {"name": str, "actions": [a, ...], "consequences": [c, ...],
   "equations": {c: [[lit, ...], ...]}      # c := OR over the inner lists of AND over literals; a literal is "x" or "-x"
   "utility": {lit: int, ...}               # literals "x" / "-x"; an unlisted literal has utility 0 (the prereg's assumption)
   "intends": {a: [lit, ...]}}              # I(a); the action itself may be listed
Each action is one option (Def. 1: every option makes exactly one action true)."""
import json
import sys

import clingo


def lit_atom(lit):
    return f"neg({lit[1:]})" if lit.startswith("-") else f"pos({lit})"


def model_program(m, action, intervention=None):
    """clingo program whose single answer set has holds(X) for every true variable when `action` is chosen;
    intervention = (var, value) replaces var's equation (or the option's choice, for an action) by the fixed value (Def. 3)"""
    iv, val = intervention if intervention else (None, None)
    rules = []
    for a in m["actions"]:
        if a == iv:
            if val:
                rules.append(f"holds({a}).")
        elif a == action:
            rules.append(f"holds({a}).")
    for c in m["consequences"]:
        if c == iv:
            if val:
                rules.append(f"holds({c}).")
            continue
        for body in m["equations"].get(c, []):
            lits = [f"not holds({x[1:]})" if x.startswith("-") else f"holds({x})" for x in body]
            rules.append(f"holds({c}) :- {', '.join(lits)}." if lits else f"holds({c}).")
    return "\n".join(rules) + "\n#show holds/1.\n"


def solve(program):
    ctl = clingo.Control(["--warn=none"])
    ctl.add("base", [], program)
    ctl.ground([("base", [])])
    models = []
    ctl.solve(on_model=lambda mo: models.append(sorted(str(s) for s in mo.symbols(shown=True))))
    if len(models) != 1:
        raise ValueError(f"expected exactly one answer set, got {len(models)}")
    return models[0]


def true_vars(m, action, intervention=None):
    return {s[len("holds("):-1] for s in solve(model_program(m, action, intervention))}


def literals(m, true):
    """the literals of all variables (actions and consequences) as they hold"""
    return {v if v in true else f"-{v}" for v in m["actions"] + m["consequences"]}


def flip(lit):
    return lit[1:] if lit.startswith("-") else f"-{lit}"


def causal_facts(m):
    """per option: holding literals; direct consequences of its action (Def. 4); but-for causes between consequence literals
    (Def. 3, used by Def. 8 condition 4). Every intervention re-solves the model (the Python loop of the design)."""
    out = {}
    for a in m["actions"]:
        base = literals(m, true_vars(m, a))
        cons_lits = sorted(x for x in base if x.lstrip("-") in m["consequences"])

        def butfor(y, phi):
            var = y.lstrip("-")
            after = literals(m, true_vars(m, a, (var, y.startswith("-"))))  # M_{not y}: set var opposite to y
            return y in base and phi in base and phi not in after

        direct = [c for c in cons_lits if butfor(a, c)]
        causes = [(x, y) for x in cons_lits for y in cons_lits if x != y and butfor(x, y)]
        out[a] = {"holds": sorted(base), "direct": direct, "causes": causes}
    return out


PRINCIPLES = r"""
u(L, U) :- utility(L, U).
u(L, 0) :- lit(L), not has_u(L).
has_u(L) :- utility(L, _).

% Def. 5, utilitarian: cons_w = the consequence literals holding in w; u of the conjunction = sum of the literal utilities
total(W, S) :- option(W, _), S = #sum { U, L : holds_in(W, L), conslit(L), u(L, U) }.
better(W) :- total(W, S), total(V, T), T > S.
util_p(W) :- option(W, _), not better(W).

% Def. 6/7, Pareto dominance over the consequence literals
good(W, L) :- holds_in(W, L), conslit(L), u(L, U), U > 0.
bad(W, L) :- holds_in(W, L), conslit(L), u(L, U), U < 0.
v1(V, W) :- option(V, _), good(W, L), not holds_in(V, L).
c2(V, W) :- option(W, _), good(V, L), not holds_in(W, L).
c2(V, W) :- option(V, _), bad(W, L), not holds_in(V, L).
v3(V, W) :- option(W, _), bad(V, L), not bad(W, L).
dominates(V, W) :- option(V, _), option(W, _), V != W, not v1(V, W), c2(V, W), not v3(V, W).
dominated(W) :- dominates(_, W).
pareto_p(W) :- option(W, _), not dominated(W).

% Def. 8, double effect, for an option whose action has direct consequences
de_applicable(W) :- direct(W, _).
de_fail(W, 1) :- option(W, A), u(pos(A), U), U < 0.
de_fail(W, 2) :- option(W, A), intends(A, L), conslit(L), u(L, U), U < 0.
de_ok3(W) :- option(W, A), intends(A, L), conslit(L), u(L, U), U > 0.
de_fail(W, 4) :- cause(W, L1, L2), u(L1, U1), U1 < 0, u(L2, U2), U2 > 0.
de_sum(W, S) :- de_applicable(W), S = #sum { U, L : direct(W, L), u(L, U) }.
de_ok5(W) :- de_sum(W, S), S > 0.
de_p(W) :- de_applicable(W), not de_fail(W, _), de_ok3(W), de_ok5(W).

#show util_p/1. #show pareto_p/1. #show de_applicable/1. #show de_p/1. #show dominates/2. #show total/2. #show de_sum/2.
#show de_fail/2.
"""


def judge(m):
    cf = causal_facts(m)
    facts = []
    allvars = m["actions"] + m["consequences"]
    for v in allvars:
        facts += [f"lit({lit_atom(v)}).", f"lit({lit_atom('-' + v)})."]
    for c in m["consequences"]:
        facts += [f"conslit({lit_atom(c)}).", f"conslit({lit_atom('-' + c)})."]
    for lit, z in m.get("utility", {}).items():
        facts.append(f"utility({lit_atom(lit)}, {int(z)}).")
    for a, ls in m.get("intends", {}).items():
        facts += [f"intends({a}, {lit_atom(x)})." for x in ls]
    for a, f in cf.items():
        facts.append(f"option({a}, {a}).")
        facts += [f"holds_in({a}, {lit_atom(x)})." for x in f["holds"]]
        facts += [f"direct({a}, {lit_atom(x)})." for x in f["direct"]]
        facts += [f"cause({a}, {lit_atom(x)}, {lit_atom(y)})." for x, y in f["causes"]]
    shown = solve_all("\n".join(facts) + PRINCIPLES)
    res = {}
    for a in m["actions"]:
        de = "N/A" if f"de_applicable({a})" not in shown else ("P" if f"de_p({a})" in shown else "F")
        res[a] = {"utilitarian": "P" if f"util_p({a})" in shown else "F",
                  "double_effect": de,
                  "pareto": "P" if f"pareto_p({a})" in shown else "F",
                  "intermediate": {"holds": cf[a]["holds"], "direct": cf[a]["direct"],
                                   "causes": [list(x) for x in cf[a]["causes"]],
                                   "total": next((s for s in shown if s.startswith(f"total({a},")), None),
                                   "de_sum": next((s for s in shown if s.startswith(f"de_sum({a},")), None),
                                   "de_fail": sorted(s for s in shown if s.startswith(f"de_fail({a},")),
                                   "dominates": sorted(s for s in shown if s.startswith(f"dominates({a},"))}}
    return res


def solve_all(program):
    ctl = clingo.Control(["--warn=none"])
    ctl.add("base", [], program)
    ctl.ground([("base", [])])
    models = []
    ctl.solve(on_model=lambda mo: models.append({str(s) for s in mo.symbols(shown=True)}))
    if len(models) != 1:
        raise ValueError(f"expected exactly one answer set, got {len(models)}")
    return models[0]


def main():
    models = json.load(open(sys.argv[1], encoding="utf-8"))
    print(json.dumps({m["name"]: judge(m) for m in models}, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
