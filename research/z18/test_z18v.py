"""Tests for Z18 stage 1 (PREREG_Z18V): format, parser, data build, work lists, slot items and the scorer. CPU only.

The integration test simulates a perfect writer with Z18 B's already scored outputs (RESULT_Z18INV): V "writes" the gold
inventory, so W must reproduce B exactly and W-other must reproduce B-shuf. No new model output is read.
"""
import json
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18inv_data as ID      # noqa: E402
import z18inv_score as IS     # noqa: E402
import z18v_infer as VF       # noqa: E402
import z18v_items as VI       # noqa: E402
import z18v_score as VS       # noqa: E402
import z18v_slot as VSL       # noqa: E402

DATA = Path.home() / "Dev/data/z18"
B_BUILD = DATA / "z18inv/build1"
B_OUT = DATA / "z18inv/out"
V_BUILD = DATA / "z18v/build1"
HAVE_B = B_BUILD.exists() and B_OUT.exists() and V_BUILD.exists() and (DATA / "main/rerun/final").exists()


def write(path, rows):
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


# ------------------------------------------------------------------------------------------------------------ format
def test_v_line_round_trip():
    preds, consts = {("likes", 2), ("cat", 1)}, {"bob", "anne"}
    line = VI.v_line(preds, consts)
    assert line == "Predicates: cat/1, likes/2 | Constants: anne, bob"
    assert VI.parse_v_line(line) == (frozenset(preds), frozenset(consts))
    assert VI.parse_v_line(VI.v_line(preds, set())) == (frozenset(preds), frozenset())


@pytest.mark.parametrize("bad", [
    None, "", "Predicates: cat/1", "Predicates: cat/1 | Constants: a | Constants: b", "predicates: cat/1 | Constants: a",
    "Predicates: cat | Constants: a", "Predicates: cat/x | Constants: a", "Predicates:  | Constants: a",
    "Predicates: cat/1 | Constants: a b", "Predicates: cat/1, | Constants: a", "Predicates: c-at/1 | Constants: a",
    "Predicates: cat/1 | Consts: a"])
def test_malformed_lines_are_unparsed(bad):
    assert VI.parse_v_line(bad) is None


def test_inv_text_equals_b():
    assert VI.inv_text({("b", 2), ("a", 1)}, set()) == ID.inv_text({("b", 2), ("a", 1)}, set())
    assert VI.inv_text({("a", 1)}, {"y", "x"}) == ID.inv_text({("a", 1)}, {"y", "x"})


@pytest.mark.skipif(not HAVE_B, reason="Z18 B build not on this host")
def test_inv_text_equals_every_b_inventory():
    for bench in ("proverh", "folio"):
        for it in json_lines(B_BUILD / f"items_inv_{bench}.jsonl"):
            if it["testable"]:
                p, c = IS.parse_inv(it["inv"])
                assert VI.inv_text(p, c) == it["inv"]
                assert VI.parse_v_line(VI.v_line(p, c)) == (frozenset(p), frozenset(c))


def json_lines(path):
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]


# ------------------------------------------------------------------------------------------------------------ build
@pytest.mark.skipif(not V_BUILD.exists(), reason="stage-1 build not on this host")
def test_build_counts_and_disjointness():
    rep = json.loads((V_BUILD / "v_report.json").read_text(encoding="utf-8"))
    assert rep["rows"] == rep["problems"] == 3647
    assert rep["by_source"] == {"proofwriter": 3313, "folio": 334}
    for bench in ("proverh", "folio"):
        d = rep["disjointness"][bench]
        assert d["id_overlap"] == d["story_overlap"] == d["sentence_overlap"] == 0
    rows = json_lines(V_BUILD / "v_train.jsonl")
    assert len(rows) == 3647
    assert all(VI.parse_v_line(r["messages"][1]["content"]) is not None for r in rows)
    assert all(r["messages"][0]["content"].startswith("List the predicates with their arity") for r in rows)


@pytest.mark.skipif(not V_BUILD.exists(), reason="stage-1 build not on this host")
def test_vocab_work_list():
    work = VF.vocab_work_list([V_BUILD / "v_items_proverh.jsonl", V_BUILD / "v_items_folio.jsonl"])
    assert len(work) == 500 + 193
    assert len({k for k, _ in work}) == len(work)


# ------------------------------------------------------------------------------------------------------------ scorer units
def test_hv_verdict_boundaries():
    good = {"a_correct": 208, "b_correct": 156, "p_one_sided": 1e-9}
    assert VS.hv_verdict(True, 208, good) == "SUPPORTED"
    assert VS.hv_verdict(True, 207, dict(good, a_correct=207)) == "FALSIFIED"
    assert VS.hv_verdict(True, 208, dict(good, p_one_sided=0.2)) == "NOT SHOWN"
    assert VS.hv_verdict(False, 208, good) == "NOT TESTABLE"
    assert VS.gap_share(208) == 0.5 and VS.gap_share(260) == 1.0 and VS.gap_share(156) == 0.0


def test_unparsed_item_is_wrong_and_counted():
    inv_items = [{"id": "a", "sentences": ["s"], "statement": "t", "testable": True},
                 {"id": "b", "sentences": ["s"], "statement": "t", "testable": True}]
    gold = {"a": "True", "b": "Uncertain"}
    w_items = [dict(inv_items[1], inv="Predicates: p/1\nConstants: (none)")]
    fol = {"b#0": {"raw": "p(c)", "end": "newline"}, "b#1": {"raw": "q(c)", "end": "newline"}}
    per = VS.score_written(inv_items, gold, w_items, fol, "writer_unparsed")
    assert per[0] == {"id": "a", "pred": None, "failure": "writer_unparsed", "correct": False}
    assert per[1]["id"] == "b"
    assert VS.score_written(inv_items, gold, w_items, {"b#0": fol["b#0"]}, "writer_unparsed") is None


def test_inventory_quality_exact_and_arity():
    items = [{"id": "a", "testable": True, "inv": "Predicates: cat/1, likes/2\nConstants: bob"}]
    raw = [{"key": "a", "raw": "Predicates: Cat/1, fond/2 | Constants: bob, eve", "end": "newline"}]
    q = VS.inventory_quality(items, raw)
    assert q["predicates"]["hit"] == 1 and q["predicates"]["written"] == 2 and q["predicates"]["gold"] == 2
    assert q["constants"]["hit"] == 1 and q["constants"]["written"] == 2
    assert q["arity_signature"]["hit"] == 2
    q2 = VS.inventory_quality(items, [{"key": "a", "raw": "garbage", "end": "newline"}])
    assert q2["items_unparsed"] == 1 and q2["predicates"]["recall"] == 0.0 and q2["predicates"]["precision"] is None


# ------------------------------------------------------------------------------------------------------------ integration
@pytest.mark.skipif(not HAVE_B, reason="Z18 B outputs not on this host")
def test_perfect_writer_reproduces_b_and_b_shuf(tmp_path):
    """V 'writes' the gold inventory: z18v_items must give B's items, W must equal B, W-other must equal B-shuf."""
    so = tmp_path / "out"
    so.mkdir()
    gold_inv = {}
    for bench in ("proverh", "folio"):
        for it in json_lines(B_BUILD / f"items_inv_{bench}.jsonl"):
            if it["testable"]:
                gold_inv[it["id"]] = IS.parse_inv(it["inv"])
    for s in (1, 2, 3):
        write(so / f"vocab_V_s{s}.jsonl", [{"key": i, "raw": VI.v_line(*inv), "end": "newline"} for i, inv in gold_inv.items()])
        rep = VI.build(so / f"vocab_V_s{s}.jsonl", s, so, [V_BUILD / "v_items_proverh.jsonl", V_BUILD / "v_items_folio.jsonl"])
        assert rep["benches"]["proverh"]["writer_unparsed"] == 0 and rep["benches"]["proverh"]["w_items"] == 500
        for bench in ("proverh", "folio"):
            b_items = {it["id"]: it for it in json_lines(B_BUILD / f"items_inv_{bench}.jsonl") if it["testable"]}
            for it in json_lines(so / f"w_s{s}_{bench}.jsonl"):
                assert it["inv"] == b_items[it["id"]]["inv"]
            for it in json_lines(so / f"wother_s{s}_{bench}.jsonl"):
                assert it["inv"] == b_items[it["id"]]["inv_shuf"]
        shutil.copy(B_OUT / f"inv_B_s{s}.jsonl", so / f"inv_W_s{s}.jsonl")
        shutil.copy(B_OUT / f"invshuf_B_s{s}.jsonl", so / f"inv_Wother_s{s}.jsonl")
    res = VS.bench_block(DATA, B_OUT, B_BUILD, so, "proverh")
    assert res["constants_check"] == {"baseline_deciding": 156, "B_deciding": 260, "frozen": [156, 260]}
    for s in ("1", "2", "3"):
        assert res["arms"]["W"]["seeds"][s]["correct"] == res["arms"]["B"]["seeds"][s]["correct"]
    assert [res["arms"]["W_other"]["seeds"][s]["correct"] for s in ("1", "2", "3")] == [33, 48, 6]
    assert res["gap_share"] == 1.0 and res["verdict"] == "SUPPORTED"
    assert res["inventory_quality"]["1"]["pooled"]["f1"] == 1.0 and res["inventory_quality"]["1"]["items_unparsed"] == 0


# ------------------------------------------------------------------------------------------------------------ slot kit
def test_kit_pins_every_file(tmp_path):
    vb = tmp_path / "vb"
    vb.mkdir()
    for f in ("v_train.jsonl", "v_items_proverh.jsonl", "v_items_folio.jsonl"):
        (vb / f).write_text("{}\n", encoding="utf-8")
    ba = tmp_path / "ba"
    for s in (1, 2, 3):
        (ba / f"B_s{s}").mkdir(parents=True)
        for f in ("adapter_model.safetensors", "adapter_config.json"):
            (ba / f"B_s{s}" / f).write_bytes(f"{s}{f}".encode())
    zk = tmp_path / "zk"
    zk.mkdir()
    (zk / "training_runtime.py").write_text("# stub\n", encoding="utf-8")
    lines = VSL.build_kit(vb, ba, zk, tmp_path / "kit")
    assert len(lines) == len(VSL.KIT_FILES) + 1 + 1 + 2 + 6
    assert all("gold" not in ln for ln in lines)
