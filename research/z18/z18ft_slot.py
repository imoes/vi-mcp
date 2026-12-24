"""Z18FT slots (PREREG_Z18FT.md §7), GPU host, the pinned Z18 image. Infrastructure only: the frozen inference in a frozen order.
Booked by the coordinator. No training.

usage:
  z18ft_slot.py kit-route FT_BUILD A1_KIT Z18_MAIN KIT_DIR   assemble slot 1's kit (CPU host) and write KIT_DIR/expected.sha256
                          A1_KIT: the Z18V Amendment 1 kit (b/B_s*, v/V_s*); Z18_MAIN: the Z18 main directory (kits/R1.7_s*/out/sft)
  z18ft_slot.py kit-c FT_BUILD LSTAR_JSON KIT_DIR            assemble slot 2's kit; LSTAR_JSON = Z18COT's out/lstar.json (LSTAR_PIN)
  z18ft_slot.py run-route KIT_DIR HARD_END_ISO               slot 1 (GPU host)
  z18ft_slot.py run-c KIT_DIR HARD_END_ISO                   slot 2 (GPU host)
The launcher passes the image id: docker run -e Z18_IMAGE_ID="$(docker image inspect --format '{{.Id}}' IMAGE)" ...

Slot 1 order: lstar (V_s1) -> lstar_R17 (R1.7 s1) -> vocab_V_s1, s2, s3 -> per seed: items (z18v_items.py, frozen) and inv_W_s<i>
-> fol_R17_s1, s2, s3. Slot 2 order: host check against Z18COT (HOST_REF) -> L* reused (all fields equal) or measured (any field
differs or is missing) -> cot_greedy_ft, cot_s1_ft, cot_s2_ft, cot_s3_ft. A failed step stops the slot (z18inv_slot.Slot); a
finished step (out/<name>.done) is skipped on a rerun.
"""
import importlib.metadata
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18inv_slot as B       # noqa: E402

LSTAR_REPEATS = 3
SEEDS = (1, 2, 3)
BENCH = "ft"
V_ITEMS = (f"items/v_items_{BENCH}.jsonl",)
R_ITEMS = ("items/items_ft.jsonl",)
C_ITEMS = "items/cot_items_ft.jsonl"
DECODINGS = ("greedy", "s1", "s2", "s3")
ROUTE_FILES = ("z18ft_slot.py", "z18ft_infer.py", "z18v_infer_a1.py", "z18v_infer.py", "z18inv_infer.py", "z18inv_slot.py",
               "z18v_items.py")
C_FILES = ("z18ft_slot.py", "z18cot_infer.py", "z18inv_slot.py")
LSTAR_PIN = "5a6a756c68adac52cf819859478a954c4f7be0b914f316d28f16f15d11bc5f53"   # Z18COT out/lstar.json (OUT_Z18COT_slot1)
# The Z18COT host, field by field (PREREG_Z18FT §6, decision 3 of the coordinator's review):
#   gpu_name, torch, transformers: Z18COT out/host.json (sha256 bafb232d...), recorded at slot start 2026-12-21T09:59:47Z;
#   cuda: torch.version.cuda of that torch build, read from its tag "+cu128" (Z18COT did not record it separately);
#   driver_version: the GPU host's /var/log/dpkg.log, last NVIDIA package change 2026-12-05 06:10:35 (580.178.04 -> 580.196.07),
#     none later up to 2026-12-22 (Z18COT did not record it);
#   image_id: `docker inspect z18cot` (the Z18COT container, created 2026-12-21T09:59:47Z), read 2026-12-22.
HOST_REF = {"gpu_name": "NVIDIA GeForce RTX 3070", "driver_version": "580.196.07", "torch": "2.7.1+cu128",
            "transformers": "5.23.0", "cuda": "12.8",
            "image_id": "sha256:cd9009f18d7086fca324ac4600222302d321364d966bba727764983459be0c84"}
ADAPTER_PINS = {               # B and V: KIT_Z18FB.sha256; R1.7: Z18INV_KIT.sha256 (the Z18 adapters)
    "b/B_s1": ("44b1f6ff27de05eb5e15f6370abc86ca1c3f895515a360efb7cb7b83254f9871",
               "1939fc92dc82487d69500f3b80149c1b9682ccdc876aa40111fd2100ddbfe30b"),
    "b/B_s2": ("f15f8e7476a5f27624ed93b09054b5e68a2e714c0cdd134c4221f6cd09063bed",
               "6fe00f9bb90128ebfda5947a692ca78d84ab17d614771e868c6258e54244704a"),
    "b/B_s3": ("522b0b7fd893362daf072751f8d5fcce39dc17cb0481c8bf10352810a233bfb6",
               "0b4ce4229eff693d0cf035a4e41e0b76c55af81beb8ecb148d3e8057e1ce478c"),
    "v/V_s1": ("c584b7558706f9af41d316d22ac780bc036c317b061e316cca23290ae50f1d97",
               "10c474e365c9a24c5f6bf503ce6edddffd59c1a4a0f6e68cb37279baff9aa306"),
    "v/V_s2": ("67939e14958518eae26b65eaecdaaab670bcfb614908c702e96b178831d41379",
               "1858bdc95e265bfe694f25cb2eddd67d4ae4f4bf035503d5c93487990596cfd6"),
    "v/V_s3": ("f095bb59d8f1d783fee1fb006fe54cdbe0ce6d88617269900f99d8c81a21195d",
               "ff0b94187b3965ee634b00258f030c9af712a579c4d3910b16565ebf66be8418"),
    "r/R1.7_s1": ("4aef192143b4cde627fb732d4eec282cca9ce7919c8189b78762354fe497b480",
                  "389ac380f48904dd7804c52463c9cfdb859732b8631b67b2e7d3fb1f5559d397"),
    "r/R1.7_s2": ("beb060caa3dc835baf93f12e2500a897b1805ea45822fe5de7cfec05ba537b6a",
                  "554e7f60f0adca8eb600bd47a36385df2b5c1775b5b1b5cce5ca8d77fc344397"),
    "r/R1.7_s3": ("34f780a413086c43952d73a15832c881e772031410082cb10f8bcabed366463d",
                  "3774dbe7b93a6b6666a9558a6fe4072a1df2b678a5dd805662b9ace874648974"),
}   # (adapter_model.safetensors, adapter_config.json)
HARD_END_RULE = ("HARD_END rule (PREREG_Z18FT §6, §7): a step still running at HARD_END is stopped by its timeout; its out file "
                 "keeps the rows flushed so far and gets no .done marker, so it counts as partial (never completed silently). "
                 "Later steps do not run (their files are missing). Only the gate lists of §6 decide what a missing or partial "
                 "file means; nothing is extrapolated.")


# ------------------------------------------------------------------------------------------------------------ host facts
def host_facts(env=None):
    """The six compared fields (strings or None), read inside the container. CPU only apart from nvidia-smi."""
    env = os.environ if env is None else env
    smi = subprocess.run(["nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"], capture_output=True,
                         text=True)
    name, driver = (smi.stdout.strip().split(", ") + [None, None])[:2] if smi.returncode == 0 else (None, None)
    cuda = subprocess.run([sys.executable, "-c", "import torch; print(torch.version.cuda)"], capture_output=True, text=True)
    versions = {}
    for p in ("torch", "transformers"):
        try:
            versions[p] = importlib.metadata.version(p)
        except importlib.metadata.PackageNotFoundError:
            versions[p] = None
    return {"gpu_name": name, "driver_version": driver, "torch": versions["torch"], "transformers": versions["transformers"],
            "cuda": cuda.stdout.strip() if cuda.returncode == 0 else None, "image_id": env.get("Z18_IMAGE_ID") or None}


def host_diff(facts, ref=HOST_REF):
    """-> {field: {"z18cot": ref, "here": value}} for every field that differs or is missing. Pure; tested."""
    return {k: {"z18cot": v, "here": facts.get(k)} for k, v in ref.items() if facts.get(k) != v}


# ------------------------------------------------------------------------------------------------------------ kits
def pin_kit(kit):
    files = sorted(p for p in kit.rglob("*") if p.is_file() and p.name != "expected.sha256")
    lines = [f"{B.sha(p)}  {p.relative_to(kit).as_posix()}" for p in files]
    (kit / "expected.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return lines


def build_route_kit(ft_build, a1_kit, z18_main, kit):
    ft_build, a1_kit, z18_main, kit = map(Path, (ft_build, a1_kit, z18_main, kit))
    here = Path(__file__).resolve().parent
    (kit / "items").mkdir(parents=True, exist_ok=True)
    for f in ROUTE_FILES:
        shutil.copy2(here / f, kit / f)
    for rel in V_ITEMS + R_ITEMS:
        shutil.copy2(ft_build / Path(rel).name, kit / rel)
    for s in SEEDS:
        for arm, src in (("b", a1_kit / "b" / f"B_s{s}"), ("v", a1_kit / "v" / f"V_s{s}"),
                         ("r", z18_main / "kits" / f"R1.7_s{s}" / "out" / "sft")):
            dst = kit / arm / f"{'R1.7' if arm == 'r' else arm.upper()}_s{s}"
            dst.mkdir(parents=True, exist_ok=True)
            for f, pin in zip(("adapter_model.safetensors", "adapter_config.json"), ADAPTER_PINS[dst.relative_to(kit).as_posix()]):
                shutil.copy2(src / f, dst / f)
                if B.sha(dst / f) != pin:
                    raise SystemExit(f"pin mismatch: {dst.relative_to(kit).as_posix()}/{f}")
    return pin_kit(kit)


def build_c_kit(ft_build, lstar_json, kit):
    ft_build, kit = Path(ft_build), Path(kit)
    if B.sha(lstar_json) != LSTAR_PIN:
        raise SystemExit("pin mismatch: Z18COT lstar.json")
    here = Path(__file__).resolve().parent
    (kit / "items").mkdir(parents=True, exist_ok=True)
    for f in C_FILES:
        shutil.copy2(here / f, kit / f)
    shutil.copy2(ft_build / Path(C_ITEMS).name, kit / C_ITEMS)
    shutil.copy2(lstar_json, kit / "lstar_z18cot.json")
    return pin_kit(kit)


# ------------------------------------------------------------------------------------------------------------ slots
class _Slot(B.Slot):
    log_name = "slot_z18ft.log"

    def __init__(self, kit, hard_end):
        super().__init__(kit, hard_end, 1000.0)       # no time cap (user rule); HARD_END bounds a hung step
        self.log_path = self.kit / self.log_name

    def record_host(self):
        facts = host_facts()
        diff = host_diff(facts)
        (self.kit / "out" / "host_facts.json").write_text(json.dumps({"facts": facts, "reference": HOST_REF, "differs": diff},
                                                                     indent=2) + "\n", encoding="utf-8")
        self.log(f"host facts {json.dumps(facts)} differs {json.dumps(diff)}")
        return diff

    def run_step(self, script, name, args):
        done = self.kit / "out" / f"{name}.done"
        if done.exists():
            self.log(f"{name} already done")
            return
        self.step(name, self.kit, [script, *args])
        done.write_text(B.iso() + "\n", encoding="utf-8")
        out = self.kit / "out" / (f"{name}.json" if name.startswith("lstar") else f"{name}.jsonl")
        self.log(f"{name} out sha256 {B.sha(out)}")

    def begin(self):
        self.log(f"slot start, end {B.iso(self.end)}")
        self.log(HARD_END_RULE)
        self.check_pins()
        self.check_host()
        self.memory_logger()
        return self.record_host()

    def finish(self):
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


class RouteSlot(_Slot):
    log_name = "slot_z18ft_route.log"

    def infer(self, mode, adapter, name, args):
        ext = ".json" if mode == "lstar" else ".jsonl"
        self.run_step("z18ft_infer.py", name, [mode, B.BASE, str(adapter), str(self.kit / "out" / f"{name}{ext}"), *args])

    def run(self):
        self.env["Z18V_PROGRESS_LOG"] = str(self.log_path)
        self.begin()
        self.infer("lstar", self.kit / "v" / "V_s1", "lstar", [str(LSTAR_REPEATS)])
        self.infer("lstar", self.kit / "r" / "R1.7_s1", "lstar_R17", [str(LSTAR_REPEATS)])
        for s in SEEDS:
            self.infer("vocab", self.kit / "v" / f"V_s{s}", f"vocab_V_s{s}", [str(self.kit / i) for i in V_ITEMS])
        for s in SEEDS:
            self.step(f"items_W_s{s}", self.kit, ["z18v_items.py", "build", str(self.kit / "out" / f"vocab_V_s{s}.jsonl"), str(s),
                                                  str(self.kit / "out"), *[str(self.kit / i) for i in V_ITEMS]])
            self.infer("inv", self.kit / "b" / f"B_s{s}", f"inv_W_s{s}", [str(self.kit / "out" / f"w_s{s}_{BENCH}.jsonl")])
        for s in SEEDS:
            self.infer("reader", self.kit / "r" / f"R1.7_s{s}", f"fol_R17_s{s}", [str(self.kit / i) for i in R_ITEMS])
        return self.finish()


class CSlot(_Slot):
    log_name = "slot_z18ft_c.log"

    def lstar(self, diff):
        """Decision 3: reuse Z18COT's L* only if every compared host field is equal; otherwise measure it here."""
        src = self.kit / "out" / "lstar_source.json"
        if (self.kit / "out" / "lstar.done").exists():
            self.log("lstar already done")
            return
        if not diff:
            shutil.copy2(self.kit / "lstar_z18cot.json", self.kit / "out" / "lstar.json")
            src.write_text(json.dumps({"source": "reused", "sha256": LSTAR_PIN, "differs": {}}, indent=2) + "\n", encoding="utf-8")
            (self.kit / "out" / "lstar.done").write_text(B.iso() + "\n", encoding="utf-8")
            self.log(f"lstar reused from Z18COT (sha256 {LSTAR_PIN}): every compared host field is equal")
            return
        self.log(f"lstar measured: host fields differ from Z18COT {json.dumps(diff)}")
        self.run_step("z18cot_infer.py", "lstar", ["lstar", B.BASE, str(self.kit / "out" / "lstar.json"), str(LSTAR_REPEATS)])
        src.write_text(json.dumps({"source": "measured", "differs": diff}, indent=2) + "\n", encoding="utf-8")

    def run(self):
        self.env["Z18COT_PROGRESS_LOG"] = str(self.log_path)
        diff = self.begin()
        self.lstar(diff)
        for d in DECODINGS:
            name = f"cot_{d}_{BENCH}"
            self.run_step("z18cot_infer.py", name, ["run", B.BASE, d, str(self.kit / "out" / f"{name}.jsonl"),
                                                    str(self.kit / C_ITEMS)])
        return self.finish()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) == 5 and argv[0] == "kit-route":
        print(f"{len(build_route_kit(*argv[1:]))} files pinned")
        return 0
    if len(argv) == 4 and argv[0] == "kit-c":
        print(f"{len(build_c_kit(*argv[1:]))} files pinned")
        return 0
    if len(argv) == 3 and argv[0] in ("run-route", "run-c"):
        hard_end = datetime.strptime(argv[2], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
        return (RouteSlot if argv[0] == "run-route" else CSlot)(argv[1], hard_end).run()
    raise SystemExit(__doc__)


if __name__ == "__main__":
    raise SystemExit(main())
