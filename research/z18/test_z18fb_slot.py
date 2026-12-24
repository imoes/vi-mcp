"""Tests for z18fb_slot.py (PREREG_Z18FB.md §3, §8): kit contents and the order verdict files -> control files."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18fb_slot as SL      # noqa: E402


def test_kit_contents(tmp_path):
    fb = tmp_path / "fb"
    fb.mkdir()
    (fb / "v_items_medium.jsonl").write_text("{}\n", encoding="utf-8")
    a1 = tmp_path / "a1"
    for s in (1, 2, 3):
        for arm in ("b", "v"):
            d = a1 / arm / f"{arm.upper()}_s{s}"
            d.mkdir(parents=True)
            (d / "adapter_model.safetensors").write_bytes(f"w{arm}{s}".encode())
            (d / "adapter_config.json").write_text("{}", encoding="utf-8")
    lines = SL.build_kit(fb, a1, tmp_path / "kit")
    assert lines == SL.manifest(fb, a1)                                    # the pinned manifest is the built kit
    rels = sorted(x.split("  ", 1)[1] for x in lines)
    assert len(rels) == len(SL.KIT_FILES) + 1 + 12
    assert "items/v_items_medium.jsonl" in rels and "z18fb_slot.py" in rels and "z18v_infer_a1.py" in rels
    assert "v/V_s3/adapter_model.safetensors" in rels and "b/B_s1/adapter_config.json" in rels
    assert not any(r.startswith("data/") for r in rels)                    # no training data: no training in this slot
    assert not any("proverh" in r or "folio" in r for r in rels)           # medium only


def test_order_every_verdict_file_before_any_control(tmp_path):
    calls = []

    class Fake(SL.Slot):
        def check_pins(self):
            calls.append("pins")

        def check_host(self):
            calls.append("host")

        def memory_logger(self):
            (self.kit / "memory.log").write_text("", encoding="utf-8")

        def infer(self, mode, adapter, name, args):
            calls.append((name, Path(adapter).name, [Path(a).name for a in args]))

        def step(self, name, cwd, args):
            calls.append((name, args[-1].rsplit("/", 1)[-1]))

    slot = Fake(tmp_path, 4102444800.0)
    assert slot.run() == 0
    assert calls == ["pins", "host", ("lstar", "V_s1", ["3"]),
                     ("vocab_V_s1", "V_s1", ["v_items_medium.jsonl"]), ("vocab_V_s2", "V_s2", ["v_items_medium.jsonl"]),
                     ("vocab_V_s3", "V_s3", ["v_items_medium.jsonl"]),
                     ("items_W_s1", "v_items_medium.jsonl"), ("inv_W_s1", "B_s1", ["w_s1_medium.jsonl"]),
                     ("items_W_s2", "v_items_medium.jsonl"), ("inv_W_s2", "B_s2", ["w_s2_medium.jsonl"]),
                     ("items_W_s3", "v_items_medium.jsonl"), ("inv_W_s3", "B_s3", ["w_s3_medium.jsonl"]),
                     ("inv_Wother_s1", "B_s1", ["wother_s1_medium.jsonl"]), ("inv_Wother_s2", "B_s2", ["wother_s2_medium.jsonl"]),
                     ("inv_Wother_s3", "B_s3", ["wother_s3_medium.jsonl"])]
    assert slot.log_path.name == "slot_z18fb.log"
    assert slot.env["Z18V_PROGRESS_LOG"] == str(slot.log_path)
