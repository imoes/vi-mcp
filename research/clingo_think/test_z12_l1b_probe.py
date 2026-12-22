import json
from pathlib import Path

import pytest

import z12_l1_data as D
import z12_l1b_probe as B

SRC = Path.home() / "Dev/data/ct/z12_l1b/dataT/testD7F4.jsonl"
pytestmark = pytest.mark.skipif(not SRC.exists(), reason="needs the test file")


def sim(p):
    """p(frame, cell) -> share of chains"""
    return {(f, c): {"right": 1 - p(f, c), "chain": p(f, c), "other": 0} for f in range(8) for c in B.CELLS}


@pytest.fixture
def made(tmp_path):
    return B.make(D.rows(SRC), tmp_path / "o")


def test_items(made):
    assert len(made) == 8 * 7 * 20 == len({x["id"] for x in made})
    src = {x["id"]: x for x in D.rows(SRC)}
    for x in made:
        o = src[x["id"].split("-", 3)[3]]
        a, b = o["problem"].split("\n"), x["problem"].split("\n")
        assert len(a) == len(b) and sum(i != j for i, j in zip(a, b)) <= 1
        assert (a == b) == (x["probe"] == [0, "phrase, no link"])
        s = next((j for i, j in zip(a, b) if i != j), "")
        if s:
            kw, kv, link = B.CELLS[x["probe"][1]]
            assert ("wherever" in s.lower(), "leads" in s, " link" in s) == (bool(kw), bool(kv), bool(link)), s
            r = B.union_rule(x)
            assert all(n in s for n in (r["name"], r["a"], r["b"]))


def test_words_are_untrained():
    for arm in ("PR", "PP"):
        for row in D.rows(SRC.parents[1] / f"data/{arm}/train_GR.jsonl"):
            rules = row["prompt"].split("\nRules:\n", 1)[1].split("\n", 1)[1].lower()
            assert "everywhere" not in rules and "points" not in rules


def test_read(made):
    it = made[0]; r = B.union_rule(it); h, a, b = r["name"], r["a"], r["b"]
    assert B.read(it, it["G"]) == "right"
    assert B.read(it, f"{h}(X,Y) :- {a}(X,Z), {b}(Z,Y).") == "chain" == B.read(it, f"{h}(X,Y) :- {b}(X,Z), {a}(Z,Y).")
    assert B.read(it, f"{h}(X,Y) :- {a}(X,Y).") == "other" == B.read(it, "")


@pytest.mark.parametrize("p,want", [
    (lambda f, c: 0.95 * (c.startswith("phrase")), "A, the phrase"),
    (lambda f, c: 0.95 * ("no link" in c), "B, the style"),
    (lambda f, c: 0.95 * (c == "phrase, no link"), "A and B"),
    (lambda f, c: 0.95 * (c in ("phrase, no link", "phrase, link", "no phrase, no link")), "A and B"),
    (lambda f, c: 0.95, "neither"),
    (lambda f, c: 0.95 * (f == 0), "neither"),
    (lambda f, c: 0.5, "void: the failure is not reproduced"),
])
def test_verdict(p, want):
    assert B.verdict(sim(p), sim(lambda f, c: 0.0))["reading"] == want


def test_the_same_effect_in_the_control_does_not_count():
    e = sim(lambda f, c: 0.3 * c.startswith("phrase"))
    assert B.verdict({k: ({"chain": .9} if k == (0, "phrase, no link") else v) for k, v in e.items()}, e)["reading"] == "neither"


def test_score_end_to_end(made, tmp_path, capsys, monkeypatch):
    def f(path, chain):
        rec = []
        for it in made:
            r = B.union_rule(it)
            rec.append({"id": it["id"], "gen": f"{r['name']}(X,Y) :- {r['a']}(X,Z), {r['b']}(Z,Y)." if chain(it["probe"]) else it["G"]})
        path.write_text(json.dumps({"sets": {"testPROBE": {"items": rec}}})); return str(path)
    D.write(tmp_path / "p.jsonl", made)
    monkeypatch.setattr("sys.argv", ["x", "score", str(tmp_path / "p.jsonl"), f(tmp_path / "a", lambda q: q[1].startswith("phrase")), f(tmp_path / "b", lambda q: False)])
    B.main()
    o = json.loads(capsys.readouterr().out)
    assert o["reading"] == "A, the phrase" and o["cells"]["phrase, link"]["GR-P+"]["chain"] == 1
