"""Z18 stage 1, Amendment 1 slot (PREREG_Z18V.md §11): rerun V's vocab and the W / W-other readers with the fixed inference
(z18v_infer_a1.py), on the frozen V and B adapters. No training. Booked by the coordinator.

usage:
  z18v_slot_a1.py kit  V_KIT V_ADAPTERS KIT_DIR        assemble the kit and write KIT_DIR/expected.sha256 (CPU host)
                       V_KIT is the first stage-1 kit (code, items, B adapters, training_runtime.py); V_ADAPTERS holds V_s{1,2,3}
  z18v_slot_a1.py run  KIT_DIR HARD_END_ISO            run the slot (GPU host); the user's rule: no time cap, HARD_END bounds a hung step

Order (§11.3): preflight `lstar` (LSTAR_REPEATS batch-1 runs on a synthetic prompt) -> vocab_V_s1, vocab_V_s2, vocab_V_s3 (the
cheapest diagnostic, V's genuine runaways, exists before the long reader work) -> per seed i = 1, 2, 3: items for W and W-other
(z18v_items.py, frozen) -> inv_W_s<i> -> inv_Wother_s<i>. A failed step stops the slot (z18inv_slot.Slot). The inference appends one
progress line per finished batch to the slot log (date -u, file, rows done of total, OOM batches and rows so far).
"""
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18inv_slot as B       # noqa: E402

LSTAR_REPEATS = 3
KIT_FILES = ("z18v_slot_a1.py", "z18v_infer_a1.py", "z18v_infer.py", "z18inv_infer.py", "z18inv_slot.py", "z18v_items.py")
FROM_V_KIT = ("items/v_items_proverh.jsonl", "items/v_items_folio.jsonl")
V_ITEMS = FROM_V_KIT
BENCHES = ("proverh", "folio")
SEEDS = (1, 2, 3)


def build_kit(v_kit, v_adapters, kit):
    v_kit, v_adapters, kit = map(Path, (v_kit, v_adapters, kit))
    here = Path(__file__).resolve().parent
    (kit / "items").mkdir(parents=True, exist_ok=True)
    for f in KIT_FILES:
        B.shutil.copy2(here / f, kit / f)
    for f in FROM_V_KIT:
        B.shutil.copy2(v_kit / f, kit / f)
    for s in (1, 2, 3):
        for arm, src in (("b", v_kit / "b" / f"B_s{s}"), ("v", v_adapters / f"V_s{s}")):
            dst = kit / arm / f"{arm.upper()}_s{s}"
            dst.mkdir(parents=True, exist_ok=True)
            for f in ("adapter_model.safetensors", "adapter_config.json"):
                B.shutil.copy2(src / f, dst / f)
    files = sorted(p for p in kit.rglob("*") if p.is_file() and p.name != "expected.sha256")
    lines = [f"{B.sha(p)}  {p.relative_to(kit).as_posix()}" for p in files]
    (kit / "expected.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return lines


class Slot(B.Slot):
    def __init__(self, kit, hard_end):
        super().__init__(kit, hard_end, 1000.0)
        self.log_path = self.kit / "slot_z18v_a1.log"

    def infer(self, mode, adapter, name, args):
        done = self.kit / "out" / f"{name}.done"
        if done.exists():
            self.log(f"{name} already done")
            return None
        ext = ".json" if mode == "lstar" else ".jsonl"
        t = self.step(name, self.kit, ["z18v_infer_a1.py", mode, B.BASE, str(adapter), str(self.kit / "out" / f"{name}{ext}"),
                                       *args])
        done.write_text(B.iso() + "\n", encoding="utf-8")
        return t

    def vocab(self, s):
        self.infer("vocab", self.kit / "v" / f"V_s{s}", f"vocab_V_s{s}", [str(self.kit / i) for i in V_ITEMS])

    def readers(self, s):
        self.step(f"items_W_s{s}", self.kit, ["z18v_items.py", "build", str(self.kit / "out" / f"vocab_V_s{s}.jsonl"), str(s),
                                              str(self.kit / "out"), *[str(self.kit / i) for i in V_ITEMS]])
        reader = self.kit / "b" / f"B_s{s}"
        self.infer("inv", reader, f"inv_W_s{s}", [str(self.kit / "out" / f"w_s{s}_{b}.jsonl") for b in BENCHES])
        self.infer("inv", reader, f"inv_Wother_s{s}", [str(self.kit / "out" / f"wother_s{s}_{b}.jsonl") for b in BENCHES])

    def run(self):
        self.env["Z18V_PROGRESS_LOG"] = str(self.log_path)
        self.log(f"slot start, end {B.iso(self.end)}")
        self.check_pins()
        self.check_host()
        self.memory_logger()
        self.infer("lstar", self.kit / "v" / "V_s1", "lstar", [str(LSTAR_REPEATS)])
        for s in SEEDS:
            self.vocab(s)
        for s in SEEDS:
            self.readers(s)
        for p in sorted((self.kit / "out").glob("*.json*")):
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
    if len(argv) == 4 and argv[0] == "kit":
        print(f"{len(build_kit(*argv[1:]))} files pinned")
        return 0
    if len(argv) == 3 and argv[0] == "run":
        hard_end = datetime.strptime(argv[2], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
        return Slot(argv[1], hard_end).run()
    raise SystemExit(__doc__)


if __name__ == "__main__":
    raise SystemExit(main())
