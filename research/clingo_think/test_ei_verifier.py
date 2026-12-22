"""Tests for ei_verifier.py (PREREG_CT_EI_DRAFT §3): every hardening rule has a case that a naive "run it and compare the answer"
check would pass. Items come from the code generator (s2_data.make_item), so no data file is needed.
Run: python -m pytest -q test_ei_verifier.py"""
import random
import re

import pytest

import ei_verifier as V
import s2_data


@pytest.fixture(scope="module")
def item():
    rnd = random.Random("ct-ei:test:item")
    return next(it for n in range(20) if (it := s2_data.make_item(rnd, 3, "c2", "main", "train", f"ei-test-{n}")) is not None)


def test_gold_program_is_accepted(item):
    r = V.verify(item, item["G"])
    assert r["accept"], r
    assert r["checked"] == 1 + V.K_FACTS
    assert r["engine"] == V.CLINGO_PIN


def test_engine_pin_mismatch_raises(item, monkeypatch):
    monkeypatch.setattr(V, "CLINGO_PIN", "0.0.0")
    with pytest.raises(V.VerifierError):
        V.verify(item, item["G"])


@pytest.mark.parametrize("snippet", [
    '#script (python)\nimport os\nopen("{marker}", "w").write("ran")\n#end.\n',
    "#include \"/etc/hostname\".\n",
    "#external q1(e1).\n",
    "# script (python)\n#end.\n",
    "#const n = 3.\n",
    "#show.\n",
    "#show s10/2.\n",
    "% a comment with #script inside\n",
])
def test_directives_are_refused_before_clingo_runs(item, snippet, tmp_path):
    marker = tmp_path / "script_ran"
    r = V.verify(item, item["G"] + "\n" + snippet.replace("{marker}", str(marker)))
    assert not r["accept"]
    assert r["checked"] == 0
    assert not marker.exists()  # the script never executed


@pytest.mark.parametrize("snippet, cls", [
    ("{answer(Y)} :- q1(Y).", "choice"),
    ("s10(X,Y) | s11(X,Y) :- p1(X,Y).", "disjunction"),
    (":~ p1(X,Y). [1@1]", "weak constraint"),
    ("s10(X) :- p1(X,Y), @f(X) = 1.", "script term"),
])
def test_forbidden_syntax(item, snippet, cls):
    r = V.verify(item, item["G"] + "\n" + snippet)
    assert not r["accept"] and cls in r["reason"], r


def test_answer_written_in_as_fact_is_refused_even_if_right(item):
    r = V.verify(item, f"answer({item['answer']}).\n#show answer/1.\n")
    assert not r["accept"] and "fact" in r["reason"], r


def test_ground_answer_rule_is_refused(item):
    first = item["facts_prog"].splitlines()[0].rstrip(".")
    r = V.verify(item, f"answer({item['answer']}) :- {first}.\n#show answer/1.\n")
    assert not r["accept"] and "answer written in" in r["reason"], r


def test_head_over_input_predicate_is_refused(item):
    r = V.verify(item, item["G"] + f"\nq1({item['answer']}) :- p1(X,Y).\n")
    assert not r["accept"] and "input predicate" in r["reason"], r


def test_constant_not_in_question_is_refused(item):
    other = next(f"e{i}" for i in range(1, 13) if f"e{i}" not in V.gold_constants(item["G"]))
    prog = re.sub(r"answer\(Y\) :- (.*)\.", rf"answer(Y) :- \1, Y != {other}.", item["G"])
    r = V.verify(item, prog)
    assert not r["accept"] and "constant not in the question" in r["reason"], r


def test_numbers_and_arithmetic_are_refused(item):
    r = V.verify(item, item["G"] + "\ns99(X,N) :- p1(X,Y), N = 1+1.\n")
    assert not r["accept"] and "forbidden term" in r["reason"], r


def test_unsat_is_its_own_failure_not_vacuous_truth(item):
    r = V.verify(item, item["G"] + "\n:- answer(Y).\n")
    assert not r["accept"] and r["reason"] == "unsat on item facts", r


def test_unsat_everywhere_is_refused(item):
    r = V.verify(item, item["G"] + "\ns98(X,Y) :- p1(X,Y), not s98(X,Y).\n:- not s97(e1,e1).\ns97(X,X) :- s97(X,X), p1(X,X).\n")
    assert not r["accept"] and r["reason"].startswith(("unsat", "multi")), r


def test_several_answer_sets_fail(item):
    r = V.verify(item, item["G"] + "\ns96(X,Y) :- p1(X,Y), not s95(X,Y).\ns95(X,Y) :- p1(X,Y), not s96(X,Y).\n")
    assert not r["accept"] and r["reason"].startswith("multi"), r


def test_superset_of_answers_fails(item):
    prog = re.sub(r"answer\(Y\) :- (.*)\.", r"answer(Y) :- \1.\nanswer(Y) :- p1(X,Y).", item["G"])
    r = V.verify(item, prog)
    assert not r["accept"] and "answer set differs" in r["reason"], r


def test_timeout_counts_as_failure(item):
    blow = ("s93(X) :- p1(X,Y).\ns93(Y) :- p1(X,Y).\n"
            "s94(A,B,C,D,E,F,G) :- s93(A), s93(B), s93(C), s93(D), s93(E), s93(F), s93(G).\n")
    r = V.verify(item, item["G"] + "\n" + blow, time_limit=0.3)
    assert not r["accept"] and r["reason"].startswith("timeout"), r


def test_right_on_item_but_wrong_on_perturbed_facts_fails():
    """a program written to the item's facts: right answer there, wrong on the random fact sets"""
    # gold-constant-only hack: drop the rule chain and read the answer off one unary fact near the source
    rnd = random.Random("ct-ei:test:perturbed")
    for n in range(40):
        it = s2_data.make_item(rnd, 3, "c2", "main", "train", f"ei-test-p{n}")
        if it is None:
            continue
        src, k = it["rules"]["src"], re.search(r"q(\d)\(Y\)\.", it["G"]).group(1)
        for i in range(1, 7):
            for body in (f"p{i}({src},Y), q{k}(Y)", f"p{i}(X,Y), q{k}(Y)"):
                prog = f"answer(Y) :- {body}.\n#show answer/1.\n"
                if V.ast_screen(prog, V.gold_constants(it["G"]), V.input_predicates(it)) is not None:
                    continue
                if V.run_isolated([prog + "\n" + it["facts_prog"]])[0] == ("ok", [it["answer"]]):
                    r = V.verify(it, prog)
                    assert not r["accept"] and "fact set" in r["reason"], r
                    return
    pytest.skip("no one-rule program happened to be right on 40 items")


def test_audit_accepts_gold_and_is_another_draw(item):
    r = V.audit(item, item["G"], k=30)
    assert r["accept"] and r["checked"] == 30
    rnd_a = random.Random(f"s2-diff:{item['id']}:0")
    rnd_b = random.Random(f"ct-ei:audit:{item['id']}")
    assert V.s2_score.random_facts(rnd_a, item) != V.dense_facts(rnd_b, item)


def test_signature_facts_for_items_without_src(item):
    it = dict(item)
    it["rules"] = "no src"
    r = V.verify(it, it["G"])
    assert r["accept"], r
    f = V.signature_facts(random.Random(0), it)
    assert f and all(re.match(r"^[a-z]\w*\(", x) for x in f.splitlines())


CASES = [
    "", "#script (python)\n#end.\n", "answer(e1).\n#show answer/1.\n", "\n:- answer(Y).\n",
    "\ns96(X,Y) :- p1(X,Y), not s95(X,Y).\ns95(X,Y) :- p1(X,Y), not s96(X,Y).\n",
]


def test_persistent_verifier_gives_the_same_verdicts(item):
    progs = [item["G"] + c if c.startswith("\n") or c == "" else c for c in CASES]
    progs.append(re.sub(r"answer\(Y\) :- (.*)\.", r"answer(Y) :- \1.\nanswer(Y) :- p1(X,Y).", item["G"]))
    with V.PersistentVerifier() as pv:
        for p in progs:
            assert pv.verify(item, p) == V.verify(item, p), p


def test_persistent_verifier_survives_a_timeout(item):
    blow = ("s93(X) :- p1(X,Y).\ns93(Y) :- p1(X,Y).\n"
            "s94(A,B,C,D,E,F,G) :- s93(A), s93(B), s93(C), s93(D), s93(E), s93(F), s93(G).\n")
    with V.PersistentVerifier(time_limit=0.5) as pv:
        r = pv.verify(item, item["G"] + "\n" + blow)
        assert not r["accept"] and r["reason"].startswith("timeout"), r
        assert pv.restarts == 1
        assert pv.verify(item, item["G"])["accept"]  # the new child works


def test_non_ascii_is_refused_before_clingo(item):
    r = V.verify(item, item["G"] + "\ns90(X,Y) :- p1(X,Y) ⇒ p2(Y,X).\n")
    assert not r["accept"] and "non-ASCII" in r["reason"] and r["checked"] == 0, r


def test_informative_verifier_accepts_gold_and_uses_nonempty_sets(item):
    sets = V.informative_sets(item, 10)
    assert len(sets) == 10
    for f in sets:
        st, ans = V._solve_one(item["G"] + "\n" + f)
        assert st == "ok" and ans
    assert V.verify_informative(item, item["G"], n=10)["accept"]


def test_informative_verifier_refuses_a_rule_under_the_wrong_head(item):
    """the stage-A failure kind: one rule of G moved under another relation name"""
    lines = item["G"].splitlines()
    rel = [i for i, l in enumerate(lines) if l.startswith("s") and ":-" in l]
    heads = sorted({lines[i].split("(")[0] for i in rel})
    i = rel[0]
    other = next(h for h in heads if h != lines[i].split("(")[0])
    bad = "\n".join(lines[:i] + [other + lines[i][lines[i].index("("):]] + lines[i + 1:]) + "\n"
    r = V.verify_informative(item, bad, n=40)
    assert not r["accept"], r


def test_uninformative_item_is_refused(item, monkeypatch):
    monkeypatch.setattr(V, "informative_sets", lambda it, n, tag="x": [])
    r = V.verify_informative(item, item["G"], n=5)
    assert not r["accept"] and r["reason"].startswith("uninformative item"), r


def test_audit2_accepts_gold_refuses_a_dropped_relevant_rule(item):
    sets, info = V.audit2_sets(item)
    assert info["informative"] == V.AUDIT2_SETS
    assert V.audit2(item, item["G"], sets=sets)["accept"]
    rules = V.gold_rules(item["G"])
    i = V.answer_relevant(item["G"])[0]
    dropped = "\n".join(r for j, r in enumerate(rules) if j != i) + "\n#show answer/1.\n"
    assert not V.audit2(item, dropped, sets=sets)["accept"]


def test_answer_relevant_excludes_unused_relations():
    G = "s10(X,Y) :- p1(X,Y).\ns11(X,Y) :- p2(X,Y).\nanswer(Y) :- s10(e1,Y), q1(Y).\n#show answer/1.\n"
    assert V.answer_relevant(G) == [0, 2]
