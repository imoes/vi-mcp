"""Z13 small attempt 2 harness (PREREG_Z13_SMALL_2): language rule, one-rendering aggregation, holder split, W3′ training rows,
§5 choice with F1/F2, the LTT report, one-rendering timing, the trainer's extra rows. Fake data only — no model of the attempt, no
writer output, no calibration or gate item."""
import json
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import z13small_a2 as a2  # noqa: E402
import z13small_dev as dev  # noqa: E402


@pytest.mark.parametrize("q,lang", [
    ("Wie viele Gäste hat kx41?", "de"),
    ("Größe von kx41", "de"),                       # ß survives: casefold would have made it "ss"
    ("welche vms auf kx41 haben chronyd nicht", "de"),
    ("How many guests does kx41 have?", "en"),
    ("kx41 stopped count", "en"),
    ("WELCHE GÄSTE", "de"),
    ("kx41 node-7b", "en"),
])
def test_question_lang(q, lang):
    assert a2.question_lang(q) == lang


def test_rendering_order_is_en_then_de():
    assert dev.NONE_SENT == ("none of these", "keiner davon") and a2.LANG_INDEX == {"en": 0, "de": 1}


def test_aggregate_arms():
    flat = [0.1, 0.9, 0.8, 0.2, 0.3, 0.4]           # 3 candidates × (EN, DE)
    assert a2.aggregate(flat, "X1-2", "How many guests?") == [0.9, 0.8, 0.4]
    assert a2.aggregate(flat, "X1-L", "How many guests?") == [0.1, 0.8, 0.3]
    assert a2.aggregate(flat, "X1-L", "Wie viele Gäste?") == [0.9, 0.2, 0.4]


def rows(n_per_cell=7, writers=("W1", "W2")):
    out = []
    for w in writers:
        for k in [1, 2, 3, 4, 5, 6, 7, "none"]:
            for i in range(n_per_cell):
                r = {"id": f"{w}-{k}-{i:03d}", "writer": w, "lang": "en" if i % 2 else "de", "question": f"q {w} {k} {i}", "kind": k}
                if k != "none":
                    r.update({"node": f"kx{i}", "host": f"kx{i}", "guest": f"vm{i}", "unit": "chronyd", "image": "acme/web"})
                out.append(r)
    return out


def test_split_is_deterministic_disjoint_stratified_and_complete():
    rs = rows()
    cal, gat = a2.split_parts(rs)
    cal2, gat2 = a2.split_parts(list(reversed(rs)))
    assert [r["id"] for r in cal] == [r["id"] for r in cal2] and [r["id"] for r in gat] == [r["id"] for r in gat2]
    ids_c, ids_g = {r["id"] for r in cal}, {r["id"] for r in gat}
    assert not ids_c & ids_g and len(ids_c | ids_g) == len(rs)
    for w in ("W1", "W2"):                         # 7 per cell → 3 calibration, 4 gate
        for k in ["1", "7", "none"]:
            assert sum(1 for r in cal if r["writer"] == w and str(r["kind"]) == k) == 3
    assert a2.split_parts(rs, seed=1)[0] != cal


def test_split_refuses_the_training_writer():
    with pytest.raises(SystemExit):
        a2.split_parts(rows(writers=("W1", "W3")))


def test_w3_training_rows_have_teacher_format_and_gold_in_candidates():
    w3 = [{"id": "W3-001", "writer": "W3", "lang": "en", "question": "How many guests does kx41.lab.example have?", "kind": 1,
           "node": "kx41.lab.example"},
          {"id": "W3-002", "writer": "W3", "lang": "en", "question": "What is the uptime of kx41?", "kind": "none"}]
    tr = a2.train_rows(w3)
    assert [r["label"]["kind"] for r in tr] == ["count_guests", "none"] and all(r["split"] == "train" for r in tr)
    import z13small_gate as gate
    pairs, counts = dev.train_pairs(tr, gate.fresh_gazetteer(w3))
    assert counts["rows"] == 2 and counts["skipped_gold_not_in_candidates"] == 0 and counts["positives"] == 4
    with pytest.raises(SystemExit):
        a2.train_rows([{**w3[0], "writer": "W1", "id": "W1-001"}])


def cal_set(n=900, wrong_rate=0.0, seed=3):
    """Calibration-like records with real candidates and fake flat scores (EN, DE per candidate)."""
    gaz = dev.Gazetteer(frozenset({"kx41", "vm-7b"}), frozenset({"chronyd"}), frozenset())
    texts = ["How many guests does kx41 have?", "Wie viele Gäste hat kx41?", "Where does vm-7b run?", "What is the uptime of kx41?"]
    golds = [("count_guests", "kx41", None), ("count_guests", "kx41", None), ("agree", "vm-7b", None), None]
    rng = random.Random(seed)
    qs, flat = [], {}
    for i in range(n):
        j = i % 4
        r = dev.q_record(f"q{i}", "fresh", texts[j], golds[j], gaz, lang="de" if j == 1 else "en", writer=("W1", "W2")[i % 2],
                         kind=["1", "1", "6", "none"][j])
        r = json.loads(json.dumps(r))
        r["gold"] = tuple(r["gold"]) if r["gold"] else None
        r["cands"] = [dev.Cand(c["kind"], tuple(c["goal"]) if c["goal"] else None, tuple(c["sentences"])) for c in r["cands"]]
        f = [rng.random() * 0.3 for _ in range(2 * len(r["cands"]))]
        goals = [c.goal for c in r["cands"]]
        if golds[j] is None:
            best = len(goals) - 1 if rng.random() >= wrong_rate else 0
        else:
            best = goals.index(golds[j])
        f[2 * best] = f[2 * best + 1] = 0.9 + 0.09 * rng.random()
        qs.append(r)
        flat[r["id"]] = f
    return qs, flat


def test_configs_have_19_tau_and_mu_zero():
    qs, flat = cal_set()
    cs = a2.configs(qs, flat, "X1-L", 1)
    assert len(cs) == 19 and {c["mu"] for c in cs} == {0.0} and [c["tau_q"] for c in cs] == list(a2.TAU_Q)
    assert all(cs[i]["tau"] <= cs[i + 1]["tau"] for i in range(18))


def test_choose_f1_f2_and_a_choice():
    qs, flat = cal_set()
    cs = a2.configs(qs, flat, "X1-2", 1) + a2.configs(qs, flat, "X1-L", 1)
    assert a2.choose(cs, {"X1-2": 310.0, "X1-L": 301.0})["decision"] == "F1"
    assert a2.choose(cs, {})["decision"] == "F1"
    res = a2.choose(cs, {"X1-2": 400.0, "X1-L": 150.0})
    assert res["decision"] == "chosen" and res["chosen"]["arm"] == "X1-L"          # X1-2 is not CPU-eligible
    bad_qs, bad_flat = cal_set(wrong_rate=0.5)
    bad = a2.configs(bad_qs, bad_flat, "X1-2", 1)
    assert a2.choose(bad, {"X1-2": 100.0})["decision"] == "F2"


def test_choose_tie_goes_to_the_lower_p95_then_the_lower_seed():
    base = {"tau_q": 0.5, "tau": 0.9, "mu": 0.0, "answered": 600, "wrong": 0, "wrong_cp95": 0.005, "coverage": 0.8}
    cs = [{**base, "arm": "X1-2", "seed": 1}, {**base, "arm": "X1-L", "seed": 2}, {**base, "arm": "X1-L", "seed": 1}]
    assert a2.choose(cs, {"X1-2": 200.0, "X1-L": 120.0})["chosen"] == {**base, "arm": "X1-L", "seed": 1}


def test_ltt_stops_a_family_at_its_first_non_rejection_and_decides_nothing():
    def c(seed, tau, ans, wrong, cov):
        return {"arm": "X1-2", "seed": seed, "tau": tau, "answered": ans, "wrong": wrong, "coverage": cov}
    cs = [c(1, 0.99, 700, 0, 0.6), c(1, 0.98, 720, 3, 0.62), c(1, 0.97, 800, 0, 0.9),   # the third is never reached
          c(2, 0.99, 650, 0, 0.55)]
    rep = a2.ltt_report(cs)
    assert rep["families"] == 2 and rep["passing"] == 2 and rep["decides"] == "nothing"
    assert rep["pick"]["coverage"] == 0.6 and rep["level"] == pytest.approx(0.025)


class FakeScorer:
    def __init__(self):
        self.calls = []

    def too_long(self, q, s):
        return False

    def score(self, q, sents):
        self.calls.append(len(sents))
        return [0.5] * len(sents)


def test_one_rendering_timing_scores_half_the_pairs():
    qs, _ = cal_set(8)
    sc = FakeScorer()
    for q in qs:
        a2.time_one(sc, q, "X1-2", 0.5)
        a2.time_one(sc, q, "X1-L", 0.5)
    assert sc.calls[0::2] == [2 * n for n in sc.calls[1::2]]


def test_score_flat_keeps_every_rendering(tmp_path):
    qs, _ = cal_set(4)
    p = tmp_path / "s.jsonl"
    counts = a2.score_flat(qs, FakeScorer(), p)
    got = [json.loads(x) for x in open(p)]
    assert counts == {"ok": 4} and all(len(g["flat"]) == 2 * len(q["cands"]) for g, q in zip(got, qs))
    assert a2.score_flat(qs, FakeScorer(), p) == {}           # resumable: nothing scored twice


torch = pytest.importorskip("torch")


def test_trainer_extra_rows_add_pairs_and_leave_the_default_meta_alone(tmp_path):
    import test_z13small_dev_train as T
    import z13small_dev_train as tr
    fams, rws = T.fake_inputs(tmp_path / "in")
    model = T.tiny_model(tmp_path / "tiny")
    base = ["train", "X1", None, "--seed", "1", "--rows", str(rws), "--families", str(fams), "--device", "cpu", "--dry-run"]
    a = list(base)
    a[2] = str(tmp_path / "o1")
    assert tr.main(a, model_dir=model) == 0
    m1 = json.loads((tmp_path / "o1" / "X1_seed1" / "train_meta.json").read_text())
    assert "extra_rows" not in m1
    x = tmp_path / "x.jsonl"
    x.write_text(json.dumps({"id": "W3-1", "family": "w3", "split": "train", "lang": "en", "source": "w3",
                             "question": "How many guests does kx-3a list?", "label": {"kind": "count_guests", "node": "kx-3a"}}) + "\n")
    g = tmp_path / "g.json"
    g.write_text(json.dumps({"names": ["kx-3a"], "units": [], "images": []}))
    b = list(base)
    b[2] = str(tmp_path / "o2")
    assert tr.main(b + ["--extra-rows", str(x), "--extra-gazetteer", str(g)], model_dir=model) == 0
    m2 = json.loads((tmp_path / "o2" / "X1_seed1" / "train_meta.json").read_text())
    assert m2["extra_rows"]["pairs"] > 0 and m2["pairs"] == m1["pairs"] + m2["extra_rows"]["pairs"]
    assert {k: v for k, v in m2.items() if k not in ("extra_rows", "pairs", "pairs_encoded", "rows", "tokenizer_files_sha256")} == \
        {k: v for k, v in m1.items() if k not in ("pairs", "pairs_encoded", "rows", "tokenizer_files_sha256")}
    with pytest.raises(SystemExit):
        tr.main([*b[:2], str(tmp_path / "o3"), *b[3:], "--extra-rows", str(x)], model_dir=model)


# ── §5.4 freeze and the §7 gate of attempt 2 ────────────────────────────────────────────────────────────────────────────────────
import hashlib  # noqa: E402

import z13small_gate as G  # noqa: E402

GATE_PY_D9549957 = "228f356e6ea1d1b5140e98cc05a567b0d4011b492e42c72d39aafdd4f0554e29"


def frozen(arm="X1-2", tau=0.9):
    return {"arm": arm, "seed": 1, "tau": tau, "mu": 0.0, "model_sha256": "f" * 64,
            "calibration": {"n": 500, "answerable": 375, "answered": 300, "correct": 299, "wrong": 1, "wrong_cp95": 0.0158,
                            "coverage": 0.797}}


def test_the_attempt_1_gate_file_is_byte_identical():
    assert hashlib.sha256((ROOT / "scripts" / "z13small_gate.py").read_bytes()).hexdigest() == GATE_PY_D9549957


def test_frozen_as_sets_and_restores_also_on_error():
    old = G.FROZEN
    with a2.frozen_as(frozen()):
        assert G.FROZEN["arm"] == "X1-2" and G.FROZEN["tau"] == 0.9
    assert G.FROZEN is old
    with pytest.raises(RuntimeError):
        with a2.frozen_as(frozen()):
            raise RuntimeError
    assert G.FROZEN is old and G.FROZEN["arm"] == "X2"


def test_x1_2_through_the_new_step_equals_the_attempt_1_path(monkeypatch):
    qs, flat = cal_set(480)
    cq = [json.loads(json.dumps(r)) for r in G.canary_items()]
    for r in cq:
        r["gold"] = tuple(r["gold"]) if r["gold"] else None
        r["cands"] = [dev.Cand(c["kind"], tuple(c["goal"]) if c["goal"] else None, tuple(c["sentences"])) for c in r["cands"]]
    cflat = {r["id"]: [0.99 if (c.goal == r["gold"] or (r["gold"] is None and c.kind == "none")) else 0.1
                       for c in r["cands"] for _ in (0, 1)] for r in cq}
    p_outs = [None] * len(qs)
    cpu = {"state": "pass"}
    new = a2.gate_verdict(frozen("X1-2", 0.95), qs, flat, p_outs, qs, flat, cq, cflat, cpu)
    monkeypatch.setattr(G, "FROZEN", {"arm": "X1-2", "seed": 1, "tau": 0.95, "mu": 0.0, "model_sha256": "f" * 64})
    agg = {k: dev.aggregate(v) for k, v in flat.items()}
    cagg = {k: dev.aggregate(v) for k, v in cflat.items()}
    old = G.gate(qs, agg, p_outs, qs, agg, G.canary_verdict(cq, cagg), cpu)
    strip = lambda d: {k: v for k, v in d.items() if k not in ("frozen", "calibration_to_gate")}  # noqa: E731
    assert strip(new) == strip(old) and new["guards"]["canary"]["state"] == "pass" and new["verdict"] == old["verdict"]
    assert new["calibration_to_gate"]["coverage"]["calibration"] == 0.797


def test_x1_l_reads_only_the_question_language_rendering():
    qs, flat = cal_set(8)
    q = next(q for q in qs if q["question"].startswith("How many"))          # English, gold count_guests
    i = [c.goal for c in q["cands"]].index(q["gold"])
    f = [0.1] * (2 * len(q["cands"]))
    f[2 * i + 1] = 0.99                                                        # only the DE rendering of the gold is high
    one = {q["id"]: f}
    with a2.frozen_as(frozen("X1-2", 0.9)):
        out2, _ = G.frozen_outputs([q], a2.aggs_from_flat([q], one, "X1-2"))
    with a2.frozen_as(frozen("X1-L", 0.9)):
        outl, why = G.frozen_outputs([q], a2.aggs_from_flat([q], one, "X1-L"))
    assert out2 == [q["gold"]] and outl == [None]


def test_cpu_part_needs_the_frozen_model_and_arm(tmp_path):
    fz = frozen("X1-L")
    base = {"model_sha256": "f" * 64, "arm": "X1-L", "p95_ms": 120.0, "model_bytes": 470_588_492, "n": 1719}
    for i, (d, want) in enumerate([(base, "pass"), ({**base, "arm": "X1-2"}, "fail"), ({**base, "model_sha256": "0" * 64}, "fail"),
                                   ({**base, "p95_ms": 300.1}, "fail")]):
        p = tmp_path / f"c{i}.json"
        p.write_text(json.dumps(d))
        assert a2.cpu_part(str(p), fz)["state"] == want
    assert a2.cpu_part(None, fz)["state"] == "not_measured"


def test_report_runs_through_the_attempt_1_functions():
    qs, flat = cal_set(240)
    res = a2.report(frozen("X1-2", 0.95), qs, flat, [None] * len(qs))
    assert res["a2"]["cells"] == 4 and res["a1"]["reading"] in (     # cal_set couples writer and kind: 4 cells
        "the measures separated the broken mapping", "the measures did not separate a broken mapping",
        "the control did not exercise the measures")


def test_freeze_takes_the_chosen_seed_and_its_model_sha(tmp_path):
    xd = tmp_path / "X1_seed2"
    xd.mkdir()
    (xd / "model.safetensors").write_bytes(b"weights")
    (xd / "tokenizer.json").write_bytes(b"{}")
    sha = {n: hashlib.sha256((xd / n).read_bytes()).hexdigest() for n in ("model.safetensors", "tokenizer.json")}
    (xd / "train_meta.json").write_text(json.dumps({"arm": "X1", "seed": 2, "files_sha256": sha}))
    c = {"arm": "X1-L", "seed": 2, "tau": 0.97, "mu": 0.0, "n": 500, "answerable": 375, "answered": 300, "correct": 300, "wrong": 0,
         "wrong_cp95": 0.00994, "coverage": 0.8}
    ch = tmp_path / "choice_a2.json"
    ch.write_text(json.dumps({"decision": "chosen", "chosen": c}))
    ns = type("A", (), {"out": str(tmp_path / "f"), "choice": str(ch), "choice_sha256": dev.sha256_file(ch), "x_dir": str(xd)})
    assert a2.cmd_freeze(ns) == 0
    f = json.loads((tmp_path / "f" / "frozen_a2.json").read_text())
    assert (f["arm"], f["seed"], f["tau"], f["model_sha256"]) == ("X1-L", 2, 0.97, sha["model.safetensors"])
    ch.write_text(json.dumps({"decision": "F2"}))
    ns.out, ns.choice_sha256 = str(tmp_path / "g"), dev.sha256_file(ch)
    with pytest.raises(SystemExit):
        a2.cmd_freeze(ns)
