"""Z18 step 2 slot (PREREG_Z18FB.md §3, §8): V's vocabulary and the W / W-other readers on ProverQA medium, with the frozen
inference of Z18V Amendment 1 (z18v_infer_a1.py, batch 8) and the frozen V and B adapters. No training. Booked by the coordinator.

usage:
  z18fb_slot.py manifest FB_BUILD A1_KIT       print the kit's expected.sha256 lines without copying anything (the freeze pins them)
  z18fb_slot.py kit  FB_BUILD A1_KIT KIT_DIR   assemble the kit and write KIT_DIR/expected.sha256 (CPU host)
                     FB_BUILD holds v_items_medium.jsonl (z18fb_data.py); A1_KIT is the Z18V Amendment 1 kit (b/B_s*, v/V_s*)
  z18fb_slot.py run  KIT_DIR HARD_END_ISO      run the slot (GPU host); the user's rule: no time cap, HARD_END bounds a hung step

Order (§3): preflight `lstar` -> vocab_V_s1, s2, s3 -> per seed: items (z18v_items.py, frozen) and inv_W_s<i> -> then
inv_Wother_s1, s2, s3. Unlike Amendment 1, every verdict file comes before every control file, so HARD_END can cut only a control.
"""
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18inv_slot as B       # noqa: E402
import z18v_slot_a1 as A1     # noqa: E402

BENCH = "medium"
V_ITEMS = (f"items/v_items_{BENCH}.jsonl",)
KIT_FILES = A1.KIT_FILES + ("z18fb_slot.py",)
SEEDS = A1.SEEDS


def sources(fb_build, a1_kit):
    """-> [(source path, path in the kit)]: the kit's whole content."""
    fb_build, a1_kit = Path(fb_build), Path(a1_kit)
    here = Path(__file__).resolve().parent
    out = [(here / f, f) for f in KIT_FILES] + [(fb_build / Path(f).name, f) for f in V_ITEMS]
    for s in SEEDS:
        for arm in ("b", "v"):
            rel = f"{arm}/{arm.upper()}_s{s}"
            out += [(a1_kit / rel / f, f"{rel}/{f}") for f in ("adapter_model.safetensors", "adapter_config.json")]
    return out


def manifest(fb_build, a1_kit):
    """The kit's expected.sha256 lines, computed from the sources without copying them (the freeze pins these)."""
    return [f"{B.sha(src)}  {rel}" for src, rel in sorted(sources(fb_build, a1_kit), key=lambda x: x[1])]


def build_kit(fb_build, a1_kit, kit):
    kit = Path(kit)
    for src, rel in sources(fb_build, a1_kit):
        (kit / rel).parent.mkdir(parents=True, exist_ok=True)
        B.shutil.copy2(src, kit / rel)
    files = sorted(p for p in kit.rglob("*") if p.is_file() and p.name != "expected.sha256")
    lines = [f"{B.sha(p)}  {p.relative_to(kit).as_posix()}" for p in files]
    (kit / "expected.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return lines


class Slot(A1.Slot):
    def __init__(self, kit, hard_end):
        super().__init__(kit, hard_end)
        self.log_path = self.kit / "slot_z18fb.log"

    def vocab(self, s):
        self.infer("vocab", self.kit / "v" / f"V_s{s}", f"vocab_V_s{s}", [str(self.kit / i) for i in V_ITEMS])

    def reader_w(self, s):
        self.step(f"items_W_s{s}", self.kit, ["z18v_items.py", "build", str(self.kit / "out" / f"vocab_V_s{s}.jsonl"), str(s),
                                              str(self.kit / "out"), *[str(self.kit / i) for i in V_ITEMS]])
        self.infer("inv", self.kit / "b" / f"B_s{s}", f"inv_W_s{s}", [str(self.kit / "out" / f"w_s{s}_{BENCH}.jsonl")])

    def reader_wother(self, s):
        self.infer("inv", self.kit / "b" / f"B_s{s}", f"inv_Wother_s{s}", [str(self.kit / "out" / f"wother_s{s}_{BENCH}.jsonl")])

    def run(self):
        self.env["Z18V_PROGRESS_LOG"] = str(self.log_path)
        self.log(f"slot start, end {B.iso(self.end)}")
        self.check_pins()
        self.check_host()
        self.memory_logger()
        self.infer("lstar", self.kit / "v" / "V_s1", "lstar", [str(A1.LSTAR_REPEATS)])
        for s in SEEDS:
            self.vocab(s)
        for s in SEEDS:
            self.reader_w(s)
        for s in SEEDS:
            self.reader_wother(s)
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
    if len(argv) == 3 and argv[0] == "manifest":
        print("\n".join(manifest(*argv[1:])))
        return 0
    if len(argv) == 3 and argv[0] == "run":
        hard_end = datetime.strptime(argv[2], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
        return Slot(argv[1], hard_end).run()
    raise SystemExit(__doc__)


if __name__ == "__main__":
    raise SystemExit(main())
