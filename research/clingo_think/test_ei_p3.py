"""Tests for ei_p3_score.py and ei_p7_check.py (PREREG_CT_EI_DRAFT P3/P7), on generated items and made-up records.
Run: python -m pytest -q test_ei_p3.py"""
import json
import random

import pytest

import ei_p3_score as P3
import ei_p7_check as P7
import s2_data


@pytest.fixture(scope="module")
def items():
    rnd, out = random.Random("ct-ei:test:p3"), []
    while len(out) < 4:
        it = s2_data.make_item(rnd, 3, "c2", "main", "train", f"ei-p3t-{len(out)}")
        if it is not None:
            out.append(dict(it, band="X"))
    return out


def rec(it, greedy, samples, seed=0):
    return {"id": it["id"], "seed": seed, "greedy": {"text": greedy, "budget_hit": False, "entropy": None},
            "samples": [{"text": s, "budget_hit": False, "entropy": 0.1} for s in samples]}


def test_question_classes(items):
    it = items[0]
    wrong = "answer(Y) :- q1(Y).\n#show answer/1.\n"
    q = P3.score_question(it, rec(it, wrong, [wrong] * 7 + [it["G"]]))
    assert (q["greedy_ok"], q["accepted"], q["hit"], q["learnable"], q["distinct"], q["distinct_accepted"]) == (False, 1, True, True, 2, 1)
    q = P3.score_question(it, rec(it, it["G"], [it["G"]] * 8))
    assert (q["greedy_ok"], q["hit"], q["learnable"], q["distinct"]) == (True, True, False, 1)


def test_budget_hit_is_never_accepted(items):
    it = items[1]
    r = rec(it, it["G"], [it["G"]] * 8)
    r["greedy"]["budget_hit"] = True
    for s in r["samples"]:
        s["budget_hit"] = True
    q = P3.score_question(it, r)
    assert not q["greedy_ok"] and q["accepted"] == 0 and q["budget_hits"] == 8


def test_rule_selects_first_qualifying_band(items, tmp_path, capsys, monkeypatch):
    qs = tmp_path / "q.jsonl"
    rows = [dict(items[0], band="A"), dict(items[1], band="A"), dict(items[2], band="B"), dict(items[3], band="B")]
    qs.write_text("".join(json.dumps(r) + "\n" for r in rows))
    wrong = "answer(Y) :- q1(Y).\n#show answer/1.\n"
    out = tmp_path / "o.jsonl"
    recs = [rec(rows[0], rows[0]["G"], [rows[0]["G"]] * 8), rec(rows[1], rows[1]["G"], [rows[1]["G"]] * 8),  # band A: greedy 1.0
            rec(rows[2], wrong, [wrong] * 7 + [rows[2]["G"]]), rec(rows[3], wrong, [wrong] * 8)]  # band B: greedy 0, hit 0.5
    out.write_text("".join(json.dumps(r) + "\n" for r in recs))
    monkeypatch.setattr("sys.argv", ["x", str(qs), str(out), "--bands", "A,B"])
    P3.main()
    res = json.loads(capsys.readouterr().out)
    assert res["bands"]["A"]["qualifies"] is False and res["bands"]["B"]["qualifies"] is True
    assert res["selected_band"] == "B"
    assert res["by_band_and_seed"]["B"]["0"]["learnable_share"] == 0.5


def test_p7_check_pass_and_fail():
    pub = {"sets": {"testI": {"n": 2, "solved": {"none": 1, "rep": 2}, "budget_hits": 0,
                              "items": [{"id": "a", "gen": "x"}, {"id": "b", "gen": "y"}]}}}
    assert P7.check(json.loads(json.dumps(pub)), pub)["pass"]
    bad = json.loads(json.dumps(pub))
    bad["sets"]["testI"]["solved"]["rep"] = 1
    assert not P7.check(bad, pub)["pass"]
    gen = json.loads(json.dumps(pub))
    gen["sets"]["testI"]["items"][1]["gen"] = "z"  # counts equal, but 1 of 2 programs differ: 50 % < 99 %
    r = P7.check(gen, pub)
    assert not r["pass"] and r["same_gen_share"] == 0.5
