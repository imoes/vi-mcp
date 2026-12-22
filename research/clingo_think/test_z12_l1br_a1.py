"""Tests of the repair's Amendment 1 (no model): the top-up loop with a fake writer."""
import json
from pathlib import Path

import pytest

import z12_l1_a2 as A2
import z12_l1b_pool as PO
import z12_l1br as R
import z12_l1br_a1 as A

B = Path.home() / "Dev/data/ct/z12_l1b"
pytestmark = pytest.mark.skipif(not (B / "pool.json").exists(), reason="needs the lever 1b data")
OLD = A2.train_wordings()
BASE = json.loads((B / "pool.json").read_text())["slots"]
TWIN = {"union": "join", "filter": "neg", "join": "union", "neg": "filter"}


def writer(log, per_frame, words_of):
    """a fake generation run: per_frame sentences per frame, made from the words of words_of(slot, n)"""
    def gen(n, words, cand, w_r, w_a1, out, url, model):
        log.append((n, words))
        slots = {s: {f: {"kept": [{"s": f"{words_of(s, n)} zz{n}{'abcdefghij'[k]} {f} {{A}} {{R}}"} for k in range(per_frame)], "done": True} for f in PO.FRAMES} for s in words}
        Path(out).write_text(json.dumps({"slots": slots}))
    return gen


def run(tmp_path, gen):
    rc = A.build(None, None, B / "pool.json", tmp_path, "", "", gen=gen)
    return rc, json.loads((tmp_path / "pool.json").read_text())


def test_gather_drops_the_four_and_keeps_the_rest():
    pool, dropped = A.gather(BASE, [], OLD)
    n = lambda p: sum(len(x) for fr in p.values() for x in fr.values())  # noqa: E731
    assert len(dropped) == 4 and n(pool) == n(BASE) - 4 and not pool["union"]


def test_no_round_when_nothing_is_short(tmp_path):
    allw = " ".join(sorted(R.CLOSED))
    log = []
    rc, p = run(tmp_path, writer(log, 5, lambda s, n: allw if s in ("union", "filter") else "x"))
    short_first = p["rounds"][0]["short"]
    assert (rc == 0) == (not p["stop"]) and len(p["rounds"]) == len(log) and (len(log) == 1) == (not short_first)


def test_rounds_ask_the_short_slot_and_its_pair_and_end_after_three(tmp_path):
    log = []
    rc, p = run(tmp_path, writer(log, 5, lambda s, n: "beneath" if s in ("join", "neg") else "x"))  # no shared connector, ever
    assert rc == 3 and p["stop"] and len(log) == 1 + A.ROUNDS
    assert set(log[0][1]) == {"filter", "union"}
    for _, w in log[1:]:
        assert all(TWIN.get(s) in w for s in w if s in TWIN)
    assert log[1][1]["filter"] and "precisely" in log[1][1]["filter"]  # asked to use neg's connectors
    with pytest.raises(AssertionError):
        R.cmd_data(tmp_path, tmp_path / "pool.json", tmp_path / "o")


def test_top_up_can_rescue(tmp_path):
    log, allw = [], " ".join(sorted(R.CLOSED))
    rc, p = run(tmp_path, writer(log, 5, lambda s, n: "x" if n == 0 else (allw if s in ("union", "filter") else "x")))
    assert 1 < len(log) <= 4 and len(p["rounds"]) == len(log)
    assert not [w for v in p["one-sided after (sequences, reported only)"].values() for w in v if " " not in w]


def test_resume_uses_the_stored_files(tmp_path):
    log = []
    run(tmp_path, writer(log, 5, lambda s, n: "x"))
    a = (tmp_path / "pool.json").read_bytes(); (tmp_path / "pool.json").unlink()

    def never(*x):
        raise AssertionError("a stored round was asked again")
    run(tmp_path, never)
    assert (tmp_path / "pool.json").read_bytes() == a


def test_generate_patches(tmp_path, monkeypatch):
    for w, s in (("r", ("filter", "union")), ("a", ("plain", "join", "inv", "neg", "target"))):
        (tmp_path / w).mkdir(); (tmp_path / w / "kept.json").write_text(json.dumps({"slots": {x: ["{A} blue whale {R}"] for x in s}}))
    seen = {}

    def fake(w, out, url, model):
        ban, norm, held = PO.prepare(w)
        seen.update(slots=set(ban), prompt=PO.gen_prompt("join", "active", held), plain=A._gen_prompt("join", "active", held), seed=A.T.seed("pool", "join", "active", 0),
                    verify=A.T.seed("verify", "join", "x"), dup=PO.why_drop("join", BASE["join"]["active"][0], ban["join"], norm["join"], held, set()),
                    tri=PO.why_drop("join", "Wherever {A} leads into a lamp and {B} follows, the {R} is there.", ban["join"], norm["join"], held, set()))
    for m, k in ((PO, "cmd_run"), (PO, "prepare"), (PO, "why_drop"), (PO, "gen_prompt"), (A.T, "seed")):
        monkeypatch.setattr(m, k, fake if k == "cmd_run" else getattr(m, k))
    A.generate(2, {"join": ["such", "which"], "union": []}, BASE, tmp_path / "r", tmp_path / "a", tmp_path / "x", "", "")
    assert seen["slots"] == {"join", "union"} and seen["prompt"] == seen["plain"] + "\n\nWhere it fits naturally, use one or more of these words: such, which."
    assert seen["seed"] == A._seed("top2", "pool", "join", "active", 0) and seen["verify"] == A._seed("verify", "join", "x")
    assert seen["dup"] == "duplicate" and "wherever # leads" in seen["tri"]
