"""tests for predicate-directed recovery (PLAN_Z1_pdr.md): gold-freedom of the item builder, the relation path, the walk,
the three arms' items, the merge, the bars, McNemar and the mechanism rule"""
import ast
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pdr_items as I  # noqa: E402
import pdr_score as S  # noqa: E402

# 1. the item builder uses no gold: imports, names, and only "pred" of the runtime's score
src = (HERE / "pdr_items.py").read_text()
tree = ast.parse(src)
code = src.replace(ast.get_docstring(tree, clean=False), "")  # the names are checked in the code, the docstring may explain them
mods = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)} | \
       {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
assert mods <= {"collections", "json", "random", "sys", "pathlib", "miss_gate", "qread_own_alias", "qread_score", "probe_qa",
                "reask_items"}, mods
for bad in ("answer_id", "id_aliases", "golds", "evidences", "supporting_facts", "dev.json", "Runtime(", "em_alias", "key.json",
            "judge.json", "\"answer\"", "'answer'", "fresh", "G.program", "G.em", "final_answer", "S1"):
    assert bad not in code, bad
assert re.findall(r"sc\[[^\]]*\]\[[^\]]*\]", code) == ['sc[i]["pred"]'], "the runtime's score is read only for pred"

# 2. the relation path of a goal
KIN = ["paternal grandfather", "maternal grandfather", "father-in-law", "uncle", "father", "mother", "child"]
assert I.path_of(("compositional", ("director", "date of birth")), "x", KIN) == (("director", "date of birth"), None)
assert I.path_of(("compositional", ("director",)), "x", KIN)[0] is None
assert I.path_of(("inference", "one_hop", ("father",)), "Who is the father of X?", KIN) == (("father",), None)
assert I.path_of(("inference", "paternal grandfather"), "Who is the paternal grandfather of X?", KIN) == (("father", "father"), None)
assert I.path_of(("inference", "father-in-law"), "Who is the Father-in-law of X?", KIN) == (("spouse", "father"), None)
assert I.path_of(("inference", "uncle"), "Who is X's uncle?", KIN) == (None, "kin path not unique")
assert I.path_of(("comparison", (), ("date of birth",), "max"), "x", KIN) == (None, "not a chain goal")

# 3. the walk: the first missing hop, its subject bound by the previous hop; the first fact in read order is followed
eq = lambda a, b: a.lower() == b.lower()  # noqa: E731
facts = [["Film A", "director", "Ann Bee"], ["Film A", "director", "Cy Dee"], ["Cy Dee", "date of birth", "1950"]]
assert I.walk(("director", "date of birth"), "film a", facts, eq) == {"hop": 2, "relation": "date of birth", "subject": "Ann Bee"}
assert I.walk(("director", "date of birth"), "Film B", facts, eq) == {"hop": 1, "relation": "director", "subject": "Film B"}
assert I.walk(("director",), "Film A", facts, eq) is None
assert I.walk(("director", "date of birth"), "Film A", facts[1:], eq) is None

# 4. the arms' items: same paragraphs, D's prefix from the atom, N2 the RE2 question without prefix, X seeded and not r_k
atom = {"hop": 2, "relation": "date of birth", "subject": "Ann \"Bee\""}
paras = [["Ann Bee", "Ann Bee was born in 1940."]]
REL = ["date of birth", "director", "father", "place of birth"]
d, n2, x = I.arm_items("q1", "When was the director of Film A born?", paras, atom, REL)
assert d == {"id": "q1", "question": "When was the director of Film A born?", "paras": paras, "prefix": 'date_of_birth("Ann \'Bee\'", "'}
assert n2 == {"id": "q1", "question": "When was the director of Film A born? Read the question again: When was the director of Film A born?",
              "paras": paras} and "prefix" not in n2
assert x["x_relation"] != "date of birth" and x["x_relation"] in REL and x["paras"] == paras
assert x["prefix"] == I.prefix(x["x_relation"], atom["subject"])
assert I.arm_items("q1", "q", paras, atom, REL)[2]["x_relation"] == x["x_relation"], "X is seeded per question"
assert len({I.arm_items(f"q{k}", "q", paras, atom, REL)[2]["x_relation"] for k in range(40)}) > 1

# 5. the merge keeps N's facts and order, adds only new ones
assert S.merged([["a", "r", "b"]], [["a", "r", "b"], ["b", "s", "c"], ("b", "s", "c")]) == [["a", "r", "b"], ["b", "s", "c"]]

# 6. the bars
assert S.outcome(20, 10, 10) == "PASS"
assert S.outcome(20, 11, 10) == "INCONCLUSIVE"
assert S.outcome(20, 0, 11) == "INCONCLUSIVE"
assert S.outcome(20, 0, 15) == "FALSIFIED"
assert S.outcome(5, 0, -20) == "FALSIFIED"
assert S.outcome(6, 0, 0) == "INCONCLUSIVE"
assert S.outcome(30, 2, 24) == "INCONCLUSIVE"

# 7. McNemar: exact two-sided, undetermined below 10 discordant pairs
assert S.mcnemar(5, 4) is None
assert S.mcnemar(10, 0) == 2 / 2 ** 10
assert abs(S.mcnemar(7, 3) - 0.34375) < 1e-12
assert S.mcnemar(5, 5) == 1.0

# 8. the mechanism rule
assert S.mechanism(80, 15, 10, 2) == "not readable from that paragraph by this reader"
assert S.mechanism(80, 40, 30, 10) == "downstream: template chain or program"
assert S.mechanism(80, 40, 10, 10) == "downstream: OWN+A check"
assert S.mechanism(80, 40, 30, 20) == "between"
assert S.mechanism(80, 30, 30, 2) == "between"
assert S.mechanism(0, 0, 0, 0) == "no eligible question"
print("test_pdr: all passed")
