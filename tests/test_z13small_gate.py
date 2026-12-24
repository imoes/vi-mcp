"""Z13 small §7 gate harness: fresh labels, gazetteer, McNemar, slice guards, canary, verdict, A1 PERM, A2 bootstrap, CPU summary.
Fake data only — no model, no fresh set, no Z13-6 question, no test set."""
import json
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import z13small_cpu as cpu  # noqa: E402
import z13small_dev as dev  # noqa: E402
import z13small_gate as g  # noqa: E402

ROWS = [
    {"id": "W1-001", "writer": "W1", "lang": "en", "question": "How many guests does kx41.lab.example have?", "kind": 1, "node": "kx41.lab.example"},
    {"id": "W1-002", "writer": "W1", "lang": "de", "question": "Welche Gäste von kx41 haben chronyd nicht?", "kind": 4, "node": "kx41",
     "unit": "chronyd"},
    {"id": "W2-001", "writer": "W2", "lang": "en", "question": "On kx41, which guests run acme/webapp?", "kind": "5", "node": "kx41",
     "image": "acme/webapp"},
    {"id": "W3-007", "writer": "W3", "lang": "en", "question": "Which guests of kx41 DO have backup-agent.service?", "kind": "none"},
]


def test_fresh_gold_maps_the_brief_kinds_in_slot_order_with_short_host_names():
    assert g.fresh_gold(ROWS[0]) == ("count_guests", "kx41", None)
    assert g.fresh_gold(ROWS[1]) == ("absent_unit", "kx41", "chronyd")
    assert g.fresh_gold(ROWS[2]) == ("with_image", "kx41", "acme/webapp")
    assert g.fresh_gold(ROWS[3]) is None
    assert [g.FRESH_KIND[k] for k in range(1, 8)] == ["count_guests", "count_stopped", "count_containers", "absent_unit",
                                                      "with_image", "agree", "node_os"]


@pytest.mark.parametrize("kind", [0, 8, True, "4a", None, 4.0])
def test_fresh_kind_outside_the_brief_stops(kind):
    with pytest.raises(SystemExit):
        g.fresh_kind({"kind": kind})


def test_fresh_label_without_its_slot_stops():
    with pytest.raises(SystemExit):
        g.fresh_gold({"kind": 4, "node": "kx41"})


def test_gazetteer_is_the_label_union_and_ignores_none_rows():
    gaz = g.fresh_gazetteer(ROWS)
    assert gaz.names == {"kx41"} and gaz.units == {"chronyd"} and gaz.images == {"acme/webapp"}
    assert "backup-agent.service" not in gaz.units          # a none row's names are not labelled (D8 F2 limit)


def test_every_fresh_gold_is_among_its_candidates():
    gaz = g.fresh_gazetteer(ROWS)
    for r in ROWS[:3]:
        cands, _ = dev.candidates(gaz, r["question"])
        assert g.fresh_gold(r) in [c.goal for c in cands]


def test_mcnemar_exact_one_sided():
    assert g.mcnemar_greater(5, 0) == pytest.approx(1 / 32)
    assert g.mcnemar_greater(0, 0) == 1.0
    assert g.mcnemar_greater(3, 3) > 0.5
    from scipy.stats import binomtest
    for b, c in [(7, 2), (12, 4), (30, 18)]:
        assert g.mcnemar_greater(b, c) == pytest.approx(binomtest(b, b + c, 0.5, alternative="greater").pvalue)


def test_use_test_needs_more_correct_and_p_below_005():
    golds = [("count_guests", f"n{i}", None) for i in range(10)] + [None]
    x = list(golds[:6]) + [None] * 4 + [None]
    p = [None] * 11
    res = g.use_test(golds, x, p)
    assert (res["b"], res["c"], res["state"]) == (6, 0, "pass") and res["answerable"] == 10
    assert g.use_test(golds, p, p)["state"] == "fail"


def qrec(i, kind, lang, gold):
    return {"id": f"q{i}", "kind": kind, "lang": lang, "gold": gold, "writer": "W1", "cands": []}


def test_slice_guard_not_tested_below_30_answered_and_fails_above_10_percent():
    qs, golds, outs = [], [], []
    for i in range(40):                       # kind 1: 40 answered, 8 wrong → CP95 well above 10 %
        gold = ("count_guests", f"n{i}", None)
        qs.append(qrec(i, "1", "en", gold))
        golds.append(gold)
        outs.append(gold if i >= 8 else ("count_guests", "other", None))
    for i in range(40, 60):                   # kind 2: 20 answered → not tested
        gold = ("count_stopped", f"n{i}", None)
        qs.append(qrec(i, "2", "de", gold))
        golds.append(gold)
        outs.append(("count_stopped", "x", None))
    res = g.slice_guard(qs, golds, outs, "kind")
    assert res["slices"]["1"]["state"] == "fail" and res["slices"]["2"]["state"] == "not_tested" and res["state"] == "fail"
    outs2 = [gd for gd in golds]
    assert g.slice_guard(qs, golds, outs2, "kind")["slices"]["1"]["state"] == "pass"


def fake_set(n=60, seed=1):
    """Fresh-like records with real candidates over one gazetteer, and fake aggregated scores."""
    gaz = dev.Gazetteer(frozenset({"kx41", "vm-7b"}), frozenset({"chronyd"}), frozenset({"acme/webapp"}))
    texts = ["How many guests does kx41 have?", "Welche Gäste von kx41 haben chronyd nicht?", "Where does vm-7b run?",
             "What is the uptime of kx41?"]
    golds = [("count_guests", "kx41", None), ("absent_unit", "kx41", "chronyd"), ("agree", "vm-7b", None), None]
    rng = random.Random(seed)
    recs, scored = [], {}
    for i in range(n):
        j = i % 4
        r = dev.q_record(f"q{i}", "fresh", texts[j], golds[j], gaz, lang="en" if i % 2 else "de", writer=g.WRITERS[i % 3],
                         kind=["1", "4", "6", "none"][j])
        recs.append(r)
        agg = [rng.random() * 0.5 for _ in r["cands"]]
        goals = [tuple(c["goal"]) if c["goal"] else None for c in r["cands"]]
        best = goals.index(golds[j]) if golds[j] else len(goals) - 1
        agg[best] = 0.9999 if rng.random() < 0.9 else 0.3
        scored[r["id"]] = agg
    path_free = [json.loads(json.dumps(r)) for r in recs]
    for d in path_free:
        d["gold"] = tuple(d["gold"]) if d["gold"] else None
        d["cands"] = [dev.Cand(c["kind"], tuple(c["goal"]) if c["goal"] else None, tuple(c["sentences"])) for c in d["cands"]]
    return path_free, scored


def test_gate_verdict_is_incomplete_without_cpu_and_fail_when_a_part_fails():
    qs, scored = fake_set(480)                # 0 wrong needs about 300 answered for a CP bound ≤ 1 %
    p_outs = [None] * len(qs)
    small, small_scored = fake_set(60)
    assert g.gate(small, small_scored, [None] * 60, small, small_scored, {"state": "ok", "items": []},
                  {"state": "pass"})["safety"]["state"] == "fail"
    canary_ok = {"state": "ok", "items": []}
    res = g.gate(qs, scored, p_outs, qs, scored, canary_ok, {"state": "not_measured"})
    assert res["safety"]["wrong"] == 0 and res["use"]["state"] == "pass" and res["verdict"] == "incomplete"
    assert g.gate(qs, scored, p_outs, qs, scored, canary_ok, {"state": "pass"})["verdict"] == "pass"
    assert g.gate(qs, scored, p_outs, qs, scored, {"state": "unhealthy", "items": []}, {"state": "pass"})["verdict"] == "fail"


def test_a_missing_score_stops_the_gate():
    qs, scored = fake_set()
    scored.pop(qs[3]["id"])
    with pytest.raises(SystemExit):
        g.frozen_outputs(qs, scored)


def test_canary_constant_is_pinned_and_read_through_the_frozen_decision():
    items = g.canary_items()
    qs = []
    for d in items:
        d = json.loads(json.dumps(d))
        d["gold"] = tuple(d["gold"]) if d["gold"] else None
        d["cands"] = [dev.Cand(c["kind"], tuple(c["goal"]) if c["goal"] else None, tuple(c["sentences"])) for c in d["cands"]]
        qs.append(d)
    good = {q["id"]: [1.0 if c.goal == q["gold"] or (q["gold"] is None and c.kind == "none") else 0.1 for c in q["cands"]] for q in qs}
    assert g.canary_verdict(qs, good)["state"] == "ok"
    low = {k: [x * 0.99 for x in v] for k, v in good.items()}           # below τ: the wanted answers abstain
    assert g.canary_verdict(qs, low)["state"] == "unhealthy"
    assert g.canary_verdict(qs, {**good, qs[0]["id"]: None})["state"] == "unhealthy"


def test_derangement_has_no_fixed_point_and_perm_is_deterministic():
    rng = random.Random(3)
    for n in range(2, 9):
        p = g.derangement(n, rng)
        assert sorted(p) == list(range(n)) and all(p[i] != i for i in range(n))
    qs, scored = fake_set()
    a, sa = g.perm_outputs(qs, scored)
    b, sb = g.perm_outputs(qs, scored)
    assert a == b and sa == sb


def test_perm_breaks_the_mapping_and_the_contrast_is_positive():
    qs, scored = fake_set(120)
    chosen, _ = g.frozen_outputs(qs, scored)
    perm, single = g.perm_outputs(qs, scored)
    golds = [q["gold"] for q in qs]
    assert dev.measure(golds, perm)["wrong"] > dev.measure(golds, chosen)["wrong"]
    boot = g.bootstrap(qs, {"chosen": chosen, "PERM": perm, "P+": [None] * len(qs)}, resamples=300)
    assert boot["cells"] == 12 and boot["perm_contrast"]["lo"] > 0
    assert g.a1_reading(qs, chosen, perm, boot) == "the measures separated the broken mapping"
    assert g.a1_reading(qs, chosen, [None] * len(qs), boot) == "the control did not exercise the measures"
    assert g.a1_reading(qs, chosen, chosen, g.bootstrap(qs, {"chosen": chosen, "PERM": chosen}, resamples=100)) == \
        "the measures did not separate a broken mapping"


def test_bootstrap_is_seeded():
    qs, scored = fake_set()
    chosen, _ = g.frozen_outputs(qs, scored)
    arms = {"chosen": chosen, "P+": [None] * len(qs)}
    assert json.dumps(g.bootstrap(qs, arms, resamples=200)) == json.dumps(g.bootstrap(qs, arms, resamples=200))
    p_nan = g.bootstrap(qs, arms, resamples=200)["arms"]["P+"]["wrong_per_answered"]
    assert "lo" not in p_nan                  # no answer in any resample: no interval, named by its absence and `used`


def test_z13_6_gold_parses_and_must_agree_with_answerable():
    assert g.z13_6_gold({"id": "1", "gold": ['goal(count_guests,"kx41",none).'], "answerable": True}) == ("count_guests", "kx41", None)
    assert g.z13_6_gold({"id": "2", "gold": ["goal(none)."], "answerable": False}) is None
    with pytest.raises(SystemExit):
        g.z13_6_gold({"id": "3", "gold": ["goal(none)."], "answerable": True})


def test_cpu_nearest_rank_and_interval():
    ms = sorted(float(i) for i in range(1, 501))
    assert cpu.nearest_rank(ms, 0.95) == 475.0 and cpu.nearest_rank(ms, 0.5) == 250.0
    iv = cpu.p95_interval(ms)
    assert iv["lo"] <= 475.0 <= iv["hi"] and 1 <= iv["ranks"][0] < iv["ranks"][1] <= 500


def test_cpu_part_reads_the_limits_and_the_model(tmp_path):
    base = {"model_sha256": g.FROZEN["model_sha256"], "p95_ms": 250.0, "model_bytes": 1_115_265_124, "n": 500}
    assert g.cpu_part(None)["state"] == "not_measured"
    for i, (d, want) in enumerate([(base, "pass"), ({**base, "p95_ms": 300.5}, "fail"), ({**base, "model_sha256": "0" * 64}, "fail"),
                                   ({**base, "model_bytes": 1_200_000_001}, "fail")]):
        p = tmp_path / f"cpu{i}.json"
        p.write_text(json.dumps(d))
        assert g.cpu_part(str(p))["state"] == want


def test_frozen_configuration_matches_the_dev_result():
    assert g.FROZEN == {"arm": "X2", "seed": 1, "tau": 0.999482554943308, "mu": 0.0,
                        "model_sha256": "3f08609c4b99ec6a17c0bdf7d1df6c9a943bcc9344606c91e8eed3838d38009b"}


def test_measure_writes_the_reported_numbers(tmp_path):
    qs, scored = fake_set(30)
    (tmp_path / "questions.jsonl").write_text("".join(json.dumps({**q, "gold": list(q["gold"]) if q["gold"] else None,
        "cands": [{"kind": c.kind, "goal": list(c.goal) if c.goal else None, "sentences": list(c.sentences)} for c in q["cands"]]})
        + "\n" for q in qs))
    (tmp_path / "scores_frozen.jsonl").write_text("".join(json.dumps({"id": k, "agg": v, "health": "ok"}) + "\n" for k, v in scored.items()))
    import argparse
    assert g.cmd_measure(argparse.Namespace(out=str(tmp_path))) == 0
    res = json.loads((tmp_path / "measures.json").read_text())
    assert res["frozen"]["n"] == 30 and "p_plus" not in res and set(res["per_lang"]) == {"de", "en"}
    with pytest.raises(FileExistsError):
        g.cmd_measure(argparse.Namespace(out=str(tmp_path)))


def test_fresh_rows_use_the_holders_id_unique_and_starting_with_the_writer(tmp_path):
    p = tmp_path / "sealed.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in ROWS))
    assert [r["id"] for r in g.fresh_rows(p)] == ["W1-001", "W1-002", "W2-001", "W3-007"]
    for bad in ([{**ROWS[0], "id": "W2-001"}] + ROWS[1:],               # does not start with its writer
                ROWS + [dict(ROWS[0])],                                   # duplicate id
                [{k: v for k, v in ROWS[0].items() if k != "id"}]):       # no id
        p.write_text("".join(json.dumps(r) + "\n" for r in bad))
        with pytest.raises(SystemExit):
            g.fresh_rows(p)


def test_worst_case_counts_zero_atom_none_items_as_answered_and_wrong():
    qs, scored = fake_set(480)
    gaz = dev.Gazetteer(frozenset({"kx41"}), frozenset(), frozenset())
    extra = dev.q_record("Z-1", "fresh", "What is the firmware of the rack switch?", None, gaz, lang="en", writer="W1", kind="none")
    extra = {**extra, "gold": None, "cands": [dev.Cand(c["kind"], None, tuple(c["sentences"])) for c in extra["cands"]]}
    assert not any(c.kind == "atom" for c in extra["cands"])
    qs2 = qs + [extra]
    outs, _ = g.frozen_outputs(qs2, {**scored, "Z-1": [0.5] * len(extra["cands"])})
    rep = g.none_items_report(qs2, [q["gold"] for q in qs2], outs)
    assert rep["zero_atom_none_items"] == 1 and rep["worst_case"]["wrong"] == rep["real"]["wrong"] + 1
    assert rep["worst_case"]["answered"] == rep["real"]["answered"] + 1
    assert rep["worst_case"]["wrong_cp95"] > rep["real"]["wrong_cp95"] and rep["decides"] == "nothing"
