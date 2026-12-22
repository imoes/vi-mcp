"""Amendment 2 of PREREG_CT_EI_A: pins of the new seeds, the cap rule, the stack check."""
import json

import run_ei_a1_3060 as R
import run_ei_a2_seeds_3060 as S


def test_cap_keeps_lowest_seed_numbers():
    assert R.cap_eligible([19, 3, 12, 0, 1, 2, 4, 5, 6, 7, 8, 9, 10]) == [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]
    assert R.cap_eligible([15, 1, 9]) == [1, 9, 15]
    assert R.cap_eligible([]) == []


def test_pin_frozen_seeds_and_seeds_file(tmp_path, monkeypatch):
    monkeypatch.setattr(R, "OUT", tmp_path)
    assert R.pin(0) == R.PINS[0]
    assert R.pin(12) is None  # no seeds_a2.json yet: unpinned, never used
    (tmp_path / "seeds_a2.json").write_text(json.dumps({"seeds": {"12": {"sha256": "ab" * 32}}}))
    assert R.pin(12) == "ab" * 32
    assert R.pin(13) is None
    assert R.pin(3) == R.PINS[3]  # the file never overrides a frozen pin


def test_stack_diffs_pass_and_fail():
    ref = S.G_S0_LOSSES
    same = [[s, v] for s, v in ref.items()]
    assert all(d == 0 for d in S.stack_diffs(same).values())
    off = [[0, ref[0]], [100, ref[100] + 0.06], [200, ref[200]]]
    d = S.stack_diffs(off)
    assert d[100] > S.STACK_TOL and d[0] == 0
    missing = [[0, ref[0]], [100, ref[100]]]
    assert S.stack_diffs(missing)[200] == float("inf")


def test_recipe_constants():
    assert S.STEPS == 5000 and S.NEW_SEEDS == tuple(range(10, 20))
    assert not set(S.NEW_SEEDS) & set(R.PINS)
    assert R.MAX_SEEDS == 10 and R.MIN_ELIGIBLE == 3 and R.ELIG_MAX == 0.90
