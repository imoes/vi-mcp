"""Tests for the GPU-side code of Z18 step B (z18inv_infer.work_list, z18inv_slot.plan, z18inv_score), CPU only, no new data.

The integration tests read only Z18 data that are already scored and published (RESULT_Z18, RESULT_Z18C2) and the build outputs.
"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_data as D          # noqa: E402
import z18inv_data as ID      # noqa: E402
import z18inv_infer as II     # noqa: E402
import z18inv_score as SC     # noqa: E402
import z18inv_slot as SL      # noqa: E402

DATA = Path.home() / "Dev/data/z18"
BUILD = DATA / "z18inv/build1"
CB_ITEMS = DATA / "z18c2/out/run_c_b/out/items.jsonl"
RELEASE = DATA / "z18c2/src/core/dataset/datasets/folio/dataset_rawpairs.jsonl"


def write(path, rows):
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


# ------------------------------------------------------------------------------------------------------------------ infer
def test_prompts_equal_the_build():
    assert II.PROMPT_INV == ID.INV_PROMPT
    assert II.PROMPT_READER == D.R_PROMPT


def test_work_list_keys_and_testable(tmp_path):
    p = tmp_path / "items.jsonl"
    write(p, [{"id": 7, "sentences": ["A.", "B."], "statement": "C.", "testable": True, "inv": "I", "inv_shuf": "J"},
              {"id": 8, "sentences": ["A."], "statement": "D.", "testable": False, "inv": None, "inv_shuf": None}])
    w = II.work_list("inv", [p])
    assert [k for k, _ in w] == ["7#0", "7#1", "7#2"]
    assert w[0][1] == ID.INV_PROMPT.format("I", "A.")
    assert II.work_list("invshuf", [p])[2][1] == ID.INV_PROMPT.format("J", "C.")
    r = II.work_list("reader", [p])
    assert [k for k, _ in r] == ["A.", "B.", "C.", "D."]          # unique sentences, testable flag not needed


def test_work_list_rejects_duplicate_keys(tmp_path):
    p = tmp_path / "items.jsonl"
    row = {"id": 1, "sentences": ["A."], "statement": "C.", "testable": True, "inv": "I", "inv_shuf": "J"}
    write(p, [row, row])
    with pytest.raises(SystemExit):
        II.work_list("inv", [p])


# ------------------------------------------------------------------------------------------------------------------ projection
def test_plan_all_arms_when_time_suffices():
    p = SL.plan(100_000, 1000, 100, 100, 1000, 500)
    assert p == {**p, "k_seeds": [2, 1, 3], "cc": True, "stop": False}


def test_plan_cut_order():
    # b_rest = 2*1200*1.1 = 2640; k_one = (1000*K/B + 100)*1.1 ~ 1197; cc = 0.1*500*3*1.1 = 165
    k_one = (1000 * SL.K_TOKENS / SL.B_TOKENS + 100) * 1.1
    full = 2640 + 3 * k_one + 165
    assert SL.plan(full + 1, 1000, 100, 100, 1000, 500)["cc"] is True
    p = SL.plan(full - 1, 1000, 100, 100, 1000, 500)
    assert p["cc"] is False and p["k_seeds"] == [2, 1, 3]
    p = SL.plan(2640 + 3 * k_one - 1, 1000, 100, 100, 1000, 500)
    assert p["k_seeds"] == [2] and p["cc"] is False and not p["stop"]
    p = SL.plan(2640 + k_one - 1, 1000, 100, 100, 1000, 500)
    assert p["stop"] and p["k_seeds"] == [] and "NOT TESTABLE" in p["verdict"]


# ------------------------------------------------------------------------------------------------------------------ scoring
def test_parse_inv_roundtrip():
    preds, consts = {("cat", 1), ("likes", 2)}, {"tom"}
    assert SC.parse_inv(ID.inv_text(preds, consts)) == (preds, consts)
    assert SC.parse_inv(ID.inv_text({("a", 1)}, set())) == ({("a", 1)}, set())


def test_paired_and_verdicts():
    a = [{"id": i, "correct": i < 60} for i in range(100)]
    b = [{"id": i, "correct": i < 40} for i in range(100)]
    d = SC.paired(a, b)
    assert (d["a_only"], d["b_only"], d["a_correct"], d["b_correct"]) == (20, 0, 60, 40)
    assert d["p_one_sided"] < 1e-5
    assert SC.hb_verdict(500, True, d, d) == "SUPPORTED"
    assert SC.hb_verdict(399, True, d, d) == "NOT TESTABLE"
    assert SC.hb_verdict(500, False, d, d) == "NOT TESTABLE"
    assert SC.hb_verdict(500, True, SC.paired(b, a), d) == "FALSIFIED"
    tie = SC.paired([{"id": 0, "correct": True}, {"id": 1, "correct": False}], [{"id": 0, "correct": False}, {"id": 1, "correct": False}])
    assert SC.hb_verdict(500, True, tie, d) == "NOT SHOWN"


def test_deciding_seed():
    s = {1: {"accuracy": 0.3}, 2: {"accuracy": 0.5}, 3: {"accuracy": 0.4}}
    assert SC.deciding(s) == 3
    assert SC.deciding({2: {"accuracy": 0.1}}) == 2
    assert SC.deciding({1: None, 2: {"accuracy": 0.1}, 3: {"accuracy": 0.2}}) is None


def test_score_keyed_decides_with_the_frozen_solver():
    items = [{"id": "a", "sentences": ["s0", "s1"], "statement": "s2", "testable": True},
             {"id": "b", "sentences": ["s0"], "statement": "s1", "testable": False}]
    fol = {"a#0": {"raw": "cat(tom)", "end": "eos"}, "a#1": {"raw": "∀x (cat(x) → red(x))", "end": "eos"},
           "a#2": {"raw": "red(tom)", "end": "eos"}}
    out = SC.score_keyed(items, {"a": "True", "b": "False"}, fol)
    assert out == [{"id": "a", "pred": "True", "failure": None, "correct": True}]
    del fol["a#2"]
    assert SC.score_keyed(items, {"a": "True"}, fol) is None


def test_off_inventory():
    inv = ID.inv_text({("cat", 1)}, {"tom"})
    items = [{"id": "a", "sentences": ["s0"], "statement": "s1", "testable": True, "inv": inv}]
    fol = {"a#0": {"raw": "cat(tom)", "end": "eos"}, "a#1": {"raw": "dog(tom)", "end": "eos"}}
    assert SC.off_inventory(items, fol) == {"lines_parsed": 2, "lines_off_inventory": 1, "share": 0.5}


# ------------------------------------------------------------------------------------------------------------------ integration
@pytest.mark.skipif(not (BUILD.exists() and (DATA / "main/rerun/final").exists()), reason="Z18 data not on this host")
def test_baseline_reproduces_result_z18_and_no_slot_output_is_not_testable(tmp_path):
    out = SC.bench_block(DATA, tmp_path, BUILD, "proverh")
    base = out["arms"]["baseline"]
    assert base["deciding_seed"] == 3
    assert base["seeds"]["3"]["correct"] == 156 and base["seeds"]["3"]["n"] == 500     # RESULT_Z18.md line 81
    assert out["verdict"] == "NOT TESTABLE" and out["testable"] == 500


@pytest.mark.skipif(not (CB_ITEMS.exists() and RELEASE.exists() and BUILD.exists()), reason="C-b data not on this host")
def test_cc_denominator_and_items(tmp_path):
    cb = [json.loads(x) for x in CB_ITEMS.read_text(encoding="utf-8").splitlines() if x.strip()]
    assert sum(r["new"]["failure"] is None for r in cb) == 161                          # RESULT_Z18C2 §0
    items = [json.loads(x) for x in (BUILD / "items_cc.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(items) == 202
    assert SC.cc_block(tmp_path, BUILD, RELEASE, CB_ITEMS) == {"run": False}


@pytest.mark.skipif(not (BUILD.exists() and (DATA / "main/rerun/final").exists()), reason="Z18 data not on this host")
def test_mechanism_on_the_baseline_reproduces_z18a_population():
    import z18_score as S
    import z18c_breaks as C
    items, gold = C.load_items(DATA, "proverh")
    fol = C.load_fol(DATA, "R1.7", 3)
    per = S.score_reader(items, gold, fol)
    m1, m2 = SC.baseline_mechanism(items, gold, fol, per, C.gold_records(DATA, "proverh"), "proverh")
    assert m1["items_decided_wrong_with_gold"] == 276          # RESULT_Z18A co-occurrence: 3+9+42+70+87+53+12
    assert m1["excluded_gold_failure"] == {}
    assert 0 < m2["share"] < 1


def test_amendment1_gold_solver_failure_is_excluded_and_counted(monkeypatch):
    """A FOLIO-style item whose gold formalisation raises too_big leaves the m1 population and is counted by class."""
    import z18_fol as F
    big = ["∃x p(x)", "∃x q(x)", "∃x r(x)", "∃x s(x)", "∃x t(x)", "p(a)"]
    ok = ["∀x (p(x) → q(x))", "p(a)", "q(a)"]
    gold_lines = {"big": [F.canonical(F.parse(x)) for x in big], "ok": [F.canonical(F.parse(x)) for x in ok]}
    monkeypatch.setattr(SC, "gold_asts", lambda it, recs, bench: gold_lines[it["id"]])
    rows = {"big": [{"raw": x, "end": "eos"} for x in big], "ok": [{"raw": x, "end": "eos"} for x in ok]}
    items = [{"id": "big"}, {"id": "ok"}]
    gold = {"big": "True", "ok": "True"}
    per = [{"id": "big", "correct": False, "failure": None}, {"id": "ok", "correct": False, "failure": None}]
    m1, _, _ = SC.mechanism(items, gold, lambda it: rows[it["id"]], per, per, None, "folio")
    assert m1["excluded_gold_failure"] == {"too_big": 1}
    assert m1["items_decided_wrong_with_gold"] == 1
