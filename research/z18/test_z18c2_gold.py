"""Tests for z18c2_gold.py (PREREG_Z18C2.md). Synthetic fixtures only; the release data is never read here."""
import json
import time

import pytest

import z18c2_gold as G


def test_split_top_and_depth_zero_only():
    assert G.split_top_and("∀x (A(x) ∧ B(x)) ∧ C(c) ∧ (D(c) ∧ E(c))") == ["∀x (A(x) ∧ B(x))", "C(c)", "(D(c) ∧ E(c))"]
    assert G.split_top_and("A(c)") == ["A(c)"]


def test_old_lines_drop_empty():
    assert G.old_lines("A(c)\n\n  B(c) \n") == ["A(c)", "B(c)"]


def test_decide_true_false_uncertain():
    prem = ["∀x (A(x) → B(x))", "A(c)"]
    assert G.decide_strings(prem, "B(c)") == {"label": "True", "failure": None}
    assert G.decide_strings(prem, "¬B(c)") == {"label": "False", "failure": None}
    assert G.decide_strings(prem, "D(c)") == {"label": "Uncertain", "failure": None}


def test_split_piece_with_free_variable_fails_as_class():
    pieces = G.split_top_and("∀x A(x) ∧ B(x)")       # an unparenthesised quantifier before a depth-0 ∧
    res = G.decide_strings(pieces, "A(c)")
    assert res["label"] is None and res["failure"] in ("unparsed", "unnormalized")


def test_conjunction_split_equals_lines():
    lines = ["∀x (A(x) → B(x))", "A(c)", "¬C(c)"]
    joined = " ∧ ".join(lines)
    for concl in ("B(c)", "C(c)", "D(c)"):
        assert G.decide_strings(G.split_top_and(joined), concl) == G.decide_strings(lines, concl)


def test_unparseable_string_is_a_named_class():
    res = G.decide_strings(["A(c) ∧ ("], "A(c)")
    assert res["label"] is None and res["failure"] in G.F.FAILURES


def _slow_child(q, premises, conclusion):
    time.sleep(5)
    q.put({"label": "True", "failure": None})


def test_item_timeout_kills_the_child():
    t0 = time.monotonic()
    res = G.decide_isolated(["A(c)"], "A(c)", seconds=0.5, target=_slow_child)
    assert res == {"label": None, "failure": "item_timeout"}
    assert time.monotonic() - t0 < 4


def test_isolated_gives_the_same_answer():
    assert G.decide_isolated(["A(c)"], "A(c)") == {"label": "True", "failure": None}


def test_verdict_h1_bar_and_floor():
    assert G.verdict_h1(29, 29) == "NOT TESTABLE"
    assert G.verdict_h1(95, 100) == "SUPPORTED"
    assert G.verdict_h1(94, 100) == "FALSIFIED"


def test_verdict_h2_rows():
    assert G.verdict_h2(5, 4)[0] == "NOT TESTABLE"          # 9 discordant < 10
    assert G.verdict_h2(5, 5)[0] == "FALSIFIED"             # new <= old
    assert G.verdict_h2(7, 4)[0] == "NOT SHOWN"             # p = 0.27
    v, p = G.verdict_h2(10, 0)
    assert v == "SUPPORTED" and p == pytest.approx(1 / 1024)


def _release(tmp_path):
    recs = [
        {"id": "story_1", "corrected": "no",
         "FOL_sentence_old": "∀x (A(x) → B(x))\nA(c)", "FOL_sentence_new": "∀x (A(x) → B(x)) ∧ A(c)"},
        {"id": "concl_1_0", "corrected": "no", "is_original_correct": "yes", "FOL_sentence_old": "B(c)",
         "FOL_sentence_new": "B(c)", "label_old": "True", "label": "True", "label_old_z3": "True", "label_z3": "True"},
        {"id": "story_2", "corrected": "yes",
         "FOL_sentence_old": "∀x (A(x) → B(x)\nA(d)", "FOL_sentence_new": "∀x (A(x) → B(x)) ∧ A(d)"},
        {"id": "concl_2_1", "corrected": "yes", "is_original_correct": "no", "FOL_sentence_old": "B(d)",
         "FOL_sentence_new": "B(d)", "label_old": "True", "label": "True", "label_old_z3": "not_parsable",
         "label_z3": "True"},
        {"id": "concl_2_2", "corrected": "no", "is_original_correct": "yes", "FOL_sentence_old": "E(d)",
         "FOL_sentence_new": "E(d)", "label_old": "Uncertain", "label": "True", "label_old_z3": "not_parsable",
         "label_z3": "True", "NLI_requires_more_info": "∀x (B(x) → E(x))"},
    ]
    d = tmp_path / "release"
    f = d / G.DATA_REL
    f.parent.mkdir(parents=True)
    f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs), encoding="utf-8")
    return d


def test_end_to_end_synthetic_and_deterministic(tmp_path):
    rel = _release(tmp_path)
    assert G.run(rel, tmp_path / "a", decide=G.decide_strings, check=False) == 0
    assert G.run(rel, tmp_path / "b", decide=G.decide_strings, check=False) == 0
    for name in ("items.jsonl", "strings.jsonl"):
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes()
    s = json.loads((tmp_path / "a" / "summary.json").read_text())
    items = {json.loads(x)["id"]: json.loads(x) for x in (tmp_path / "a" / "items.jsonl").read_text().splitlines()}
    assert items["concl_2_1"]["old"]["failure"] is not None                 # broken old story
    assert items["concl_2_1"]["new"]["label"] == "True"
    assert items["concl_2_2"]["new"]["label"] == "True"                     # with the background premise
    assert items["concl_2_2"]["new_nobk"]["label"] == "Uncertain"
    assert s["n_primary"] == 2 and s["n_background"] == 1                  # the background item is out of the primaries
    assert s["K1"] == {"n": 1, "disagreements": [], "verdict": "label-preserving"}
    assert s["K1_precheck"] == {"equal": {"n": 1, "ids": ["story_1"]}}
    assert s["H1"]["jointly_decided"] == 2 and s["H1"]["of"] == 2 and s["H1"]["verdict"] == "NOT TESTABLE"
    assert s["H1"]["jointly_decided_of_all"] == "2/3"
    assert s["H1_old_arm_descriptive"]["jointly_decided"] == 1              # concl_2_1 old z3 is not_parsable
    assert (s["H2"]["new_only"], s["H2"]["old_only"]) == (1, 0)
    assert s["H2"]["decomposition"]["new_only_from_undecided"] == 1
    assert s["H2"]["carrier"] == "undecided->equal (parse/decide coverage)"
    assert s["H2"]["verdict"] == "NOT TESTABLE"
    assert s["unstable_timeout"] == []
    assert s["M1_coverage"]["old|story"]["n"] == 4 and s["M1_coverage"]["new|story"]["n"] == 4
    assert s["M1_coverage"]["new|background"]["n"] == 1
    assert len(s["background_items"]["with_bk_in_new"]) == 1
    text = (tmp_path / "a" / "items.jsonl").read_text() + (tmp_path / "a" / "summary.json").read_text()
    assert "∀" not in text and "B(c)" not in text                           # no formula text in outputs


def test_pin_mismatch_stops(tmp_path, monkeypatch):
    rel = _release(tmp_path)
    monkeypatch.setattr(G, "check_inputs", lambda d: ({"release_head": "x"}, ["release_head"]))
    assert G.run(rel, tmp_path / "o") == 2
    stop = json.loads((tmp_path / "o" / "stop.json").read_text())
    assert stop["fields"] == ["release_head"]
    assert not (tmp_path / "o" / "summary.json").exists()


def test_h2_decomposition_and_carrier():
    items = [{"id": f"i{k}", "old": {"label": "True"}, "new": {"label": "True"}} for k in range(3)]
    T, U, Fl = ({"label": "True", "failure": None}, {"label": None, "failure": "unparsed"},
                {"label": "False", "failure": None})
    res = {"i0": {"old": Fl, "new": T}, "i1": {"old": Fl, "new": T}, "i2": {"old": U, "new": T}}
    h = G.h2_block(items, res)
    assert h["decomposition"] == {"new_only_from_undecided": 1, "new_only_from_unequal": 2,
                                  "old_only_to_undecided": 0, "old_only_to_unequal": 0}
    assert h["carrier"] == "unequal->equal (gold content)"


def _items(*ids):
    return [{"id": i} for i in ids]


def test_merge_passes_timeout_becomes_unstable_in_all_arms():
    T, TO = {"label": "True", "failure": None}, {"label": None, "failure": "item_timeout"}
    p1 = {"a": {"old": T, "new": T}, "b": {"old": T, "new": TO}}
    p2 = {"a": {"old": T, "new": T}, "b": {"old": T, "new": T}}
    res, unstable, other = G.merge_passes(_items("a", "b"), p1, p2)
    assert unstable == ["b"] and other == []
    assert res["b"] == {"old": {"label": None, "failure": "unstable_timeout"},
                        "new": {"label": None, "failure": "unstable_timeout"}}
    assert res["a"] == p1["a"]


def test_merge_passes_other_difference_stops():
    T, Fl = {"label": "True", "failure": None}, {"label": "False", "failure": None}
    _, unstable, other = G.merge_passes(_items("a"), {"a": {"old": T}}, {"a": {"old": Fl}})
    assert unstable == [] and other == [{"id": "a", "arms": ["old"]}]


def test_run_stops_on_non_timeout_difference(tmp_path):
    rel = _release(tmp_path)
    flip = lambda prem, concl: {"label": "False", "failure": None}
    assert G.run(rel, tmp_path / "o", decide=G.decide_strings, check=False, second=flip) == 3
    assert json.loads((tmp_path / "o" / "stop.json").read_text())["stop"].startswith("K2")
    assert not (tmp_path / "o" / "summary.json").exists()


def test_k1_precheck_classes():
    stories = {
        "story_1": {"corrected": "no", "FOL_sentence_old": "A(c)\nB(c)", "FOL_sentence_new": "A(c) ∧ B(c)"},
        "story_2": {"corrected": "no", "FOL_sentence_old": "A(c)\nB(c)", "FOL_sentence_new": "A(c) ∧ B(c) ∧ D(c)"},
        "story_3": {"corrected": "no", "FOL_sentence_old": "A(c)\nB(c)", "FOL_sentence_new": "A(c) ∧ E(c)"},
        "story_4": {"corrected": "no", "FOL_sentence_old": "A(c", "FOL_sentence_new": "A(c)"},
        "story_5": {"corrected": "yes", "FOL_sentence_old": "A(c)", "FOL_sentence_new": "B(c)"},
    }
    k = G.k1_precheck(stories)
    assert {c: v["ids"] for c, v in k.items()} == {"equal": ["story_1"], "piece count differs": ["story_2"],
                                                  "normalised text differs": ["story_3"], "parse failure": ["story_4"]}


def test_wilson_interval():
    lo, hi = G.wilson(95, 100)
    assert lo == pytest.approx(0.8882, abs=1e-4) and hi == pytest.approx(0.9785, abs=1e-4)
