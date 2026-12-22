"""CPU tests for the stage-B pieces that need no model (ei_qwen.Order/plan_steps, run_ei_b.keep/variant_rows).
Run: python -m pytest -q test_ei_qwen.py"""
import random

import ei_qwen as Q
import run_ei_b as R


def test_order_covers_each_row_once_per_epoch():
    o = Q.Order(40, "t", accum=16)
    batches = [o.next() for _ in range(3)]  # 16 + 16 + 8 = one epoch of 40
    assert sorted(i for b in batches for i in b) == list(range(40))
    assert [len(b) for b in batches] == [16, 16, 8]


def test_plan_steps_matches_a_replay():
    lengths = [random.Random(i).randint(300, 5000) for i in range(12000)]
    steps, total = Q.plan_steps(lengths, "tag", 60_000_000)
    o = Q.Order(len(lengths), "tag")
    assert sum(sum(lengths[i] for i in o.next()) for _ in range(steps)) == total
    assert abs(total - 60_000_000) / 60_000_000 < 0.002  # at real sizes the granularity is tiny (one step ~ 0.04 M tokens)


def test_keep_shortest_two_over_rounds():
    k = R.keep(len, {"q": ["bbbb", "a"]}, {"q": ["cc", "a"], "r": []})
    assert k == {"q": ["a", "cc"]}


def test_variant_rows_only_for_no_hit():
    G = "s10(X,Y) :- p1(X,Z), p2(Z,Y).\nanswer(Y) :- s10(e1,Y), q1(Y).\n#show answer/1.\n"
    items = [{"id": "q1", "problem": "P", "G": G}, {"id": "q2", "problem": "P", "G": G}]
    rows = R.variant_rows(items, {"q1"}, "t")
    assert rows and all(p == "P" for p, _ in rows) and len(rows) <= R.N_VARIANTS


def test_a_tot_and_a_fin_share_first_batches_and_differ_in_steps():
    lengths = [random.Random(i).randint(300, 900) for i in range(13000)]
    b1, b2 = 7_800_000, 7_900_000
    st_tot, tok_tot = Q.plan_steps(lengths, "ct-ei:B:s0:a", b1 + b2)
    st_fin, tok_fin = Q.plan_steps(lengths, "ct-ei:B:s0:a", b2)
    assert st_tot > st_fin and abs(tok_tot - (b1 + b2)) / (b1 + b2) < 0.02 and abs(tok_fin - b2) / b2 < 0.02
    o1, o2 = Q.Order(len(lengths), "ct-ei:B:s0:a"), Q.Order(len(lengths), "ct-ei:B:s0:a")
    assert [o1.next() for _ in range(st_fin)] == [o2.next() for _ in range(st_fin)]


def test_eval_arms_name_both_controls():
    assert R.ARMS_EVAL == ("start", "a_tot", "a_fin", "b", "c")


def test_scorer_falsifier_2_needs_all_three_seeds_and_a_tie_is_not_ahead():
    import ei_b_score as S
    good = [("correct", "wrong")] * 60 + [("correct", "correct")] * 940
    tie = [("correct", "wrong")] * 5 + [("wrong", "correct")] * 5 + [("correct", "correct")] * 990
    r = S.compare({0: good, 1: good, 2: tie}, S.X_POINTS, S.Y_POINTS, S.ALPHA_H1, S.MIN_SEEDS_AHEAD)
    assert S.MIN_SEEDS_AHEAD == 3 and r["pooled"]["seeds_ahead"] == 2 and r["falsifiers"]["2_seeds_ahead"] and not r["holds"]
    r = S.compare({0: good, 1: good, 2: good}, S.X_POINTS, S.Y_POINTS, S.ALPHA_H1, S.MIN_SEEDS_AHEAD)
    assert r["holds"] and r["pooled"]["difference_points"] == 6.0


def test_scorer_falsifier_1_below_x():
    import ei_b_score as S
    small = [("correct", "wrong")] * 20 + [("correct", "correct")] * 980  # +2.0 points < X = 2.6
    r = S.compare({0: small, 1: small, 2: small}, S.X_POINTS, S.Y_POINTS, S.ALPHA_H1, S.MIN_SEEDS_AHEAD)
    assert r["falsifiers"]["1_difference_or_significance"] and not r["holds"]


def test_vinf_accepts_gold_refuses_filter_swap_accepts_rewrite_and_caches_200_sets():
    import ei_b_verify as BV
    import ei_verifier as V
    G = ("s10(X,Y) :- p1(X,Y).\ns11(X,Y) :- s10(X,Z), p2(Z,Y).\nanswer(Y) :- s11(e1,Y), q1(Y).\n#show answer/1.\n")
    facts = "p1(e1,e2).\np2(e2,e3).\nq1(e3).\np1(e4,e5).\np2(e5,e6).\nq2(e6).\n"
    it = {"id": "t-vinf", "G": G, "facts_prog": facts, "answer": "e3", "rules": {"src": "test"}}
    assert (BV.N_INF, BV.INF_TRIES, BV.INF_TAG) == (V.AUDIT2_SETS, V.AUDIT2_TRIES, "ct-ei:v2")  # audit2's sizes, not its tag
    with V.PersistentVerifier() as pv:
        assert R.vinf(it, G, pv)["accept"]
        assert BV.informative(it) and len(BV._SETS["t-vinf"]) == 200
        inlined = "s11(X,Y) :- p1(X,Z), p2(Z,Y).\nanswer(Y) :- s11(e1,Y), q1(Y).\n#show answer/1.\n"
        assert R.vinf(it, G.replace("q1(Y)", "q2(Y)"), pv)["accept"] is False  # a filter swap is refused
        assert R.vinf(it, inlined, pv)["accept"] is True  # an equivalent rewrite (s10 inlined) is accepted


def test_loop_sets_and_audit2_sets_are_separate_draws():
    import ei_b_verify as BV
    import ei_verifier as V
    G = ("s10(X,Y) :- p1(X,Y).\nanswer(Y) :- s10(e1,Y), q1(Y).\n#show answer/1.\n")
    it = {"id": "t-sep", "G": G, "facts_prog": "p1(e1,e2).\nq1(e2).\n", "answer": "e2", "rules": {"src": "test"}}
    loop = set(BV.inf_sets(it))
    audit = set(V.audit2_sets(it)[0])
    assert len(loop) > 150 and len(loop & audit) < 0.05 * len(loop)  # independent seeded draws; a chance repeat of a set is possible


def test_uninformative_question_is_flagged():
    import ei_b_verify as BV
    G = ("s10(X,Y) :- p1(X,Y), p2(X,Y), p3(X,Y), p4(X,Y), p5(X,Y), p6(X,Y).\nanswer(Y) :- s10(e1,Y), q1(Y), q2(Y), q3(Y).\n#show answer/1.\n")
    f = "p1(e1,e2).\np2(e1,e2).\np3(e1,e2).\np4(e1,e2).\np5(e1,e2).\np6(e1,e2).\nq1(e2).\nq2(e2).\nq3(e2).\n"
    it = {"id": "t-uninf", "G": G, "facts_prog": f, "answer": "e2", "rules": {"src": "test"}}
    assert not BV.informative(it)


def test_scorer_excludes_exactly_the_seen_blind_item():
    import ei_b_score as S
    assert S.EXCLUDED == frozenset({"ei-blind-BF4-D5-0"})


def test_scorer_direction_and_reading():
    import ei_b_score as S
    worse = [("wrong", "correct")] * 60 + [("correct", "correct")] * 940
    r = S.compare({0: worse, 1: worse, 2: worse}, S.X_POINTS, S.Y_POINTS, S.ALPHA_H1, S.MIN_SEEDS_AHEAD)
    assert not r["holds"] and r["opposite_significant"] and r["falsifiers"]["1_difference_or_significance"]


def test_scorer_counts_a_timeout_as_its_own_class_never_correct():
    import ei_b_score as S

    class FakeV:
        @staticmethod
        def verify(item, text, runner=None):
            return {"accept": False, "reason": "timeout on fact set 3"}
    old, S.BV = S.BV, FakeV
    try:
        assert S.classify({"id": "x"}, {"budget_hit": False, "text": "p"}, None) == "timeout"
    finally:
        S.BV = old


def test_measure_table_exit_rule():
    import ei_b_measure_table as MT
    m = {"questions": 20, "seed": 1, "budget_hits_in_samples": 0,
         "times": {"draw_sets_per_question_s": 1.0, "sample_per_question_s": 8.0, "verify_per_question_s": 2.0,
                   "train_per_step_s": 7.0, "tokens_per_step": 4000, "greedy_per_question_s": 1.5, "verified_programs": 100,
                   "verifier_timeouts": 0, "verifier_timeout_share": 0.0, "uninformative_questions": 0},
         "estimate": {"draw_sets_once_h": 0.3, "sampling_3_rounds_h": 8.3, "training_h": 10.2, "eval_5_arms_h": 6.5,
                      "per_seed_h": 25.3}}
    assert MT.verdict(m) == (True, [])
    assert "≈ 25.3 h" in MT.table(m, "RTX 3060")
    m["estimate"]["per_seed_h"] = 30.01
    assert not MT.verdict(m)[0]
    m["estimate"]["per_seed_h"] = 30.0  # the rule is "> 30 h": exactly 30 passes
    assert MT.verdict(m)[0]
    m["times"]["verifier_timeout_share"] = 0.0011
    ok, why = MT.verdict(m)
    assert not ok and "time-outs" in why[0]


def test_measure_table_host_label_is_required_and_used():
    import subprocess
    import sys
    from pathlib import Path
    import ei_b_measure_table as MT
    import pytest
    m = {"questions": 20, "seed": 0, "budget_hits_in_samples": 0,
         "times": {"draw_sets_per_question_s": 0.3, "sample_per_question_s": 5.5, "verify_per_question_s": 0.4,
                   "train_per_step_s": 7.1, "tokens_per_step": 9582, "greedy_per_question_s": 3.0, "verified_programs": 56,
                   "verifier_timeouts": 0, "verifier_timeout_share": 0.0, "uninformative_questions": 0},
         "estimate": {"draw_sets_once_h": 0.08, "sampling_3_rounds_h": 4.89, "training_h": 10.36, "eval_5_arms_h": 5.69,
                      "per_seed_h": 21.01}}
    head = MT.table(m, "RTX 3070").splitlines()[0]
    assert "RTX 3070" in head and "3060" not in head and "seed 0" in head
    with pytest.raises(ValueError):
        MT.table(m, " ")
    r = subprocess.run([sys.executable, str(Path(__file__).with_name("ei_b_measure_table.py")), "x.json"],
                       capture_output=True, text=True)
    assert r.returncode != 0 and "host label is required" in r.stderr
