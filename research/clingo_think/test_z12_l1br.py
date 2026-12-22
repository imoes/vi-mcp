"""Tests of the repair's code (no model, no GPU; needs the lever 1b data, clingo, numpy)."""
import collections
import json
import re
from pathlib import Path

import pytest

import z12_l1_a2 as A2
import z12_l1_data as D
import z12_l1br as R

C = Path.home() / "Dev/data/ct"
B = C / "z12_l1b"
pytestmark = pytest.mark.skipif(not (B / "pool.json").exists(), reason="needs the lever 1b data")
OLD = A2.train_wordings()
POOL = json.loads((B / "pool.json").read_text())["slots"]


def test_grams():
    g = R.grams("Wherever {A} leads, {R} does not; via {B} and from it.")
    assert {("wherever",), ("wherever", "#"), ("and",), ("from", "it")} <= g
    assert not any({"leads", "not", "via"} & set(x) for x in g)


def test_stage1_pool_would_have_been_flagged_for_wherever():
    f = R.one_sided(POOL, OLD)
    assert ("wherever",) in f["join", "union"] and not f["union", "join"]
    assert len([g for g in f["plain", "inv"] if len(g) == 1]) + len([g for g in f["inv", "plain"] if len(g) == 1]) <= 1


def test_spreading_a_word_removes_the_flag():
    p = {**POOL, "union": {f: [x.replace("{A}", "{A} wherever", 1) for x in ss] for f, ss in POOL["join"].items()}}
    f = R.one_sided(p, OLD)
    assert ("wherever",) not in f["join", "union"] and ("for",) not in f["join", "union"]


def test_settle_ends_and_leaves_none():
    p, log = R.settle(POOL, OLD)
    assert not [g for v in R.one_sided(p, OLD).values() for g in v if len(g) == 1]
    n = lambda q: sum(len(x) for fr in q.values() for x in fr.values())  # noqa: E731
    assert log and n(POOL) - n(p) == len(log) and not any("wherever" in x.lower() for ss in p["join"].values() for x in ss)
    assert all(fr and all(fr.values()) for fr in p.values())


def test_trigrams():
    ban = R.banned_trigrams(OLD)
    assert ("wherever", "#", "leads") in ban
    assert not any(R.trigrams(x) & ban for ss in OLD.values() for x in ss)
    hit = [x for fr in POOL.values() for ss in fr.values() for x in ss if R.trigrams(x) & ban]
    assert len(hit) == 4 and sum("Wherever {A} leads" in x for x in hit) == 2


def fake_pool(tmp_path, stop=()):
    p = {**POOL, **{s: {"x": [f"NEW {w}" for w in OLD[s][:5]]} for s in ("filter", "union")}}
    (tmp_path / "pool.json").write_text(json.dumps({"slots": p, "stop": list(stop)}))
    return tmp_path / "pool.json"


def test_data(tmp_path, capsys):
    src = next((C / "z12_l1").rglob("train_items.jsonl")).parent
    R.cmd_data(src, fake_pool(tmp_path), tmp_path / "o")
    took = json.loads(capsys.readouterr().out)["new sentences per slot"]
    items = {x["id"]: x for x in D.rows(src / "train_items.jsonl")}
    rows, pr = D.rows(tmp_path / "o/P2/train_GR.jsonl"), D.rows(B / "data/PR/train_GR.jsonl")
    new = {s: [x for ss in f.values() for x in ss] for s, f in json.loads((tmp_path / "pool.json").read_text())["slots"].items()}
    pat = {s: re.compile("|".join("(?:" + R.P.PLACEHOLDER.sub(r"[ps]\\d+|q\\d+", re.escape(x).replace(r"\{", "{").replace(r"\}", "}")).replace("[ps]\\d+|q\\d+", r"(?:[pqs]\d+)") + ")"
                                  for x in v)) for s, v in new.items()}
    changed = collections.Counter()
    for a, b in zip(rows, pr, strict=True):
        assert (a["id"], a["target"]) == (b["id"], b["target"])
        for x, y in zip(a["prompt"].split("\n"), b["prompt"].split("\n"), strict=True):
            if x != y:  # every line that is not GR-Pr's is a new sentence
                assert any(r.fullmatch(x) for r in pat.values()), x
                changed[a["id"].endswith("-rep")] += 1
    assert len(rows) == 12000 and set(took) == set(new) and changed[False] == sum(took.values()) and len(items) == 10000
    assert 0.48 < took["target"] / 10000 < 0.52


def test_data_refuses_a_stopped_pool(tmp_path):
    with pytest.raises(AssertionError):
        R.cmd_data(tmp_path, fake_pool(tmp_path, ["join: 3"]), tmp_path / "o")


def counts(f):
    return {(s, i): [f(s, i), 10] for s in ("union", "filter", "inv") for i in range(20)}


def test_harm():
    pr = counts(lambda s, i: 9)
    assert R.harm(counts(lambda s, i: 9), pr)[1:] == ([], [])
    assert R.harm(counts(lambda s, i: 8 if s == "union" else 10), pr)[1:] == ([], [])            # 40 against 20 of 200: exactly the margin
    assert R.harm(counts(lambda s, i: 7 if s == "union" else 10), pr)[1] == ["union"]
    assert R.harm(counts(lambda s, i: 0 if (s, i) in (("union", 3), ("inv", 4)) else 10), pr)[2] == [("inv", 4), ("union", 3)]
    assert R.harm(counts(lambda s, i: 0), counts(lambda s, i: 1))[2] == []                          # already bad in the control


def run(tmp_path, capsys, p2_l1b, broken=0, f4=560):
    l1b = D.rows(B / "dataT/testL1B.jsonl")
    l1br = [{"id": f"r-{s}-{i}-{k}", "l1b": [s, i]} for s in ("filter", "union") for i in range(20) for k in range(10)]
    D.write(tmp_path / "r.jsonl", l1br)
    sets = {n: [{"id": str(i), "none": True, "info": i < ok} for i in range(600)] for n, ok in (("testT7", 600), ("testD7", 600), ("testD7F4", f4))}
    rec = {"testL1B": [{"id": x["id"], "none": p2_l1b(x["l1b"])} for x in l1b],
           "testL1BR": [{"id": x["id"], "none": not (x["l1b"][0] == "union" and x["l1b"][1] < broken)} for x in l1br], **sets}
    w = lambda n, d: (tmp_path / n).write_text(json.dumps({"sets": {k: {"items": v} for k, v in d.items()}})) and str(tmp_path / n)  # noqa: E731
    base = w("b", {"testL1BR": [{"id": x["id"], "none": True} for x in l1br]})
    grp = w("g", {"testD7": sets["testD7"], "testD7F4": [{"id": str(i), "info": i < 566} for i in range(600)]})
    R.cmd_verdict(str(B / "dataT/testL1B.jsonl"), str(tmp_path / "r.jsonl"), w("p", rec), str(B / "stage1/runs/PR_s0/eval.json"), base, grp)
    return json.loads(capsys.readouterr().out)


@pytest.mark.parametrize("kw,want,cond", [
    ({}, "passes", None), ({"broken": 2}, "passes", None), ({"broken": 3}, "ends the lever", "3 at most 2 wordings broken"),
    ({"f4": 553}, "ends the lever", "4 guards"), ({"f4": 554}, "passes", None)])
def test_verdict(tmp_path, capsys, kw, want, cond):
    o = run(tmp_path, capsys, lambda w: True, **kw)
    assert o["verdict"] == want
    if cond:
        assert not o["conditions"][cond]


def test_verdict_needs_the_gain(tmp_path, capsys):
    o = run(tmp_path, capsys, lambda w: w[0] != "inv")
    assert o["verdict"] == "ends the lever" and "inv" in o["slots broken"]


def test_slots():
    assert collections.Counter(x for p in R.PAIRS for x in p) == collections.Counter(R.P.FORMS)
