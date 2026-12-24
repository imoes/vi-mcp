"""Tests for Z18FT (PREREG_Z18FT.md): z18ft_data.py, z18ft_infer.py, z18ft_slot.py, z18ft_score.py. CPU only, synthetic data only.

The Tango (1998) tests use the numbers printed in the paper (Statist. Med. 17:891-908): Table I, Section 6.1 (Table V) and
Section 6.2 (Table VII), and the closed forms (29), (31), (34).
"""
import json
import math
import random
import sys
from hashlib import sha256
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_data as D           # noqa: E402
import z18ft_data as FD        # noqa: E402
import z18ft_infer as FI       # noqa: E402
import z18ft_score as FS       # noqa: E402
import z18ft_slot as SL        # noqa: E402
import z18inv_infer as II      # noqa: E402
import z18v_step1 as ST        # noqa: E402

Z90 = 1.6448536269514722


# ------------------------------------------------------------------------------------------------------------ Tango
TABLE_I = [  # n, c, Z (Delta 0.1, b = 0), 90 % interval for pi_N - pi_S
    (30, 0, 1.83, -0.083, 0.083), (30, 1, 1.22, -0.136, 0.052), (30, 2, 0.61, -0.183, 0.022),
    (50, 0, 2.36, -0.051, 0.051), (50, 1, 1.89, -0.085, 0.032), (50, 2, 1.41, -0.114, 0.013),
    (80, 0, 2.98, -0.033, 0.033), (80, 1, 2.61, -0.054, 0.021), (80, 2, 2.24, -0.073, 0.009)]


@pytest.mark.parametrize("n,c,z,lo,hi", TABLE_I)
def test_tango_table_i(n, c, z, lo, hi):
    assert round(FS.tango_z(0, c, n, 0.1), 2) == z
    got_lo, got_hi = FS.tango_limits(0, c, n, 0.90)
    assert round(got_lo, 3) == lo and round(got_hi, 3) == hi


def test_tango_example_6_1_contact_lenses():
    # Table V: hydrogen peroxide (N) effective / thermal (S) ineffective = 0 = b; N ineffective / S effective = 1 = c; n = 44
    z = FS.tango_z(0, 1, 44, 0.1)
    assert round(z, 3) == 1.709
    assert round(1 - FS.NormalDist().cdf(z), 3) == 0.044
    assert round(FS.tango_limits(0, 1, 44, 0.90)[0], 3) == -0.096


def test_tango_example_6_2_marijuana():
    # Table VII: b = 9, c = 3, n = 32; Delta = 0 is McNemar's Z (eq. 31); 95 % score interval -0.027 to 0.390
    assert round(FS.tango_z(9, 3, 32, 0.0), 2) == 1.73
    lo, hi = FS.tango_limits(9, 3, 32, 0.95)
    assert round(lo, 3) == -0.027 and round(hi, 3) == 0.390


def test_tango_closed_forms():
    for n in (10, 44, 500):
        for d in (0.05, 0.1):
            assert math.isclose(FS.tango_z(0, 0, n, d), math.sqrt(n * d / (1 - d)), rel_tol=1e-9)        # eq. (29)
        lo, hi = FS.tango_limits(0, 0, n, 0.90)                                                         # eq. (34)
        assert math.isclose(hi, Z90 ** 2 / (n + Z90 ** 2), rel_tol=1e-6) and math.isclose(lo, -hi, rel_tol=1e-6)
    for b, c in ((5, 2), (2, 5), (30, 10)):
        assert math.isclose(FS.tango_z(b, c, 500, 0.0), (b - c) / math.sqrt(b + c), rel_tol=1e-9)        # eq. (31)


def test_tango_monotone_and_duality():
    rng = random.Random(1)
    for _ in range(200):
        n = rng.randint(20, 600)
        b, c = rng.randint(0, n // 4), rng.randint(0, n // 4)
        zs = [FS.tango_z(b, c, n, -t / 100) for t in range(-95, 96, 5)]
        assert all(x >= y - 1e-9 for x, y in zip(zs, zs[1:]))           # Z falls as theta rises
        lo, hi = FS.tango_limits(b, c, n, 0.90)
        assert lo <= (b - c) / n <= hi
        # the paper's duality (Section 4): equivalence at Delta <=> lower limit of the 1 - 2 alpha interval > -Delta
        for d in (0.01, 0.05):
            assert (FS.tango_z(b, c, n, d) > Z90) == (lo > -d) or abs(lo + d) < 1e-6


# ------------------------------------------------------------------------------------------------------------ verdicts
def per(ids, right):
    return [{"id": i, "pred": None, "failure": None, "correct": i in right} for i in ids]


def ni_for(n, both, new_only, std_only):
    ids = list(range(n))
    new = set(range(both)) | set(range(both, both + new_only))
    std = set(range(both)) | set(range(both + new_only, both + new_only + std_only))
    return FS.noninferiority(per(ids, new), per(ids, std))


def test_primary_rows():
    assert FS.primary_verdict(False, ni_for(500, 300, 0, 0)) == "NOT TESTABLE"
    assert FS.primary_verdict(True, None) == "NOT TESTABLE"
    assert FS.primary_verdict(True, ni_for(500, 300, 0, 5)) == "FALSIFIED"        # estimate 5/500 = delta: >= delta
    assert FS.primary_verdict(True, ni_for(500, 300, 0, 4)) == "NOT SHOWN"        # estimate below, bound above delta
    assert FS.primary_verdict(True, ni_for(500, 300, 0, 0)) == "SUPPORTED"        # no discordant pair: bound 0.0054 < 0.01
    v = ni_for(500, 300, 0, 0)
    assert math.isclose(v["upper_bound"], Z90 ** 2 / (500 + Z90 ** 2), rel_tol=1e-6)
    v = ni_for(500, 300, 3, 1)
    assert v["a_only"] == 3 and v["b_only"] == 1 and math.isclose(v["std_minus_new"], -2 / 500)


def test_holm_and_secondary_rows():
    assert FS.holm({"S-a": 0.01, "S-b": 0.04}) == {"S-a": 0.02, "S-b": 0.04}
    assert FS.holm({"S-a": 0.03, "S-b": 0.02}) == {"S-b": 0.04, "S-a": 0.04}
    win = {"a_correct": 10, "b_correct": 5, "p_one_sided": 0.01}
    weak = {"a_correct": 10, "b_correct": 9, "p_one_sided": 0.3}
    tie = {"a_correct": 9, "b_correct": 9, "p_one_sided": 0.6}
    v = FS.secondary_verdicts(True, {"S-a": {"greedy": win, "sampled_median": win}, "S-b": {"greedy": win, "sampled_median": tie}})
    assert v["S-a"]["verdict"] == "SUPPORTED" and v["S-b"]["verdict"] == "FALSIFIED" and v["S-b"]["p_iut"] == 0.6
    v = FS.secondary_verdicts(True, {"S-a": {"greedy": win, "sampled_median": weak}, "S-b": {"greedy": win, "sampled_median": win}})
    assert v["S-a"]["verdict"] == "NOT SHOWN" and v["S-b"]["verdict"] == "SUPPORTED"
    assert FS.secondary_verdicts(False, None)["S-a"]["verdict"] == "NOT TESTABLE"


# ------------------------------------------------------------------------------------------------------------ rules
def row(i, pred, failure, gold):
    return {"id": i, "pred": pred, "failure": failure, "correct": pred is not None and pred == gold[i]}


def test_rules_all_branches():
    gold = {1: "True", 2: "Uncertain", 3: "False", 4: "Uncertain", 5: "True", 6: "Uncertain"}
    w = [row(1, "True", None, gold), row(2, None, "inconsistent", gold), row(3, None, "inconsistent", gold),
         row(4, None, "unparsed", gold), row(5, "False", None, gold), row(6, "Uncertain", None, gold)]
    r = [row(1, "False", None, gold), row(2, "Uncertain", None, gold), row(3, "False", None, gold),
         row(4, "Uncertain", None, gold), row(5, "True", None, gold), row(6, "True", None, gold)]
    c = [row(1, "False", None, gold), row(2, "Uncertain", None, gold), row(3, None, "runaway", gold),
         row(4, "Uncertain", None, gold), row(5, "Uncertain", None, gold), row(6, "Uncertain", None, gold)]
    out = FS.rules(w, r, gold, c)
    ok = {k: [x["correct"] for x in v] for k, v in out.items()}
    assert ok["R-B"] == [True, True, True, False, False, True]
    assert ok["R-U"] == [True, True, False, False, False, True]
    assert ok["R-C"] == [True, True, False, False, False, True]
    assert [x["branch"] for x in out["R-G"]] == ["C", "R1.7", "R1.7", "C_kept", "W", "W"]
    assert ok["R-G"] == [False, True, True, True, False, True]
    # coordinator point 7: C Uncertain and R-B Uncertain -> Uncertain, no tie-break (item 6: W's own Uncertain)
    assert out["R-G"][5]["pred"] == "Uncertain"
    # R-B equals the frozen Z18FB rule
    fb, routed = ST.fallback(w, r)
    assert [x["correct"] for x in fb] == ok["R-B"] and routed == 2


# ------------------------------------------------------------------------------------------------------------ data
WORDS = ["amber", "brisk", "cobalt", "dune", "ember", "fable", "glade", "harbor", "ivory", "jasper", "kelp", "lumen", "mire",
         "nimbus", "onyx", "pebble", "quill", "russet", "sable", "thistle"]


def synth_record(i, rng, three=True, gold="A"):
    name = f"Zorvak{i}"
    sents = [f"{name} is {rng.choice(WORDS)} and {rng.choice(WORDS)} number {i} {k}." for k in range(rng.randint(3, 6))]
    stmt = f"{name} is {rng.choice(WORDS)} {i}."
    opts = "A) True\nB) False\nC) Uncertain\n" if three else "A) True\nB) False\n"
    instr = (f"Context:\n{' '.join(sents)}\n\nQuestion: {FD.STEM}{stmt}\n\nOptions:\n{opts}")
    out = json.dumps({"reasoning": f"Made up. The correct option is: {gold}.", "answer": gold}, indent=2)
    return {"system": "sys", "instruction": instr, "input": "", "output": out}


def refs_of(lines_by_name):
    return {k: FD.keysets(v) for k, v in lines_by_name.items()}


def test_parse_record_accepts_and_maps_to_dev_format():
    rng = random.Random(3)
    rec, why = FD.parse_record(synth_record(7, rng, gold="C"), 7)
    assert why is None and rec["id"] == "pg5000_0007" and rec["answer"] == "C" and rec["options"] == D.OPT_UNCERTAIN
    item, g = D.read_test("medium", rec, 0)
    assert g == "Uncertain" and item["statement"].startswith("Zorvak7 is") and len(item["sentences"]) >= 3


def test_parse_record_rejects_by_class():
    rng = random.Random(4)
    base = synth_record(1, rng)
    two = synth_record(2, rng, three=False)
    assert not FD.is_three_option(two) and FD.is_three_option(base)
    bad = dict(base, instruction=base["instruction"].replace("Question: ", "Q: "))
    assert FD.parse_record(bad, 1) == (None, "markers")
    bad = dict(base, instruction=base["instruction"].replace("C) Uncertain", "C) Unknown"))
    assert FD.parse_record(bad, 1) == (None, "options")
    bad = dict(base, instruction=base["instruction"].replace("or uncertain?", "or unknown?"))
    assert FD.parse_record(bad, 1) == (None, "question")
    bad = dict(base, instruction=base["instruction"].replace("Context:\n", "Context:\n\n\nX. "))
    assert FD.parse_record(bad, 1) == (None, "context")
    bad = dict(base, output='{"reasoning": "none", "answer": "A"}')
    assert FD.parse_record(bad, 1) == (None, "gold_missing")
    bad = dict(base, output=json.dumps({"reasoning": "The correct option is: B.", "answer": "A"}))
    assert FD.parse_record(bad, 1) == (None, "gold_conflict")
    ok = dict(base, output='{"reasoning": "a "quote" breaks JSON. The correct option is: B.", "answer": "B"}')
    assert FD.parse_record(ok, 1)[0]["answer"] == "B"           # JSON that does not load: the phrase decides


def test_overlap_keys_exact_and_near():
    ref = refs_of({"r": ["Zorvak1 is amber.", "Kelp-glade is, brisk!"]})["r"]
    assert FD.hits(["zorvak1  is AMBER"], ref) == (1, 1)
    assert FD.hits(["Kelp glade is brisk."], ref) == (0, 1)
    assert FD.hits(["Zorvak2 is amber."], ref) == (0, 0)


def test_template_lines_skip_the_item_slot():
    tpl = ('Context:\nAnna is kind. Bob is tall.\n\nQuestion: Based on the above information, is the following statement true, '
           'false, or uncertain? Anna is tall.\n\nOptions:\nA) True\nB) False\nC) Uncertain\n\nThe correct option is: {\n  '
           '"reasoning": "Anna is kind. So it is uncertain.",\n  "answer": "C"\n}\n------\nContext:\n[[CONTEXT]]\n\nQuestion: '
           '[[QUESTION]]\n\nOptions:\n[[OPTIONS]]\n')
    lines, blocks = FD.template_lines(tpl)
    assert blocks == 1 and "Anna is tall." in lines and "So it is uncertain." in lines and "Bob is tall." in lines


def test_select_sample_exclusion_and_stops():
    rng = random.Random(5)
    recs = [synth_record(i, rng, three=(i % 3 != 0), gold="ABC"[i % 3]) for i in range(400)]
    first_line = FD.item_lines(FD.parse_record(recs[1], 1)[0])[0]
    second_line = FD.item_lines(FD.parse_record(recs[2], 2)[0])[0]
    refs = refs_of({"dev_medium": [first_line], "dev_hard": [second_line.replace(" ", "-")]})   # record 2: a near-only hit
    f, rep = FD.select(recs, refs, seed=11, n=100)
    assert rep["pool_three_option"] == 266 and rep["excluded_by_overlap"] == {
        "dev_medium:exact": 1, "dev_medium:near": 1, "dev_medium:any": 1,
        "dev_hard:exact": 0, "dev_hard:near": 1, "dev_hard:any": 1, "any": 2}
    assert rep["eligible"] == 264 and len(f) == 100 and not {"pg5000_0001", "pg5000_0002"} & {r["id"] for r in f}
    ids = [r["id"] for r in f]
    assert ids == sorted(ids)
    f2, _ = FD.select(recs, refs, seed=11, n=100)
    assert [r["id"] for r in f2] == ids                                   # deterministic
    eligible = sorted(i for i in range(400) if i % 3 != 0 and i not in (1, 2))
    want = sorted(random.Random(11).sample(eligible, 100))
    assert ids == [FD.ID_FMT.format(i) for i in want]                     # random.Random(SEED).sample over the sorted pool
    with pytest.raises(SystemExit, match="eligible"):
        FD.select(recs, refs, seed=11, n=300)
    broken = list(recs)
    for i in range(1, 12):                                               # 8 three-option rejections > 1 % of 266 = 2
        if i % 3:
            broken[i] = dict(recs[i], output="{}")
    with pytest.raises(SystemExit, match="rejections"):
        FD.select(broken, refs, seed=11, n=100)
    ok = list(recs)
    ok[4] = dict(recs[4], output="{}")                                   # 1 rejection <= 2: the build goes on
    _, rep = FD.select(ok, refs, seed=11, n=100)
    assert rep["rejected"] == {"gold_missing": 1}


def test_build_dry_run_on_synthetic_records(tmp_path):
    """The whole build from loaded inputs, synthetic only: outputs, no gold on the GPU-side files, 0/0 overlap on F."""
    rng = random.Random(6)
    recs = [synth_record(i, rng, three=(i % 4 != 0), gold="ABC"[i % 3]) for i in range(900)]
    dev_rec = {"id": 1, "context": "Quorra is brisk. Quorra is dune.", "question": FD.STEM + "Quorra is kelp.",
               "options": D.OPT_UNCERTAIN, "answer": "B"}
    shared = FD.parse_record(recs[5], 5)[0]
    dev_rec2 = dict(dev_rec, id=2, context=shared["context"])             # a dev item sharing record 5's context
    tpl = ('Context:\nAnna is kind.\n\nQuestion: ' + FD.STEM + 'Anna is tall.\n\nOptions:\nA) True\n\nThe correct option is: {\n'
           '  "reasoning": "Anna is kind.",\n  "answer": "C"\n}\n------\nContext:\n[[CONTEXT]]\n\nQuestion: [[QUESTION]]\n\n'
           'Options:\n[[OPTIONS]]')
    train = {"B": [{"messages": [{"role": "user", "content": "Write this.\nSentence: Anna is kind."}]}]}
    rep = FD.build_from(recs, {"dev_medium": ("medium", [dev_rec, dev_rec2])}, {"medium_CoT": tpl}, train, tmp_path, seed=7, n=500)
    assert rep["n"] == 500 and rep["overlap_zero"] and rep["excluded_by_overlap"]["dev_medium:any"] == 1
    assert sum(rep["labels"].values()) == 500
    assert rep["overlap_on_f"]["B"]["exact_line_hits"] == 0 and rep["overlap_on_f"]["dev_medium"]["near_line_hits"] == 0
    for name, keys in (("items_ft.jsonl", {"id", "sentences", "statement", "e_user", "letters"}),
                       ("v_items_ft.jsonl", {"id", "sentences", "statement", "testable", "partner", "v_prompt"}),
                       ("cot_items_ft.jsonl", {"id", "messages"})):
        rows = [json.loads(x) for x in (tmp_path / name).read_text(encoding="utf-8").splitlines()]
        assert len(rows) == 500 and all(set(r) == keys for r in rows), name      # no gold field goes to the GPU host
    v = [json.loads(x) for x in (tmp_path / "v_items_ft.jsonl").read_text(encoding="utf-8").splitlines()]
    assert all(x["testable"] and x["partner"] not in (None, x["id"]) for x in v)
    cot = json.loads((tmp_path / "cot_items_ft.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert cot["messages"][1]["content"].startswith("Context:\nAnna is kind.")
    assert rep["outputs_sha256"]["gold_ft.jsonl"] == sha256((tmp_path / "gold_ft.jsonl").read_bytes()).hexdigest()
    gold = [json.loads(x) for x in (tmp_path / "gold_ft.jsonl").read_text(encoding="utf-8").splitlines()]
    recs_out = json.loads((tmp_path / "records_ft.json").read_text(encoding="utf-8"))
    assert [g["id"] for g in gold] == [r["id"] for r in recs_out] == [r["id"] for r in rows]


# ------------------------------------------------------------------------------------------------------------ infer, slot
def test_infer_wrapper_adds_reader_only(tmp_path):
    assert set(FI.MODES) == {"vocab", "inv", "lstar", "reader"}
    p = tmp_path / "items_ft.jsonl"
    p.write_text(json.dumps({"id": "a", "sentences": ["X is y.", "Z is w."], "statement": "X is w."}) + "\n" +
                 json.dumps({"id": "b", "sentences": ["X is y."], "statement": "Q."}) + "\n", encoding="utf-8")
    work = FI.A.work_list("reader", [str(p)])
    assert work == II.work_list("reader", [str(p)])
    assert [k for k, _ in work] == ["X is y.", "Z is w.", "X is w.", "Q."]
    assert work[0][1] == D.R_PROMPT.format("X is y.") == II.PROMPT_READER.format("X is y.")


def test_host_diff_reuse_rule():
    assert SL.host_diff(dict(SL.HOST_REF)) == {}
    d = SL.host_diff(dict(SL.HOST_REF, driver_version="590.1"))
    assert list(d) == ["driver_version"] and d["driver_version"]["z18cot"] == "580.196.07"
    assert "image_id" in SL.host_diff(dict(SL.HOST_REF, image_id=None))      # not passed by the launcher -> re-measure
    assert set(SL.HOST_REF) == {"gpu_name", "driver_version", "torch", "transformers", "cuda", "image_id"}


def test_c_gate_refuses_reuse_with_a_host_difference(tmp_path):
    (tmp_path / "lstar_source.json").write_text(json.dumps({"source": "reused"}), encoding="utf-8")
    (tmp_path / "host_facts.json").write_text(json.dumps({"facts": dict(SL.HOST_REF, cuda="12.9")}), encoding="utf-8")
    g = FS.c_gate(tmp_path, ["a"], [])
    assert g["gate"] == "NOT TESTABLE" and any("reused although" in r for r in g["reasons"])


# ------------------------------------------------------------------------------------------------------------ slot dry run
def _dry_kit(tmp_path, monkeypatch, facts):
    """A pinned kit with stub inputs; the real pin check runs, the subprocess, nvidia-smi and the host facts are stubbed."""
    kit = tmp_path / "kit"
    (kit / "items").mkdir(parents=True)
    for rel in (*SL.V_ITEMS, *SL.R_ITEMS, SL.C_ITEMS):
        (kit / rel).write_text("{}\n", encoding="utf-8")
    (kit / "lstar_z18cot.json").write_text("{}\n", encoding="utf-8")
    SL.pin_kit(kit)
    calls = []

    def fake_step(self, name, cwd, args):
        calls.append((name, args[0], args[1]))
        for a in args[2:]:
            p = Path(a)
            if p.parent == self.kit / "out" and p.suffix in (".json", ".jsonl") and not p.exists():
                p.write_text("{}\n", encoding="utf-8")
        return 0.0

    monkeypatch.setattr(SL.B.Slot, "step", fake_step)
    monkeypatch.setattr(SL.B.Slot, "check_host", lambda self: self.log("host stub"))
    monkeypatch.setattr(SL.B.Slot, "memory_logger",
                        lambda self: (self.kit / "memory.log").write_text("2026-01-01T00:00:00Z 7\n", encoding="utf-8"))
    monkeypatch.setattr(SL, "host_facts", lambda env=None: dict(facts))
    return kit, calls


def test_route_slot_dry_run_runs_the_frozen_order(tmp_path, monkeypatch):
    kit, calls = _dry_kit(tmp_path, monkeypatch, SL.HOST_REF)
    assert SL.RouteSlot(kit, 4102444800.0).run() == 0
    names = [c[0] for c in calls]
    assert names == ["lstar", "lstar_R17", "vocab_V_s1", "vocab_V_s2", "vocab_V_s3",
                     "items_W_s1", "inv_W_s1", "items_W_s2", "inv_W_s2", "items_W_s3", "inv_W_s3",
                     "fol_R17_s1", "fol_R17_s2", "fol_R17_s3"]
    assert [c[1:] for c in calls if not c[0].startswith("items_")] == \
        [("z18ft_infer.py", m) for m in ["lstar"] * 2 + ["vocab"] * 3 + ["inv"] * 3 + ["reader"] * 3]
    log = (kit / "slot_z18ft_route.log").read_text(encoding="utf-8")
    assert "pins ok" in log and "ALL DONE" in log and SL.HARD_END_RULE in log
    assert json.loads((kit / "out" / "host_facts.json").read_text(encoding="utf-8"))["differs"] == {}
    calls.clear()                                    # a rerun skips every step with a .done marker
    SL.RouteSlot(kit, 4102444800.0).run()
    assert [c[0] for c in calls] == ["items_W_s1", "items_W_s2", "items_W_s3"]


@pytest.mark.parametrize("facts,source,names", [
    (SL.HOST_REF, "reused", ["cot_greedy_ft", "cot_s1_ft", "cot_s2_ft", "cot_s3_ft"]),
    (dict(SL.HOST_REF, driver_version="590.1"), "measured", ["lstar", "cot_greedy_ft", "cot_s1_ft", "cot_s2_ft", "cot_s3_ft"])])
def test_c_slot_dry_run_reuses_or_measures_lstar(tmp_path, monkeypatch, facts, source, names):
    kit, calls = _dry_kit(tmp_path, monkeypatch, facts)
    assert SL.CSlot(kit, 4102444800.0).run() == 0
    assert [c[0] for c in calls] == names and all(c[1] == "z18cot_infer.py" for c in calls)
    assert json.loads((kit / "out" / "lstar_source.json").read_text(encoding="utf-8"))["source"] == source
    assert "ALL DONE" in (kit / "slot_z18ft_c.log").read_text(encoding="utf-8")


# ------------------------------------------------------------------------------------------------------------ scorer dry run
STMT = {"True": "K(a)", "False": "¬K(a)", "Uncertain": "T(a)"}


def fol_rows(item, answer, key_of):
    """Reader rows for one item whose lines decide `answer` (a label, 'inconsistent', 'unparsed' or 'runaway')."""
    n = len(item["sentences"])
    prem = ["K(a)"] * n
    if answer == "inconsistent":
        prem[-1] = "¬K(a)"
    stmt = STMT.get(answer, "T(a)")
    rows = [{"key": key_of(item, i, s), "raw": f, "end": "eos", "oom": False}
            for i, (s, f) in enumerate(zip(item["sentences"] + [item["statement"]], prem + [stmt]))]
    if answer == "unparsed":
        rows[-1]["raw"] = "K(a"
    if answer == "runaway":
        rows[-1].update(raw="", end="runaway")
    return rows


def write_rows(path, rows):
    Path(path).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def other(label):
    return {"True": "False", "False": "Uncertain", "Uncertain": "True"}[label]


def test_scorer_dry_run_on_synthetic_slot_outputs(tmp_path):
    import z18v_items as VI
    rng = random.Random(8)
    recs = [synth_record(i, rng, gold="ABC"[i % 3]) for i in range(80)]
    build = tmp_path / "build"
    rep = FD.build_from(recs, {}, {"medium_CoT": "Context:\nAnna is kind.\n\nQuestion: q\n\nOptions:\n------\n[[CONTEXT]]"},
                        {}, build, seed=3, n=60)
    rep["pins"] = {"source_sha256": FD.SRC_PIN, "z18_split_sha256": FD.SPLIT_PIN, "train_sha256": dict(FD.TRAIN_PINS),
                   "template_sha256": dict(FS.CS.CD.TEMPLATE_PINS)}
    (build / "ft_report.json").write_text(json.dumps(rep), encoding="utf-8")
    items = [json.loads(x) for x in (build / "items_ft.jsonl").read_text(encoding="utf-8").splitlines()]
    gold = {json.loads(x)["id"]: json.loads(x)["gold"] for x in (build / "gold_ft.jsonl").read_text(encoding="utf-8").splitlines()}
    ro = tmp_path / "route"
    ro.mkdir()
    lstar = {"runs": [{"total_len": 38000, "oom": True}] * 3}
    for name in ("lstar.json", "lstar_R17.json"):
        (ro / name).write_text(json.dumps(lstar), encoding="utf-8")
    plan_w = {}           # per item: W's outcome on every seed (same on all seeds here)
    plan_r = {}           # per item: R1.7's outcome
    for k, it in enumerate(items):
        g = gold[it["id"]]
        plan_w[it["id"]] = [g, g, "inconsistent", "unparsed", other(g)][k % 5]
        plan_r[it["id"]] = [g, "Uncertain", other(g)][k % 3]
    for s in SEEDS_T:
        write_rows(ro / f"vocab_V_s{s}.jsonl", [{"key": it["id"], "raw": VI.v_line({("K", 1), ("T", 1)}, {"a"}), "end": "eos"}
                                                for it in items])
        VI.build(ro / f"vocab_V_s{s}.jsonl", s, ro, [build / "v_items_ft.jsonl"])
        write_rows(ro / f"inv_W_s{s}.jsonl", [r for it in items for r in fol_rows(it, plan_w[it["id"]],
                                                                                  lambda it_, i, s_: f"{it_['id']}#{i}")])
        seen, rows = set(), []
        for it in items:
            for r in fol_rows(it, plan_r[it["id"]], lambda it_, i, s_: s_):
                if r["key"] not in seen:
                    seen.add(r["key"])
                    rows.append(r)
        write_rows(ro / f"fol_R17_s{s}.jsonl", rows)
    res = FS.score(ro, None, build)
    assert res["gate_primary"]["gate"] == "TESTABLE", res["gate_primary"]["reasons"]
    # expected counts by hand
    rb = sum((plan_r[i] == gold[i]) if plan_w[i] == "inconsistent" else (plan_w[i] == gold[i]) for i in gold)
    ru = sum((gold[i] == "Uncertain") if plan_w[i] == "inconsistent" else (plan_w[i] == gold[i]) for i in gold)
    ni = res["H_T"]["R-U_vs_R-B"]
    assert (ni["a_correct"], ni["b_correct"], ni["n"]) == (ru, rb, 60)
    assert res["seeds"]["1"]["routed"] == sum(v == "inconsistent" for v in plan_w.values())
    assert res["H_T"]["verdict"] == FS.primary_verdict(True, ni)
    # slot 2: C answers the gold on even items, "Uncertain" on odd ones; runaway on item 0 of greedy
    co = tmp_path / "c"
    co.mkdir()
    (co / "lstar.json").write_text(json.dumps(lstar), encoding="utf-8")
    (co / "host_facts.json").write_text(json.dumps({"facts": dict(SL.HOST_REF, driver_version="999")}), encoding="utf-8")
    (co / "lstar_source.json").write_text(json.dumps({"source": "measured"}), encoding="utf-8")
    letter = {"True": "A", "False": "B", "Uncertain": "C"}
    for run in ("greedy", "s1", "s2", "s3"):
        rows = []
        for k, it in enumerate(items):
            ans = gold[it["id"]] if k % 2 == 0 else "Uncertain"
            rows.append({"key": it["id"], "raw": json.dumps({"reasoning": "r", "answer": letter[ans]}),
                         "end": "runaway" if (run == "greedy" and k == 0) else "eos", "oom": False})
        write_rows(co / f"cot_{run}_ft.jsonl", rows)
    res = FS.score(ro, co, build)
    assert res["gate_secondary"]["gate"] == "TESTABLE", res["gate_secondary"]["reasons"]
    v = res["secondary"]["verdicts"]
    assert set(v) == {"S-a", "S-b"} and all(x["verdict"] in ("SUPPORTED", "NOT SHOWN", "FALSIFIED") for x in v.values())
    c_greedy = sum(1 for k, it in enumerate(items) if k != 0 and (k % 2 == 0 or gold[it["id"]] == "Uncertain"))
    assert res["secondary"]["comparisons"]["S-a"]["greedy"]["b_correct"] == c_greedy
    # a missing R1.7 seed makes both NOT TESTABLE; a count never changes
    (ro / "fol_R17_s3.jsonl").unlink()
    res = FS.score(ro, co, build)
    assert res["gate_primary"]["gate"] == "NOT TESTABLE" and res["H_T"]["verdict"] == "NOT TESTABLE"
    assert all(x["verdict"] == "NOT TESTABLE" for x in res["secondary"]["verdicts"].values())


SEEDS_T = (1, 2, 3)
