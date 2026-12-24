"""Z13 small dev-run harness core: frozen pieces, candidates, §2 decision, measures, grid, §5 choice, P+. Fake data only — no model,
no dev row, no fresh set, no test set."""
import json
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import z13small_dev as dev  # noqa: E402
import z13small_teacher as t1  # noqa: E402

G = dev.Gazetteer(frozenset({"kx-3a", "vm-7b", "lab"}), frozenset({"chronyd", "chronyd.service"}), frozenset({"corp/queue:1.4.0"}))


def test_frozen_pieces_are_the_v0820_bytes():
    assert all(v == "ok" for v in dev.check_frozen().values())


def test_frozen_check_names_a_changed_piece(tmp_path):
    for rel in dev.FROZEN:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_bytes((ROOT / rel).read_bytes())
    (tmp_path / "vi_mcp/inventory_lvc.py").write_bytes(b"changed")
    res = dev.check_frozen(tmp_path)
    assert res["vi_mcp/inventory_lvc.py"].startswith("mismatch") and sum(v == "ok" for v in res.values()) == len(dev.FROZEN) - 1


def test_candidates_cover_every_allowed_type_and_slot_combination():
    cands, offer = dev.candidates(G, "Which guests of kx-3a do not have chronyd.service?")
    assert offer == {"names": ["kx-3a"], "units": ["chronyd.service", "chronyd"], "images": []}
    kinds = [c.kind for c in cands]
    assert kinds.count("none") == 1 and kinds[-1] == "none" and kinds.count("has_unit") == 2
    goals = {c.goal for c in cands if c.kind == "atom"}
    assert ("absent_unit", "kx-3a", "chronyd.service") in goals and ("count_guests", "kx-3a", None) in goals
    assert not any(c.goal and c.goal[0] in ("with_image", "node_os") for c in cands)   # no image offered
    # concept §3: 4n + 2nu + ni + i executable or contrast candidates, plus "none of these"
    n, u, i = 1, 2, 0
    assert len(cands) == 4 * n + 2 * n * u + n * i + i + 1
    c = next(c for c in cands if c.goal == ("absent_unit", "kx-3a", "chronyd"))
    assert c.sentences == ("list the guests of Proxmox node kx-3a that do NOT have the systemd unit chronyd",
                           "liste die Gäste des Proxmox-Knotens kx-3a, die die systemd-Unit chronyd NICHT haben")


def test_no_name_offers_only_none_and_image_types():
    cands, _ = dev.candidates(G, "Which OS do the nodes running corp/queue:1.4.0 have?")
    assert [c.goal[0] for c in cands if c.goal] == ["node_os"] and cands[-1].kind == "none"


def _cands():
    return [dev.Cand("atom", ("count_guests", "kx-3a", None), ("a", "a")), dev.Cand("atom", ("count_stopped", "kx-3a", None), ("b", "b")),
            dev.Cand("has_unit", ("has_unit", "kx-3a", "cron"), ("c", "c")), dev.Cand("none", None, dev.NONE_SENT)]


@pytest.mark.parametrize("agg,tau,mu,sc,want", [
    ([0.9, 0.5, 0.1, 0.2], 0.8, 0.3, False, (("count_guests", "kx-3a", None), "answered")),
    ([0.9, 0.5, 0.1, 0.2], 0.95, 0.0, False, (None, "below_tau")),
    ([0.9, 0.7, 0.1, 0.2], 0.5, 0.3, False, (None, "below_mu")),
    ([0.9, 0.9, 0.1, 0.2], 0.0, 0.0, False, (None, "tie")),
    ([0.2, 0.1, 0.9, 0.3], 0.0, 0.0, False, (None, "best_is_has_unit")),
    ([0.2, 0.1, 0.3, 0.9], 0.0, 0.0, False, (None, "best_is_none")),
    ([0.9, 0.1, 0.1, float("nan")], 0.0, 0.0, False, (None, "scorer_error")),
    ([0.9, 0.1, 0.1], 0.0, 0.0, False, (None, "scorer_error")),      # one score missing
    ([0.9, 0.1, 0.1, 0.75], 0.5, 0.1, False, (("count_guests", "kx-3a", None), "answered")),
    ([0.9, 0.1, 0.1, 0.75], 0.5, 0.2, True, (None, "below_mu")),    # none is s2 here, so the plain μ already refuses
])
def test_decision_rule(agg, tau, mu, sc, want):
    assert dev.decide(_cands(), agg, tau, mu, sc) == want


def test_second_check_never_changes_a_decision_when_none_is_ranked():
    """Finding for D6 H10: §2 ranks "none of these" with the atoms, so s(none) ≤ s2 whenever the best is an atom, and
    s1 − s(none) ≥ s1 − s2 ≥ μ. The X·c second check (same scores, same μ) can then never refuse what X answered."""
    import random
    rnd = random.Random(7)
    for _ in range(5000):
        agg = [round(rnd.random(), 2) for _ in range(4)]
        tau, mu = rnd.choice([0.0, 0.3, 0.6]), rnd.choice(dev.MU)
        assert dev.decide(_cands(), agg, tau, mu, False) == dev.decide(_cands(), agg, tau, mu, True)


def test_aggregate_takes_the_max_of_the_two_renderings():
    assert dev.aggregate([0.1, 0.4, 0.9, 0.2]) == [0.4, 0.9]


def test_cp_bound_matches_scipy_formula_and_the_prereg_table():
    from scipy.stats import beta
    assert dev.cp_upper(2, 714) == pytest.approx(beta.ppf(0.95, 3, 712))
    assert dev.cp_upper(0, 299) <= 0.01 < dev.cp_upper(0, 298)       # 0 wrong needs ≥ 299 answered for a 1 % bound
    assert dev.cp_upper(5, 1071) <= 0.01 < dev.cp_upper(6, 1071)     # §3.1: 1,071 answered allow 5 wrong
    assert dev.cp_upper(0, 0) == 1.0 and dev.cp_upper(3, 3) == 1.0


def test_measure_counts_any_answer_to_a_none_question_as_wrong():
    g = ("count_guests", "kx-3a", None)
    m = dev.measure([g, g, None, None], [g, ("count_stopped", "kx-3a", None), None, g])
    assert m == {"n": 4, "answerable": 2, "answered": 3, "correct": 1, "wrong": 2, "wrong_cp95": dev.cp_upper(2, 3), "coverage": 0.5}


def test_gold_goal_in_the_type_slot_order():
    assert dev.gold_goal({"kind": "with_image", "image": "ledger", "node": "kx-3a"}) == ("with_image", "kx-3a", "ledger")
    assert dev.gold_goal({"kind": "agree", "guest": "vm-7b"}) == ("agree", "vm-7b", None)
    assert dev.gold_goal({"kind": "none"}) is None
    # D6 H3b: host names in their Kb form (inventory_facts.short), units and images unchanged
    assert dev.gold_goal({"kind": "absent_unit", "node": "pve-11a.corp.example", "unit": "chronyd.service"}) == \
        ("absent_unit", "pve-11a", "chronyd.service")
    assert dev.gold_goal({"kind": "with_image", "node": "kx-3a.lab.example", "image": "corp/queue:1.4.0"}) == \
        ("with_image", "kx-3a", "corp/queue:1.4.0")


def test_fqdn_gold_is_among_the_candidates_after_h3b():
    g = dev.Gazetteer(frozenset(), frozenset(), frozenset())
    cands, offer = dev.candidates(g, "How many guests does pve-11a.corp.example list?")
    assert offer["names"] == ["pve-11a"]
    gold = dev.gold_goal({"kind": "count_guests", "node": "pve-11a.corp.example"})
    assert gold in [c.goal for c in cands]


def test_grid_and_choice_on_a_synthetic_dev_set():
    good = ("count_guests", "kx-3a", None)
    cands = _cands()
    qs, scored = [], {}
    for i in range(600):          # answerable, the scorer is right and sure
        qs.append({"id": f"a{i}", "gold": good, "cands": cands})
        scored[f"a{i}"] = [0.95, 0.2, 0.1, 0.3]
    for i in range(300):          # none questions: the scorer prefers a wrong atom, but less surely
        qs.append({"id": f"n{i}", "gold": None, "cands": cands})
        scored[f"n{i}"] = [0.6, 0.5, 0.1, 0.4]
    cfg = dev.grid(qs, scored, "FAKE")
    assert len(cfg) == 9 * len(dev.MU)
    assert {c["n"] for c in cfg} == {900}
    ch = dev.choose(cfg)
    assert ch["decision"] in ("chosen", "tie_needs_cpu_p95")
    best = ch["chosen"] if ch["decision"] == "chosen" else ch["tied"][0]
    assert best["wrong"] == 0 and best["correct"] == 600 and best["coverage"] == 1.0


def test_choice_ends_by_name():
    bad = [{"wrong_cp95": 0.5, "answered": 600, "coverage": 0.9}]
    assert dev.choose(bad)["decision"] == "failed_no_eligible"
    small = [{"wrong_cp95": 0.5, "answered": 499, "coverage": 0.9}]
    assert dev.choose(small)["decision"] == "no_verdict_dev_too_small"
    tie = [{"wrong_cp95": 0.0, "answered": 600, "coverage": 0.9}, {"wrong_cp95": 0.001, "answered": 600, "coverage": 0.9}]
    assert dev.choose(tie)["decision"] == "tie_needs_cpu_p95"


def test_p_plus_parses_a_template_and_applies_synonyms_first():
    t = json.loads((ROOT / "vi_mcp/rules/inventory_templates.json").read_text(encoding="utf-8"))
    q = t["count_guests"]["en"][0].format(node="kx-3a")
    assert dev.p_plus(G, q, []) == (("count_guests", "kx-3a", None), "")
    para = q.replace("guests", "VMs")
    assert dev.p_plus(G, para, [])[0] is None
    assert dev.p_plus(G, para, [(r"\bVMs\b", "guests")]) == (("count_guests", "kx-3a", None), "")


def test_teacher_gazetteer_is_label_free_and_holds_every_generated_name():
    fams = t1.families()
    g = dev.teacher_gazetteer(fams)
    f = next(x for x in fams if x["kind"] == "absent_unit")
    s = t1.names_for(f["id"], t1.SLOTS["absent_unit"], t1.PER_FAMILY)[0]
    assert s["node"] in g.names and s["unit"] in g.units
    assert g.short_of == {} and not (g.units & g.names) and not (g.images & g.names)
    assert len(g.units) <= 18 and len(g.images) <= 28          # 9 units × {"", ".service"}, 7 images × 4 tags


def test_no_token_cap_and_no_fresh_or_test_path():
    src = (ROOT / "scripts/z13small_dev.py").read_text()
    assert "max_tokens" not in src and "n_predict" not in src
    assert "fresh_holder" not in src and "test_items" not in src and "z13-6" not in src


# ── coordinator's required cases (D6) ─────────────────────────────────────────────────────────────────────────────────────────────
def test_contract_has_unit_none_and_tie_give_goal_none():
    c = _cands()
    assert dev.decide(c, [0.1, 0.2, 0.99, 0.3], 0.0, 0.0) == (None, "best_is_has_unit")
    assert dev.decide(c, [0.1, 0.2, 0.3, 0.99], 0.0, 0.0) == (None, "best_is_none")
    assert dev.decide(c, [0.7, 0.7, 0.1, 0.1], 0.0, 0.0) == (None, "tie")


def test_contract_answer_iff_s1_at_least_tau_and_margin_at_least_mu():
    c = _cands()
    assert dev.decide(c, [0.8, 0.6, 0.1, 0.1], 0.8, 0.2)[1] == "answered"        # both at the boundary: ≥ holds
    assert dev.decide(c, [0.8, 0.6, 0.1, 0.1], 0.80001, 0.2)[1] == "below_tau"
    assert dev.decide(c, [0.8, 0.6, 0.1, 0.1], 0.8, 0.20001)[1] == "below_mu"


def test_fewer_than_500_answered_in_every_configuration_gives_no_verdict():
    cfgs = [{"wrong_cp95": 0.02, "answered": a, "coverage": 0.4} for a in (10, 200, 499)]
    assert dev.choose(cfgs)["decision"] == "no_verdict_dev_too_small"
    cfgs.append({"wrong_cp95": 0.02, "answered": 500, "coverage": 0.4})
    assert dev.choose(cfgs)["decision"] == "failed_no_eligible"


def test_gazetteer_holds_no_ip_and_no_alias_surface_form():
    import re
    g = dev.teacher_gazetteer(t1.families())
    assert not any(re.fullmatch(r"\d+\.\d+\.\d+\.\d+", n) for n in g.names)
    # every name is a canonical generator shape: syllable, optional hyphen, digits, optional letter, optional domain
    shape = re.compile(r"(kx|node|pve|hv|srv|vm|app|db|web|gw|lab|core|edge|zt|qa|rx|mx|nova)-?\d{1,2}[abx]?(\.lab\.example|\.corp\.example)?")
    assert all(shape.fullmatch(n) for n in g.names)


def test_z13_2_gold_shapes():
    assert dev.z13_2_gold(["none"]) is None and dev.z13_2_gold([]) is None and dev.z13_2_gold(None) is None
    assert dev.z13_2_gold(["count_guests", "kx-3a", "none"]) == ("count_guests", "kx-3a", None)
    assert dev.z13_2_gold(["absent_unit", "kx-3a", "cron"]) == ("absent_unit", "kx-3a", "cron")
    with pytest.raises(SystemExit):
        dev.z13_2_gold({"t": 1})


class FakeScorer:
    name = "FAKE"

    def __init__(self, fail_on=None):
        self.fail_on = fail_on or {}

    def too_long(self, q, s):
        return self.fail_on.get(q) == "long"

    def score(self, q, sents):
        how = self.fail_on.get(q)
        if how == "raise":
            raise RuntimeError("boom")
        if how == "nan":
            return [float("nan")] * len(sents)
        return [0.9 if "count ALL" in s or "zähle ALLE" in s else 0.1 for s in sents]


def test_score_questions_names_each_health_class_and_resumes(tmp_path):
    cands, _ = dev.candidates(G, "How many guests does kx-3a have?")
    qs = [{"id": str(i), "question": q, "cands": cands} for i, q in enumerate(["ok", "long", "raise", "nan"])]
    p = tmp_path / "s.jsonl"
    counts = dev.score_questions(qs, FakeScorer({"long": "long", "raise": "raise", "nan": "nan"}), p)
    assert counts == {"ok": 1, "too_long": 1, "error:RuntimeError": 1, "non_finite": 1}
    assert dev.score_questions(qs, FakeScorer(), p) == {}          # resumable: nothing scored twice
    s = dev.load_scores(p)
    assert s["0"] is not None and s["1"] is None and s["2"] is None and s["3"] is None
    best = max(range(len(cands)), key=lambda i: s["0"][i])
    assert cands[best].goal == ("count_guests", "kx-3a", None)


def test_cli_end_to_end_on_fake_rows(tmp_path, monkeypatch):
    fams = tmp_path / "families.json"
    fams.write_text(json.dumps(t1.families()))
    rows = tmp_path / "rows.jsonl"
    with open(rows, "w") as f:
        for i in range(30):
            f.write(json.dumps({"family": "count_guests.en.0.plain", "split": "dev", "lang": "en", "source": "phrasing",
                                "question": f"How many guests does kx-{i}a have in total?",
                                "label": {"kind": "count_guests", "node": f"kx-{i}a"}}) + "\n")
            f.write(json.dumps({"family": "none.ip.plain", "split": "dev", "lang": "en", "source": "phrasing",
                                "question": "How many guests run on 10.1.2.3?", "label": {"kind": "none"}}) + "\n")
            f.write(json.dumps({"family": "x", "split": "train", "lang": "en", "source": "phrasing", "question": "train row",
                                "label": {"kind": "none"}}) + "\n")
    out = tmp_path / "out"
    monkeypatch.setattr(sys, "argv", ["z", "questions", str(rows), str(out), "--families", str(fams)])
    assert dev.main() == 0
    meta = json.loads((out / "questions_meta.json").read_text())
    assert meta["counts"] == {"teacher": 60, "z13-2": 0} and meta["answerable"] == 30
    assert meta["gold_not_in_candidates"] == 0 and meta["zero_atom_candidates"] == {"teacher": 30, "z13-2": 0}
    qs = dev.load_questions(out / "questions.jsonl")
    dev.score_questions(qs, FakeScorer(), out / "scores_FAKE.jsonl")
    monkeypatch.setattr(sys, "argv", ["z", "grid", str(out), "FAKE"])
    assert dev.main() == 0
    monkeypatch.setattr(sys, "argv", ["z", "choose", str(out)])
    assert dev.main() == 0
    ch = json.loads((out / "choice.json").read_text())
    assert ch["decision"] == "no_verdict_dev_too_small"      # 30 answerable: far below 500
    monkeypatch.setattr(sys, "argv", ["z", "choose", str(out)])
    with pytest.raises(FileExistsError):                     # no step overwrites its file
        dev.main()


def test_questions_refuses_another_z13_2_file(tmp_path, monkeypatch):
    fams = tmp_path / "f.json"
    fams.write_text(json.dumps(t1.families()))
    (tmp_path / "rows.jsonl").write_text("")
    other = tmp_path / "dev_items.jsonl"
    other.write_text('{"id": 1}\n')
    monkeypatch.setattr(sys, "argv", ["z", "questions", str(tmp_path / "rows.jsonl"), str(tmp_path / "o"), "--families", str(fams),
                                      "--z13-2", str(other), "--kb", str(other)])
    with pytest.raises(SystemExit) as e:
        dev.main()
    assert "D6 H2" in str(e.value)


def test_model_module_without_torch_imports_and_names_limits():
    import z13small_dev_models as M
    assert M.LIMIT == {"R0": 512, "E": 512, "X1": 128, "X2": 128}
    assert M.sigmoid(0.0) == 0.5 and M.sigmoid(-800) >= 0.0 and M.sigmoid(800) <= 1.0
    src = (ROOT / "scripts/z13small_dev_models.py").read_text()
    assert "max_tokens" not in src and "truncation=True" not in src


def test_verified_dir_refuses_a_changed_file(tmp_path):
    import hashlib
    import z13small_dev_models as M
    d = tmp_path / "org__m" / "rev1"
    d.mkdir(parents=True)
    (d / "w.bin").write_bytes(b"weights")
    good = hashlib.sha256(b"weights").hexdigest()
    (tmp_path / "MANIFEST.json").write_text(json.dumps([{"id": "org/m", "revision": "rev1", "files": [{"name": "w.bin", "sha256": good}]}]))
    assert M.verified_dir("org/m", tmp_path) == d
    (d / "w.bin").write_bytes(b"changed")
    with pytest.raises(SystemExit) as e:
        M.verified_dir("org/m", tmp_path)
    assert "sha_mismatch" in str(e.value)


def test_derive_synonyms_uses_train_only_single_token_diffs_and_thresholds():
    fams = {f["id"]: f for f in t1.families()}
    fa = next(f for f in fams.values() if f["kind"] == "count_guests" and f["lang"] == "en" and f["template"].count("guests"))
    fb = next(f for f in fams.values() if f["kind"] == "count_guests" and f["lang"] == "en" and f["id"] != fa["id"]
              and f["template"] == fa["template"])
    rows = []
    for k, f in enumerate([fa, fa, fb, fb]):
        node = f"kx-{k}a"
        rows.append({"family": f["id"], "split": "train", "question": f["template"].format(node=node).replace("guests", "VMs"),
                     "label": {"kind": "count_guests", "node": node}})
    rows.append({"family": fa["id"], "split": "dev", "question": fa["template"].format(node="kx-9a").replace("guests", "boxes"),
                 "label": {"kind": "count_guests", "node": "kx-9a"}})
    got = dev.derive_synonyms([r for r in rows if r["split"] == "train"], fams)
    assert got == [{"from": "vms", "to": "guests", "count": 4, "families": 2}]
    assert dev.derive_synonyms(rows[:2], fams) == []                         # one family only: below SYN_MIN_FAMILIES
    rules_ = dev.synonyms_as_rules(got)
    g = dev.Gazetteer(frozenset({"kx-5a"}), frozenset(), frozenset())
    assert dev.p_plus(g, fa["template"].format(node="kx-5a").replace("guests", "VMs"), rules_)[0] == ("count_guests", "kx-5a", None)


def test_train_pairs_use_the_same_short_name_gold_as_dev():
    g = dev.Gazetteer(frozenset(), frozenset({"chronyd"}), frozenset())
    rows = [{"split": "train", "question": "Which guests of pve-11a.corp.example lack chronyd?",
             "label": {"kind": "absent_unit", "node": "pve-11a.corp.example", "unit": "chronyd"}},
            {"split": "train", "question": "How many guests run on 10.1.2.3?", "label": {"kind": "none"}},
            {"split": "dev", "question": "dev row", "label": {"kind": "none"}}]
    pairs, counts = dev.train_pairs(rows, g)
    assert counts["rows"] == 2 and counts["skipped_gold_not_in_candidates"] == 0
    pos = [s for _q, s, y in pairs if y == 1]
    assert pos == ["list the guests of Proxmox node pve-11a that do NOT have the systemd unit chronyd",
                   "liste die Gäste des Proxmox-Knotens pve-11a, die die systemd-Unit chronyd NICHT haben",
                   "none of these", "keiner davon"]
    assert not any("corp.example" in s for _q, s, _y in pairs)          # no FQDN positive that never appears as a candidate
    dev_gold = dev.gold_goal(rows[0]["label"])
    assert dev_gold == ("absent_unit", "pve-11a", "chronyd")


def test_merged_short_names_counts_groups_with_more_than_one_name():
    g = dev.Gazetteer(frozenset({"kx-3a", "kx-3a.lab.example", "kx-3a.corp.example", "vm-7b", "db-1.lab.example"}), frozenset(),
                      frozenset())
    assert dev.merged_short_names(g) == {"kx-3a"}


def test_model_root_can_be_set_per_host(monkeypatch):
    import importlib
    import z13small_dev_models as M
    monkeypatch.setenv("Z13SMALL_MODELS", "/somewhere/else")
    try:
        assert str(importlib.reload(M).MODELS) == "/somewhere/else"
    finally:
        monkeypatch.delenv("Z13SMALL_MODELS")
        assert str(importlib.reload(M).MODELS) == "<data root>/data/z13small"
