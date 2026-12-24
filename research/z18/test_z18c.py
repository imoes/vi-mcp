"""Tests for z18c_breaks.py on synthetic fixtures only (no benchmark item, no reader output)."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_fol as F       # noqa: E402
import z18c_breaks as B   # noqa: E402


def node(text):
    return F.canonical(F.parse(text))


def row(raw, end="eos"):
    return {"raw": raw, "end": end}


# ---------------------------------------------------------------- surface form
@pytest.mark.parametrize("sentence,num", [
    ("Dogs are mammals.", "plural"), ("All dogs are mammals.", "plural"), ("Every dog is a mammal.", "singular"),
    ("If someone is kind, then they are happy.", "singular"), ("People who don't smile are sad.", "plural"),
    ("Anyone who can swim will float.", "unmarked"), ("Cats aren't dogs.", "plural"), ("A cat doesn’t bark.", "singular"),
    ("Isaac is tall.", "singular"), ("Doing nothing helps.", "unmarked"), ("Doing is believing.", "singular"), ("Haven't they left?", "plural"),
])
def test_verb_number(sentence, num):
    assert B.verb_number(sentence) == num


def test_surface_classes():
    assert B.surface("Rex is a dog.", node("dog(rex)")) == "fact"
    assert B.surface("Some dogs bark.", node("∃x (dog(x) ∧ bark(x))")) == "existential"
    assert B.surface("Dogs are mammals.", node("∀x (dog(x) → mammal(x))")) == "univ-plural"
    assert B.surface("Every dog is a mammal.", node("∀x (dog(x) → mammal(x))")) == "univ-singular"
    assert B.surface("Anyone who can swim will float.", node("∀x (swim(x) → float(x))")) == "univ-unmarked"
    assert B.surface("No dog is a cat.", node("¬∃x (dog(x) ∧ cat(x))")) == "other"


def test_first_word_and_disagreement():
    assert B.first_word("All dogs are mammals.") == "all"
    assert B.first_word("Rex is a dog.") == "other"
    assert B.disagrees("All of the team is ready.", "univ-singular")
    assert B.disagrees("Every dog and cat are pets.", "univ-plural")
    assert not B.disagrees("All dogs are mammals.", "univ-plural")
    assert not B.disagrees("Every dog is a mammal.", "univ-singular")


# ---------------------------------------------------------------- rule shape
@pytest.mark.parametrize("text,sh", [
    ("∃x (dog(x) ∧ bark(x))", "existential"),
    ("∀x ∀y (likes(x, y) → knows(x, y))", "multi"),
    ("∀x (likes(x, rex) → happy(x))", "multi"),
    ("∀x (dog(x) ↔ barks(x))", "univ-biconditional"),
    ("∀x (dog(x) → (big(x) ⊕ small(x)))", "univ-disj-or-xor"),
    ("∀x (dog(x) ∧ big(x) → loud(x))", "univ-conj-antecedent"),
    ("∀x (dog(x) → ¬cat(x))", "univ-simple"),
    ("¬dog(rex)", "ground-literal"),
    ("dog(rex) ∨ cat(rex)", "ground-compound"),
    ("∀x (¬dog(x) → cat(x))", "other"),
])
def test_shapes(text, sh):
    assert B.shape(node(text)) == sh


# ---------------------------------------------------------------- naming kinds
@pytest.mark.parametrize("a,b,kind", [
    ("is_happy", "happy", "function-word"),
    ("dogs", "dog", "inflection"), ("puppies", "puppy", "inflection"), ("barked", "bark", "inflection"),
    ("not_shy", "shy", "negation"),
    ("skilled_painter", "painter", "granularity"),
    ("vampire", "vumpus", "different-word"),
    ("red_car", "blue_car", "other"),
])
def test_naming_kind(a, b, kind):
    assert B.naming_kind(a, b) == kind


# ---------------------------------------------------------------- skeleton and map
def test_skeleton_ignores_names_and_variables():
    assert B.skeleton(node("∀x (dog(x) → mammal(x))")) == B.skeleton(node("∀y (hund(y) → tier(y))"))
    assert B.skeleton(node("∀x (dog(x) → mammal(x))")) != B.skeleton(node("∀x (dog(x) → ¬mammal(x))"))
    assert B.skeleton(node("p(a) ∧ q(a)")) != B.skeleton(node("p(a) ∧ q(b)"))


def test_name_map_majority_and_ties():
    g = ("p", ("dog", 1))
    assert B.name_map([("p", ("dog", 1), "hound"), ("p", ("dog", 1), "hound"), ("p", ("dog", 1), "dog")])[g] == "hound"
    assert B.name_map([("p", ("dog", 1), "doge"), ("p", ("dog", 1), "dog")])[g] == "dog"
    assert B.name_map([("p", ("dog", 1), "zz"), ("p", ("dog", 1), "aa")])[g] == "aa"


# ---------------------------------------------------------------- one synthetic item
ITEM = {"id": "t1", "sentences": ["Dogs are mammals.", "Rex is a dog."], "statement": "Rex is a mammal."}
GOLD = ["∀x (dog(x) → mammal(x))", "dog(rex)", "mammal(rex)"]


def test_classify_naming_on_the_plural_line_and_repair_recovers():
    rows = [row("∀x (doge(x) → mammal(x))"), row("dog(rex)"), row("mammal(rex)")]
    info = B.classify_item(ITEM, rows, GOLD, "proverh")
    ls = info["lines"]
    assert [r["fail"] for r in ls] == ["naming", "clean", "clean"]
    assert ls[0]["surface"] == "univ-plural" and ls[0]["sub"] == "different-word"
    assert [r["surface"] for r in ls[1:]] == ["fact", "fact"]
    assert B.repair(info, set()) == {"label": "Uncertain", "failure": None}
    sets = B.repair_sets(info)
    assert sets["surface:univ-plural"] == {0} and sets["surface:fact"] == set()
    assert B.repair(info, sets["surface:univ-plural"])["label"] == "True"
    assert B.repair(info, sets["all"])["label"] == "True"


def test_plural_merge_is_applied_before_comparing():
    rows = [row("∀x (dogs(x) → mammal(x))"), row("dog(rex)"), row("mammal(rex)")]
    info = B.classify_item(ITEM, rows, GOLD, "proverh")
    assert [r["fail"] for r in info["lines"]] == ["clean", "clean", "clean"]


def test_structure_subclasses_and_constant():
    rows = [row("∀x (dog(x) → ¬mammal(x))"), row("dog(rex)"), row("mammal(rex)")]
    assert B.classify_item(ITEM, rows, GOLD, "proverh")["lines"][0]["sub"] == "polarity"
    rows = [row("∀x (dog(x) ∧ pet(x) → mammal(x))"), row("dog(rex)"), row("mammal(rex)")]
    assert B.classify_item(ITEM, rows, GOLD, "proverh")["lines"][0]["sub"] == "granularity"
    rows = [row("∀x (dog(x) ∨ mammal(x))"), row("dog(rex)"), row("mammal(rex)")]
    assert B.classify_item(ITEM, rows, GOLD, "proverh")["lines"][0]["sub"] == "connective"
    rows = [row("∀x (dog(x) → mammal(x))"), row("dog(rexy)"), row("mammal(rex)"), ]
    ls = B.classify_item(ITEM, rows, GOLD, "proverh")["lines"]
    assert ls[1]["fail"] == "constant" or ls[2]["fail"] == "constant"


def test_unparsed_runaway_and_the_scorers_order():
    rows = [row("∀x (dog(x) →"), row("dog(rex)"), row("x", end="runaway")]
    info = B.classify_item(ITEM, rows, GOLD, "proverh")
    assert [r["fail"] for r in info["lines"]] == ["unparsed", "clean", "runaway"]
    assert info["lines"][0]["sub"] == "unexpected"
    assert B.repair(info, set())["failure"] == "runaway"          # runaway first, as z18_score.score_reader
    assert B.repair(info, {2})["failure"] == "unparsed"
    assert B.repair(info, {0, 2})["label"] == "True"


def test_no_gold_and_gold_unparsed_lines():
    rows = [row("∀x (dog(x) → mammal(x))"), row("dog(rex)"), row("mammal(rex)")]
    info = B.classify_item(ITEM, rows, [None, "dog(rex", "mammal(rex)"], "proverh")
    assert [r["gold"] for r in info["lines"]] == ["no_gold", "gold_unparsed", "ok"]


def test_folio_gold_goes_through_the_frozen_normaliser():
    info = B.classify_item(ITEM, [row("∀x (Dog(x) → Mammal(x))"), row("Dog(rex)"), row("Mammal(rex)")],
                           ["∀x (Dog(x) → Mammal(x))", "Dog(rex)", "Mammal(rex)"], "folio")
    assert [r["fail"] for r in info["lines"]] == ["clean", "clean", "clean"]


# ---------------------------------------------------------------- alignment
def test_gold_lines_rules():
    item = {"sentences": ["A b.", "C  d", "E f."], "statement": "s"}
    pairs = [("A b.", "p(a)"), ("C d.", "q(a)"), ("E f.", "r(a)"), ("E f.", "r(b)")]
    out, rule2 = B.gold_lines(item, pairs, "s(a)")
    assert out == ["p(a)", "q(a)", None, "s(a)"] and rule2 == 1


# ---------------------------------------------------------------- statistics and the verdict table
def test_wilson():
    lo, hi = B.wilson(5, 10)
    assert abs(lo - 0.2366) < 1e-3 and abs(hi - 0.7634) < 1e-3
    assert B.wilson(0, 0) == [0.0, 0.0]


def rec(plural, others=0, all_=10):
    r = {s: others for s in B.SURFACES}
    r["univ-plural"], r["all"] = plural, all_
    return r


def test_verdict_rows():
    # row 1: eligible floor and wrong-items floor
    assert B.verdict(40, 100, 50, rec(8), 0.9, 0.1, 100, 100)["row"] == 1
    assert B.verdict(90, 100, 29, rec(8), 0.9, 0.1, 100, 100)["row"] == 1
    # row 2: a tie is not ahead -> F1 holds
    v = B.verdict(90, 100, 50, rec(3, others=3), 0.9, 0.1, 100, 100)
    assert v["row"] == 2 and v["F1"] and v["verdict"] == "FALSIFIED"
    # row 2 holds even with fewer than 30 plural lines
    assert B.verdict(90, 100, 50, rec(0, others=2), 0.9, 0.1, 5, 100)["row"] == 2
    # row 3: F1 not holding, too few plural or singular lines
    v = B.verdict(90, 100, 50, rec(4, others=1), 0.9, 0.1, 29, 100)
    assert v["row"] == 3 and v["F2"] == "undecided" and v["verdict"] == "NOT TESTABLE"
    assert B.verdict(90, 100, 50, rec(4, others=1), 0.9, 0.1, 100, 29)["row"] == 3
    # row 4: F2 holds (equal rates count)
    assert B.verdict(90, 100, 50, rec(4, others=1), 0.3, 0.3, 100, 100)["row"] == 4
    # row 5 / 6 by share
    v = B.verdict(90, 100, 50, rec(5, others=1, all_=10), 0.9, 0.1, 100, 100)
    assert v["row"] == 5 and v["verdict"] == "SUPPORTED" and v["share"] == 0.5
    v = B.verdict(90, 100, 50, rec(4, others=1, all_=10), 0.9, 0.1, 100, 100)
    assert v["row"] == 6 and v["verdict"] == "PARTLY"


def test_count_refuses_without_step0(tmp_path):
    assert B.count(tmp_path, tmp_path) == 1
    (tmp_path / "step0.json").write_text(json.dumps({"pass": False}))
    assert B.count(tmp_path, tmp_path) == 1


def test_primary_is_the_median_seed_of_result_z18():
    assert B.PRIMARY == ("R1.7", 3)


# ---------------------------------------------------------------- end to end on a synthetic data directory
def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def synthetic_data(root):
    """Two benchmarks, 3 items each; item 0 breaks on its plural line, item 1 is clean, item 2 has no gold."""
    import z18_score as S
    sents = {0: ITEM["sentences"], 1: ["Every cat is a pet.", "Tom is a cat."], 2: ["Birds fly.", "Tweety is a bird."]}
    stmts = {0: "Rex is a mammal.", 1: "Tom is a pet.", 2: "Tweety flies."}
    gfol = {0: GOLD, 1: ["∀x (cat(x) → pet(x))", "cat(tom)", "pet(tom)"], 2: ["∀x (bird(x) → fly(x))", "bird(tweety)",
                                                                              "fly(tweety)"]}
    reader = {0: ["∀x (doge(x) → mammal(x))", "dog(rex)", "mammal(rex)"], 1: gfol[1], 2: gfol[2]}
    golds = {}
    for b in B.BENCHES:
        ids = [f"folio_val_{i}" if b == "folio" else i for i in range(3)]
        items = [{"id": ids[i], "sentences": sents[i], "statement": stmts[i]} for i in range(3)]
        write_jsonl(root / B.PATHS["items"].format(b=b), items)
        write_jsonl(root / B.PATHS["gold"].format(b=b), [{"id": ids[i], "gold": "True"} for i in range(3)])
        golds[b] = (items, {ids[i]: "True" for i in range(3)})
        if b == "proverh":
            recs = [{"id": i, "nl2fol": dict(zip(sents[i], gfol[i][:2])) if i < 2 else {}, "conclusion_fol": gfol[i][2]}
                    for i in range(3)]
            (root / B.PATHS["proverh_src"]).parent.mkdir(parents=True, exist_ok=True)
            (root / B.PATHS["proverh_src"]).write_text(json.dumps(recs), encoding="utf-8")
        else:
            write_jsonl(root / B.PATHS["folio_src"], [{"premises": sents[i] if i < 2 else ["x"],
                                                       "premises-FOL": gfol[i][:2] if i < 2 else ["p(a)"],
                                                       "conclusion": stmts[i], "conclusion-FOL": gfol[i][2]}
                                                      for i in range(3)])
    fol_rows = [{"key": s, "raw": f, "end": "eos"} for i in range(3) for s, f in zip(sents[i] + [stmts[i]], reader[i])]
    ref = {}
    for arm, seed in B.RUNS:
        write_jsonl(root / B.PATHS["fol"].format(arm=arm, seed=seed), fol_rows)
        fol = {r["key"]: r for r in fol_rows}
        for b in B.BENCHES:
            items, gold = golds[b]
            ref.setdefault(arm, {}).setdefault(b, {})[str(seed)] = S.summarize(S.score_reader(items, gold, fol), gold)
    (root / B.PATHS["score"]).parent.mkdir(parents=True, exist_ok=True)
    (root / B.PATHS["score"]).write_text(json.dumps({"arms": ref}), encoding="utf-8")
    write_jsonl(root / B.PATHS["r_train"], [{"messages": [{"role": "user", "content": "Write...\nSentence: Dogs are big."},
                                                          {"role": "assistant", "content": "∀x (dog(x) → big(x))"}]}])


def test_end_to_end_synthetic(tmp_path):
    data, out = tmp_path / "data", tmp_path / "out"
    synthetic_data(data)
    out.mkdir()
    assert B.count(data, out) == 1                      # refuses before step 0
    assert B.step0(data, out)["pass"]
    assert B.count(data, out) == 0
    rep = json.loads((out / "counts.json").read_text(encoding="utf-8"))
    assert rep["training_forms"] == {"univ-plural": 1}
    for b in B.BENCHES:
        r = rep["benches"][b]["runs"]["R1.7 s3"]
        assert r["items"] == 3 and r["eligible"] == 2 and r["not_eligible"] == {"no_gold": 1}
        assert r["wrong_eligible"] == 1 and r["none_inconsistent"] == 0
        assert r["recovered"]["all"] == 1 and r["recovered"]["surface:univ-plural"] == 1
        assert r["recovered"]["fail:naming"] == 1 and r["recovered"]["surface:fact"] == 0
        assert r["overlap"] == {"one_class": 1, "two_or_more": 0, "none": 0, "univ_plural_recovered_in_one_class": 1}
        assert r["break_rate"]["univ-plural"]["lines"] == 1 and r["break_rate"]["univ-singular"]["lines"] == 1
        assert r["decision"]["row"] == 1                # 1 wrong item < 30: NOT TESTABLE
        assert rep["benches"][b]["verdict"]["robustness"] == "stable over seeds"
    text = "".join(p.read_text(encoding="utf-8") for p in out.iterdir())
    assert "dog" not in text and "mammal" not in text and "Rex" not in text   # counts, ids, classes only
    assert B.sample(data, out) == 0
    s = json.loads((out / "sample.json").read_text(encoding="utf-8"))
    assert len(s["proverh"]) == 6 and s == json.loads((out / "sample.json").read_text(encoding="utf-8"))


def test_step0_records_the_interpreter(tmp_path):
    import clingo
    data, out = tmp_path / "data", tmp_path / "out"
    synthetic_data(data)
    out.mkdir()
    rep = B.step0(data, out)
    assert rep["interpreter"] == sys.executable and rep["sys_version"] == sys.version
    assert rep["clingo_version"] == clingo.__version__


def test_add1_empty_repair_mismatch_on_the_deciding_run_stops(tmp_path, monkeypatch):
    data, out = tmp_path / "data", tmp_path / "out"
    synthetic_data(data)
    out.mkdir()
    assert B.step0(data, out)["pass"]
    real = B.repair
    monkeypatch.setattr(B, "repair", lambda info, L: {"label": "False", "failure": None} if not L else real(info, L))
    assert B.count(data, out) == 1
    stop = json.loads((out / "stop.json").read_text(encoding="utf-8"))
    assert stop["run"] == "R1.7 s3" and stop["bench"] == "proverh" and stop["mismatches"] == 1
    assert not (out / "counts.json").exists()
    assert not list(out.glob("items_*.jsonl"))          # nothing of the deciding run is written before the check


def test_add1_mismatch_on_another_run_is_counted_not_stopping(tmp_path, monkeypatch):
    data, out = tmp_path / "data", tmp_path / "out"
    synthetic_data(data)
    out.mkdir()
    assert B.step0(data, out)["pass"]
    real_run = B.analyse_run

    def run(data_, b, arm, seed, *rest):
        per_item, lines = real_run(data_, b, arm, seed, *rest)
        if (arm, seed) == ("R0.6", 1):
            for x in per_item:
                if x.get("none_consistent") is True:
                    x["none_consistent"], x["recovered"] = False, {}
        return per_item, lines
    monkeypatch.setattr(B, "analyse_run", run)
    assert B.count(data, out) == 0
    rep = json.loads((out / "counts.json").read_text(encoding="utf-8"))
    assert rep["benches"]["proverh"]["runs"]["R0.6 s1"]["none_inconsistent"] == 1
    assert rep["benches"]["proverh"]["runs"]["R0.6 s1"]["wrong_eligible"] == 0
    assert rep["benches"]["proverh"]["runs"]["R1.7 s3"]["none_inconsistent"] == 0
