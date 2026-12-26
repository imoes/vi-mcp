"""Step 2 of docs/PREREG_FEEDBACK_TRAINING.md with amendment A2: the append-only feedback log, and the equivalence of §2.3 — on a
memory where every write happened with the log on, the hint counters from the log equal bandit.recompute's counters row for row."""
import json
import random

import pytest

from vi_mcp import bandit, feedback_log, intuition, scorer, session
from vi_mcp import memory as g


@pytest.fixture()
def log(gd, monkeypatch):
    feedback_log._ready["db"] = None
    feedback_log.enable()
    monkeypatch.setattr(intuition, "HOLD_BACK", 0.2)
    yield
    feedback_log.disable()


def _k(text, tags):
    return g.new_object("insight", text, tags, {"source": "test 06.12.2026"}, instance="b")


def _events(event=None):
    with g.reading() as con:
        rows = con.execute("SELECT event, experience_id, hint_id, payload FROM feedback_event ORDER BY id").fetchall()
    return [(e, x, h, json.loads(p)) for e, x, h, p in rows if event is None or e == event]


def _act(cmd, conv, ok, rnd, used=None, inst="a"):
    s = session.begin(inst, conv)
    with session.on_behalf(s):
        v = intuition.before("Bash", {"command": cmd}, inst, False, [], "%016x" % rnd.getrandbits(64))
        return v, intuition.after("Bash", {"command": cmd}, ok, 10, None if ok else "exit 1", "x" if ok else None, v["before_id"], inst,
                                  used=used)


def test_vi_after_writes_outcome_and_offered_rows_with_the_joint_propensity(log):
    for i in range(6):
        _k(f"nginx note {i} for web1", ["host:web1.example", "topic:nginx"])
    v, r = _act('ssh web1.example "nginx -t"', "c1", True, random.Random(1))
    out = _events("outcome")
    assert len(out) == 1 and out[0][1] == r["experience"] and out[0][3]["ok"] == "yes"
    off = _events("offered")
    z = v["before"]
    assert {h for _e, _x, h, _p in off} == set(z["offer"])
    q = z.get("hold_probability", 0.0)
    for _e, _x, h, p in off:
        assert p["pi"] == pytest.approx(z["offer"][h] * (1 - q)) and p["q"] == q and p["shown"] == (h in z["shown"])


def test_label_input_changes_are_appended_never_updated(log):
    _k("nginx note for web1", ["host:web1.example", "topic:nginx"])
    _v, r = _act('ssh web1.example "nginx -t"', "c1", True, random.Random(2))
    e = r["experience"]
    g.update_data(e, lambda d: d.__setitem__("judge", {"hints": {"insight:x": "used"}}))
    g.update_data(e, lambda d: d.__setitem__("score", {"note": 0.2, "version": 9}))
    g.update_data(e, lambda d: d.__setitem__("score", {"note": 0.9, "version": 9}))
    evs = [(ev, p) for ev, x, _h, p in _events() if x == e and ev in ("judge", "score")]
    assert [ev for ev, _p in evs] == ["judge", "score", "score"]
    assert evs[-1][1]["value"]["note"] == 0.9 and evs[-2][1]["value"]["note"] == 0.2  # both kept, the latest counts


def test_equivalence_counters_from_the_log_equal_bandit_recompute(log):
    """§2.3 synthetic: actions through vi_before/vi_after with hints, direct feedback, declared use, a judge verdict, the scorer's code
    stage, a conversation grade and an ok-unknown close — then the log's counters equal bandit.recompute's, row for row."""
    rnd = random.Random(20261206)
    hints = [_k(f"note {i} on web{i % 3}", [f"host:web{i % 3}.example", "topic:nginx"]) for i in range(9)]
    results = []
    for i in range(160):
        ok = rnd.random() < 0.75
        v, r = _act(f'ssh web{i % 3}.example "nginx -t"', f"c{i // 8}", ok, rnd, used=[] if i % 5 == 0 else None)
        results.append((v, r))
    # direct feedback, a judge verdict and a scorer code stage on some actions
    for v, r in results[::7]:
        shown = v["before"]["shown"]
        if shown:
            intuition.feedback("a", shown[0], 1 if rnd.random() < 0.5 else -1, v["before_id"])
    for v, r in results[3::11]:
        shown = v["before"]["shown"]
        if shown:
            g.update_data(r["experience"], lambda d, h=shown[-1]: d.__setitem__("judge", {"hints": {h: "misleading"}}))
    for v, r in results[5::13]:
        g.update_data(r["experience"], lambda d: d.__setitem__("score", {"note": 0.2, "version": scorer.CODE_VERSION}))
    with g.lock:
        g.db().commit()
    # a conversation grade (a human grade counts at once) and an action closed without an outcome
    serial = g.load(results[30][1]["experience"]).conversation  # the real conversation serial of the actions of "c3"
    assert serial
    scorer._create_rating("human", 1, serial, "a", 0.1, "bad conversation", {}, "rating:human-c3-test", "human")
    intuition.before("Bash", {"command": "uptime"}, "a", False, [], "f" * 16)
    intuition.close_open(only_older_than_s=0)
    bandit.recompute()
    want = {}
    with g.reading() as con:
        for oid, data in con.execute("SELECT id, data FROM object WHERE data LIKE ?", ('%"useful"%',)):
            u = json.loads(data).get("useful")
            if u:
                want[oid] = u
    got = feedback_log.counters()
    assert want and set(got) == set(want), (set(got) ^ set(want))
    for h in want:
        assert got[h] == want[h], (h, got[h], want[h])
    assert not {k: v for k, v in feedback_log.FAILURES.items() if v}


def test_a_failing_log_never_breaks_the_action_and_is_counted(log, monkeypatch):
    monkeypatch.setattr(feedback_log, "_insert", lambda rows: (_ for _ in ()).throw(RuntimeError("disk")))
    before = feedback_log.FAILURES["RuntimeError"]
    _k("nginx note for web1", ["host:web1.example", "topic:nginx"])
    _v, r = _act('ssh web1.example "nginx -t"', "c1", True, random.Random(3))
    assert g.load(r["experience"]) is not None and feedback_log.FAILURES["RuntimeError"] > before
    assert "write failures" in feedback_log.line(1)


def test_retention_deletes_whole_old_days_and_counts_them(log):
    feedback_log._table()
    with g.lock:
        g.db().execute("INSERT INTO feedback_event (id, ts, schema, event, payload) VALUES (?,?,?,?,?)",
                       ("2020-01-01T00:00:00-1", "2020-01-01T00:00:00+00:00", feedback_log.SCHEMA, "outcome", "{}"))
        g.db().commit()
    assert feedback_log.cleanup() == 1 and "deleted since start" in feedback_log.line(1)


def test_copy_equivalence_passes_on_actions_since_the_log_start_and_counts_older_history(log):
    """§2.3 on a copy: equivalence() compares the log with bandit's arithmetic on the same actions since the log's start."""
    rnd = random.Random(7)
    for i in range(6):
        _k(f"note {i} on web1", ["host:web1.example", "topic:nginx"])
    feedback_log.disable()  # history before the log existed
    for i in range(20):
        _act('ssh web1.example "nginx -t"', f"old{i // 5}", rnd.random() < 0.7, rnd)
    start = g.now()
    feedback_log.enable()
    for i in range(60):
        _act('ssh web1.example "nginx -t"', f"new{i // 6}", rnd.random() < 0.7, rnd)
    bandit.recompute()
    res = feedback_log.equivalence(start)
    assert res["pass"] and res["compared_hints"] > 0 and res["different"] == 0, res


def test_config_reads_the_log_switch_and_retention(tmp_path):
    from vi_mcp import config
    p = tmp_path / "c.json"
    for raw, want in (({}, ("on", 365)), ({"feedback_log": "OFF"}, ("off", 365)), ({"feedback_log_days": 10}, ("on", 30)),
                      ({"feedback_log_days": "x"}, ("on", 365))):
        p.write_text(json.dumps(raw))
        k = config.load(p)
        assert (k.feedback_log, k.feedback_log_days) == want


def test_export_from_the_log_equals_the_export_from_the_counters(log):
    """§2.2/§2.3: the KTO and DPO hint rows built from the log's counters equal those from the objects' counters, except meta.source."""
    from vi_mcp import dataset
    rnd = random.Random(9)
    for i in range(6):
        _k(f"note {i} on web{i % 2}", [f"host:web{i % 2}.example", "topic:nginx"])
    hs = {h.id: n for n, h in enumerate(g.load_many([o.id for _, o, _g in g.recall("kind:insight topic:nginx", limit=20)]).values())}
    for i in range(120):
        v, _r = _act(f'ssh web{i % 2}.example "nginx -t"', f"c{i // 6}", rnd.random() < 0.7, rnd)
        for h in v["before"]["shown"]:  # direct feedback: even notes helped, odd ones misled — the label of the counters
            intuition.feedback("a", h, 1 if hs.get(h, 1) % 2 == 0 else -1, v["before_id"])
    bandit.recompute()
    a = dataset.build(agentic=False)
    b = dataset.build(agentic=False, from_log=True)

    def strip(rows):
        return [json.dumps({**r, "meta": {k: v for k, v in r["meta"].items() if k != "source"}}, sort_keys=True) for r in rows]
    assert a["kto"] and strip(a["kto"]) == strip(b["kto"]) and strip(a["dpo"]) == strip(b["dpo"])
    assert {r["meta"]["source"] for r in b["kto"]} == {"log"} and {r["meta"]["source"] for r in a["kto"]} == {"counters"}
