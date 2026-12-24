"""Tests for Z18b (PREREG_Z18B.md): the rewrite rule, its equality with the generator's own forms and meanings, the item
builder, the gate's gold-label check, and the decision rule. Run with a Python that has clingo, numpy and scipy (the generator
imports scipy); the generator copy is git archive 066f73fc of asaparov/prontoqa at Z18B_V1 (default below).

Nothing here reads a test item: the generator is only asked to render and parse logical forms built in the test, and the data
test uses the development output of seed 7 (DEV_SEED), which the item builder excludes from the test items.
"""
import json
import os
import re
from pathlib import Path

import pytest

import z18_fol as F
import z18_score as S
import z18b_fresh as FR
import z18b_rewrite as RW
import z18b_score as SC

V1 = Path(os.environ.get("Z18B_V1", str(Path.home() / "Dev/data/z18b/src/prontoqa-v1")))
DEV = Path(os.environ.get("Z18B_DEV", str(Path.home() / "Dev/data/z18b/dev/dev_seed7.json")))
ADJECTIVES = ["blue", "red", "brown", "orange", "small", "large", "metallic", "wooden", "luminous", "liquid", "transparent",
              "opaque", "nervous", "happy", "feisty", "shy", "bright", "dull", "sweet", "sour", "spicy", "bitter", "floral",
              "fruity", "earthy", "hot", "cold", "temperate", "kind", "mean", "angry", "amenable", "aggressive"]


@pytest.fixture(scope="module")
def gen():
    if not V1.exists():
        pytest.fail(f"generator copy missing at {V1}; the freeze requires 0 skipped tests")
    return FR.load_generator(V1)


# ------------------------------------------------------------------------------------------------------------- rewrite rule
@pytest.mark.parametrize("src,want,cls", [
    ("Wumpuses are tumpuses.", "Every wumpus is a tumpus.", "rewritten"),
    ("Tumpuses are impuses.", "Every tumpus is an impus.", "rewritten"),
    ("Wumpuses are not fruity.", "Every wumpus is not fruity.", "rewritten"),
    ("Impuses are opaque.", "Every impus is opaque.", "rewritten"),
    ("Jompuses are not impuses.", "Every jompus is not an impus.", "rewritten"),
    ("Every wumpus is a tumpus.", "Every wumpus is a tumpus.", "unchanged"),
    ("Each yumpus is not cold.", "Each yumpus is not cold.", "unchanged"),
    ("Max is a yumpus.", "Max is a yumpus.", "unchanged"),
    ("Alex is not feisty.", "Alex is not feisty.", "unchanged"),
    ("Cats are mammals.", "Cats are mammals.", "unrewritable"),
    ("Wumpuses are tumpus.", "Wumpuses are tumpus.", "unrewritable"),
    ("Wumpuses are big and red.", "Wumpuses are big and red.", "unrewritable"),
    ("All wumpuses are red.", "All wumpuses are red.", "unrewritable"),
])
def test_rewrite_sentence(src, want, cls):
    assert RW.rewrite_sentence(src) == (want, cls)


def test_article_rule_is_the_generators():
    assert RW.article("impus") == "an" and RW.article("tumpus") == "a"
    assert RW.article("eupus") == "a" and RW.article("opaque") == "an"


def test_rewrite_sentences_counts():
    new, c = RW.rewrite_sentences(["Wumpuses are red.", "Every wumpus is a tumpus.", "Cats are mammals."])
    assert new == ["Every wumpus is red.", "Every wumpus is a tumpus.", "Cats are mammals."]
    assert c == {"rewritten": 1, "unchanged": 1, "unrewritable": 1}


# ------------------------------------------------------------------------------------------------------------- against the generator
def test_noun_table_is_the_generators(gen):
    gen_run, _, _ = gen
    src = (V1 / "run_experiment.py").read_text(encoding="utf-8")
    m = re.search(r'available_concept_names = (\["wumpus".*?\])', src)
    assert m is not None
    assert json.loads(m.group(1)) == list(RW.NOUNS)
    for noun, plural in RW.NOUNS.items():
        assert gen_run.morphology.to_plural(noun) == plural


def test_adjective_list_is_the_generators():
    src = (V1 / "run_experiment.py").read_text(encoding="utf-8")
    block = src[src.index("available_property_families = ["):]
    block = block[:block.index("]]") + 2]
    assert sorted(re.findall(r'"([a-z]+)"', block)) == sorted(ADJECTIVES)


@pytest.mark.parametrize("src,want,cls", [
    ("Wumpuses are tumpuses.", "All wumpuses are tumpuses.", "rewritten"),
    ("Wumpuses are not fruity.", "All wumpuses are not fruity.", "rewritten"),
    ("Impuses are opaque.", "All impuses are opaque.", "rewritten"),
    ("Every wumpus is a tumpus.", "Every wumpus is a tumpus.", "unchanged"),
    ("Max is a yumpus.", "Max is a yumpus.", "unchanged"),
    ("Cats are mammals.", "Cats are mammals.", "unrewritable"),
    ("All wumpuses are red.", "All wumpuses are red.", "unrewritable"),
])
def test_rewrite_sentence_all(src, want, cls):
    assert RW.rewrite_sentence_all(src) == (want, cls)


def _render(gen, lf, form):
    """The generator's own sentence for a logical form, with its random choices fixed. form: 'plural' (its bare plural, the
    only plural it writes, since randrange(1) is always 0), 'every' (singular with 'every'), 'all' (its 'all' + plural branch,
    reached by fixing randrange to 1)."""
    gen_run, gen_syntax, _ = gen
    saved_choice, saved_randrange = gen_syntax.choice, gen_syntax.randrange

    def fixed(options):
        if options == [True, False]:
            return form != "every"
        if options == ["each", "every"]:
            return "every"
        return saved_choice(options)

    gen_syntax.choice = fixed
    if form == "all":
        gen_syntax.randrange = lambda n: 1
    try:
        return gen_syntax.inflect(gen_syntax.yield_tokens(gen_syntax.formula_to_clause(lf, gen_run.morphology)), end_punctuation=".")
    finally:
        gen_syntax.choice, gen_syntax.randrange = saved_choice, saved_randrange


def _rules(gen):
    _, _, gen_fol = gen
    x = gen_fol.FOLVariable(1)
    for a in RW.NOUNS:
        for b in list(RW.NOUNS) + ADJECTIVES:
            if b == a:
                continue
            for neg in (False, True):
                cons = gen_fol.FOLFuncApplication(b, [x])
                if neg:
                    cons = gen_fol.FOLNot(cons)
                yield gen_fol.FOLForAll(1, gen_fol.FOLIfThen(gen_fol.FOLFuncApplication(a, [x]), cons))


@pytest.mark.parametrize("form,rule", [("every", RW.rewrite_sentence), ("all", RW.rewrite_sentence_all)])
def test_rewrite_equals_generator_form_and_meaning(gen, form, rule):
    """Every universal rule over the fictional nouns and the adjectives, both polarities: the generator's plural sentence,
    rewritten, is exactly the generator's own 'every' (W) or 'all' (A) sentence, and the generator's parser reads the same
    logical form back."""
    gen_run, gen_syntax, _ = gen
    n = 0
    for lf in _rules(gen):
        plural, target = _render(gen, lf, "plural"), _render(gen, lf, form)
        text, cls = rule(plural)
        assert cls == "rewritten", plural
        assert text == target, (plural, text, target)
        assert gen_syntax.parse_sentence(text[:-1], gen_run.morphology, False) == lf
        n += 1
    assert n == 10 * (9 + len(ADJECTIVES)) * 2


def test_singular_sentences_stay(gen):
    for lf in _rules(gen):
        singular = _render(gen, lf, "every")
        assert RW.rewrite_sentence(singular) == (singular, "unchanged")
        assert RW.rewrite_sentence_all(singular) == (singular, "unchanged")


def test_lf_text_and_clingo_on_a_toy_chain(gen):
    gen_run, gen_syntax, gen_fol = gen
    sents = ["Wumpuses are tumpuses.", "Every tumpus is not red.", "Max is a wumpus."]
    lines = [FR.lf_text(gen_syntax.parse_sentence(s[:-1], gen_run.morphology, False), gen_fol) for s in sents]
    assert lines[0] == "∀x1 (wumpus(x1) → tumpus(x1))"
    assert lines[1] == "∀x1 (tumpus(x1) → ¬red(x1))"
    assert lines[2] == "wumpus(max)"
    concl = FR.lf_text(gen_syntax.parse_sentence("Max is red", gen_run.morphology, False), gen_fol)
    assert F.decide(lines, concl)["label"] == "False"
    concl = FR.lf_text(gen_syntax.parse_sentence("Max is not red", gen_run.morphology, False), gen_fol)
    assert F.decide(lines, concl)["label"] == "True"


# ------------------------------------------------------------------------------------------------------------- items + gate
def _fake_generated(contexts, query="True or false: Max is red.", answer="True"):
    return {f"example{i}": {"test_example": {"question": c, "query": query, "chain_of_thought": [], "answer": answer}}
            for i, c in enumerate(contexts, 1)}


def test_build_items_excludes_spent_dev_and_duplicates():
    a = "Wumpuses are red. Max is a wumpus."
    b = "Every wumpus is red. Max is a wumpus."
    c = "Tumpuses are red. Max is a tumpus."
    d = "Impuses are red. Max is an impus."
    gen = _fake_generated([a, b, a, c, d])
    its, gold, rmap, rep = FR.build_items(gen, spent_contexts=["Every  wumpus is red. Max is a wumpus."],
                                          dev_contexts=[c], n_items=5)
    u, w, al = its["U"], its["W"], its["A"]
    assert rep["drops"] == {"spent_or_dev_context": 2, "duplicate_context": 1}
    assert [x["id"] for x in u] == ["pfresh_U_0001", "pfresh_U_0002"]
    assert [x["id"] for x in w] == ["pfresh_W_0001", "pfresh_W_0002"]
    assert [x["id"] for x in al] == ["pfresh_A_0001", "pfresh_A_0002"]
    assert u[0]["sentences"] == ["Wumpuses are red.", "Max is a wumpus."]
    assert w[0]["sentences"] == ["Every wumpus is red.", "Max is a wumpus."]
    assert al[0]["sentences"] == ["All wumpuses are red.", "Max is a wumpus."]
    assert w[1]["sentences"] == ["Every impus is red.", "Max is an impus."]
    assert u[0]["statement"] == w[0]["statement"] == al[0]["statement"] == "Max is red."
    assert [g["gold"] for g in gold["U"]] == [g["gold"] for g in gold["W"]] == [g["gold"] for g in gold["A"]] == ["True"] * 2
    assert u[0]["letters"] == {"A": "True", "B": "False"}
    assert "Is the following statement true or false? Max is red." in u[0]["e_user"]
    assert rep["enough"] is False and rep["kept"] == 2
    assert rmap["Wumpuses are red."] == {"cls": "rewritten", "W": "Every wumpus is red.", "A": "All wumpuses are red."}


def test_build_items_false_answer_and_bad_query():
    gen = _fake_generated(["Wumpuses are red. Max is a wumpus."], query="Prove: Max is red.")
    assert FR.build_items(gen, [], [], n_items=1)[3]["drops"] == {"query_form": 1}
    gen = _fake_generated(["Wumpuses are red. Max is a wumpus."], query="True or false: Max is not red.", answer="False")
    its, gold, _, _ = FR.build_items(gen, [], [], n_items=1)
    assert gold["U"][0]["gold"] == "False" and its["U"][0]["statement"] == "Max is not red."


def test_spent_file_is_read_for_contexts_only(monkeypatch, tmp_path):
    """items() touches only the 'context' field of the spent file (a key-recording record)."""
    seen = set()

    class Rec(dict):
        def __getitem__(self, k):
            seen.add(k)
            return super().__getitem__(k)

    monkeypatch.setattr(FR, "check_pin", lambda path, pin: None)
    monkeypatch.setattr(FR.D, "load_records", lambda path: [Rec(id="x", context="Max is red.", question="SENTINEL",
                                                                  answer="SENTINEL", explanation="SENTINEL")])
    gen = tmp_path / "g.json"
    gen.write_text(json.dumps(_fake_generated(["Wumpuses are red. Max is a wumpus."])), encoding="utf-8")
    dev = tmp_path / "d.json"
    dev.write_text(json.dumps(_fake_generated(["Tumpuses are red. Max is a tumpus."])), encoding="utf-8")
    FR.items(gen, tmp_path, dev, tmp_path / "out")
    assert seen == {"context"}


def test_dev_items_pass_the_gate(gen, tmp_path):
    """The development output (seed 7, 30 items): every sentence classified, nothing unrewritable, the meaning of every
    rewritten sentence equal by the generator's parser, and clingo on gold FOL gives the gold label for U, W and A."""
    generated = json.loads(DEV.read_text(encoding="utf-8"))
    its, gold, rmap, rep = FR.build_items(generated, [], [], n_items=30)
    assert rep["kept"] == 30 and rep["sentences"]["unrewritable"] == 0 and rep["sentences"]["rewritten"] > 0
    FR.write_items(tmp_path / "items", its, gold, rmap)
    report = FR.gate(V1, tmp_path / "items", tmp_path / "gate", n_items=30)
    for cond in ("W", "A"):
        r = report["conditions"][cond]
        assert r["checks"] == {k: True for k in r["checks"]}, (cond, r)
        assert r["counts"].get("meaning_changed", 0) == 0 and r["counts"]["meaning_equal"] > 0
    assert report["pass"] is True and report["arm_A_pass"] is True
    assert report["labels"] == {c: {"equal_gold": 30} for c in ("U", "W", "A")}


def test_gate_catches_a_meaning_change(gen, tmp_path):
    """A wrong rewrite (negation dropped) must fail G1a, G1b and G1c for that condition, and only for it."""
    its, gold, rmap, _ = FR.build_items(_fake_generated(
        ["Wumpuses are not red. Max is a wumpus."], query="True or false: Max is red.", answer="False"), [], [], n_items=1)
    its["W"][0]["sentences"][0] = "Every wumpus is red."
    FR.write_items(tmp_path / "items", its, gold, rmap)
    rep = FR.gate(V1, tmp_path / "items", tmp_path / "gate", n_items=1)
    w = rep["conditions"]["W"]
    assert w["counts"]["meaning_changed"] == 1
    assert w["checks"]["G1a_meaning_equal_on_every_sentence_pair"] is False
    assert w["checks"]["G1b_form"] is False
    assert w["checks"]["G1c_gold_label_by_clingo_W"] is False
    assert rep["pass"] is False and rep["arm_A_pass"] is True


def test_gate_drops_only_arm_a(gen, tmp_path):
    its, gold, rmap, _ = FR.build_items(_fake_generated(
        ["Wumpuses are not red. Max is a wumpus."], query="True or false: Max is red.", answer="False"), [], [], n_items=1)
    its["A"][0]["sentences"][0] = "All wumpuses are red."
    FR.write_items(tmp_path / "items", its, gold, rmap)
    rep = FR.gate(V1, tmp_path / "items", tmp_path / "gate", n_items=1)
    assert rep["pass"] is True and rep["arm_A_pass"] is False


def test_generate_refuses_a_changed_generator(tmp_path):
    for name in FR.GEN_PINS:
        (tmp_path / name).write_text("x", encoding="utf-8")
    with pytest.raises(SystemExit):
        FR.generate(tmp_path, tmp_path / "out")


def test_generate_reproduces_the_dev_run(tmp_path):
    """Amendment 1: generate() itself, end to end, with the development seed. Its first 30 test examples must equal the disclosed
    development run (30 trials, seed 7). This is the test whose absence let the "-I" failure through."""
    rep = FR.generate(V1, tmp_path, seed=FR.DEV_SEED)
    assert rep["exit"] == 0 and "error" not in rep and rep["stderr_lines"] == 0
    assert rep["command"][:4] == ["-E", "-s", "-W", "ignore"]
    got = FR.ordered_examples(json.loads((tmp_path / "generated.json").read_text(encoding="utf-8")))
    dev = FR.ordered_examples(json.loads(DEV.read_text(encoding="utf-8")))
    assert len(got) == FR.N_GENERATE and got[:30] == dev


def test_main_fails_on_a_failed_generation(monkeypatch):
    monkeypatch.setattr(FR, "generate", lambda v1, out: {"error": "generator failed", "exit": 1})
    assert FR.main(["generate", "x", "y"]) == 1


def test_environment_records_venv_and_freeze():
    env = FR.environment()
    assert env["executable"] and env["venv"] and isinstance(env["pip_freeze"], list)


def test_frozen_generation_settings():
    assert FR.SEED not in (FR.DEV_SEED, 62471893)
    assert "--seed" not in FR.FLAGS
    assert FR.FLAGS[FR.FLAGS.index("--min-hops") + 1] == FR.FLAGS[FR.FLAGS.index("--max-hops") + 1] == "5"
    assert FR.FLAGS[FR.FLAGS.index("--ontology") + 1] == "fictional"
    assert FR.N_ITEMS == 500 and FR.N_GENERATE > FR.N_ITEMS


@pytest.mark.parametrize("s,form", [
    ("Every cat is big.", "Every"), ("Each cat is big.", "Each"), ("All big things are kind.", "All"),
    ("No cat is big.", "No"), ("Cats are big.", "plural_subject"), ("The cat is big.", "other"),
    ("If someone is big then they are kind.", "other"), ("Bob is big.", "other"),
])
def test_sentence_form(s, form):
    assert FR.sentence_form(s) == form


def test_trainforms_on_a_fake_file(monkeypatch, tmp_path):
    monkeypatch.setattr(FR, "check_pin", lambda path, pin: None)
    rows = [{"messages": [{"role": "user", "content": "Write this sentence as one first-order logic formula.\nSentence: " + s},
                          {"role": "assistant", "content": "x"}]} for s in ("All cats are big.", "Cats are big.", "Bob is big.")]
    p = tmp_path / "r.jsonl"
    FR.write_jsonl(p, rows)
    assert FR.trainforms(p) == {"sentences": 3, "forms": {"All": 1, "other": 1, "plural_subject": 1}, "All_with_are": 1}


# ------------------------------------------------------------------------------------------------------------- decision
def _res(bits):
    return [{"id": str(i), "correct": bool(b)} for i, b in enumerate(bits)]


def test_paired_counts():
    p = SC.paired(_res([1, 0, 0, 1]), _res([1, 1, 1, 0]))
    assert (p["x_only"], p["u_only"], p["u_correct"], p["x_correct"]) == (2, 1, 2, 3)
    assert p["delta"] == pytest.approx(0.25)
    assert p["mcnemar_p"] == pytest.approx(S.mcnemar_one_sided(2, 1))


def _seed(delta, p):
    return {"delta": delta, "mcnemar_p": p}


@pytest.mark.parametrize("seeds,outcome,median", [
    ({1: _seed(0.30, 1e-9), 2: _seed(0.25, 1e-9), 3: _seed(0.40, 1e-9)}, "SUPPORTED", 1),
    ({1: _seed(0.30, 1e-9), 2: _seed(-0.01, 0.6), 3: _seed(0.40, 1e-9)}, "PARTIAL", 1),
    ({1: _seed(0.10, 1e-4), 2: _seed(0.12, 1e-4), 3: _seed(0.08, 1e-3)}, "PARTIAL", 1),
    ({1: _seed(0.04, 0.01), 2: _seed(0.30, 1e-9), 3: _seed(0.02, 0.2)}, "NOT SUPPORTED", 1),
    ({1: _seed(0.10, 0.06), 2: _seed(0.10, 0.06), 3: _seed(0.10, 0.06)}, "NOT SUPPORTED", 2),
    ({1: _seed(0.20, 0.009), 2: _seed(0.20, 0.009), 3: _seed(0.21, 0.009)}, "SUPPORTED", 2),
])
def test_verdict(seeds, outcome, median):
    m = SC.median_delta_seed(seeds)
    assert m == median and SC.verdict(seeds, m)["outcome"] == outcome


def test_verdict_missing_seed():
    seeds = {1: _seed(0.3, 0.0), 2: None, 3: _seed(0.3, 0.0)}
    assert SC.median_delta_seed(seeds) is None
    assert SC.verdict(seeds, None)["outcome"].startswith("UNDETERMINED")


def test_arm_a_uses_the_seed_of_w():
    w = {1: _seed(0.30, 1e-9), 2: _seed(0.25, 1e-9), 3: _seed(0.40, 1e-9)}     # median by W: seed 1
    a = {1: _seed(0.02, 0.3), 2: _seed(0.50, 1e-9), 3: _seed(0.45, 1e-9)}      # A's own median would be seed 3
    m = SC.median_delta_seed(w)
    assert m == 1 and SC.verdict(a, m)["outcome"] == "NOT SUPPORTED"


def test_name_agreement_strict_and_tolerant():
    goldfol = {"Every wumpus is a tumpus.": "∀x1 (wumpus(x1) → tumpus(x1))", "Every impus is red.": "∀x1 (impus(x1) → red(x1))",
               "All wumpuses are tumpuses.": "∀x1 (wumpus(x1) → tumpus(x1))"}
    fol = {"Every wumpus is a tumpus.": {"raw": "∀x (wumpus(x) → tumpus(x))"},
           "Every impus is red.": {"raw": "∀x (impu(x) → red(x))"},
           "All wumpuses are tumpuses.": {"raw": "∀x (wumpuses(x) → tumpuses(x))"}}
    r = SC.name_agreement(sorted(goldfol), fol, goldfol)
    assert (r["lines"], r["agree"], r["agree_plural_tolerant"]) == (3, 1, 2)
    fol["Every impus is red."] = {"raw": "∀x (impus(x) → "}
    r = SC.name_agreement(sorted(goldfol), fol, goldfol)
    assert (r["agree"], r["agree_plural_tolerant"]) == (1, 2)


def test_readings():
    assert SC.interpret("SUPPORTED", 0.95).startswith("(ii) supported")
    assert SC.interpret("SUPPORTED", 0.50).startswith("gain without")
    assert SC.interpret("PARTIAL", 0.95) == "(ii) contributes; the rest stays open"
    assert SC.interpret("PARTIAL", 0.50) == "(ii) contributes; names still drift"
    assert SC.interpret("NOT SUPPORTED", 0.50).startswith("names drift")
    assert SC.interpret("NOT SUPPORTED", 0.95).startswith("names agree")
    sup, par, non = {"outcome": "SUPPORTED"}, {"outcome": "PARTIAL"}, {"outcome": "NOT SUPPORTED"}
    assert SC.interpret_a(sup, par).startswith("both gain: determiner frame")
    assert SC.interpret_a(par, non).startswith("W gains, A does not")
    assert SC.interpret_a(non, sup).startswith("A gains, W does not")
    assert SC.interpret_a(non, non).startswith("neither gains")
    assert SC.interpret_a({"outcome": "UNDETERMINED (a seed is missing)"}, sup) == "no reading"


def _world(tmp_path, a_gate=True):
    """Two items; readers that fail the plural sentence in U and read W and A right."""
    gen = _fake_generated(["Wumpuses are red. Max is a wumpus.", "Tumpuses are not red. Max is a tumpus."],
                          query="True or false: Max is red.", answer="True")
    gen["example2"]["test_example"]["answer"] = "False"
    its, gold, rmap, _ = FR.build_items(gen, [], [], n_items=2)
    items_dir, gate_dir, outs = tmp_path / "items", tmp_path / "gate", tmp_path / "outs"
    for d in (gate_dir, outs):
        d.mkdir()
    FR.write_items(items_dir, its, gold, rmap)
    gold_lines = {"Wumpuses are red.": "∀x1 (wumpus(x1) → red(x1))", "Every wumpus is red.": "∀x1 (wumpus(x1) → red(x1))",
                  "All wumpuses are red.": "∀x1 (wumpus(x1) → red(x1))",
                  "Tumpuses are not red.": "∀x1 (tumpus(x1) → ¬red(x1))",
                  "Every tumpus is not red.": "∀x1 (tumpus(x1) → ¬red(x1))",
                  "All tumpuses are not red.": "∀x1 (tumpus(x1) → ¬red(x1))",
                  "Max is a wumpus.": "wumpus(max)", "Max is a tumpus.": "tumpus(max)", "Max is red.": "red(max)"}
    FR.write_jsonl(gate_dir / "goldfol.jsonl", [{"sentence": k, "formula": v} for k, v in gold_lines.items()])
    (gate_dir / "gate_report.json").write_text(json.dumps({"pass": True, "arm_A_pass": a_gate}), encoding="utf-8")
    reader = dict(gold_lines)
    reader["Wumpuses are red."] = "∀x (wumpuse(x) → red(x))"           # the plural drift seen in Z18 (RESULT §5.5):
    reader["Tumpuses are not red."] = "∀x (tumpuse(x) → ¬red(x))"      # the plural merge does not repair it, no chain in U
    for arm in ("R1.7", "R0.6"):
        for s in (1, 2, 3):
            FR.write_jsonl(outs / f"fol_{arm}_s{s}.jsonl", [{"key": k, "raw": v, "end": "eos"} for k, v in reader.items()])
    for s in (1, 2, 3):
        FR.write_jsonl(outs / f"label_E1.7_s{s}.jsonl", [{"key": x["id"], "raw": "A" if x["id"].endswith("1") else "B",
                                                          "end": "eos"} for c in its for x in its[c]])
    return items_dir, gate_dir, outs


def test_score_end_to_end_on_a_fake_world(tmp_path):
    items_dir, gate_dir, outs = _world(tmp_path)
    out = tmp_path / "score.json"
    assert SC.main([str(items_dir), str(gate_dir), str(outs), str(out)]) == 0
    rep = json.loads(out.read_text(encoding="utf-8"))
    r = rep["arms"]["R1.7"]["1"]
    assert (r["paired_W"]["u_correct"], r["paired_W"]["x_correct"], r["paired_W"]["x_only"]) == (0, 2, 2)
    assert r["paired_A"]["x_correct"] == 2
    assert r["names"]["rewritten_W_lines"]["share"] == 1.0 and r["names"]["plural_U_lines"]["share"] == 0.0
    assert r["names"]["rewritten_A_lines"]["share"] == 1.0
    assert rep["decision"]["outcome"] == "NOT SUPPORTED"    # delta 1.0, but McNemar p = 0.25 on n = 2 is >= 0.05
    assert rep["decision"]["median_seed"] == 2             # equal deltas: ties by seed number, the middle one
    assert rep["decision"]["arm_A"]["reading"].startswith("neither gains")
    assert rep["arms"]["E1.7"]["1"]["paired_W"]["delta"] == 0.0


def test_score_without_arm_a(tmp_path):
    items_dir, gate_dir, outs = _world(tmp_path, a_gate=False)
    out = tmp_path / "score.json"
    SC.main([str(items_dir), str(gate_dir), str(outs), str(out)])
    rep = json.loads(out.read_text(encoding="utf-8"))
    assert rep["decision"]["arm_A"]["outcome"].startswith("NO TEST for A")
    assert "paired_A" not in rep["arms"]["R1.7"]["1"]


def test_score_no_test_when_gate_fails(tmp_path):
    (tmp_path / "gate_report.json").write_text(json.dumps({"pass": False}), encoding="utf-8")
    out = tmp_path / "s.json"
    SC.main([str(tmp_path), str(tmp_path), str(tmp_path), str(out)])
    assert json.loads(out.read_text(encoding="utf-8"))["decision"]["outcome"].startswith("NO TEST")


def _infer_calls(mode):
    """Amendment 2: every `z18_infer.py MODE` call of z18b_slot.sh with $ITEMS expanded and the loop variables of its line."""
    text = (Path(__file__).resolve().parent / "z18b_slot.sh").read_text(encoding="utf-8")
    items = re.search(r'^ITEMS="([^"]*)"', text, re.M).group(1)
    calls = []
    for line in text.splitlines():
        if line.lstrip().startswith("#") or f"z18_infer.py {mode} " not in line:
            continue
        args = line.split(f"z18_infer.py {mode} ", 1)[1].replace("$ITEMS", items).split()
        calls.append(args)
    return calls


def test_slot_label_calls_pass_one_item_file():
    # z18_infer.py label BASE ADAPTER OUT ITEMS: exactly one item file (z18_infer.py:43); the first slot stopped on this
    calls = _infer_calls("label")
    assert len(calls) == 2                                    # smoke + the per-condition main call
    assert all(len(a) == 4 for a in calls)
    assert calls[1][3] == "items/items_pfresh$c.jsonl" and calls[1][2] == "out/label_E1.7_s$s.jsonl"


def test_slot_reader_calls_cover_all_three_conditions():
    calls = _infer_calls("reader")
    assert [len(a) for a in calls] == [4, 6]
    assert calls[1][3:] == ["items/items_pfreshU.jsonl", "items/items_pfreshW.jsonl", "items/items_pfreshA.jsonl"]


def test_slot_label_loop_runs_u_w_a():
    text = (Path(__file__).resolve().parent / "z18b_slot.sh").read_text(encoding="utf-8")
    assert "for c in U W A; do" in text
