"""Z18 stage 1 slot (PREREG_Z18V.md §7, §9): one GPU slot, booked by the coordinator. It reuses Z18 B's Slot (z18inv_slot.py:
pins, host record, memory log, subprocess steps with a timeout at the slot's end, skip of finished steps, stop on a failed step).

usage:
  z18v_slot.py kit  V_BUILD B_ADAPTERS Z18_KIT KIT_DIR    assemble the kit and write KIT_DIR/expected.sha256 (CPU host)
  z18v_slot.py run  KIT_DIR HARD_END_ISO [CAP_HOURS]      run the slot (GPU host); the user's rule: no time cap, HARD_END governs

Kit: z18v_slot.py, z18inv_slot.py, z18inv_train.py, z18inv_infer.py, z18v_infer.py, z18v_items.py, training_runtime.py (Z18's),
data/v_train.jsonl, items/v_items_{proverh,folio}.jsonl, b/B_s{1,2,3}/adapter_{model.safetensors,config.json} (Z18 B's adapters,
equal to the sha256 lines of the Z18 B slot log), expected.sha256. No gold label is in the kit.

Order, per seed i = 1, 2, 3: train V_s<i> -> vocab_V_s<i> (V writes the inventories) -> items for W and W-other (z18v_items) ->
inv_W_s<i> (B_s<i> reads with the own written inventory) -> inv_Wother_s<i> (B_s<i> reads with the partner's written inventory).
No projection: the user set no time cap; HARD_END only bounds a hung step.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18inv_slot as B       # noqa: E402

BATCH, ACCUM = "4", "4"                       # effective batch 16 as Z18; V rows are up to 509 tokens (v_report.json)
KIT_FILES = ("z18v_slot.py", "z18inv_slot.py", "z18inv_train.py", "z18inv_infer.py", "z18v_infer.py", "z18v_items.py")
V_ITEMS = ("items/v_items_proverh.jsonl", "items/v_items_folio.jsonl")
BENCHES = ("proverh", "folio")


def build_kit(v_build, b_adapters, z18_kit, kit):
    v_build, b_adapters, z18_kit, kit = map(Path, (v_build, b_adapters, z18_kit, kit))
    here = Path(__file__).resolve().parent
    for d in ("data", "items"):
        (kit / d).mkdir(parents=True, exist_ok=True)
    for f in KIT_FILES:
        B.shutil.copy2(here / f, kit / f)
    B.shutil.copy2(z18_kit / "training_runtime.py", kit / "training_runtime.py")
    B.shutil.copy2(v_build / "v_train.jsonl", kit / "data" / "v_train.jsonl")
    for f in V_ITEMS:
        B.shutil.copy2(v_build / Path(f).name, kit / f)
    for s in (1, 2, 3):
        dst = kit / "b" / f"B_s{s}"
        dst.mkdir(parents=True, exist_ok=True)
        for f in ("adapter_model.safetensors", "adapter_config.json"):
            B.shutil.copy2(b_adapters / f"B_s{s}" / f, dst / f)
    files = sorted(p for p in kit.rglob("*") if p.is_file() and p.name != "expected.sha256")
    lines = [f"{B.sha(p)}  {p.relative_to(kit).as_posix()}" for p in files]
    (kit / "expected.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return lines


class Slot(B.Slot):
    def __init__(self, kit, hard_end, cap_hours):
        super().__init__(kit, hard_end, cap_hours)
        self.log_path = self.kit / "slot_z18v.log"
        self.env["Z18_BATCH"], self.env["Z18_ACCUM"] = BATCH, ACCUM

    def infer_v(self, mode, adapter, name, items):
        done = self.kit / "out" / f"{name}.done"
        if done.exists():
            self.log(f"{name} already done")
            return None
        t = self.step(name, self.kit, ["z18v_infer.py", mode, B.BASE, str(adapter), str(self.kit / "out" / f"{name}.jsonl"),
                                       *[str(self.kit / i) for i in items]])
        done.write_text(B.iso() + "\n", encoding="utf-8")
        return t

    def seed(self, s):
        self.train("V", s)
        self.infer_v("vocab", self.kit / "kits" / f"V_s{s}" / "out" / "sft", f"vocab_V_s{s}", V_ITEMS)
        self.step(f"items_W_s{s}", self.kit, ["z18v_items.py", "build", str(self.kit / "out" / f"vocab_V_s{s}.jsonl"), str(s),
                                              str(self.kit / "out"), *[str(self.kit / i) for i in V_ITEMS]])
        reader = self.kit / "b" / f"B_s{s}"
        self.infer_v("inv", reader, f"inv_W_s{s}", [f"out/w_s{s}_{b}.jsonl" for b in BENCHES])
        self.infer_v("inv", reader, f"inv_Wother_s{s}", [f"out/wother_s{s}_{b}.jsonl" for b in BENCHES])

    def run(self):
        self.log(f"slot start, end {B.iso(self.end)}")
        self.check_pins()
        self.check_host()
        self.memory_logger()
        for s in (1, 2, 3):
            self.seed(s)
        outs = sorted((self.kit / "out").glob("*.json*")) + sorted((self.kit / "kits").glob("*/out/sft/adapter_model.safetensors"))
        for p in outs:
            self.log(f"sha256 {B.sha(p)}  {p.relative_to(self.kit).as_posix()}")
        peak = 0
        for line in (self.kit / "memory.log").read_text(encoding="utf-8").splitlines():
            try:
                peak = max(peak, int(line.split()[-1]))
            except (ValueError, IndexError):
                pass
        self.log(f"ALL DONE, peak memory {peak} MiB")
        return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) == 5 and argv[0] == "kit":
        print(f"{len(build_kit(*argv[1:]))} files pinned")
        return 0
    if len(argv) in (3, 4) and argv[0] == "run":
        hard_end = datetime.strptime(argv[2], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
        return Slot(argv[1], hard_end, float(argv[3]) if len(argv) == 4 else 1000.0).run()
    raise SystemExit(__doc__)


if __name__ == "__main__":
    raise SystemExit(main())
