"""Tests for z18_rerun.py (PREREG_Z18_AMEND1.md). CPU only, no model."""
import json

import pytest

import z18_infer
import z18_rerun


def rows_file(path, rows):
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return path


def row(key, end="eos", oom=False):
    return {"key": key, "raw": "x", "end": end, "new_tokens": 3, "oom": oom}


def test_prepare_drops_only_oom_rows(tmp_path):
    orig = rows_file(tmp_path / "o.jsonl", [row("a"), row("b", "runaway", True), row("c", "newline"), row("d", "runaway", True)])
    rep = z18_rerun.prepare(orig, tmp_path / "p.jsonl")
    assert rep == {"orig_rows": 4, "kept": 2, "oom_removed": 2}
    assert [r["key"] for r in z18_rerun.load(tmp_path / "p.jsonl")] == ["a", "c"]
    assert json.loads((tmp_path / "p.jsonl.oom_keys.json").read_text()) == ["b", "d"]


def test_prepare_keeps_a_plain_runaway(tmp_path):
    orig = rows_file(tmp_path / "o.jsonl", [row("a", "runaway", False), row("b", "runaway", True)])
    assert z18_rerun.prepare(orig, tmp_path / "p.jsonl")["kept"] == 1


def test_prepare_refuses_duplicate_keys(tmp_path):
    orig = rows_file(tmp_path / "o.jsonl", [row("a"), row("a")])
    with pytest.raises(SystemExit):
        z18_rerun.prepare(orig, tmp_path / "p.jsonl")


def test_finalize_full_rerun(tmp_path):
    orig = rows_file(tmp_path / "o.jsonl", [row("a"), row("b", "runaway", True), row("c", "runaway", True)])
    prep = rows_file(tmp_path / "p.jsonl", [row("a"), row("b", "newline"), row("c", "runaway", True)])
    rep = z18_rerun.finalize(orig, prep, tmp_path / "f.jsonl")
    assert rep["rerun_done"] == 2 and rep["not_rerun"] == 0
    assert rep["rerun_end_classes"] == {"newline": 1, "oom_again": 1}
    final = {r["key"]: r for r in z18_rerun.load(tmp_path / "f.jsonl")}
    assert final["b"]["end"] == "newline" and final["c"]["oom"] is True


def test_finalize_fills_unreached_keys_with_the_original_oom_row(tmp_path):
    orig = rows_file(tmp_path / "o.jsonl", [row("a"), row("b", "runaway", True), row("c", "runaway", True)])
    prep = rows_file(tmp_path / "p.jsonl", [row("a"), row("b", "eos")])
    rep = z18_rerun.finalize(orig, prep, tmp_path / "f.jsonl")
    assert rep["not_rerun"] == 1 and rep["rows"] == 3
    final = {r["key"]: r for r in z18_rerun.load(tmp_path / "f.jsonl")}
    assert final["c"]["oom"] is True and final["c"]["end"] == "runaway" and final["c"]["not_rerun"] is True


def test_finalize_refuses_a_missing_non_oom_key(tmp_path):
    orig = rows_file(tmp_path / "o.jsonl", [row("a"), row("b", "runaway", True)])
    prep = rows_file(tmp_path / "p.jsonl", [row("b", "eos")])
    with pytest.raises(SystemExit):
        z18_rerun.finalize(orig, prep, tmp_path / "f.jsonl")


def test_finalize_refuses_a_foreign_key(tmp_path):
    orig = rows_file(tmp_path / "o.jsonl", [row("a"), row("b", "runaway", True)])
    prep = rows_file(tmp_path / "p.jsonl", [row("a"), row("z", "eos")])
    with pytest.raises(SystemExit):
        z18_rerun.finalize(orig, prep, tmp_path / "f.jsonl")


def test_infer_sets_batch_one_and_calls_the_frozen_main(monkeypatch):
    seen = {}
    monkeypatch.setattr(z18_infer, "BATCH", {"reader": 64, "label": 8})
    monkeypatch.setattr(z18_infer, "main", lambda argv: seen.update(argv=argv, batch=dict(z18_infer.BATCH)) or 0)
    assert z18_rerun.main(["infer", "reader", "B", "A", "o.jsonl", "i.jsonl"]) == 0
    assert seen["batch"] == {"reader": 1, "label": 8}
    assert seen["argv"] == ["reader", "B", "A", "o.jsonl", "i.jsonl"]
