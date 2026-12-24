"""Tests for z18cot_data.py, z18cot_infer.py (CPU parts) and z18cot_score.py (PREREG_Z18COT.md §4-§7).
Synthetic data only; every scorer test runs with string and with integer item ids (lesson of RESULT_Z18FB §0)."""
import json
import sys
from hashlib import sha256
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18cot_data as CD        # noqa: E402
import z18cot_infer as CI       # noqa: E402
import z18cot_score as CS       # noqa: E402
import z18fb_score as FS        # noqa: E402

N = 12
RIGHT, WRONG = ("p(a)", "p(a)"), ("p(a)", "q(a)")      # gold is True for every item


def dump(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


INT_IDS = False


def iid(i):
    return i if INT_IDS else f"m{i}"


# ------------------------------------------------------------------------------------------------------------ parser
@pytest.mark.parametrize("raw, letter, rule", [
    ('{\n  "reasoning": "x",\n  "answer": "A"\n}', "A", "json"),
    ('```json\n{"reasoning": "x", "answer": "B"}\n```', "B", "json"),
    ('{"reasoning": "x", "answer": "C) Uncertain"}', "C", "json"),
    ('{"answer": "A"} then again {"reasoning": "y", "answer": "B"}', "B", "json"),
    ('{"reasoning": "he said "no" twice", "answer": "C"}', "C", "answer_key"),
    ('{"reasoning": "unfinished", "answer": "B', "B", "answer_key"),
    ("Step 1 ... The correct option is: (A)", "A", "option_phrase"),
    ('{"reasoning": "x", "answer": "D"}', None, "unparsed"),
    ("", None, "unparsed"),
    ('{"reasoning": {"answer": "A"}, "answer": "B"}', "B", "json"),
])
def test_parse(raw, letter, rule):
    assert CS.parse(raw) == (letter, rule)


def test_per_item_counts_runaway_unparsed_and_missing_as_wrong():
    gold = {"a": "True", "b": "True", "c": "True", "d": "True"}
    rows = [{"key": "a", "raw": '{"answer": "A"}', "end": "eos"}, {"key": "b", "raw": '{"answer": "A"}', "end": "runaway"},
            {"key": "c", "raw": "no idea", "end": "eos"}]
    per = {x["id"]: x for x in CS.per_item_c(rows, ["a", "b", "c", "d"], gold)}
    assert per["a"]["correct"] and per["a"]["pred"] == "True"
    assert [per[k]["failure"] for k in "bcd"] == ["runaway", "unparsed", "missing"]
    assert not any(per[k]["correct"] for k in "bcd")


def test_per_item_matches_integer_ids_against_string_keys():
    per = CS.per_item_c([{"key": "7", "raw": '{"answer": "B"}', "end": "eos"}], [7], {7: "False"})
    assert per[0]["correct"]


# ------------------------------------------------------------------------------------------------------------ infer (CPU parts)
def test_decoding_settings():
    g, seed = CI.decoding("greedy")
    assert g["do_sample"] is False and seed is None and g["temperature"] is None and g["top_k"] is None
    s, seed = CI.decoding("s2")
    assert s == {"do_sample": True, "temperature": 0.7, "top_p": 0.8, "top_k": 20, "min_p": 0.0} and seed == 2
    with pytest.raises(SystemExit):
        CI.decoding("s4")


def test_order_is_independent_of_file_order_and_id_type():
    def w(i, n):
        return (i, [{"role": "system", "content": "s"}, {"role": "user", "content": "x" * n}])
    work = [w(10, 5), w(2, 5), w("b", 3), w(1, 9)]
    assert [x[0] for x in CI.order(work)] == ["b", 10, 2, 1]
    assert CI.order(list(reversed(work))) == CI.order(work)


def test_end_of_only_eos_ends_an_answer():
    assert CI.end_of([5, 6, 9, 7], {9}) == (2, "eos")
    assert CI.end_of([5, 6, 7], {9}) == (None, "runaway")


def test_split_halves():
    assert CI.split_halves([1, 2, 3]) == ([1, 2], [3])


# ------------------------------------------------------------------------------------------------------------ data
TEMPLATE = "Example...\n\nContext:\n[[CONTEXT]]\n\nQuestion: [[QUESTION]]\n\nOptions:\n[[OPTIONS]]\n\nThe correct option is:"


def test_create_prompt_as_provergen():
    rec = {"context": "  Ann is kind. \n", "question": " Is Ann kind? ", "options": [" A) True", "B) False ", "C) Uncertain"]}
    p = CD.create_prompt(TEMPLATE, rec)
    assert "Context:\nAnn is kind.\n\nQuestion: Is Ann kind?\n\nOptions:\nA) True\nB) False\nC) Uncertain\n\n" in p
    m = CD.messages(TEMPLATE, rec)
    assert m[0] == {"role": "system", "content": CD.SYSTEM} and m[1]["role"] == "user"


def make_src(tmp_path, monkeypatch, wrong_gold=False):
    data = tmp_path / "data"
    tpl = {"medium_CoT": TEMPLATE, "hard_CoT": TEMPLATE + " "}
    p = data / "src" / CD.TEMPLATE_FILE
    p.parent.mkdir(parents=True)
    p.write_text(json.dumps(tpl), encoding="utf-8")
    monkeypatch.setattr(CD, "TEMPLATE_PINS", {k: sha256(v.encode()).hexdigest() for k, v in tpl.items()})
    pins = dict(CD.D.PINS)
    for level, cfg in CD.LEVELS.items():
        recs = [{"id": i, "context": f"C{i}.", "question": f"Q{i}?", "options": ["A) True", "B) False", "C) Uncertain"],
                 "answer": "A", "reasoning": "r", "nl2fol": {}, "conclusion_fol": "x"} for i in range(4)]
        f = data / "src" / cfg["src"]
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(recs), encoding="utf-8")
        pins[cfg["src"]] = sha256(f.read_bytes()).hexdigest()
        gold = "False" if wrong_gold and level == "hard" else "True"
        dump(data / CD.GOLD_PATH.format(b=cfg["gold"]), [{"id": i, "gold": gold} for i in range(4)])
    monkeypatch.setattr(CD.D, "PINS", pins)
    return data


def test_build_writes_items_without_gold(tmp_path, monkeypatch):
    data = make_src(tmp_path, monkeypatch)
    rep = CD.build(data, tmp_path / "out")
    rows = [json.loads(x) for x in (tmp_path / "out/cot_items_medium.jsonl").read_text().splitlines()]
    assert len(rows) == 4 and set(rows[0]) == {"id", "messages"}
    assert "[[" not in rows[0]["messages"][1]["content"] and "C0." in rows[0]["messages"][1]["content"]
    assert rep["levels"]["hard"]["gold_check"] == "equal" and rep["levels"]["medium"]["template_examples_in_dev_contexts"] == 0


def test_build_stops_on_gold_mismatch_and_template_pin(tmp_path, monkeypatch):
    data = make_src(tmp_path, monkeypatch, wrong_gold=True)
    with pytest.raises(SystemExit):
        CD.build(data, tmp_path / "out")
    data2 = make_src(tmp_path / "b", monkeypatch)
    monkeypatch.setitem(CD.TEMPLATE_PINS, "hard_CoT", "0" * 64)
    with pytest.raises(SystemExit):
        CD.build(data2, tmp_path / "out2")


# ------------------------------------------------------------------------------------------------------------ scorer world
def zitem(i, prefix):
    return {"id": iid(i), "sentences": [f"{prefix} sentence {i}."], "statement": f"{prefix} statement {i}."}


@pytest.fixture(params=["str_ids", "int_ids"])
def world(tmp_path, monkeypatch, request):
    """R1.7 wrong everywhere; the Z18FB fallback right everywhere (W right, nothing routed); gold True for every item."""
    monkeypatch.setitem(globals(), "INT_IDS", request.param == "int_ids")
    data, cbuild, cout, fout, fbuild = (tmp_path / x for x in ("data", "cbuild", "cout", "fout", "fbuild"))
    fol = []
    for bench, prefix in (("medium", "M"), ("proverh", "H")):
        dump(data / f"kit/items/items_{bench}.jsonl", [zitem(i, prefix) for i in range(N)])
        dump(data / f"step3/gold_{bench}.jsonl", [{"id": iid(i), "gold": "True"} for i in range(N)])
        for i in range(N):
            fol += [{"key": f"{prefix} sentence {i}.", "raw": WRONG[0], "end": "stop"},
                    {"key": f"{prefix} statement {i}.", "raw": WRONG[1], "end": "stop"}]
    pins = {}
    for s in FS.SEEDS:
        p = data / f"main/rerun/final/fol_R1.7_s{s}.jsonl"
        dump(p, fol)
        pins[s] = sha256(p.read_bytes()).hexdigest()
    monkeypatch.setattr(FS, "BASELINE_PINS", pins)
    dump(fbuild / "v_items_medium.jsonl", [dict(zitem(i, "M"), testable=True, partner=iid((i + 1) % N), v_prompt="x")
                                           for i in range(N)])
    monkeypatch.setattr(CS, "FB_BUILD_PIN", sha256((fbuild / "v_items_medium.jsonl").read_bytes()).hexdigest())
    dump(fout / "w_s2_medium.jsonl", [dict(zitem(i, "M"), testable=True, inv="Predicates: p/1\nConstants: a") for i in range(N)])
    dump(fout / "inv_W_s2.jsonl", [r for i in range(N) for r in ({"key": f"{iid(i)}#0", "raw": RIGHT[0], "end": "stop"},
                                                                  {"key": f"{iid(i)}#1", "raw": RIGHT[1], "end": "stop"})])
    monkeypatch.setattr(CS, "FB_FILE_PINS", {n: sha256((fout / n).read_bytes()).hexdigest()
                                             for n in ("w_s2_medium.jsonl", "inv_W_s2.jsonl")})
    monkeypatch.setattr(CS, "FB_EXPECTED_CORRECT", N)
    cbuild.mkdir()
    (cbuild / "cot_items_report.json").write_text(json.dumps({"template_sha256": dict(CD.TEMPLATE_PINS)}), encoding="utf-8")
    cout.mkdir()
    (cout / "lstar.json").write_text(json.dumps({"runs": [{"total_len": 1000, "oom": True}]}), encoding="utf-8")
    return data, cbuild, cout, fout, fbuild


def write_c(cout, name, right, level="medium", infra=(), drop=()):
    """C-run file: items with index < right answer A (right), the rest answer B (wrong)."""
    rows = []
    for i in range(N):
        if i in drop:
            continue
        r = {"key": iid(i), "raw": json.dumps({"reasoning": "r", "answer": "A" if i < right else "B"}), "end": "eos", "oom": False}
        if i in infra:
            r = {"key": iid(i), "raw": "", "end": "runaway", "oom": True, "oom_total_len": 10}
        rows.append(r)
    dump(cout / f"cot_{name}_{level}.jsonl", rows)


def all_c(cout, greedy, sampled, level="medium"):
    write_c(cout, "greedy", greedy, level)
    for name, k in zip(CS.SAMPLED, sampled):
        write_c(cout, name, k, level)


def run(w):
    data, cbuild, cout, fout, fbuild = w
    return CS.score(cout, cbuild, fout, fbuild, data)


def test_supported_when_fallback_beats_both_arms(world):
    all_c(world[2], 0, (0, 1, 2))
    res = run(world)
    assert res["gate"]["gate"] == "TESTABLE", res["gate"]["reasons"]
    assert res["levels"]["medium"]["sampled_deciding_seed"] == 2
    assert res["H_C"]["fallback_vs_C_sampled_median"]["b_correct"] == 1
    assert res["H_C"]["verdict"] == "SUPPORTED"
    assert res["fallback"]["correct"] == N


def test_falsified_if_either_arm_ties(world):
    all_c(world[2], N, (0, 0, 0))
    assert run(world)["H_C"]["verdict"] == "FALSIFIED"
    all_c(world[2], 0, (N, N, N))
    assert run(world)["H_C"]["verdict"] == "FALSIFIED"


def test_not_shown_if_one_arm_is_close(world):
    all_c(world[2], 0, (10, 10, 10))       # 12 vs 10: discordant 2:0, p = 0.25
    assert run(world)["H_C"]["verdict"] == "NOT SHOWN"


def test_missing_preflight_partial_run_and_infra_are_not_testable(world, monkeypatch):
    all_c(world[2], 0, (0, 0, 0))
    (world[2] / "lstar.json").unlink()
    res = run(world)
    assert res["H_C"]["verdict"] == "NOT TESTABLE" and "preflight L* missing" in res["gate"]["reasons"]
    (world[2] / "lstar.json").write_text(json.dumps({"runs": [{"total_len": 1000, "oom": True}]}), encoding="utf-8")
    write_c(world[2], "s3", 0, drop=(5,))
    res = run(world)
    assert res["H_C"]["verdict"] == "NOT TESTABLE" and "C-s3 medium output is partial" in res["gate"]["reasons"]
    write_c(world[2], "s3", 0)
    monkeypatch.setattr(CS, "MAX_INFRA", 1)
    write_c(world[2], "greedy", 0, infra=(3, 4))
    res = run(world)
    assert res["gate"]["runs"]["greedy"]["infra_items"] == 2
    assert res["H_C"]["verdict"] == "NOT TESTABLE"
    write_c(world[2], "greedy", 0, infra=(3,))
    assert run(world)["H_C"]["verdict"] == "SUPPORTED"


@pytest.mark.parametrize("what", ["baseline", "fb_file", "fb_build", "template", "fb_value"])
def test_frozen_input_mismatch_is_not_testable(world, monkeypatch, what):
    all_c(world[2], 0, (0, 0, 0))
    if what == "baseline":
        monkeypatch.setitem(FS.BASELINE_PINS, 1, "0" * 64)
    elif what == "fb_file":
        monkeypatch.setitem(CS.FB_FILE_PINS, "inv_W_s2.jsonl", "0" * 64)
    elif what == "fb_build":
        monkeypatch.setattr(CS, "FB_BUILD_PIN", "0" * 64)
    elif what == "template":
        (world[1] / "cot_items_report.json").write_text(json.dumps({"template_sha256": {}}), encoding="utf-8")
    else:
        monkeypatch.setattr(CS, "FB_EXPECTED_CORRECT", N - 1)
    assert run(world)["H_C"]["verdict"] == "NOT TESTABLE"


def test_hard_is_descriptive_only(world):
    all_c(world[2], 0, (0, 0, 0))
    res = run(world)
    assert res["levels"]["hard"]["runs"]["greedy"] == {"state": "missing"}
    assert res["H_C"]["verdict"] == "SUPPORTED"
    all_c(world[2], 3, (1, 2, 3), level="hard")
    res = run(world)
    h = res["levels"]["hard"]
    assert h["runs"]["greedy"]["correct"] == 3 and h["sampled_deciding_seed"] == 2
    assert set(h["constants"]) == {"Uncertain", "False"} and h["constants"]["Uncertain"]["correct"] == 0
    assert h["c_vs_r17"]["greedy"]["a_correct"] == 3 and h["c_vs_r17"]["greedy"]["b_correct"] == 0
    assert res["H_C"]["verdict"] == "SUPPORTED"


def test_runaway_rate_is_reported(world):
    all_c(world[2], 0, (0, 0, 0))
    write_c(world[2], "greedy", 0, infra=(0,))
    g = run(world)["levels"]["medium"]["runs"]["greedy"]
    assert g["runaway"] == 1 and g["runaway_rate"] == pytest.approx(1 / N)


def test_two_sided():
    assert CS.two_sided(0, 0) == 1.0
    assert CS.two_sided(5, 0) == pytest.approx(2 / 32)
    assert CS.two_sided(0, 5) == CS.two_sided(5, 0)
