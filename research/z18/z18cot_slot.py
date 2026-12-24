"""Z18COT slot (PREREG_Z18COT.md §8), GPU host, pinned Z18 image. Infrastructure only: it runs z18cot_infer.py in the frozen order.
Booked by the coordinator.

usage:
  z18cot_slot.py kit COT_BUILD KIT_DIR        assemble the kit and write KIT_DIR/expected.sha256 (CPU host)
  z18cot_slot.py run KIT_DIR HARD_END_ISO     run the slot (GPU host); no time cap, HARD_END bounds a hung step

Order: lstar (3 repeats) -> medium greedy, s1, s2, s3 -> hard greedy, s1, s2, s3. A failed step stops the slot (z18inv_slot.Slot);
a finished step (out/<name>.done) is skipped on a rerun. Each step's wall time and the out file's sha, rows and runaways are logged.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18inv_slot as B       # noqa: E402

LSTAR_REPEATS = 3
KIT_FILES = ("z18cot_slot.py", "z18cot_infer.py", "z18inv_slot.py")
ITEMS = {"medium": "items/cot_items_medium.jsonl", "hard": "items/cot_items_hard.jsonl"}
DECODINGS = ("greedy", "s1", "s2", "s3")
HARD_END_RULE = ("HARD_END rule (PREREG_Z18COT §7, §8): a step still running at HARD_END is stopped by its timeout; its out file "
                 "keeps the rows flushed so far and gets no .done marker, so it counts as incomplete (state partial; never "
                 "completed silently). Later steps do not run (their files are missing). An incomplete or missing MEDIUM file makes "
                 "H-C NOT TESTABLE (§7 item 2). Hard files are descriptive: reported with their state, no verdict changes. A resume "
                 "in a later slot happens only with the coordinator's release: finished steps are skipped by their .done marker, a "
                 "partial file is continued from its rows, and a resumed sampled run is marked `resumed` in its meta file.")


def build_kit(cot_build, kit):
    cot_build, kit = Path(cot_build), Path(kit)
    here = Path(__file__).resolve().parent
    (kit / "items").mkdir(parents=True, exist_ok=True)
    for f in KIT_FILES:
        B.shutil.copy2(here / f, kit / f)
    for rel in ITEMS.values():
        B.shutil.copy2(cot_build / Path(rel).name, kit / rel)
    files = sorted(p for p in kit.rglob("*") if p.is_file() and p.name != "expected.sha256")
    lines = [f"{B.sha(p)}  {p.relative_to(kit).as_posix()}" for p in files]
    (kit / "expected.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return lines


def file_stats(path):
    """-> rows, runaways, OOM rows of an out file (counts only; CPU, tested)."""
    rows = [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]
    return {"rows": len(rows), "runaway": sum(r.get("end") == "runaway" for r in rows), "oom": sum(bool(r.get("oom")) for r in rows)}


class Slot(B.Slot):
    def __init__(self, kit, hard_end):
        super().__init__(kit, hard_end, 1000.0)
        self.log_path = self.kit / "slot_z18cot.log"

    def infer(self, name, args):
        done = self.kit / "out" / f"{name}.done"
        if done.exists():
            self.log(f"{name} already done")
            return
        self.step(name, self.kit, ["z18cot_infer.py", *args])
        done.write_text(B.iso() + "\n", encoding="utf-8")
        out = self.kit / "out" / (f"{name}.json" if name == "lstar" else f"{name}.jsonl")
        stats = file_stats(out) if out.suffix == ".jsonl" else {}
        self.log(f"{name} out sha256 {B.sha(out)} {json.dumps(stats)}")

    def run(self):
        self.env["Z18COT_PROGRESS_LOG"] = str(self.log_path)
        self.log(f"slot start, end {B.iso(self.end)}")
        self.log(HARD_END_RULE)
        self.check_pins()
        self.check_host()
        self.memory_logger()
        self.infer("lstar", ["lstar", B.BASE, str(self.kit / "out" / "lstar.json"), str(LSTAR_REPEATS)])
        for level in ("medium", "hard"):
            for d in DECODINGS:
                name = f"cot_{d}_{level}"
                self.infer(name, ["run", B.BASE, d, str(self.kit / "out" / f"{name}.jsonl"), str(self.kit / ITEMS[level])])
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
    if len(argv) == 3 and argv[0] == "kit":
        print(f"{len(build_kit(*argv[1:]))} files pinned")
        return 0
    if len(argv) == 3 and argv[0] == "run":
        hard_end = datetime.strptime(argv[2], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
        return Slot(argv[1], hard_end).run()
    raise SystemExit(__doc__)


if __name__ == "__main__":
    raise SystemExit(main())
