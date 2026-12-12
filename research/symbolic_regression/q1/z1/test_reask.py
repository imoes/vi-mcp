"""tests for lever B (PLAN_Z1_reask.md): gold-freedom of the item builder, chain facts, the replacement rule, the bars, McNemar"""
import ast
import re
import string
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reask_items as I  # noqa: E402
import reask_score as S  # noqa: E402
from qread_rows import lines, parse  # noqa: E402

# 1. the item builder knows no gold: imports and names
src = (HERE / "reask_items.py").read_text()
mods = {n.module for n in ast.walk(ast.parse(src)) if isinstance(n, ast.ImportFrom)} | \
       {a.name for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Import) for a in n.names}
assert mods <= {"collections", "json", "re", "sys", "pathlib", "z1_levers", "qread_own_alias", "probe_match", "probe_qa", "qread_rows"}, mods
for bad in ("answer_id", "id_aliases", "golds", "evidences", "supporting_facts", "dev.json", "Runtime(", "miss_gate", "\"answer\"", "'answer'", "fresh"):
    assert bad not in src, bad


# 2. chain facts and the build of one question, with stand-in name rules
def norm(s):
    s = "".join(ch for ch in s.lower() if ch not in set(string.punctuation))
    return " ".join(re.sub(r"\b(a|an|the)\b", " ", s).split())


class L:
    joins = staticmethod(lambda a, b: norm(a) == norm(b))
    alias_match = staticmethod(lambda a, b: False)


class Q:
    norm = staticmethod(norm)


class A:
    NAMES = {}

    @staticmethod
    def verdict(Q_, s, o, paras):
        t, x = paras[0]
        return "kept" if f" {norm(o)} " in f" {norm(t)} {norm(x)} " else "object not in its own paragraph"


facts = [["Floris de Voogd", "mother", "Matilda of Brabant"], ["Matilda of Brabant", "father", "Mathilde of Flanders"]]
assert I.chain_facts(L, facts) == [1]
item = {"id": "q", "question": "Who is the maternal grandfather of Floris de Voogd?",
        "paras": [["Floris de Voogd", "Floris was the son of Matilda of Brabant."],
                  ["Matilda of Brabant", "Matilda was the daughter of Henry I and Mathilde of Flanders."]]}
ASK = {"father": "Who is the father of {}?"}
rows, b1, b0, why = I.build(L, Q, A, ASK, lambda t: t, item, lines(facts), parse)
assert why == {"re-asked": 1} and rows[0]["title"] == "Matilda of Brabant" and rows[0]["k"] == 1
assert b1[0]["question"] == "Who is the father of Matilda of Brabant?" and b1[0]["paras"] == [item["paras"][1]]
assert b0[0]["question"] == item["question"] and b0[0]["id"] == b1[0]["id"] == "q#1"
assert b1[0]["prefix"] == b0[0]["prefix"] == 'father("Matilda of Brabant", "'
rows2, *_x, why2 = I.build(L, Q, A, ASK, lambda t: t, item, lines(facts[:1]), parse)
assert rows2 == [] and why2 == {"no chain fact": 1}

# 3. the replacement rule: no r2 fact, same value, not grounded, replaced; and apply
row, T = rows[0], [item["paras"][1]]
assert S.decide(Q, A, row, 'mother("Matilda of Brabant", "X").', T, parse) == (None, "no r2 fact")
assert S.decide(Q, A, row, 'father("Matilda of Brabant", "Mathilde of Flanders").', T, parse) == (None, "same value")
assert S.decide(Q, A, row, 'father("Matilda of Brabant", "Otto").', T, parse) == (None, "not grounded")
assert S.decide(Q, A, row, 'mother("M", "Z").\nfather("Matilda", "Henry I").', T, parse) == ("Henry I", "replaced")
new = parse(S.apply(lines(facts), {1: "Henry I"}, parse, lines))
assert new == [facts[0], ["Matilda of Brabant", "father", "Henry I"]]
assert parse(S.apply(lines(facts), {}, parse, lines)) == facts

# 4. bars and the mechanism test
assert S.outcome(30, 10) == "PASS" and S.outcome(31, 11) == "INCONCLUSIVE" and S.outcome(15, 10) == "FALSIFIED" and S.outcome(12, 2) == "INCONCLUSIVE"
assert abs(S.mcnemar(9, 1) - 0.021484375) < 1e-12 and S.mcnemar(0, 0) == 1.0 and S.mcnemar(5, 5) == 1.0
ids = [f"q{k}" for k in range(20)]
m = S.mechanism(ids, {i: k < 9 for k, i in enumerate(ids)}, {i: k == 19 for k, i in enumerate(ids)})
assert m["b1_only"] == 9 and m["b0_only"] == 1 and m["supported"] is True
m = S.mechanism(ids, {i: k < 5 for k, i in enumerate(ids)}, {i: False for i in ids})
assert m["supported"] is None and m["p"] is None          # 5 discordant pairs: undetermined
print("ok")
