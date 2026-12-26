"""Z19 Phase 1: the daily monitor (PREREG_Z19_PHASE1 §8). Its boundary must equal the frozen power script's, its binomial test
the exact one, and on a real memory it must count the logged coins and stop on a missing record."""
import importlib.util
import json
import math
import random
import sqlite3
from pathlib import Path

import pytest

from vi_mcp import intuition
from vi_mcp import memory as g

ROOT = Path(__file__).resolve().parent.parent


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


mon = _load("z19_phase1_monitor")


def test_zeta_constant():
    special = pytest.importorskip("scipy.special")
    assert abs(mon.ZETA_1_4 - float(special.zeta(1.4))) < 1e-12


def test_boundary_equals_the_frozen_power_script_and_stays_below_eq24():
    pytest.importorskip("scipy")
    np = pytest.importorskip("numpy")
    power = _load("z19_phase1_power")
    for v in (0.5, 1.0, 37.0, 100.0, 250.0, 5000.0):
        assert abs(mon.boundary(v) - float(power.boundary(np.array(v), 0.10))) < 1e-9
        assert mon.boundary(v, alpha=0.025, m=1.0) <= float(power.eq24(np.array(v)))


def test_binomial_matches_scipy():
    stats = pytest.importorskip("scipy.stats")
    for x, n, p in ((25, 100, 0.25), (10, 100, 0.25), (2600, 10000, 0.25), (0, 30, 0.1), (30, 30, 0.1)):
        assert abs(mon.binom_two_sided(x, n, p) - stats.binomtest(x, n, p).pvalue) < 1e-6


def test_harm_sequence_equals_the_power_script_path():
    np = pytest.importorskip("numpy")
    pytest.importorskip("scipy")
    power = _load("z19_phase1_power")
    rng = np.random.default_rng(5)
    n, rho = 3000, 0.25
    k = rng.choice([1, 2, 3, 4], size=n, p=power.PK)
    p = (1 - rho) ** k
    z = rng.random(n) < p
    y = (rng.random(n) < np.where(z, 0.55, 0.45)).astype(float)
    t = np.arange(1, n + 1)
    yhat = np.concatenate([[0.5], np.cumsum(y)[:-1] / t[:-1]])
    x = (z - p) / (p * (1 - p)) * (y - yhat)
    c0 = 4.0
    xp = (x + c0) / (2 * c0)
    mean = np.cumsum(xp) / t
    pred = np.concatenate([[0.5], mean[:-1]])
    v = np.cumsum((xp - pred) ** 2)
    lower = (mean - power.boundary(v, 0.10) / t) * 2 * c0 - c0
    out = mon.harm_sequence([(int(a), int(b), float(c), rho) for a, b, c in zip(k, z, y)])
    assert out["c0"] == c0 and out["units"] == n
    assert abs(out["delta_lower_bound"] - float(lower[-1])) < 1e-9
    assert out["stop"] == bool((lower > 0).any())


def test_harm_sequence_null_and_large_harm():
    rnd = random.Random(1)
    null, harm = [], []
    for _ in range(4000):
        k = rnd.choice([1, 2, 3, 4, 4, 4])
        z = int(rnd.random() < 0.75 ** k)
        null.append((k, z, int(rnd.random() < 0.5), 0.25))
        harm.append((k, z, int(rnd.random() < (0.8 if z else 0.3)), 0.25))
    assert not mon.harm_sequence(null)["stop"]
    h = mon.harm_sequence(harm)
    assert h["stop"] and h["delta_lower_bound"] > 0 and h["first_unit_above_zero"] < 4000


def test_monitor_on_a_real_memory(gd, monkeypatch):
    db = Path(gd)
    if not db.is_file():
        pytest.skip("the monitor reads SQLite; this run uses another backend")
    g.new_object("insight", "rsync needs --partial to resume interrupted transfers", ["tool:rsync"], {"source": "t"}, instance="x")
    g.new_object("insight", "never resume rsync without checksums", ["tool:rsync", "topic:requirement"], {"source": "t"}, instance="x")
    t0 = g.now()
    monkeypatch.setattr(intuition, "HOLD_BACK", 0.2)
    monkeypatch.setattr(intuition, "WITHHOLD", 0.25)
    rng = random.Random(3)
    monkeypatch.setattr(random, "random", rng.random)
    for i in range(60):
        r = intuition.before("rsync", {"src": f"s{i}"}, "a", False)
        intuition.after("rsync", {"src": f"s{i}"}, i % 3 != 0, 5, None, "x", r["before_id"], "a")
    g.db().commit()
    out = mon.monitor(str(db), t0)
    assert out["rho_logged"] == [0.25]
    assert out["gate1_completeness"]["stop"] is False
    days = out["gate1_completeness"]["days"]
    assert sum(v["missing_record"] for v in days.values()) == 0 and sum(v["eligible_not_held"] for v in days.values()) > 0
    assert out["exempt"]["slots"] > 0 and out["exempt"]["distinct_hints"] == 1
    assert out["gate2_srm"]["coins"] == sum(v["eligible_not_held"] for v in days.values())  # one coin per action: the other is exempt
    assert out["gate3_harm"]["units"] > 0
    assert "erkenntnis:" not in json.dumps(out) and "insight:" not in json.dumps(out)  # no hint id leaves the monitor
    # switched off after t0 without the record: the completeness gate stops
    monkeypatch.setattr(intuition, "WITHHOLD", 0.0)
    monkeypatch.setattr(random, "random", lambda: 0.99)
    for i in range(5):
        r = intuition.before("rsync", {"src": f"off{i}"}, "a", False)
        intuition.after("rsync", {"src": f"off{i}"}, True, 5, None, "x", r["before_id"], "a")
    g.db().commit()
    out = mon.monitor(str(db), t0)
    assert out["gate1_completeness"]["stop"] is True and out["decision"] == "STOP"


def test_monitor_opens_read_only(gd):
    db = Path(gd)
    if not db.is_file():
        pytest.skip("SQLite only")
    g.db().commit()
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    with pytest.raises(sqlite3.OperationalError):
        con.execute("CREATE TABLE x (a)")
    con.close()
    assert mon.main(["--db", str(db), "--t0", "2026-12-25T00:00:00Z"]) == 0
