"""Tests for Z18 (PREREG_Z18.md §8): run with  python -m pytest -q test_z18.py -p no:cacheprovider  (needs clingo)."""
import ast
import json
import random
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import z18_data as D   # noqa: E402
import z18_fol as F    # noqa: E402
import z18_gate0 as G  # noqa: E402
import z18_infer as I  # noqa: E402
import z18_pwfc as P   # noqa: E402
import z18_score as SC  # noqa: E402
import z18_split as SP  # noqa: E402
import z18_tt as T     # noqa: E402

# the rules.json templates of ProverGen at 1d8abd22 (copied here so the mutation test needs no data directory)
NORMAL = ["[F] → [F]", "[F] ⊕ [F]", "[F] ∨ [F]", "[F] → ([F] ∧ [F])", "[F] → ([F] ∨ [F])", "[F] → ([F] ⊕ [F])",
          "([F] ∧ [F]) → [F]", "([F] ∨ [F]) → [F]", "([F] ⊕ [F]) → [F]"]
GOAL = NORMAL[:3] + ["[F] ∧ [F]", "[F] ∧ ([F] ∧ [F])", "[F] ∨ ([F] ∧ [F])"] + NORMAL[6:] + NORMAL[3:6] + \
    ["[F] ∨ ([F] ∨ [F])", "[F] ∧ ([F] ∨ [F])"]


def lab(prem, concl, extra=0):
    r = F.decide(prem, concl, extra)
    return r["label"] or r["failure"]


# ------------------------------------------------------------------------------------------------ encoding on hand-made worlds
HAND = [
    (["∀x (cat(x) → animal(x))", "cat(tom)"], "animal(tom)", "True"),
    (["∀x (cat(x) → animal(x))", "cat(tom)"], "¬animal(tom)", "False"),
    (["∀x (cat(x) → animal(x))"], "animal(tom)", "Uncertain"),
    (["p(a)", "¬p(a)"], "q(a)", "inconsistent"),
    (["p(a) ⊕ q(a)", "p(a)"], "q(a)", "False"),
    (["p(a) ∨ q(a)", "p(a)"], "q(a)", "Uncertain"),
    (["p(a) ↔ q(a)", "¬q(a)"], "p(a)", "False"),
    (["∃x p(x)", "∀x (p(x) → q(x))"], "∃x q(x)", "True"),
    (["∀x (p(x) → q(x))"], "∀x (p(x) → q(x))", "True"),
    (["∀x (p(x) → q(x))"], "∀x (q(x) → p(x))", "Uncertain"),
    (["∀x ∀y (loves(x, y) → loves(y, x))", "loves(ann, bob)"], "loves(bob, ann)", "True"),
    (["∀x (p(x) → q(x))", "¬q(ann)"], "p(ann)", "False"),          # contraposition: classical
    (["¬(p(a) ∧ q(a))", "p(a)"], "q(a)", "False"),
    (["∀x (p(x) ∨ q(x))", "¬p(b)"], "q(b)", "True"),
]


@pytest.mark.parametrize("prem,concl,want", HAND)
def test_encoding_hand_worlds(prem, concl, want):
    assert lab(prem, concl) == want


@pytest.mark.parametrize("prem,concl,want", HAND)
def test_tt_hand_worlds(prem, concl, want):
    assert T.label(prem, concl) == want


def test_d2_does_not_change_ground_labels():
    for prem, concl, want in HAND:
        assert lab(prem, concl, extra=2) == want


# ------------------------------------------------------------------------------------------------ syntax and precedence
def test_precedence_and_associativity():
    a, b, c = (("atom", n, (("c", "k"),)) for n in "abc")
    assert F.parse("a(k) ∧ b(k) ∨ c(k)") == ("or", ("and", a, b), c)
    assert F.parse("a(k) ∨ b(k) ⊕ c(k)") == ("xor", ("or", a, b), c)
    assert F.parse("a(k) ⊕ b(k) → c(k)") == ("imp", ("xor", a, b), c)
    assert F.parse("a(k) → b(k) → c(k)") == ("imp", a, ("imp", b, c))
    assert F.parse("a(k) → b(k) ↔ c(k)") == ("iff", ("imp", a, b), c)
    assert F.parse("¬a(k) ∧ b(k)") == ("and", ("not", a), b)


def test_maximal_quantifier_scope():
    t = F.parse("∀x p(x) → q(x)")
    assert t[0] == "all" and t[2][0] == "imp"
    t = F.parse("(∀x p(x)) → q(a)")
    assert t[0] == "imp" and t[1][0] == "all"


def test_unicode_only_and_unbound_variable():
    for bad in ("p(a) -> q(a)", "p(a) & q(a)", "p(a) ^ q(a)", "all x (p(x))", "p(x)", ""):
        assert lab([bad], "q(a)") == "unparsed"


def test_too_big():
    prem = ["∃x p(x)", "∃x q(x)", "∃x r(x)", "∃x s(x)", "∃x t(x)"]
    assert lab(prem, "p(a)") == "too_big"


def random_formula(rng, depth, bound):
    if depth == 0 or rng.random() < 0.25:
        args = rng.choice([("c", rng.choice("ab"))] + [("v", v) for v in bound]) if bound else ("c", rng.choice("ab"))
        return ("atom", rng.choice(["p", "q", "r"]), (args,))
    op = rng.choice(["not", "and", "or", "xor", "imp", "iff", "all", "ex"])
    if op == "not":
        return ("not", random_formula(rng, depth - 1, bound))
    if op in ("all", "ex"):
        v = "xyz"[len(bound) % 3]
        return (op, v, random_formula(rng, depth - 1, bound | {v}))
    return (op, random_formula(rng, depth - 1, bound), random_formula(rng, depth - 1, bound))


def test_printer_round_trip_and_tt_parser_agree():
    rng = random.Random(5)
    for _ in range(400):
        t = random_formula(rng, 4, frozenset())
        text = F.to_text(t)
        assert F.parse(text) == t, text
        T.to_tree(text)   # the independent parser reads every canonical line


def test_both_parsers_agree_on_random_problems():
    """Labels of z18_fol and z18_tt on random closed formulas over two constants (a small differential test inside the suite)."""
    rng = random.Random(11)
    for _ in range(150):
        prem = [F.to_text(random_formula(rng, 3, frozenset())) for _ in range(rng.randint(1, 3))]
        concl = F.to_text(random_formula(rng, 2, frozenset()))
        if F.quantifiers(F.parse(concl)) + sum(F.witnesses(F.parse(p)) for p in prem) > F.MAX_FRESH:
            continue
        assert lab(prem, concl) == T.label(prem, concl), (prem, concl)


# ------------------------------------------------------------------------------------------------ independence of z18_tt
def imports(path):
    tree = ast.parse(Path(path).read_text(encoding="utf-8"))
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            found.add((node.module or "").split(".")[0])
    return found


def test_tt_shares_no_code_with_fol():
    assert not imports(HERE / "z18_tt.py") & {"z18_fol", "clingo", "z18_gate0", "z18_pwfc", "z18_score", "z18_data"}
    assert "z18_tt" not in imports(HERE / "z18_fol.py")
    code = ("import sys; sys.path.insert(0, %r); import z18_tt; "
            "print(sorted(m for m in sys.modules if m.startswith(('z18', 'clingo'))))") % str(HERE)
    out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, check=True).stdout
    assert out.strip() == "['z18_tt']"


def test_differential_test_finds_an_injected_encoding_bug(monkeypatch):
    """Mutation check: exclusive or encoded wrongly (as 'and') must produce disagreements with z18_tt."""
    original = F.asp_program
    monkeypatch.setattr(F, "asp_program", lambda g, roots, croot: _xor_as_or(original(g, roots, croot)))
    rng = random.Random(3)
    differ = 0
    for _ in range(150):
        prem, concl = G.make_problem(rng, NORMAL, GOAL)
        a = F.decide(prem, concl)
        differ += (a["label"] or a["failure"]) != T.label(prem, concl)
    assert differ > 0


def _xor_as_or(program):
    out = []
    for line in program.splitlines():
        # the xor rules are the only two-literal rules with exactly one 'not' between two body literals
        if line.startswith("t(") and line.count(", ") == 1 and line.count("not ") == 1:
            line = line.replace("not ", "")
        out.append(line)
    return "\n".join(out)


def test_problem_generator_is_seeded_and_mixed():
    a = [G.make_problem(random.Random(18), NORMAL, GOAL) for _ in range(2)]
    assert a[0] == a[1]
    rng = random.Random(4)
    labels = {T.label(*G.make_problem(rng, NORMAL, GOAL)) for _ in range(120)}
    assert {"True", "False", "Uncertain"} <= labels


# ------------------------------------------------------------------------------------------------ normalizers, names, plural
def test_proofwriter_normalizer():
    rule = '((("someone" "is" "white" "+") ("someone" "is" "kind" "~")) -> ("someone" "is" "nice" "+"))'
    assert F.pw_formula(rule) == "∀x (white(x) ∧ ¬kind(x) → nice(x))"
    assert F.pw_formula('("bald eagle" "needs" "Bob" "-")') == "¬needs(bald_eagle, bob)"
    assert F.pw_formula('((("cow" "sees" "dog" "+")) -> ("cow" "is" "big" "+"))') == "sees(cow, dog) → big(cow)"
    assert F.pw_formula('((("something" "chases" "cat" "+")) -> ("cat" "needs" "something" "+"))') == \
        "∀x (chases(x, cat) → needs(cat, x))"


def test_folio_normalizer():
    assert F.folio_formula("∀x (Project(x) → (WrittenIn(x, python) ⊕ WrittenIn(x, c++)))") == \
        "∀x (project(x) → written_in(x, python) ⊕ written_in(x, c_plus_plus))"
    with pytest.raises(F.Failure) as e:
        F.folio_formula("¬(GraduateStudent(joe) ^ Student(joe))")
    assert e.value.cls == "unnormalized"


def test_plural_merge():
    prem = ["wumpuses(fae)", "∀x (wumpus(x) → cold(x))", "∀x (tumpus(x) → red(x))", "∀x (cold(x) → tumpuses(x))"]
    assert lab(prem, "red(fae)") == "True"
    nodes, merged = F.plural_merge([F.parse("glass(a)"), F.parse("glasses(a, b)")])
    assert merged == {}     # different arity: no merge


def test_split_and_statement():
    assert SP.sentences("Each jompus is fruity. Every jompus is a wumpus. Fae is a wumpus.") == \
        ["Each jompus is fruity.", "Every jompus is a wumpus.", "Fae is a wumpus."]
    assert SP.sentences(["a b.", " ", "c d. "]) == ["a b.", "c d."]
    assert SP.statement("Is the following statement true or false? Max is sour.") == "Max is sour."
    assert SP.statement("Based on the above information, is the following statement true, false, or uncertain? Tom is a cat.") \
        == "Tom is a cat."
    assert SP.statement("True or false: Alex is not shy.") == "Alex is not shy."


def test_forward_chainer_has_no_contraposition():
    prem = ["¬rough(bob)", "∀x (big(x) → rough(x))", "kind(bob)", "∀x (kind(x) → smart(x))"]
    assert P.label(prem, "big(bob)")["label"] == "Uncertain"
    assert lab(prem, "big(bob)") == "False"
    assert P.label(prem, "smart(bob)")["label"] == "True"
    assert P.label(prem, "¬smart(bob)")["label"] == "False"
    assert P.label(["p(a) ∨ q(a)"], "p(a)")["failure"] == "unsupported"


# ------------------------------------------------------------------------------------------------ fields read from test files
class Recorder(dict):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.read = set()

    def __getitem__(self, key):
        self.read.add(key)
        return super().__getitem__(key)

    def get(self, key, default=None):
        self.read.add(key)
        return super().get(key, default)


SECRET = "SENTINEL-FORBIDDEN"
FORBIDDEN = {"nl2fol": SECRET, "conclusion_fol": SECRET, "reasoning": SECRET, "explanation": SECRET,
             "premises-FOL": [SECRET], "conclusion-FOL": SECRET}


@pytest.mark.parametrize("bench", ["pronto", "proverh", "pw", "easy", "medium"])
def test_test_reader_fields_logic_llm_and_proverqa(bench):
    r = Recorder({"id": "x1", "context": "Tom is a cat. Cats are animals.", "question": "Is the following statement true or false? "
                  "Tom is an animal.", "options": ["A) True", "B) False", "C) Uncertain"], "answer": "A", **FORBIDDEN})
    item, gold = D.read_test(bench, r, 0)
    assert r.read <= {"id", "context", "question", "options", "answer"}
    assert SECRET not in json.dumps(item) and gold == "True" and "answer" not in json.dumps(item)


def test_test_reader_fields_folio():
    r = Recorder({"premises": ["Tom is a cat.", "Cats are animals."], "conclusion": "Tom is an animal.", "label": "Uncertain",
                  **FORBIDDEN})
    item, gold = D.read_test("folio", r, 7)
    assert r.read <= {"premises", "conclusion", "label"}
    assert SECRET not in json.dumps(item) and gold == "Uncertain" and item["id"] == "folio_val_7"


def test_forbidden_field_names_not_in_reading_code():
    src = ast.get_source_segment(Path(D.__file__).read_text(encoding="utf-8"),
                                 next(n for n in ast.parse(Path(D.__file__).read_text(encoding="utf-8")).body
                                      if isinstance(n, ast.FunctionDef) and n.name == "read_test"))
    for name in FORBIDDEN:
        assert name not in src


# ------------------------------------------------------------------------------------------------ no token cap
def test_generation_limit_is_the_context_and_no_max_new_tokens():
    gc = SimpleNamespace(max_new_tokens=20, max_length=20, do_sample=True, temperature=0.6, top_p=0.95, top_k=20)
    model = SimpleNamespace(config=SimpleNamespace(max_position_embeddings=40960), generation_config=gc)
    context, out = I.generation_settings(model)
    assert context == 40960 and out.max_length == 40960 and out.max_new_tokens is None and out.do_sample is False


def test_infer_passes_no_token_cap():
    tree = ast.parse((HERE / "z18_infer.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            assert not any(k.arg in ("max_new_tokens", "max_tokens", "n_predict") for k in node.keywords)
    assert I.PROMPT_READER == D.R_PROMPT


# ------------------------------------------------------------------------------------------------ scoring
def test_wilson_bars_match_prereg():
    assert SC.needed(0.6440, 500) == 343
    assert SC.needed(0.4300, 500) == 237
    assert SC.needed(0.4039, 204) == 97
    assert abs(SC.wilson_lower(0, 10)) < 1e-12


def test_mcnemar():
    assert SC.mcnemar_one_sided(5, 0) == 1 / 32
    assert SC.mcnemar_one_sided(0, 0) == 1.0
    assert SC.mcnemar_one_sided(0, 3) == 1.0


def test_failures_count_wrong():
    items = [{"id": "a", "sentences": ["S1."], "statement": "S2."}, {"id": "b", "sentences": ["S3."], "statement": "S4."},
             {"id": "c", "sentences": ["S5."], "statement": "S6."}, {"id": "d", "sentences": ["S7."], "statement": "S8."}]
    gold = {"a": "True", "b": "True", "c": "True", "d": "True"}
    fol = {"S1.": {"raw": "p(a)", "end": "eos"}, "S2.": {"raw": "p(a)", "end": "eos"},
           "S3.": {"raw": "p(a", "end": "eos"}, "S4.": {"raw": "p(a)", "end": "eos"},
           "S5.": {"raw": "p(a)", "end": "runaway"}, "S6.": {"raw": "p(a)", "end": "eos"},
           "S7.": {"raw": "p(a) ∧ ¬p(a)", "end": "eos"}, "S8.": {"raw": "p(a)", "end": "eos"}}
    res = {r["id"]: r for r in SC.score_reader(items, gold, fol)}
    assert res["a"]["correct"] and res["a"]["failure"] is None
    assert (res["b"]["failure"], res["c"]["failure"], res["d"]["failure"]) == ("unparsed", "runaway", "inconsistent")
    assert not any(res[k]["correct"] for k in "bcd")
    s = SC.summarize(list(res.values()), gold)
    assert s["correct"] == 1 and s["yield"] == 0.25 and s["accuracy_on_answered"] == 1.0
    assert SC.score_reader(items, gold, {}) is None     # a missing line -> UNDETERMINED


def test_label_arm_parsing():
    items = [{"id": i, "letters": {"A": "True", "B": "False"}} for i in "xyz"]
    gold = {"x": "True", "y": "False", "z": "True"}
    rows = [{"key": "x", "raw": "A", "end": "eos"}, {"key": "y", "raw": "C", "end": "eos"}, {"key": "z", "raw": "", "end": "runaway"}]
    res = {r["id"]: r for r in SC.score_label(items, gold, rows)}
    assert res["x"]["correct"] and res["y"]["failure"] == "unparsed" and res["z"]["failure"] == "runaway"


def test_median_seed():
    r = {1: {"accuracy": 0.7}, 2: {"accuracy": 0.6}, 3: {"accuracy": 0.8}}
    assert SC.median_seed(r) == 1
    assert SC.median_seed({1: {"accuracy": 0.5}, 2: {"accuracy": 0.5}, 3: {"accuracy": 0.5}}) == 2
    assert SC.median_seed({1: r[1], 2: None, 3: r[3]}) is None


def test_score_end_to_end(tmp_path):
    """Tiny fake world: every bench has one item; R1.7 right everywhere, E1.7 wrong; the outcome is computed, not asserted to pass."""
    items, outs = tmp_path / "items", tmp_path / "outs"
    items.mkdir()
    outs.mkdir()
    for b in SC.BENCHES:
        (items / f"items_{b}.jsonl").write_text(json.dumps({"id": f"{b}1", "sentences": ["Tom is a cat.", "Cats are animals."],
                                                            "statement": "Tom is an animal.", "e_user": "q",
                                                            "letters": {"A": "True", "B": "False"}}) + "\n")
        (items / f"gold_{b}.jsonl").write_text(json.dumps({"id": f"{b}1", "gold": "True"}) + "\n")
    fol = [{"key": "Tom is a cat.", "raw": "cat(tom)", "end": "eos"}, {"key": "Cats are animals.", "raw": "∀x (cat(x) → animal(x))",
                                                                       "end": "eos"},
           {"key": "Tom is an animal.", "raw": "animal(tom)", "end": "eos"}]
    for arm in ("R1.7", "R0.6"):
        for s in SC.SEEDS:
            (outs / f"fol_{arm}_s{s}.jsonl").write_text("".join(json.dumps(x) + "\n" for x in fol))
    for s in SC.SEEDS:
        for b in SC.BENCHES:
            (outs / f"label_E1.7_s{s}_{b}.jsonl").write_text(json.dumps({"key": f"{b}1", "raw": "B", "end": "eos"}) + "\n")
    gate = tmp_path / "gate.json"
    gate.write_text(json.dumps({"G0-PW": {"pass": True}, "G0-PQ": {"pass": False}, "G0-FO": {"pass": True}}))
    SC.main([str(items), str(outs), str(gate), str(tmp_path / "out.json")])
    rep = json.loads((tmp_path / "out.json").read_text())
    assert rep["arms"]["R1.7"]["pronto"]["1"]["correct"] == 1   # JSON keys are strings
    assert rep["decision"]["beaten"]["proverh"] == "not scored (gate failed)"
    assert rep["decision"]["outcome"].startswith("UNDETERMINED")
    assert rep["decision"]["clingo_qualifier"]["pronto"]["b"] == 1
    gate.write_text(json.dumps({"G0-PW": {"pass": False}}))
    SC.main([str(items), str(outs), str(gate), str(tmp_path / "out2.json")])
    assert json.loads((tmp_path / "out2.json").read_text())["decision"]["outcome"].startswith("NO TEST")


# ------------------------------------------------------------------------------------------------ data steps on a fake source tree
def test_data_train_and_items_on_fake_sources(tmp_path, monkeypatch):
    from hashlib import sha256
    src = tmp_path / "src"
    files = {}
    pw = {"id": "T1", "theory": "Bob is big. If someone is big then they are red.",
          "triples": {"triple1": {"text": "Bob is big.", "representation": '("Bob" "is" "big" "+")'}},
          "rules": {"rule1": {"text": "If someone is big then they are red.",
                              "representation": '((("someone" "is" "big" "+")) -> ("someone" "is" "red" "+"))'}},
          "questions": {"Q1": {"question": "Bob is red.", "answer": True, "representation": '("Bob" "is" "red" "+")'},
                        "Q2": {"question": "Bob is not big.", "answer": False, "representation": '("Bob" "is" "big" "-")'}}}
    pw_test = dict(pw, id="T2", theory="Anne is kind.")
    files["proofwriter-dataset-V2020.12.3/OWA/depth-5/meta-train.jsonl"] = json.dumps(pw) + "\n" + json.dumps(pw_test) + "\n"
    files["FOLIO/data/v0.0/folio-train.jsonl"] = "".join(json.dumps(x) + "\n" for x in [
        {"story_id": 1, "example_id": 1, "premises": ["All cats are animals.", "Tom is a cat."],
         "premises-FOL": ["∀x (Cat(x) → Animal(x))", "Cat(tom)"], "conclusion": "Tom is an animal.", "label": "True", "source": "s"},
        {"story_id": 2, "example_id": 2, "premises": ["Shared premise."], "premises-FOL": ["P(a)"], "conclusion": "Q.",
         "label": "Unknown", "source": "s"},
        {"story_id": 3, "example_id": 3, "premises": ["Odd one."], "premises-FOL": ["P(a) ^ Q(a)"], "conclusion": "Q.",
         "label": "False", "source": "s"}])
    files["FOLIO/data/v0.0/folio-validation.jsonl"] = json.dumps(
        {"premises": ["Shared premise."], "premises-FOL": [SECRET], "conclusion": "X is y.", "conclusion-FOL": SECRET,
         "label": "Uncertain"}) + "\n"
    rec = {"id": "r1", "context": "Anne is kind.", "question": "Is the following statement true or false? Anne is kind.",
           "options": ["A) True", "B) False"], "answer": "A", "explanation": SECRET}
    files["Logic-LLM/data/ProntoQA/dev.json"] = json.dumps([rec])
    files["Logic-LLM/data/ProofWriter/test.json"] = json.dumps([dict(rec, options=["A) True", "B) False", "C) Unknown"])])
    for b in ("hard", "easy", "medium"):
        files[f"ProverQA/dev/{b}.json"] = json.dumps([dict(rec, options=["A) True", "B) False", "C) Uncertain"], answer="C",
                                                          nl2fol=SECRET, conclusion_fol=SECRET, reasoning=SECRET)])
    pins = {}
    for rel, text in files.items():
        (src / rel).parent.mkdir(parents=True, exist_ok=True)
        (src / rel).write_text(text, encoding="utf-8")
        pins[rel] = sha256(text.encode("utf-8")).hexdigest()
    monkeypatch.setattr(D, "PINS", pins)
    out = tmp_path / "out"
    out.mkdir()
    rep = D.build_train(src, out)
    assert rep["proofwriter_theories_equal_to_a_T-PW_context"] == 1
    assert rep["dropped"]["folio_example_shares_a_T-FOLIO_premise"] == 1
    assert rep["dropped"]["folio_premise_unnormalized"] == 1
    r_rows = [json.loads(x) for x in (out / "r_train.jsonl").read_text().splitlines()]
    targets = {r["messages"][0]["content"].split("Sentence: ")[1]: r["messages"][1]["content"] for r in r_rows}
    assert targets["If someone is big then they are red."] == "∀x (big(x) → red(x))"
    assert targets["Bob is not big."] == "¬big(bob)"
    assert targets["All cats are animals."] == "∀x (cat(x) → animal(x))"
    assert "Shared premise." not in targets
    e_rows = [json.loads(x) for x in (out / "e_train.jsonl").read_text().splitlines()]
    assert len(e_rows) == 2 + 2 and {r["messages"][1]["content"] for r in e_rows} <= {"A", "B", "C"}
    D.build_items(src, out)
    for b in ("pronto", "proverh", "folio", "pw", "easy", "medium"):
        text = (out / f"items_{b}.jsonl").read_text()
        assert SECRET not in text and '"gold"' not in text
    assert json.loads((out / "gold_proverh.jsonl").read_text())["gold"] == "Uncertain"
    assert json.loads((out / "gold_pw.jsonl").read_text())["gold"] == "True"
    monkeypatch.setattr(D, "PINS", {**pins, "Logic-LLM/data/ProntoQA/dev.json": "0" * 64})
    with pytest.raises(SystemExit):
        D.build_items(src, out)
