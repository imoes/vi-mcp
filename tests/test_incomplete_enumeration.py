"""0.74.0: a value that needs every answer set is never formed from a partial enumeration (Codex round 3, checked on the code:
notation._values ignored the result's `complete`, MAX_MODELS = 50 or the time limit can stop the enumeration early)."""
import itertools

import pytest

pytest.importorskip("clingo")

from clingo_object import notation as n  # noqa: E402

PAIRS = "\n".join(f"a{i} <= ~b{i}\nb{i} <= ~a{i}" for i in range(1, 7))  # six independent choices: 64 answer sets > MAX_MODELS


def test_fifty_seen_all_true_and_the_fifty_first_refutes():
    seen = [{"q", f"x{i}"} for i in range(50)]  # every answer set seen holds q; a 51st (unseen) would not
    assert n._values(seen, ["q"], "q <= ~r")["q"] == "true"  # what the old code answered, complete or not
    assert n._values(seen, ["q", "-q", "nothing"], "q <= ~r", complete=False) == {"q": "incomplete", "-q": "incomplete", "nothing": "unknown"}
    assert n._values([{"q"}, set()], ["q"], "q <= ~r", complete=False)["q"] == "undetermined"  # seen to disagree: that stays
    with pytest.raises(n.IncompleteError):
        n.certain_atoms({"models": seen, "map": seen, "complete": False, "map_complete": False})


def test_a_real_enumeration_over_the_limit_never_answers_true():
    for combo in itertools.product("ab", repeat=6):  # q is refuted in exactly one of the 64 answer sets
        body = " & ".join(f"{c}{i + 1}" for i, c in enumerate(combo))
        program, stmts, _ = n.translate_full(f"{PAIRS}\nr <= {body}\nq <= ~r\np <= a1\np <= b1\n")
        r = n.run_program(program, stmts)
        assert len(r["models"]) == n.MAX_MODELS and not r["complete"] and not r["map_complete"]
        v = n.ask_result(r, ["q", "p"])
        assert v["q"] in ("undetermined", "incomplete") and v["p"] == "incomplete"  # p holds in all 64 — but only 50 were seen
        assert n.check_result(r)["vollstaendig"] is False


def test_a_philosophy_verdict_refuses_an_incomplete_run(monkeypatch):
    from clingo_object import philosophy as ph
    pkg = ph.load("kollektiv")
    r = ph.solve(pkg, "line(s, pos, fam_a, x)\nauthor(s, z)\nclosed(s)")
    assert r["vollstaendig"] and ph.evaluate(pkg, "", result=r)["complete"]  # a seed has one answer set per world
    with pytest.raises(n.IncompleteError):
        ph.evaluate(pkg, "", result={**r, "vollstaendig": False})


def test_complete_runs_are_unchanged():
    program, stmts, _ = n.translate_full("p\nq <= p\n")
    r = n.run_program(program, stmts)
    assert r["complete"] and r["map_complete"] and n.ask_result(r, ["q", "z"]) == {"q": "true", "z": "unknown"}
    assert n.certain_atoms(r) >= {"p", "q"}
