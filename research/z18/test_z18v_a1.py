"""Tests for PREREG_Z18V Amendment 1 (CPU only, synthetic data): z18v_infer_a1, z18v_gate_a1, z18v_slot_a1."""
import ast
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18v_gate_a1 as G       # noqa: E402
import z18v_infer as V0        # noqa: E402
import z18v_infer_a1 as A      # noqa: E402
import z18v_slot_a1 as SL      # noqa: E402

HERE = Path(__file__).resolve().parent


# ---------------------------------------------------------------------------------------------------------------- infer
def test_split_halves():
    assert A.split_halves([1]) == ([1], [])
    assert A.split_halves([1, 2, 3]) == ([1, 2], [3])
    assert A.split_halves(list(range(8))) == ([0, 1, 2, 3], [4, 5, 6, 7])


def test_batch_and_modes():
    assert A.BATCH <= 8
    assert A.MODES == ("vocab", "inv", "lstar")


def test_work_lists_are_the_frozen_ones(tmp_path):
    v = tmp_path / "v_items_proverh.jsonl"
    v.write_text("".join(json.dumps(x) + "\n" for x in [{"id": 1, "testable": True, "v_prompt": "P1"},
                                                        {"id": 2, "testable": False, "v_prompt": "P2"}]), encoding="utf-8")
    assert A.work_list("vocab", [v]) == V0.work_list("vocab", [v]) == [(1, "P1")]
    w = tmp_path / "w_s1_proverh.jsonl"
    w.write_text(json.dumps({"id": 1, "sentences": ["a"], "statement": "b", "testable": True, "inv": "I"}) + "\n", encoding="utf-8")
    assert A.work_list("inv", [w]) == V0.work_list("inv", [w])


def test_source_has_no_token_cap_and_recovers_outside_except():
    src = (HERE / "z18v_infer_a1.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    assert not [k for n in ast.walk(tree) if isinstance(n, ast.Call) for k in n.keywords
                if k.arg in ("max_new_tokens", "max_tokens", "n_predict")]
    sets = [n for n in ast.walk(tree) if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Attribute)
            and n.targets[0].attr == "max_new_tokens"]
    assert len(sets) == 1 and isinstance(sets[0].value, ast.Constant) and sets[0].value.value is None
    handlers = [h for n in ast.walk(tree) if isinstance(n, ast.Try) for h in n.handlers]
    assert len(handlers) == 2                      # lstar and run
    for h in handlers:
        assert h.name is None                      # the exception is not bound
        assert len(h.body) == 1 and isinstance(h.body[0], ast.Assign)
        assert h.body[0].targets[0].id == "failed"


# ----------------------------------------------------------------------------------------------------------------- gate
def write_jsonl(path, rows):
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def setup_gate(tmp_path, infra_items=0, lstar_runs=None, long_items=0):
    b = tmp_path / "build"
    b.mkdir()
    write_jsonl(b / "items_inv_proverh.jsonl", [{"id": i, "testable": True} for i in range(20)])
    write_jsonl(b / "items_inv_folio.jsonl", [{"id": 100 + i, "testable": True} for i in range(5)])
    out = tmp_path / "out"
    out.mkdir()
    if lstar_runs is not None:
        (out / "lstar.json").write_text(json.dumps({"runs": lstar_runs}), encoding="utf-8")
    for s in G.SEEDS:
        v = [{"key": i, "raw": "x", "end": "newline", "oom": False} for i in range(20)]
        for i in range(infra_items):
            v[i] = {"key": i, "raw": "", "end": "runaway", "oom": True, "oom_total_len": 300}
        for i in range(infra_items, infra_items + long_items):
            v[i] = {"key": i, "raw": "", "end": "runaway", "oom": True, "oom_total_len": 34000}
        write_jsonl(out / f"vocab_V_s{s}.jsonl", v)
        write_jsonl(out / f"inv_W_s{s}.jsonl", [{"key": f"{i}#0", "raw": "f", "end": "newline", "oom": False} for i in range(20)])
        write_jsonl(out / f"inv_Wother_s{s}.jsonl", [])
    return out, b


LSTAR = [{"total_len": 36000, "oom": True}, {"total_len": 35500, "oom": True}, {"total_len": 36100, "oom": True}]


def test_gate_missing_preflight_is_not_testable(tmp_path):
    out, b = setup_gate(tmp_path, lstar_runs=None)
    r = G.gate(out, b)
    assert r["gate"] == "NOT TESTABLE" and "preflight" in r["reasons"][0]


def test_gate_classes_and_threshold(tmp_path):
    out, b = setup_gate(tmp_path, infra_items=5, long_items=3, lstar_runs=LSTAR)
    r = G.gate(out, b)
    assert r["lstar"]["L_star"] == 35500 and r["threshold_total_len"] == 0.9 * 35500
    assert r["seeds"]["1"]["vocab_V_s1"]["proverh"] == {"long": 3, "infra": 5, "runaway_no_oom": 0}
    assert r["seeds"]["1"]["gate_infra_proverh_items"] == 5
    assert r["gate"] == "TESTABLE"                 # 5 is not more than MAX_INFRA


def test_gate_more_than_five_infra_is_not_testable(tmp_path):
    out, b = setup_gate(tmp_path, infra_items=6, lstar_runs=LSTAR)
    r = G.gate(out, b)
    assert r["gate"] == "NOT TESTABLE" and "6 ProverQA-hard items" in r["reasons"][0]


def test_gate_union_of_v_and_w_counts_items_once(tmp_path):
    out, b = setup_gate(tmp_path, infra_items=4, lstar_runs=LSTAR)
    rows = [{"key": f"{i}#0", "raw": "", "end": "runaway", "oom": True, "oom_total_len": 200} for i in (0, 1, 2, 3, 4, 5)]
    write_jsonl(out / "inv_W_s2.jsonl", rows)
    r = G.gate(out, b)
    assert r["seeds"]["2"]["gate_infra_proverh_items"] == 6 and r["gate"] == "NOT TESTABLE"
    assert r["seeds"]["1"]["gate_infra_proverh_items"] == 4


def test_gate_no_oom_in_preflight_uses_reached_length(tmp_path):
    out, b = setup_gate(tmp_path, lstar_runs=[{"total_len": 40960, "oom": False}])
    r = G.gate(out, b)
    assert r["lstar"] == {"L_star": 40960, "any_oom": False, "repeats": 1, "total_lens": [40960]}


def test_gate_agreement_with_run1(tmp_path):
    out, b = setup_gate(tmp_path, lstar_runs=LSTAR)
    run1 = tmp_path / "run1"
    run1.mkdir()
    rows = [{"key": i, "raw": "x" if i % 2 else "y", "end": "newline", "oom": False} for i in range(20)]
    for s in G.SEEDS:
        write_jsonl(run1 / f"vocab_V_s{s}.jsonl", rows)
    r = G.gate(out, b, run1)
    assert r["seeds"]["1"]["vocab_V_s1"]["agreement_with_run1"] == {"both_without_oom": 20, "identical": 10, "share": 0.5}


# ----------------------------------------------------------------------------------------------------------------- slot
def test_kit_contents(tmp_path):
    vk = tmp_path / "vkit"
    (vk / "items").mkdir(parents=True)
    for f in SL.FROM_V_KIT:
        (vk / f).write_text("{}\n", encoding="utf-8")
    va = tmp_path / "vad"
    for s in (1, 2, 3):
        for root, name in ((vk / "b", f"B_s{s}"), (va, f"V_s{s}")):
            d = root / name
            d.mkdir(parents=True)
            (d / "adapter_model.safetensors").write_bytes(b"w" + name.encode())
            (d / "adapter_config.json").write_text("{}", encoding="utf-8")
    kit = tmp_path / "kit"
    lines = SL.build_kit(vk, va, kit)
    rels = sorted(x.split("  ", 1)[1] for x in lines)
    assert len(rels) == len(SL.KIT_FILES) + len(SL.FROM_V_KIT) + 12
    assert "v/V_s3/adapter_model.safetensors" in rels and "b/B_s1/adapter_config.json" in rels
    assert not any(r.startswith("data/") for r in rels)        # no training data: no training in this slot


def test_progress_line():
    assert A.progress_line("2026-12-18T01:02:03Z", "vocab_V_s1.jsonl", 16, 693, 1, 2) == \
        "2026-12-18T01:02:03Z progress vocab_V_s1.jsonl rows 16/693 oom_batches 1 oom_rows 2"


def test_slot_order_vocab_first_and_progress_env(tmp_path):
    calls = []

    class Fake(SL.Slot):
        def check_pins(self):
            calls.append("pins")

        def check_host(self):
            calls.append("host")

        def memory_logger(self):
            (self.kit / "memory.log").write_text("", encoding="utf-8")

        def infer(self, mode, adapter, name, args):
            calls.append(name)

        def step(self, name, cwd, args):
            calls.append(name)

    slot = Fake(tmp_path, 4102444800.0)
    assert slot.run() == 0
    assert calls == ["pins", "host", "lstar", "vocab_V_s1", "vocab_V_s2", "vocab_V_s3",
                     "items_W_s1", "inv_W_s1", "inv_Wother_s1", "items_W_s2", "inv_W_s2", "inv_Wother_s2",
                     "items_W_s3", "inv_W_s3", "inv_Wother_s3"]
    assert slot.env["Z18V_PROGRESS_LOG"] == str(slot.log_path)
