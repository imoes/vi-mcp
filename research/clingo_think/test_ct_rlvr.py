"""Tests for ct_rlvr.py (PREREG_CT_Z12_RLVR draft): rewards on a real item, the R draw, GRPO advantages, the signal check, the
collapse monitor, pass@k and the §7 classification. Run: python -m pytest -q test_ct_rlvr.py"""
import json
import math
import random
from pathlib import Path

import pytest

import ct_rlvr as R

DATA = Path.home() / "Dev/data/ct/z12_l1/data/train_items.jsonl"


@pytest.fixture(scope="module")
def item():
    if not DATA.exists():
        pytest.skip("no Z12 L1 data on this host")
    with DATA.open() as f:
        return json.loads(f.readline())


def test_reward_v_gold_and_wrong(item):
    assert R.reward_v(item, item["G"]) == 1
    other = next(f"e{i}" for i in range(1, 13) if f"e{i}" != item["answer"])
    assert R.reward_v(item, f"answer({other}).") == 0
    assert R.reward_v(item, "answer(X) :- this is not clingo") == 0


def test_reward_f_parses_and_defines_answer(item):
    assert R.reward_f(item, item["G"]) == 1
    assert R.reward_f(item, "foo(X) :- p1(X,Y).") == 0          # no answer/1
    assert R.reward_f(item, "answer(X) :- p1(X,Y") == 0         # clingo error
    other = next(f"e{i}" for i in range(1, 13) if f"e{i}" != item["answer"])
    assert R.reward_f(item, f"answer({other}).") == 1            # format only, wrong answer


def test_hard_coded_answer_is_a_hack_not_semantic(item):
    """Pennino Fig. 3 analogue: asserting the gold answer passes the item-only check but fails the 20 fact sets, so the amended V
    (07.12.2026, semantic) pays 0 for it"""
    hard = f"answer({item['answer']})."
    assert R.hacked(item, hard) and R.reward_item(item, hard) == 1 and R.reward_v(item, hard) == 0
    assert not R.hacked(item, item["G"]) and R.reward_v(item, item["G"]) == 1


def test_reward_r_is_seeded_balanced_and_content_independent():
    draws = [R.reward_r(0, s, p, j) for s in range(50) for p in range(8) for j in range(8)]
    assert draws == [R.reward_r(0, s, p, j) for s in range(50) for p in range(8) for j in range(8)]
    assert abs(sum(draws) / len(draws) - 0.5) < 0.03
    assert draws != [R.reward_r(1, s, p, j) for s in range(50) for p in range(8) for j in range(8)]


def test_advantages():
    assert R.advantages([1, 1, 1, 1]) == [0.0] * 4
    a = R.advantages([1, 0, 0, 0])
    assert a[0] > 0 > a[1] and math.isclose(sum(a), 0, abs_tol=1e-12)


def test_signal_check():
    assert R.mixed_share([[0, 1], [1, 1], [0, 0], [1, 0]]) == 0.5
    assert R.signal_ok([[0, 1]] * 3 + [[1, 1]] * 7)
    assert not R.signal_ok([[0, 1]] * 2 + [[1, 1]] * 8)


def test_draw_prompts_seeded():
    xs = list(range(1000))
    assert R.draw_prompts(xs, 10) == R.draw_prompts(xs, 10) and len(set(R.draw_prompts(xs, 10))) == 10


def test_collapse_monitor():
    m = R.CollapseMonitor()
    assert [m.update(x) for x in (100, 60, 40, 45, 49)] == [False, False, False, False, True]
    m = R.CollapseMonitor()
    assert not any(m.update(x) for x in (100, 40, 45, 60, 40, 45))


def test_pass_at_k_matches_definition():
    assert R.pass_at_k(128, 0, 64) == 0.0
    assert R.pass_at_k(128, 128, 1) == 1.0
    assert math.isclose(R.pass_at_k(10, 3, 1), 0.3)
    # brute force: probability that a random k-subset of n contains at least one of c correct
    n, c, k = 8, 2, 3
    rnd = random.Random(0)
    hits = sum(any(i < c for i in rnd.sample(range(n), k)) for _ in range(200_000)) / 200_000
    assert abs(R.pass_at_k(n, c, k) - hits) < 0.005
    with pytest.raises(ValueError):
        R.pass_at_k(8, 1, 9)


def test_solvable_table_and_classify():
    start = [0] * 50 + [5] * 50
    assert R.solvable_table(start, [3] * 100) == {"both": 50, "only_start": 0, "only_ckpt": 50, "neither": 0}
    assert R.classify(start, [3] * 100, 128, reps=2000) == "expansion"
    sharp = [0] * 50 + [120] * 50          # same solvable set, much higher pass@1 where solvable
    assert R.classify(start, sharp, 128, reps=2000) == "sharpening"
    assert R.classify(start, start, 128, reps=2000) == "no change"


def test_train_reward_wrappers_on_trl_style_kwargs(item):
    """ct_rlvr_train.make_rewards with the kwargs TRL 1.18 passes (columns as lists, trainer_state, log_metric)"""
    import types
    import ct_rlvr_train as T
    other = next(f"e{i}" for i in range(1, 13) if f"e{i}" != item["answer"])
    comps = [item["G"], f"answer({other}).", f"answer({item['answer']}).", "answer(X) :- p1(X"]
    kw = {k: [item[k]] * 4 for k in ("facts_prog", "answer", "rules", "G", "id")}
    kw["trainer_state"] = types.SimpleNamespace(global_step=3)
    logged = []
    kw["log_metric"] = lambda name, value: logged.append((name, value))
    v, hack = T.make_rewards("V", 0)
    assert v(comps, **kw) == [1.0, 0.0, 0.0, 0.0]                      # amended V: the hard-coded answer gets 0
    assert v.item_monitor(comps, **kw) == [1.0, 0.0, 1.0, 0.0]         # the item-only verdict, logged
    f, _ = T.make_rewards("F", 0)
    assert f(comps, **kw) == [1.0, 1.0, 1.0, 0.0]
    r, _ = T.make_rewards("R", 0)
    assert r(comps, **kw) == [float(R.reward_r(0, 3, item["id"], i)) for i in range(4)]
    assert hack(comps, **kw) == [0.0] * 4 and ("hack_rate", 0.25) in logged
    assert all(v == 0.0 for name, v in logged if name == "truncation_rate")  # no completion_ids given: nothing truncated


def test_truncated_completion_gets_zero_in_every_arm_and_is_logged(item):
    """coordinator 06.12: a completion that hits the cap gets reward 0 in every arm, and the truncation rate is logged"""
    import types
    import ct_rlvr_train as T
    eos = frozenset({151645})
    comps = [item["G"], item["G"]]
    ids = [[1] * 10 + [151645], [1] * T.BUDGET]          # the second one hit the cap without an end token
    kw = {k: [item[k]] * 2 for k in ("facts_prog", "answer", "rules", "G", "id")}
    kw["trainer_state"] = types.SimpleNamespace(global_step=0)
    kw["completion_ids"] = ids
    for arm in ("V", "F", "R"):
        logged = []
        kw["log_metric"] = lambda name, value, _l=logged: _l.append((name, value))
        fn, _ = T.make_rewards(arm, 0, eos)
        out = fn(comps, **kw)
        assert out[1] == 0.0, arm
        assert ("truncation_rate", 0.5) in logged, arm
    v, _ = T.make_rewards("V", 0, eos)
    assert v(comps, **kw)[0] == 1.0
    assert not T.truncated([1] * (T.BUDGET - 1) + [151645], eos) and T.truncated([1] * T.BUDGET, eos)


def test_r_arm_writes_r_v_pairs_for_the_content_check(item, tmp_path):
    """§8: the R arm logs (R reward, V verdict) per sample, so the reward-content correlation can be computed after a run"""
    import types
    import ct_rlvr_train as T
    other = next(f"e{i}" for i in range(1, 13) if f"e{i}" != item["answer"])
    comps = [item["G"], f"answer({other})."]
    kw = {k: [item[k]] * 2 for k in ("facts_prog", "answer", "rules", "G", "id")}
    kw["trainer_state"] = types.SimpleNamespace(global_step=5)
    p = tmp_path / "pairs.jsonl"
    r, _ = T.make_rewards("R", 0, pairs_path=p)
    out = r(comps, **kw)
    rows = [json.loads(x) for x in p.read_text().splitlines()]
    assert [x["v"] for x in rows] == [1.0, 0.0] and [x["item"] for x in rows] == [1.0, 0.0]
    assert [x["r"] for x in rows] == out and all(x["step"] == 5 for x in rows)


def test_fresh_items_are_deeper_train_worded_and_overlap_checked(tmp_path):
    """z12_rlvr_fresh: depth-4 items by code, train pool wording, and the overlap check drops a planted duplicate"""
    import z12_rlvr_fresh as F
    import z12_l1_data as L
    pool_p = Path.home() / "Dev/data/ct/z12_l1/pool.json"
    if not pool_p.exists():
        pytest.skip("no Z12 L1 pool on this host")
    pools = L.train_pools(json.loads(pool_p.read_text()))
    items, dropped = F.generate([4], 3, pools, {})
    assert len(items) == 3 and all(it["depth"] == 4 and it["id"].startswith("rlvr-fresh-D4-") for it in items)
    again, _ = F.generate([4], 3, pools, {})
    assert [x["problem"] for x in again] == [x["problem"] for x in items]          # seeded
    forbid = {k: "testX.jsonl" for k in F.keys(items[0]) if k[0] == "facts"}     # plant item 0's facts as a test key
    items2, dropped2 = F.generate([4], 3, pools, forbid)
    assert items[0]["facts_prog"] not in [x["facts_prog"] for x in items2] and dropped2.get("facts:testX.jsonl") == 1
