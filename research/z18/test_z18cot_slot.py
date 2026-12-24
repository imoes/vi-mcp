"""Tests for z18cot_slot.py: kit contents, step order, skip on .done, per-step stats. No GPU; steps are faked."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18cot_slot as SL        # noqa: E402


def test_kit_has_code_items_and_pins(tmp_path):
    build = tmp_path / "build"
    build.mkdir()
    for lv in ("medium", "hard"):
        (build / f"cot_items_{lv}.jsonl").write_text(json.dumps({"id": 1, "messages": []}) + "\n", encoding="utf-8")
    lines = SL.build_kit(build, tmp_path / "kit")
    rels = sorted(x.split("  ", 1)[1] for x in lines)
    assert rels == sorted(list(SL.KIT_FILES) + list(SL.ITEMS.values()))


def test_file_stats(tmp_path):
    p = tmp_path / "o.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in [{"end": "eos"}, {"end": "runaway", "oom": True}, {"end": "runaway"}]))
    assert SL.file_stats(p) == {"rows": 3, "runaway": 2, "oom": 1}


def test_order_skip_and_hard_end_rule(tmp_path, monkeypatch):
    kit = tmp_path / "kit"
    kit.mkdir()
    calls = []

    def fake_step(self, name, cwd, args):
        calls.append(name)
        out = self.kit / "out" / (f"{name}.json" if name == "lstar" else f"{name}.jsonl")
        out.write_text("{}\n" if name == "lstar" else json.dumps({"key": 1, "end": "eos"}) + "\n", encoding="utf-8")
        return 1.0

    monkeypatch.setattr(SL.Slot, "step", fake_step)
    monkeypatch.setattr(SL.Slot, "check_pins", lambda self: None)
    monkeypatch.setattr(SL.Slot, "check_host", lambda self: None)
    monkeypatch.setattr(SL.Slot, "memory_logger", lambda self: (self.kit / "memory.log").write_text("x 5\n"))
    slot = SL.Slot(kit, 4e9)
    (kit / "out" / "cot_s1_medium.done").write_text("done\n")
    slot.run()
    want = ["lstar"] + [f"cot_{d}_{lv}" for lv in ("medium", "hard") for d in SL.DECODINGS]
    assert calls == [c for c in want if c != "cot_s1_medium"]
    log = (kit / "slot_z18cot.log").read_text()
    assert "HARD_END rule" in log and "cot_s1_medium already done" in log and "ALL DONE" in log
    assert '"rows": 1, "runaway": 0' in log
