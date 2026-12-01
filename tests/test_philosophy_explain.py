"""philosophy-v2: a package stores only its clingo-object seed; prose is a translation checked by the round trip
prose → rebuilt seed → the original's answers and duties (clingo_object/philosophy_explain.py). The models are replaced by functions
here; the measurement with real models is in the CHANGELOG."""
import json
from pathlib import Path

import pytest

pytest.importorskip("clingo")

from clingo_object import philosophy as ph  # noqa: E402
from clingo_object import philosophy_explain as pe  # noqa: E402

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "kollektiv_principles_1.1.0.json"


def _rules(pkg, sep=" & "):
    return "\n".join(r.replace(" & ", sep) for _b, rs in ph.blocks(pkg["seed"])[0] for r in rs)


def test_no_package_stores_prose_and_every_rule_lies_in_a_marked_block():
    for name in ph.BUILTIN:
        pkg = ph.load(name)
        assert "principles" not in pkg and pkg["format"] == "philosophy-v2"
        bl, problems = ph.blocks(pkg["seed"])
        assert not problems and bl
        assert all(ph.MARKER.match(x) for x in pkg["seed"].splitlines() if x.startswith("#"))  # no title, no prose
    assert "principles" not in ph.PRIORITY_PROFILES["maximal-candidates-v1"]


def test_the_historical_prose_is_frozen_outside_the_package_and_never_loaded():
    fx = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert fx["version"] == "1.1.0" and "HISTORICAL" in fx["_note"] and "NEVER loaded" in fx["_note"]
    assert len(fx["principles"]) == 7 and fx["principles"][0]["id"] == "P1"
    module = (Path(ph.__file__).parent / "philosophy_kollektiv.py").read_text(encoding="utf-8")
    assert fx["principles"][0]["text"] not in module and "kollektiv_principles" not in module


def test_the_hash_never_covers_a_derived_translation():
    pkg = ph.load("kollektiv")
    assert ph.package_hash({**pkg, "translation": {"whole": {"prose": "anything"}}}) == ph.package_hash(pkg)


def test_normalize_fixes_syntax_never_meaning():
    asp = "- counts(S, P, O) :- line(S, P, O, I), author(S, A), I != A.\nabsent(S) <= closed(S), not pos(S)\nnever(value(S, V), ~reasoned(S))"
    assert pe.normalize(asp).splitlines() == ["counts(S, P, O) <= line(S, P, O, I) & author(S, A) & (I != A)",
                                              "absent(S) <= closed(S) & ~pos(S)", "never(value(S, V) & ~reasoned(S))"]
    # measured with qwen27b (15.11.2026): it wrote a constraint as a rule head four rounds in a row
    assert pe.normalize("never(value(S,V)) <= value(S,V) & ~grounded(S)") == "never(value(S,V) & value(S,V) & ~grounded(S))"


def test_a_faithful_back_translation_agrees_everywhere_and_a_lossy_one_does_not():
    pkg = ph.load("kollektiv")
    good = pe.round_trip(pkg, lambda m: "prose", lambda m: _rules(pkg, ", "), random_n=20, per_block=False,
                         names={"translator": "t", "back_translator": "b"})
    assert good["whole"]["agreement"] == 1.0 and good["whole"]["worlds"] == len(pkg["worlds"]) + 20 and good["derived"]
    lossy = _rules(pkg).replace(" & (I != A)", "")  # what the measured back-translator did: self-confirmation dropped
    bad = pe.round_trip(pkg, None, lambda m: lossy, prose="given prose", control="reference prose", random_n=40, per_block=False)
    assert bad["whole"]["agreement"] < 1.0 and bad["control"]["agreement"] == bad["whole"]["agreement"]
    assert any("control (reference prose" in x for x in pe.summary_lines(bad))


def test_a_rule_only_a_never_needs_is_seen_by_the_round_trip():
    # Run 11 (15.11.2026) garbled kollektiv's grund for value n; the round trip agreed on every world, because the verdict did not
    # compare reported violations. Without that rule the never(...) fires wherever a subject is n.
    pkg = ph.load("kollektiv")
    seed = pkg["seed"].replace("grund(S, snapshot, closed) <= value(S, n)\n", "")
    assert seed != pkg["seed"]
    facts = pe.worlds(pkg, 30, 77)
    r = pe.agreement(pkg, seed, facts)
    assert 0 < r["same"] < r["worlds"]
    assert pe.agreement(pkg, pkg["seed"], facts)["agreement"] == 1.0


def test_each_block_is_measured_on_its_own():
    pkg = ph.load("kollektiv")
    blocks = dict(ph.blocks(pkg["seed"])[0])

    def back(msgs):  # a back-translator that gets every block right except P1, where it drops the guard
        text = msgs[0]["content"]
        b = next(k for k in blocks if f"PROSE-{k}." in text)  # with the dot: PROSE-P1 is a prefix of PROSE-P10
        rules = "\n".join(blocks[b])
        return rules.replace(" & (I != A)", "") if b == "P1" else rules

    def trans(msgs):
        text = msgs[-1]["content"]
        for k in blocks:
            if f"rules of block {k} " in text:
                return f"PROSE-{k}."
        return "PROSE-P1."  # the whole seed: measured like P1 here
    r = pe.round_trip(pkg, trans, back, random_n=30)
    assert r["blocks"]["P1"]["agreement"] < 1.0
    assert all(r["blocks"][b]["agreement"] == 1.0 for b in blocks if b != "P1")


def test_the_repair_loop_feeds_clingos_message_back():
    pkg = ph.load("messung")
    answers = iter(["value(S, t) <= ~pos(S)", _rules(pkg)])  # S only in a negated literal: unsafe, clingo refuses
    seen = []

    def back(msgs):
        seen.append(msgs)
        return next(answers)
    r = pe.back_translate(pkg, "prose", back)
    assert r["rounds"] == 2 and r["errors"] and "clingo refused this" in seen[1][-1]["content"]
    assert pe.back_translate(pkg, "prose", lambda m: "value(S <= ", rounds=2).get("failed")


def test_explain_store_and_show_mark_the_translation_as_derived(gd, monkeypatch):
    from vi_mcp import philosophy, tools
    pkg = ph.load("kollektiv")
    monkeypatch.setattr(pe, "chat_client", lambda url, model=None, **k: (lambda m: _rules(pkg)) if "judge" in url else (lambda m: "The rules say …"))
    with pytest.raises(tools.Rejected, match="back-translator"):
        tools.call_tool("vi_philosophy", {"action": "explain", "name": "kollektiv", "url": "http://t/v1"}, "a", False)
    with pytest.raises(tools.Rejected, match="install it first"):
        tools.call_tool("vi_philosophy", {"action": "explain", "name": "kollektiv", "url": "http://t/v1", "judge_url": "http://judge/v1",
                                          "random": 5, "whole_only": True, "store": True}, "a", False)
    tools.call_tool("vi_philosophy", {"action": "install", "name": "kollektiv"}, "a", False)
    out = tools.call_tool("vi_philosophy", {"action": "explain", "name": "kollektiv", "url": "http://t/v1", "model": "m1",
                                            "judge_url": "http://judge/v1", "judge_model": "m2", "random": 5, "store": True}, "a", False)
    assert "DERIVED, never a source" in out and "stored as a derived translation" in out and "block P7" in out
    shown = tools.call_tool("vi_philosophy", {"action": "show", "name": "kollektiv"}, "a", False)
    assert "DERIVED translation (current)" in shown and "translator m1, back-translator m2" in shown and "The rules say" in shown
    t = philosophy.stored_translation("kollektiv")
    changed = {**pkg, "seed": pkg["seed"] + "# P8\nobligatory(report(S)) <= value(S, f)\n"}
    assert "STALE" in philosophy.translation_lines(changed, t)[0]  # a changed seed makes it stale, it never updates itself
    same = philosophy.explain("kollektiv", "http://judge/v1", None, "http://judge/v1", None, random_n=0, per_block=False)
    assert "not independent" in same["warning"]


FAKE_CODEX = r'''
import os, sys
args = sys.argv[1:]
if os.listdir(os.getcwd()) or sys.stdin.read():
    sys.exit(3)  # the judge must see nothing but the prompt: an empty directory, stdin closed
out = args[args.index("-o") + 1]
assert args[args.index("-C") + 1] == os.getcwd()
prompt = args[-1]
assert prompt.startswith("Do not run any commands and do not read any files") and "[user]" in prompt
if "FAIL" in prompt:
    sys.exit(7)
open(out, "w").write("```\n" + os.environ["FAKE_RULES"] + "\n```\n")
'''


def test_a_command_is_a_back_translator_and_sees_only_the_prompt(tmp_path, monkeypatch):
    import sys
    pkg = ph.load("messung")
    (tmp_path / "fake_codex.py").write_text(FAKE_CODEX)
    monkeypatch.setenv("FAKE_RULES", _rules(pkg))
    cmd = f"{sys.executable} {tmp_path / 'fake_codex.py'} exec -s read-only"
    judge = pe.command_client(cmd, "gpt-x")
    r = pe.round_trip(pkg, None, judge, prose="the description", random_n=0, per_block=False)
    assert r["whole"]["agreement"] == 1.0 and r["whole"]["repair_rounds"] == 1  # code fences stripped, like chat_client
    assert pe.command_name(cmd, "gpt-x") == f"{Path(sys.executable).name} gpt-x"
    with pytest.raises(RuntimeError, match="exited 7"):
        judge([{"role": "user", "content": "FAIL"}])  # a broken judge stops the run, it is never the model's failure
    (tmp_path / "echo.py").write_text("import sys; print(sys.argv[1].split('[user]')[1])")
    tpl = pe.command_client(f"{sys.executable} {tmp_path / 'echo.py'} {{prompt}}")
    assert tpl([{"role": "user", "content": "rules here"}]).startswith("rules here")  # a template: {prompt}, reply on stdout


# ── 0.73.1: the compile step of the round trip (the gate failed every prose, the control too) ────────────────────────────────────

FAILED = Path(__file__).resolve().parent / "fixtures" / "kollektiv_backtranslation_failed_20261126.json"


def test_a_stored_failed_back_translation_compiles_after_the_syntax_repairs():
    """The production models' whole-seed back-translation of 26.11.2026 was refused ('|' in a rule body, line 27) and scored 0/85.
    Split into two rules it compiles and is measured — a real number, not a silent pass: 48 of 85 worlds."""
    pkg = ph.load("kollektiv")
    stored = json.loads(FAILED.read_text(encoding="utf-8"))
    with pytest.raises(Exception):
        n_check(pkg, stored["whole_rebuilt"])  # as stored, it does not run
    text, fixed = pe.normalize_counted(stored["whole_rebuilt"])
    assert fixed == {"disjunctions": 1}
    pe._probe(pkg, text)
    facts = pe.worlds(pkg, 50, 77)
    ag = pe.agreement(pkg, text, facts, package_n=len(pkg["worlds"]))
    assert (ag["same"], ag["worlds"], ag["package_same"], ag["package_worlds"]) == (48, 85, 26, 35)


def n_check(pkg, seed):
    from clingo_object import notation as n
    n.check(ph.program({**pkg, "seed": seed}) + "\n" + pkg["worlds"][0]["facts"])


def test_prose_lines_markdown_equalities_disjunctions_and_unsafe_negation_are_repaired_by_name():
    raw = ("Here's the translated rule set:\n### Independent origins\n**independent_origin(O) <= evidence_kind(O, document) & "
           "~machine_made(O) & ~derives_from(O, R)**\n- same(S, T) <= line(S, P, O, I) & line(T, P, O, J) & (I = J)\n"
           "strong(S) <= three(S) | measured(S)\n")
    text, fixed = pe.normalize_counted(raw)
    assert text.splitlines() == ["independent_origin(O) <= evidence_kind(O, document) & ~machine_made(O) & ~derives_from(O, _)",
                                 "same(S, T) <= line(S, P, O, I) & line(T, P, O, J) & (I == J)",
                                 "strong(S) <= three(S)", "strong(S) <= measured(S)"]
    assert fixed == {"prose_lines": 1, "markdown": 1, "anonymous": 1, "equalities": 1, "disjunctions": 1}  # '###' is a comment
    assert pe.normalize("counts(S, P, O) <= line(S, P, O, I), author(S, A), I != A") == \
        "counts(S, P, O) <= line(S, P, O, I) & author(S, A) & (I != A)"  # unchanged behaviour for what worked before


def test_the_original_seed_survives_the_repairs_unchanged():
    pkg = ph.load("kollektiv")
    text, fixed = pe.normalize_counted(_rules(pkg))
    assert fixed == {} and pe.agreement(pkg, text, pe.worlds(pkg, 20, 77))["agreement"] == 1.0


def test_a_back_translation_that_never_runs_is_refused_with_a_named_class_and_its_raw_answers():
    pkg = ph.load("kollektiv")
    cut = "value(S, t) <= line(S, pos, O, I) &"  # a cut answer is not repaired into a shorter rule
    assert pe.normalize(cut) == cut
    bt = pe.back_translate(pkg, "prose", lambda m: cut, rounds=2)
    assert bt["failed"] and bt["failure_class"] == "syntax" and len(bt["raw"]) == 2 and len(bt["errors"]) == 2
    assert pe.back_translate(pkg, "prose", lambda m: "Sorry, I cannot.", rounds=1)["failure_class"] == "empty"
    r = pe.round_trip(pkg, None, lambda m: cut, prose="p", random_n=0, per_block=False)
    assert r["whole"]["agreement"] == 0.0 and r["whole"]["failure_class"] == "syntax" and r["whole"]["raw"]
    from vi_mcp import philosophy
    r.update(server_model=True, worlds={"package": 35, "random": 50})
    assert "class syntax" in philosophy.gate(r, pkg)[1]
