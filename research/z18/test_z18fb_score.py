"""Tests for z18fb_score.py (PREREG_Z18FB.md §4-§6): gate boundaries, missing and partial files, routing, verdict rows.
Synthetic slot outputs only; the frozen solver decides every line."""
import json
import sys
from hashlib import sha256
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18fb_score as FS        # noqa: E402

N = 12
RIGHT, WRONG, INCONS = ("p(a)", "p(a)"), ("p(a)", "q(a)"), ("p(a) ∧ ¬p(a)", "q(a)")   # gold is True for every item


def dump(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


INT_IDS = False      # the real medium items carry integer ids (0..499); every test runs with string and with integer ids


def iid(i):
    return i if INT_IDS else f"m{i}"


def ids():
    return [iid(i) for i in range(N)]


def item(i):
    return {"id": iid(i), "sentences": [f"Sentence {i}."], "statement": f"Statement {i}."}


@pytest.fixture(params=["str_ids", "int_ids"])
def world(tmp_path, monkeypatch, request):
    """data dir with the baseline right on items 0, 1 only; an fb build; an empty slot out/ with a preflight."""
    monkeypatch.setitem(globals(), "INT_IDS", request.param == "int_ids")
    data, build, out = tmp_path / "data", tmp_path / "build", tmp_path / "out"
    dump(data / "kit/items/items_medium.jsonl", [item(i) for i in range(N)])
    dump(data / "step3/gold_medium.jsonl", [{"id": iid(i), "gold": "True"} for i in range(N)])
    fol = []
    for i in range(N):
        prem, concl = RIGHT if i < 2 else WRONG
        fol += [{"key": f"Sentence {i}.", "raw": prem, "end": "stop"}, {"key": f"Statement {i}.", "raw": concl, "end": "stop"}]
    pins = {}
    for s in FS.SEEDS:
        p = data / f"main/rerun/final/fol_R1.7_s{s}.jsonl"
        dump(p, fol)
        pins[s] = sha256(p.read_bytes()).hexdigest()
    monkeypatch.setattr(FS, "BASELINE_PINS", pins)
    dump(build / "v_items_medium.jsonl", [dict(item(i), testable=True, partner=iid((i + 1) % N), v_prompt="x") for i in range(N)])
    (out).mkdir()
    (out / "lstar.json").write_text(json.dumps({"runs": [{"total_len": 1000, "oom": True}]}), encoding="utf-8")
    return data, build, out


def write_seed(out, s, outcomes, prefix="W", files=("vocab", "items", "reader"), infra=()):
    """outcomes: per item one of RIGHT, WRONG, INCONS, or None (no written inventory: writer_unparsed)."""
    if "vocab" in files:
        dump(out / f"vocab_V_s{s}.jsonl", [dict({"key": iid(i), "raw": "Predicates: p/1 | Constants: a", "end": "stop"},
                                                **({"oom": True, "oom_total_len": 10} if i in infra else {}))
                                           for i in range(N)])
    name = "w" if prefix == "W" else "wother"
    if "items" in files:
        dump(out / f"{name}_s{s}_medium.jsonl", [dict(item(i), testable=True, inv="Predicates: p/1\nConstants: a")
                                                for i, o in enumerate(outcomes) if o is not None])
    if "reader" in files:
        rows = []
        for i, o in enumerate(outcomes):
            if o is not None:
                rows += [{"key": f"{iid(i)}#0", "raw": o[0], "end": "stop"}, {"key": f"{iid(i)}#1", "raw": o[1], "end": "stop"}]
        dump(out / f"inv_{'W' if prefix == 'W' else 'Wother'}_s{s}.jsonl", rows)


def all_seeds(out, outcomes):
    for s in FS.SEEDS:
        write_seed(out, s, outcomes)


# ------------------------------------------------------------------------------------------------------------ gate
def test_gate_testable_when_everything_is_there(world):
    data, build, out = world
    all_seeds(out, [RIGHT] * N)
    res = FS.score(out, build, data)
    assert res["gate"]["gate"] == "TESTABLE" and res["gate"]["reasons"] == []


def test_missing_preflight_is_not_testable(world):
    data, build, out = world
    all_seeds(out, [RIGHT] * N)
    (out / "lstar.json").unlink()
    res = FS.score(out, build, data)
    assert res["gate"]["gate"] == "NOT TESTABLE" and res["verdict"] == "NOT TESTABLE"
    assert "preflight L* missing" in res["gate"]["reasons"]


def test_baseline_pin_mismatch_is_not_testable(world, monkeypatch):
    data, build, out = world
    all_seeds(out, [RIGHT] * N)
    monkeypatch.setitem(FS.BASELINE_PINS, 3, "0" * 64)
    res = FS.score(out, build, data)
    assert res["verdict"] == "NOT TESTABLE"
    assert any("s3" in r for r in res["gate"]["reasons"])


@pytest.mark.parametrize("files, what", [(("items", "reader"), "vocab V output is missing"),
                                         (("vocab", "reader"), "W item file output is missing"),
                                         (("vocab", "items"), "W reader output is missing")])
def test_missing_verdict_file_is_not_testable(world, files, what):
    data, build, out = world
    all_seeds(out, [RIGHT] * N)
    for f in out.glob("*_s2*"):
        f.unlink()
    write_seed(out, 2, [RIGHT] * N, files=files)
    res = FS.score(out, build, data)
    assert res["verdict"] == "NOT TESTABLE"
    assert f"seed 2: {what}" in res["gate"]["reasons"]


def test_partial_vocab_and_partial_reader_are_not_testable(world):
    data, build, out = world
    all_seeds(out, [RIGHT] * N)
    rows = (out / "vocab_V_s1.jsonl").read_text(encoding="utf-8").splitlines()
    (out / "vocab_V_s1.jsonl").write_text("\n".join(rows[:-1]) + "\n", encoding="utf-8")
    rows = (out / "inv_W_s3.jsonl").read_text(encoding="utf-8").splitlines()
    (out / "inv_W_s3.jsonl").write_text("\n".join(rows[:-1]) + "\n", encoding="utf-8")
    res = FS.score(out, build, data)
    assert "seed 1: vocab V output is partial" in res["gate"]["reasons"]
    assert "seed 3: W reader output is partial" in res["gate"]["reasons"]
    assert res["verdict"] == "NOT TESTABLE"


@pytest.mark.parametrize("n_infra, gate", [(5, "TESTABLE"), (6, "NOT TESTABLE")])
def test_infra_boundary(world, n_infra, gate):
    data, build, out = world
    all_seeds(out, [RIGHT] * N)
    write_seed(out, 2, [RIGHT] * N, infra=set(range(n_infra)))
    res = FS.score(out, build, data)
    assert res["gate"]["seeds"]["2"]["gate_infra_items"] == n_infra
    assert res["gate"]["gate"] == gate


def test_long_oom_does_not_gate(world):
    data, build, out = world
    all_seeds(out, [RIGHT] * N)
    rows = [json.loads(x) for x in (out / "vocab_V_s1.jsonl").read_text(encoding="utf-8").splitlines()]
    for r in rows:
        r.update(oom=True, oom_total_len=950)          # >= 0.9 * L* = 900: a genuine runaway, not infrastructure
    dump(out / "vocab_V_s1.jsonl", rows)
    res = FS.score(out, build, data)
    assert res["gate"]["gate"] == "TESTABLE"
    assert res["gate"]["seeds"]["1"]["oom"]["vocab_V"]["long"] == N


# ------------------------------------------------------------------------------------------------------------ W-other never gates
def test_missing_and_partial_w_other_never_change_the_verdict(world):
    data, build, out = world
    all_seeds(out, [RIGHT] * N)
    ref = FS.score(out, build, data)
    write_seed(out, 1, [RIGHT] * N, prefix="Wother", files=("items", "reader"))
    write_seed(out, 2, [RIGHT] * N, prefix="Wother", files=("items", "reader"))
    rows = (out / "inv_Wother_s2.jsonl").read_text(encoding="utf-8").splitlines()
    (out / "inv_Wother_s2.jsonl").write_text("\n".join(rows[:5]) + "\n", encoding="utf-8")
    res = FS.score(out, build, data)
    assert res["verdict"] == ref["verdict"] == "SUPPORTED"
    assert res["fallback_vs_baseline"] == ref["fallback_vs_baseline"]
    assert res["seeds"]["1"]["W_other"]["used"] is True
    assert res["seeds"]["2"]["W_other"] == {"state": "partial", "rows": 5, "expected": 2 * N, "missing_keys": 2 * N - 5,
                                           "unexpected_keys": 0, "used": False}
    assert res["seeds"]["3"]["W_other"]["state"] == "missing" and res["seeds"]["3"]["W_other"]["used"] is False


# ------------------------------------------------------------------------------------------------------------ fallback and verdict
def test_routing_takes_the_comparators_answer_on_inconsistent_items_only(world):
    data, build, out = world
    # m0 inconsistent (baseline right there), m2 inconsistent (baseline wrong), m3 unparsed inventory (wrong, never routed)
    outcomes = [INCONS, RIGHT, INCONS, None] + [RIGHT] * 4 + [WRONG] * 4
    all_seeds(out, outcomes)
    res = FS.score(out, build, data)
    fb = res["seeds"]["2"]["fallback"]
    assert fb["routed_to_baseline"] == 2 and fb["routed_baseline_correct"] == 1
    assert fb["correct"] == 5                            # W alone: m1, m4..m7
    assert fb["fallback_correct"] == 6                   # + m0 from the baseline
    assert res["seeds"]["2"]["W"]["failures"] == {"inconsistent": 2, "writer_unparsed": 1}
    assert res["fallback_vs_baseline"] == {"n": N, "a_correct": 6, "b_correct": 2, "a_only": 4, "b_only": 0,
                                           "p_one_sided": 1 / 16}
    assert res["verdict"] == "NOT SHOWN"


def test_supported_and_deciding_seed_is_the_median_fallback(world):
    data, build, out = world
    write_seed(out, 1, [RIGHT] * 9 + [WRONG] * 3)       # 9
    write_seed(out, 2, [RIGHT] * N)                      # 12
    write_seed(out, 3, [RIGHT] * 7 + [WRONG] * 5)       # 7: a_only 5, p = 1/32
    res = FS.score(out, build, data)
    assert res["deciding_seed"] == 1
    assert res["fallback_vs_baseline"]["a_correct"] == 9 and res["fallback_vs_baseline"]["p_one_sided"] == 1 / 128
    assert res["verdict"] == "SUPPORTED"
    assert res["robustness"] == "stable over seeds"
    assert res["baseline"]["deciding_seed"] == 2 and res["baseline"]["seeds"]["2"]["correct"] == 2


def test_robustness_median_only(world):
    data, build, out = world
    write_seed(out, 1, [RIGHT] * 9 + [WRONG] * 3)
    write_seed(out, 2, [RIGHT] * N)
    write_seed(out, 3, [RIGHT] * 5 + [WRONG] * 7)       # a_only 3: p = 1/8
    res = FS.score(out, build, data)
    assert res["verdict"] == "SUPPORTED" and res["robustness"] == "median only"


def test_falsified_on_a_tie(world):
    data, build, out = world
    all_seeds(out, [RIGHT] * 2 + [WRONG] * 10)
    res = FS.score(out, build, data)
    assert res["fallback_vs_baseline"]["a_correct"] == res["fallback_vs_baseline"]["b_correct"] == 2
    assert res["verdict"] == "FALSIFIED"


@pytest.mark.parametrize("gate_ok, a, b, p, want", [(False, 9, 2, 0.001, "NOT TESTABLE"), (True, 2, 2, 1.0, "FALSIFIED"),
                                                     (True, 1, 2, 1.0, "FALSIFIED"), (True, 3, 2, 0.05, "NOT SHOWN"),
                                                     (True, 3, 2, 0.0499, "SUPPORTED")])
def test_verdict_table(gate_ok, a, b, p, want):
    assert FS.verdict(gate_ok, {"a_correct": a, "b_correct": b, "p_one_sided": p}) == want
    assert FS.verdict(True, None) == "NOT TESTABLE"


def test_ids_must_match(world):
    data, build, out = world
    all_seeds(out, [RIGHT] * N)
    dump(build / "v_items_medium.jsonl", [dict(item(i), testable=True, partner=None, v_prompt="x") for i in range(1, N)])
    with pytest.raises(SystemExit):
        FS.score(out, build, data)
