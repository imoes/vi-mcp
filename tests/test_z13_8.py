"""Z13-8 unit tests (PREREG_Z13_8), synthetic data only."""
import random
import sys
from collections import Counter
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import z13_8_assign as A  # noqa: E402
import z13_8_count as C  # noqa: E402

UNITS = ["nginx", "ssh", "cron"]
IMAGES = ["nginx", "nginx:alpine", "proj/nginx", "reg.example:443/proj/nginx:main", "redis", "team/cron:1"]


def run(items):
    ctrl = Counter({"items": 0, "subset_fail": 0, "no_slash_identical_fail": 0, "equiv_prefix_items": 0,
                    "equiv_prefix_kept_fail": 0})
    per, cost = C.count(items, UNITS, IMAGES, ctrl, {i: "S" for i, _q, _g in items})
    return per["S"], cost, ctrl


def test_slots_are_typed():
    s = C.slots(['goal(with_image,"h1","nginx").', 'goal(node_os,"redis",none).', 'goal(absent_unit,"h1","ssh").'])
    assert s == {"image": {"nginx", "redis"}, "unit": {"ssh"}}


def test_unit_drop_is_not_cost_when_gold_names_the_same_string_as_image():
    # "proj/nginx" drops the unit nginx and the bare image nginx; the gold names the path image: clean.
    per, cost, _ = run([("q1", "vms with proj/nginx", ['goal(with_image,"h1","proj/nginx").'])])
    assert per["items_with_unit_drop"] == 1 and per["clean"] == 1 and not cost
    # gold names the bare IMAGE nginx: cost through the image slot only
    per, cost, _ = run([("q2", "vms with proj/nginx", ['goal(with_image,"h1","nginx").'])])
    assert per["cost"] == 1 and cost[0]["kinds"] == ["image"]


def test_unit_cost_through_unit_slot():
    per, cost, _ = run([("q3", "vms without team/cron", ['goal(absent_unit,"h1","cron").'])])
    assert per["cost"] == 1 and cost[0]["kinds"] == ["unit"] and cost[0]["prefix_shape"] == ["project_path"]


def test_no_drop_without_slash_and_controls_hold():
    per, cost, ctrl = run([("q4", "vms with nginx alpine", ['goal(with_image,"h1","nginx:alpine").']),
                           ("q5", "vms with library/nginx", ['goal(with_image,"h1","nginx").'])])
    assert per.get("items_with_drop", 0) == 0 and not cost
    assert ctrl["subset_fail"] == 0 and ctrl["no_slash_identical_fail"] == 0
    assert ctrl["equiv_prefix_items"] == 1 and ctrl["equiv_prefix_kept_fail"] == 0


def test_cp_upper_zero():
    assert C.cp_upper_zero(60) == pytest.approx(0.0487, abs=1e-4)
    assert C.cp_upper_zero(30) == pytest.approx(0.0950, abs=1e-4)
    assert C.cp_upper_zero(0) is None


def test_repo_and_exposure():
    assert A.repo("reg.example:443/proj/nginx:main") == "reg.example:443/proj/nginx"
    assert A.repo("reg.example:443/proj/nginx") == "reg.example:443/proj/nginx"

    class K:
        units = {"h1": ["nginx", "ssh"], "h2": ["cron"]}

        def known_images(self):
            return frozenset(IMAGES)

    ex = A.exposure(K())
    assert ex["bare"] == {"nginx", "nginx:alpine"}
    assert ex["unit"] == {"nginx", "cron"}          # cron is the last segment of team/cron:1
    assert ex["paths"] == {"proj/nginx", "reg.example:443/proj/nginx:main", "team/cron:1"}
    assert ex["paths_unit"] == ex["paths"]


def test_draw_uses_each_pair_at_most_once_per_language():
    by = {"n1": {("n1", "a"), ("n1", "b")}, "n2": {("n2", "c")}}
    d = A.draw(by, 6, random.Random(1))
    assert len(d) == 6 and Counter(l for _p, l in d) == {"de": 3, "en": 3}
    assert max(Counter(d).values()) == 1          # no (pair, language) twice
    with pytest.raises(SystemExit):
        A.draw(by, 7, random.Random(1))


def test_atom_regex_rejects_garbage():
    assert C.slots(["goal(with_image,h1,nginx)", "nonsense"]) == {"image": set(), "unit": set()}


def test_split_verdict():
    base = {"image_cost": 0, "unit_cost": 0, "items_with_image_drop": 60, "unit_slot_items_with_unit_drop": 10}
    assert C.verdict(base, False)["consequence"] == "one rule for all entries cleared for a model test"
    v = C.verdict(dict(base, unit_slot_items_with_unit_drop=3), False)
    assert v["image"] == "PASS" and v["unit"].startswith("NO DECISION (unit_slot_items_with_unit_drop 3")
    assert v["consequence"] == "cleared for images only; units keep the old boundary"
    assert C.verdict(dict(base, unit_cost=1), False)["consequence"] == "not cleared"
    assert C.verdict(dict(base, image_cost=1), False)["image"] == "FAIL"
    assert C.verdict(dict(base, items_with_image_drop=59), False)["consequence"] == "not cleared (image verdict undecided)"
    assert C.verdict(base, True)["image"] == "FAIL"


def test_unit_drops_only_in_P_give_unit_no_decision():
    # 12 path-image items (no unit slot) each drop the unit nginx: clean by slot, not counted for the unit verdict
    items = [(f"q{i}", "vms with proj/nginx", ['goal(with_image,"h1","proj/nginx").']) for i in range(12)]
    ctrl = Counter({"items": 0, "subset_fail": 0, "no_slash_identical_fail": 0, "equiv_prefix_items": 0,
                    "equiv_prefix_kept_fail": 0})
    per, _cost = C.count(items, UNITS, IMAGES, ctrl, {i: "P" for i, _q, _g in items})
    p = per["P"]
    assert p["items_with_unit_drop"] == 12 and p["unit_drop_outside_unit_slot_clean_by_slot"] == 12
    assert p.get("unit_slot_items_with_unit_drop", 0) == 0
    assert C.verdict(p, False)["unit"].startswith("NO DECISION (unit_slot_items_with_unit_drop 0")
