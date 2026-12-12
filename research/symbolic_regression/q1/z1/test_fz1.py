"""Tests for Z1-F (PREREG_Z1_F.md): fz1_score's pure functions, the outcome order, the bands, fz1_open's stops and gold-freeness."""
import ast
import hashlib
import json
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fz1_open as O  # noqa: E402
import fz1_score as F  # noqa: E402


def test_mean_logits():
    s, e = F.mean_logits([{"start": [1, 2], "end": [0, 3]}, {"start": [3, 4], "end": [2, 1]}])
    assert s == [2, 3] and e == [1, 2]


def test_combine_and_trigger_only_replace():
    s = {"a": "x", "b": "y", "c": ""}
    f = {"a": "X", "b": "Y", "c": "Z"}
    assert F.combine(s, f, {"a": True, "c": True}) == {"a": "X", "b": "y", "c": "Z"}


def test_c_rand_keeps_s_outside_its_draws_and_draws_m():
    s = {str(i): f"s{i}" for i in range(50)}
    f = {str(i): f"f{i}" for i in range(50)}
    out, pick = F.c_rand(s, f, set(s), 7)
    assert len(pick) == 7
    assert all(out[i] == (f[i] if i in pick else s[i]) for i in s)
    assert F.c_rand(s, f, set(s), 7)[1] == pick            # seeded


def test_c_rand_can_keep_s_answer_when_f_agrees():
    s = {"a": "same", "b": "s"}
    f = {"a": "same", "b": "f"}
    out, _ = F.c_rand(s, f, {"a", "b"}, 2)
    assert out["a"] == s["a"]


def test_lines_for_f_only_on_chain():
    s = {"c1": "", "c2": "x", "k1": "cmp"}
    f = {"c1": "F1", "c2": "F2"}
    branch = {"c1": (True, False), "c2": (False, True)}
    L, trig = F.lines_for(s, f, branch, {"c1", "c2"})
    assert L["F-ens"]["k1"] == "cmp" and L["C"]["k1"] == "cmp" and L["C-rand"]["k1"] == "cmp"
    assert L["C"] == {"c1": "F1", "c2": "F2", "k1": "cmp"}
    assert L["C|none"] == {"c1": "F1", "c2": "x", "k1": "cmp"}
    assert L["C|dropped"] == {"c1": "", "c2": "F2", "k1": "cmp"}
    assert trig == {"c1": True, "c2": True}


def test_dropped():
    assert F.dropped(2, 1) and not F.dropped(2, 2) and not F.dropped(0, 0)


def test_mcnemar_exact():
    assert F.mcnemar_one_sided(6, 0) == pytest.approx(1 / 64)
    assert F.mcnemar_one_sided(0, 0) == 1.0
    assert F.mcnemar_one_sided(5, 5) == pytest.approx(sum([252, 210, 120, 45, 10, 1]) / 1024)


def test_tally():
    right = {"S": {"a": True, "b": False, "c": True}, "C": {"a": True, "b": True, "c": False}}
    t = F.tally("C", "S", right)
    assert (t["right"], t["gains"], t["losses"], t["net"]) == (2, 1, 1, 0)


def test_outcome_order():
    assert F.outcome(False, 50, 0.0) == "UNDETERMINED"
    assert F.outcome(True, 5, 0.0) == "FALSIFIED"
    assert F.outcome(True, -3, 0.9) == "FALSIFIED"
    assert F.outcome(True, 6, 0.05) == "INCONCLUSIVE"
    assert F.outcome(True, 6, 0.0156) == "PASS"


def test_goal_counts_s_and_c():
    assert F.goal(640, 600) == {"reached": True, "by": ["S"], "needs": 640}
    assert F.goal(639, 640) == {"reached": True, "by": ["C"], "needs": 640}
    assert F.goal(639, 639)["reached"] is False


def test_bands_as_frozen():
    assert F.BANDS == {"seed_F": (680, 775), "F-ens": (706, 746), "S": (658, 658), "C": (686, 716)}
    v, c = F.repro_verdict({"T1": 750, "T2": 703, "T3": 721}, 726, 658, 701)
    assert v == "PASS" and all(c.values())
    assert F.repro_verdict({"T1": 679, "T2": 703, "T3": 721}, 726, 658, 701)[0] == "FAIL"
    assert F.repro_verdict({"T1": 750, "T2": 703, "T3": 776}, 726, 658, 701)[0] == "FAIL"
    assert F.repro_verdict({"T1": 750, "T2": 703, "T3": 721}, 747, 658, 701)[0] == "FAIL"
    assert F.repro_verdict({"T1": 750, "T2": 703, "T3": 721}, 726, 657, 701)[0] == "FAIL"
    assert F.repro_verdict({"T1": 750, "T2": 703, "T3": 721}, 726, 658, 717)[0] == "FAIL"
    assert F.repro_verdict({"T1": 750, "T2": 703, "T3": 721}, 726, 658, 686)[0] == "PASS"


def test_constants():
    assert (F.COMPLETE, F.ALPHA, F.MARGIN, F.GOAL, F.GATE_S) == (0.95, 0.05, 5, 640, 658)
    assert F.CHAIN == ("compositional", "inference") and F.SEEDS == ("T1", "T2", "T3")


def _names(path, banned):
    tree = ast.parse(Path(path).read_text())
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value in banned:
            found.add(node.value)
    return found


def test_open_is_gold_free():
    assert _names(HERE / "fz1_open.py", {"answer", "evidences", "answer_id", "supporting_facts"}) == set()


def test_logits_is_gold_free():
    assert _names(HERE / "fz1_logits.py", {"answer", "evidences", "answer_id", "supporting_facts"}) == set()


def test_span_train_diff_is_the_save_step_only():
    src = (HERE / "span_train.py").read_text()
    assert src.count("torch.save(") == 1 and 'torch.save(model.state_dict(), out / "model.pt")' in src


def _fresh_file(tmp_path, data=b'[{"_id": "q"}]'):
    p = tmp_path / "set.json"
    p.write_bytes(data)
    return p, hashlib.sha256(data).hexdigest()


def test_open_stops_on_late_atime(tmp_path):
    p, h = _fresh_file(tmp_path)
    os.utime(p, (1797000000, 1700000000))                 # atime 2026-12-11, mtime earlier
    with pytest.raises(SystemExit):
        O.open_set(str(p), h, "2026-12-10T23:59:59Z", "unused", str(tmp_path / "kit"))
    man = json.load(open(tmp_path / "kit" / "manifest.json"))
    assert man["atime_ok"] is False and "sha256" not in man and "stat_before_any_read" in man


def test_open_stops_on_sha(tmp_path):
    p, _h = _fresh_file(tmp_path)
    os.utime(p, (1700000000, 1700000000))
    with pytest.raises(SystemExit):
        O.open_set(str(p), "0" * 64, "2026-12-10T23:59:59Z", "unused", str(tmp_path / "kit"))
    man = json.load(open(tmp_path / "kit" / "manifest.json"))
    assert man["atime_ok"] is True and man["sha_ok"] is False
    assert not (tmp_path / "kit" / "items_fresh8.json").exists()


def test_atime_ok_boundary():
    import datetime as dt
    t = dt.datetime(2026, 12, 10, 23, 59, 59, tzinfo=dt.timezone.utc).timestamp()
    assert O.atime_ok(t, "2026-12-10T23:59:59Z") and not O.atime_ok(t + 1, "2026-12-10T23:59:59Z")
