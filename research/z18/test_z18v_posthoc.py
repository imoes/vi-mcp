"""Tests for the exploratory post-hoc classifier z18v_posthoc.py (synthetic rows only)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18v_posthoc as P       # noqa: E402
import z18v_items as VI        # noqa: E402


def row(raw, end="newline", oom=False, new_tokens=10):
    return {"key": "x", "raw": raw, "end": end, "oom": oom, "new_tokens": new_tokens}


def test_classes_in_order():
    good = VI.v_line({("p", 1), ("q", 2)}, {"a"})
    assert P.classify(None) == "missing"
    assert P.classify(row(good)) == "parsed"
    assert P.classify(row(good, end="runaway")) == "runaway_no_repeat"
    assert P.classify(row("Predicates: p/1, q/2, p/1, q/2, p/1", end="runaway")) == "runaway_repeat"
    assert P.classify(row("Predicates: p/1, p/1", end="runaway", oom=True)) == "runaway_oom"
    assert P.classify(row("Predicates: p/1")) == "stop_no_sep"
    assert P.classify(row("Predicates: p/1 | Constants: a | Constants: b")) == "stop_multi_sep"
    assert P.classify(row("Preds: p/1 | Constants: a")) == "stop_bad_prefix"
    assert P.classify(row("Predicates: p | Constants: a")) == "stop_bad_pred"
    assert P.classify(row("Predicates: p/1 | Constants: a b")) == "stop_bad_const"


def test_classes_agree_with_frozen_parser():
    for raw in (VI.v_line({("p", 1)}, set()), "Predicates: p/1 | Constants: (none)", "Predicates: p/x | Constants: a"):
        assert (P.classify(row(raw)) == "parsed") == (VI.parse_v_line(raw) is not None)


def test_bins_cover_everything():
    assert [P.bin_of(n) for n in (0, 8, 9, 16, 17, 24, 25, 400)] == ["0-8", "0-8", "9-16", "9-16", "17-24", "17-24", "25+", "25+"]


def test_run_counts_only(tmp_path):
    inv = "Predicates: p/1, q/2\nConstants: a"
    items = [{"id": "i1", "testable": True, "inv": inv}, {"id": "i2", "testable": True, "inv": inv},
             {"id": "i3", "testable": False, "inv": inv}]
    b = tmp_path / "b"
    b.mkdir()
    for bench in P.BENCHES:
        (b / f"items_inv_{bench}.jsonl").write_text("".join(json.dumps(x) + "\n" for x in items), encoding="utf-8")
    v = tmp_path / "v"
    v.mkdir()
    target = VI.v_line({("p", 1)}, {"a"})
    (v / "v_train.jsonl").write_text(json.dumps({"messages": [{"role": "user", "content": "u"},
                                                              {"role": "assistant", "content": target}]}) + "\n", encoding="utf-8")
    so = tmp_path / "out"
    so.mkdir()
    secret = "SECRETNAME"
    rows = [{"key": "i1", "raw": VI.v_line({("p", 1), ("q", 2)}, {"a"}), "end": "newline", "oom": False, "new_tokens": 9},
            {"key": "i2", "raw": f"Predicates: {secret}/1, {secret}/1", "end": "runaway", "oom": False, "new_tokens": 40}]
    for s in P.SEEDS:
        (so / f"vocab_V_s{s}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    out = tmp_path / "r.json"
    assert P.main([str(so), str(b), str(v), str(out)]) == 0
    text = out.read_text(encoding="utf-8")
    assert secret not in text
    res = json.loads(text)
    blk = res["benches"]["proverh"]["seeds"]["1"]
    assert blk["classes"] == {"parsed": 1, "runaway_repeat": 1}
    assert blk["runaway"] == {"n": 1, "has_separator": 0, "median_new_tokens": 40, "median_predicate_entries": 2,
                              "median_distinct_entries": 1}
    assert blk["quality_on_parsed_only"]["predicates"]["recall"] == 1.0
    assert res["v_train_predicate_count"] == {"rows": 1, "median": 1, "max": 1, "by_bin": {"0-8": 1}}
    assert res["benches"]["proverh"]["gold_predicate_count"]["above_train_max"] == 2
