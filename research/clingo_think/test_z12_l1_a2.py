"""CPU tests for PREREG_CT_Z12_L1_AMEND2 (z12_l1_a2.py); no model calls, no eval results read."""
import json
import random
from pathlib import Path

import pytest

import z12_l1_a2 as A
import z12_l1_data as D
import z12_pool as P

DATA = Path.home() / "Dev/data/ct/z12_l1/data"


def test_recorder_draws_like_random_choice():
    seq = list("abcdefghij")
    r1, r2 = random.Random("x"), A.Recorder("x", {id(seq): "inv"})
    assert [r1.choice(seq) for _ in range(50)] == [r2.choice(seq) for _ in range(50)]
    assert all(s == "inv" and 0 <= i < 10 for s, i in r2.log)


def test_author_prompt_shows_no_family_or_pool_sentence():
    texts = [P.family(s, i) for s in P.SLOTS for i in range(4)] + list(P.FAMILY4.values())
    pool = json.loads((Path.home() / "Dev/data/ct/z12_l1/pool.json").read_text())
    texts += [k["s"] for s in P.SLOTS for k in pool["slots"][s]["kept"]]
    for t in texts:
        assert t not in A.AUTHOR_PROMPT and t not in A.VERIFIER_PROMPT_HEAD
    # no held-out family 3/4 bigram leaks through the prompt either (the reading line is shared by every item and allowed)
    prompt_wo_reading = A.AUTHOR_PROMPT.replace(P.SD.READING, "")
    assert not (A.bigrams_a2(prompt_wo_reading) & A.heldout_family_bigrams())


def test_a2a_strips_placeholders_before_lower_casing():
    s = "Every {A} arrow that is {R}-linked to {C} things."
    assert "r" in P.words(s) and ("r", "linked") in P.bigrams(s)  # the frozen quirk (z12_pool is not edited)
    assert A.words_a2(s) == ["every", "arrow", "that", "is", "linked", "to", "things"]
    assert A.bigrams_a2(s) == {("arrow", "linked"), ("linked", "things")}
    assert A.bigrams_a2("{L1} first, {L2} links later") == {("first", "links"), ("links", "later")}
    assert all(len(w) > 1 or w == "a" for b in A.heldout_family_bigrams() for w in b)


def test_slot_rules_match_gold():
    for slot in P.SLOTS:
        gold, _, _ = P.gold_clauses(slot)
        inst = A.SLOT_RULES[slot].format(**(P.INST_Q if slot == "question" else P.INST))
        assert sorted(x.strip() for x in inst.split("   ")) == sorted(gold), slot


def test_filter_order_and_reasons():
    train = {"inv": ["An {A} link read backwards is an {R} link."]}
    f34 = {("opposite", "direction")}
    sents = ["{R} mirrors {A} with ends swapped 反.", "{R} mirrors {A}(X,Y).", "An {A} link read backwards is an {R} link.",
             "{R} holds wherever {A} holds in the opposite direction.", "Some {A} link read backwards makes {R}.",
             "{R} mirrors {A}, swapping its two ends.", "{R} mirrors {A}, swapping its two ends."]
    kept, dropped = A.filter_slot("inv", sents, train, f34, set())
    assert kept == ["{R} mirrors {A}, swapping its two ends."]
    why = list(dropped.values())
    assert why[0].startswith("script") and why[1] == "placeholders or syntax" and why[2] == "duplicate"
    assert why[3].startswith("held-out family 3/4 bigram") and why[4].startswith("training bigram")
    assert dropped["{R} mirrors {A}, swapping its two ends."] == "duplicate"  # the second copy


def test_check_requires_recursion_for_target_and_keeps_author_order(tmp_path):
    pytest.importorskip("clingo")
    filt = {s: {"asked": 0, "passed_filters": [], "dropped": {}} for s in P.SLOTS}
    filt["target"]["passed_filters"] = ["t0 {T} {L1} {L2}", "t1 {T} {L1} {L2}", "t2 {T} {L1} {L2}"]
    filt["inv"]["passed_filters"] = [f"i{j} {{A}} {{R}}" for j in range(12)]
    (tmp_path / "filtered.json").write_text(json.dumps(filt))
    ver, n = [], 0
    for slot in ("target", "inv"):
        for i, s in enumerate(filt[slot]["passed_filters"]):
            n += 1; ver.append({"n": n, "slot": slot, "i": i, "s": s, "filled": s})
    (tmp_path / "verify_items.json").write_text(json.dumps(ver))
    unrolled = ["s60(X,Y) :- s51(X,Y)."] + [
        "s60(X,Y) :- s51(X,Z0), " + ", ".join(f"s52(Z{j},Z{j + 1})" for j in range(d)) + f", Z{d}=Y." for d in range(1, 2)]
    rec = ["s60(X,Y) :- s51(X,Y).", "s60(X,Y) :- s60(X,Z), s52(Z,Y)."]
    ans = {"1": unrolled, "2": rec, "3": []}
    for v in ver[3:]:
        ans[str(v["n"])] = ["s50(X,Y) :- p1(Y,X)."] if v["i"] != 1 else ["s50(X,Y) :- p1(X,Y)."]
    (tmp_path / "verify_raw.json").write_text(json.dumps(ans))
    A.cmd_check(tmp_path)
    k = json.loads((tmp_path / "kept.json").read_text())
    assert k["slots"]["target"]["kept"] == ["t1 {T} {L1} {L2}"]
    assert k["slots"]["target"]["failed"]["t2 {T} {L1} {L2}"] == "empty reply"
    assert k["slots"]["target"]["failed"]["t0 {T} {L1} {L2}"] in ("not equivalent", A.recursive.__doc__ or "",
                                                                    "not recursive (an unrolled program only matches on bounded fact sets)")
    assert k["slots"]["inv"]["kept"] == [f"i{j} {{A}} {{R}}" for j in range(12) if j != 1][:10]
    assert k["short"]["target"] == 1 and "inv" not in k["short"]


@pytest.mark.skipif(not (DATA / "testD7F4.jsonl").exists(), reason="local lever-1 data not present")
def test_build_keeps_facts_names_answers_and_logs_wordings(tmp_path):
    w = tmp_path / "w"; w.mkdir()
    kept = {s: [P.family(s, i) for i in range(3)] for s in P.SLOTS}  # stand-ins: only the mechanics are tested here
    (w / "kept.json").write_text(json.dumps({"K": 3, "short": {}, "slots": {s: {"kept": v} for s, v in kept.items()}}))
    out = tmp_path / "out"
    A.cmd_build(w, DATA, out)
    old = {it["id"]: it for it in D.rows(DATA / "testD7F4.jsonl")}
    new = D.rows(out / "testD7F4W.jsonl")
    assert len(new) == 600 and (out / "audit.json").exists()
    for it in new[:50]:
        o = old[it["id"]]
        for f in ("facts_prog", "G", "answer", "rules", "depth"):
            assert it[f] == o[f]
        assert set(D.NAME.findall(it["problem"])) == set(D.NAME.findall(o["problem"]))
        _, sents, q = D.split_problem(it["problem"])
        assert len(it["a2_wordings"]) == len(sents) + 1 and it["a2_wordings"][-1][0] == "question"
        assert q == kept["question"][it["a2_wordings"][-1][1]].format(A=o["rules"]["src"], T=o["rules"]["T"], C=o["rules"]["k"])
    A_ = D.rows(out / "testD7F4W.jsonl")
    out2 = tmp_path / "out2"; A.cmd_build(w, DATA, out2)
    assert (out / "testD7F4W.jsonl").read_bytes() == (out2 / "testD7F4W.jsonl").read_bytes() and A_


@pytest.mark.skipif(not (DATA / "testD7F4.jsonl").exists(), reason="local lever-1 data not present")
def test_inverse_by_wording_and_analyze(tmp_path, capsys):
    w = tmp_path / "w"; w.mkdir()
    kept = {s: [P.family(s, i) for i in range(3)] for s in P.SLOTS}
    (w / "kept.json").write_text(json.dumps({"K": 3, "short": {}, "slots": {s: {"kept": v} for s, v in kept.items()}}))
    out = tmp_path / "out"; A.cmd_build(w, DATA, out)
    items = D.rows(out / "testD7F4W.jsonl")
    inv_items = [it for it in items if any(it["rules"][x]["form"] == "inv" for x in ("L1", "L2"))]
    it = inv_items[0]
    good = "\n".join(it["G"].splitlines()) if isinstance(it["G"], str) else "\n".join(it["G"])
    res = A.inverse_by_wording(it, good)
    assert res and all(ok for _, ok in res)
    assert not any(ok for _, ok in A.inverse_by_wording(it, "answer(Y) :- q1(Y)."))
    # synthetic eval files (no real results): W all correct, base all wrong
    adapter = "runs/GRP_s9/adapter"
    ev_w = {"args": {"arm": "GR", "adapter": adapter}, "sets": {"testD7F4W": {"items": [
        {"id": x["id"], "info": True, "gen": good if x is it else ""} for x in items]}}}
    ev_b = {"args": {"arm": "GR", "adapter": adapter}, "sets": {"testD7F4": {"items": [{"id": x["id"], "info": False} for x in items]}}}
    (tmp_path / "w.json").write_text(json.dumps(ev_w)); (tmp_path / "b.json").write_text(json.dumps(ev_b))
    capsys.readouterr()
    A.cmd_analyze(out, [f"{tmp_path / 'w.json'}={tmp_path / 'b.json'}"])
    rep = json.loads(capsys.readouterr().out)["GRP_s9"]
    assert rep["testD7F4W"] == [600, 600] and rep["testD7F4"] == [0, 600]
    assert rep["paired"]["only_W"] == 600 and rep["paired"]["mcnemar_p_descriptive"] < 1e-100
    assert all(a == n for a, n in rep["per_wording"].values())
    inv = rep["inverse_clause_per_inv_wording_first_try"].values()
    assert sum(a for a, _ in inv) == len(res) and sum(n for _, n in inv) > len(res)


def test_mcnemar_exact():
    assert A.mcnemar_exact(0, 0) == 1.0
    assert abs(A.mcnemar_exact(42, 8) - 1.2e-6) < 2e-7  # RESULT_Z12_L2 §2, seed 0: 42 vs 8 -> 1.2e-6


@pytest.mark.skipif(not (DATA / "testD7F4.jsonl").exists(), reason="local lever-1 data not present")
def test_gpt_set_has_its_own_file_and_draw(tmp_path):
    w = tmp_path / "w"; w.mkdir()
    kept = {s: [P.family(s, i) for i in range(3)] for s in P.SLOTS}
    (w / "kept.json").write_text(json.dumps({"K": 3, "short": {}, "slots": {s: {"kept": v} for s, v in kept.items()}}))
    out = tmp_path / "out"
    A.cmd_build(w, DATA, out, "claude"); A.cmd_build(w, DATA, out, "gpt")
    c, g = D.rows(out / "testD7F4W.jsonl"), D.rows(out / "testD7F4G.jsonl")
    assert [x["id"] for x in c] == [x["id"] for x in g] and g[0]["templates"] == "a2b"
    assert sum(x["a2_wordings"] != y["a2_wordings"] for x, y in zip(c, g)) > 500  # independent draws
    with pytest.raises(AssertionError):
        A.cmd_build(w, DATA, out, "gpt")  # never overwritten


def test_gpt_request_is_the_frozen_prompt_without_token_cap():
    import z12_l1_a2b_gpt as G
    pl = G.payload()
    assert pl["input"][0]["content"][0]["text"] == A.AUTHOR_PROMPT
    assert not {"max_output_tokens", "max_tokens", "n_predict", "temperature", "top_p"} & set(pl)
    lines = ['data: {"type":"response.created","response":{"id":"r1","model":"gpt-x"}}',
             'data: {"type":"response.output_text.delta","delta":"{\\"a\\": 1"}',
             'data: {"type":"response.output_text.delta","delta":"}"}', "data: [DONE]"]
    text, meta = G.parse_stream(lines)
    assert meta == {"created.id": "r1", "created.model": "gpt-x"} and text.endswith("}")
