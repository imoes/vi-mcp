"""Z18 step B slot (PREREG_Z18INV.md §7, §10): one GPU slot, booked by the coordinator. Python, so the same file runs natively on
the 3060 host (Windows, venv, PYTHONUTF8=1) and inside the pinned image on the 3070 host (Linux).

usage:
  z18inv_slot.py kit  BUILD_DIR Z18_MAIN Z18_KIT KIT_DIR    assemble the kit and write KIT_DIR/expected.sha256 (CPU host)
  z18inv_slot.py run  KIT_DIR HARD_END_ISO [CAP_HOURS]      run the slot (GPU host); CAP_HOURS default 12

Kit: z18inv_slot.py, z18inv_train.py, z18inv_infer.py, training_runtime.py (Z18's, unchanged), data/b_train.jsonl,
data/k_train.jsonl, items/items_inv_{proverh,folio}.jsonl, items/items_cc.jsonl, z18/R1.7_s{1,2,3}/ (the Z18 adapters for C-c),
expected.sha256. No gold label is in the kit.

Order (PREREG §10): B s1 (train, inv, invshuf) -> projection.json -> B s2, s3 (each train, inv, invshuf) -> K seeds (train, invshuf)
-> C-c (reader on the Z18 adapters). Every step is a subprocess with a timeout at the slot's end (the earlier of HARD_END and
start + CAP_HOURS). A finished step is skipped on a rerun (adapter present / .done marker). A failed step stops the slot; nothing is
retried without the coordinator's release.
"""
import hashlib
import importlib.metadata
import json
import os
import platform
import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

BASE = "Qwen/Qwen3-1.7B"
TRAIN_ARGS = ["--stage", "sft", "--lora-rank", "16", "--epochs", "3", "--lr", "1e-4"]
BATCH, ACCUM = "8", "2"                       # effective batch 16 as Z18 (z18inv_train.py)
B_TOKENS, K_TOKENS = 2_239_274, 2_233_227     # sequence tokens per epoch (inv_report.json, build1)
MARGIN = 1.10                                 # PREREG §7: projected costs x 1.10
Z18_VERSIONS = {"torch": "2.7.1+cu128", "transformers": "5.23.0", "trl": "1.18.0", "peft": "0.21.3", "datasets": "5.2.0",
                "accelerate": "1.15.0"}       # the Z18 image (tok_R1.7_s1.log)
K_ORDER = (2, 1, 3)                           # seed 2 first: the one kept when K is cut to one seed
KIT_FILES = ("z18inv_slot.py", "z18inv_train.py", "z18inv_infer.py")
BENCH_ITEMS = ("items/items_inv_proverh.jsonl", "items/items_inv_folio.jsonl")


def now():
    return time.time()


def iso(t=None):
    return datetime.fromtimestamp(now() if t is None else t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ------------------------------------------------------------------------------------------------------------------ projection
def plan(remaining_s, t_train_b, t_inv, t_shuf, inv_calls, cc_calls, margin=MARGIN):
    """The frozen projection rule (PREREG §7), from the MEASURED B s1 seconds. Pure; tested.

    Costs: a further B seed = train + inv + invshuf; a K seed = B's train x K/B tokens + invshuf (K is tested with the shuffled
    inventory); C-c = inv seconds per call x C-c calls x 3 seeds. Cut order: C-c, then K to one seed (seed 2), then stop.
    -> {"k_seeds": [...], "cc": bool, "stop": bool, "costs": {...}, "needed_s": ..., "remaining_s": ...}
    """
    b_rest = 2 * (t_train_b + t_inv + t_shuf) * margin
    k_one = (t_train_b * K_TOKENS / B_TOKENS + t_shuf) * margin
    cc = (t_inv / inv_calls) * cc_calls * 3 * margin
    costs = {"B_s2_s3": b_rest, "K_per_seed": k_one, "C_c": cc}
    options = [(list(K_ORDER), True, b_rest + 3 * k_one + cc), (list(K_ORDER), False, b_rest + 3 * k_one),
               ([2], False, b_rest + k_one)]
    for k_seeds, with_cc, need in options:
        if need <= remaining_s:
            return {"k_seeds": k_seeds, "cc": with_cc, "stop": False, "costs": costs, "needed_s": need, "remaining_s": remaining_s}
    return {"k_seeds": [], "cc": False, "stop": True, "costs": costs, "needed_s": b_rest + k_one, "remaining_s": remaining_s,
            "verdict": "NOT TESTABLE (B s2-s3 + K one seed do not fit)"}


# ------------------------------------------------------------------------------------------------------------------ kit
def build_kit(build_dir, z18_main, z18_kit, kit):
    build_dir, z18_main, z18_kit, kit = map(Path, (build_dir, z18_main, z18_kit, kit))
    here = Path(__file__).resolve().parent
    (kit / "data").mkdir(parents=True, exist_ok=True)
    (kit / "items").mkdir(exist_ok=True)
    for f in KIT_FILES:
        shutil.copy2(here / f, kit / f)
    shutil.copy2(z18_kit / "training_runtime.py", kit / "training_runtime.py")
    for f in ("b_train.jsonl", "k_train.jsonl"):
        shutil.copy2(build_dir / f, kit / "data" / f)
    for f in ("items_inv_proverh.jsonl", "items_inv_folio.jsonl", "items_cc.jsonl"):
        shutil.copy2(build_dir / f, kit / "items" / f)
    for s in (1, 2, 3):
        dst = kit / "z18" / f"R1.7_s{s}"
        dst.mkdir(parents=True, exist_ok=True)
        for f in ("adapter_model.safetensors", "adapter_config.json"):
            shutil.copy2(z18_main / "kits" / f"R1.7_s{s}" / "out" / "sft" / f, dst / f)
    files = sorted(p for p in kit.rglob("*") if p.is_file() and p.name != "expected.sha256")
    lines = [f"{sha(p)}  {p.relative_to(kit).as_posix()}" for p in files]
    (kit / "expected.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return lines


# ------------------------------------------------------------------------------------------------------------------ run
class Slot:
    def __init__(self, kit, hard_end, cap_hours):
        self.kit = Path(kit).resolve()
        self.start = now()
        self.end = min(hard_end, self.start + cap_hours * 3600)
        self.log_path = self.kit / "slot_z18inv.log"
        (self.kit / "logs").mkdir(exist_ok=True)
        (self.kit / "out").mkdir(exist_ok=True)
        (self.kit / "kits").mkdir(exist_ok=True)
        self.env = dict(os.environ, HF_HUB_OFFLINE="1", PYTHONUNBUFFERED="1", PYTHONUTF8="1", Z18_BATCH=BATCH, Z18_ACCUM=ACCUM)
        if platform.system() == "Linux":
            self.env["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"

    def log(self, msg):
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(f"{iso()} {msg}\n")

    def fail(self, msg):
        self.log(msg)
        raise SystemExit(1)

    def check_pins(self):
        bad = []
        for line in (self.kit / "expected.sha256").read_text(encoding="utf-8").splitlines():
            digest, rel = line.split("  ", 1)
            p = self.kit / rel
            if not p.exists() or sha(p) != digest:
                bad.append(rel)
        if bad:
            self.fail(f"HASH-MISMATCH {bad}")
        self.log("pins ok")

    def check_host(self):
        smi = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.used,memory.total", "--format=csv,noheader"],
                             capture_output=True, text=True)
        free_gb = shutil.disk_usage(self.kit).free / 2 ** 30
        versions = {}
        for p in Z18_VERSIONS:
            try:
                versions[p] = importlib.metadata.version(p)
            except importlib.metadata.PackageNotFoundError:
                versions[p] = None
        diff = {p: {"z18": Z18_VERSIONS[p], "here": versions[p]} for p in Z18_VERSIONS if versions[p] != Z18_VERSIONS[p]}
        host = {"platform": platform.platform(), "python": platform.python_version(), "gpu": smi.stdout.strip(),
                "nvidia_smi_rc": smi.returncode, "free_disk_gb": round(free_gb, 1), "versions": versions,
                "differs_from_z18_image": diff}
        (self.kit / "out" / "host.json").write_text(json.dumps(host, indent=2), encoding="utf-8")
        self.log(f"host {json.dumps(host)}")
        if smi.returncode != 0 or free_gb < 20:
            self.fail("START CONDITION FAILED (nvidia-smi or < 20 GB free disk)")

    def memory_logger(self):
        def loop():
            with open(self.kit / "memory.log", "a", encoding="utf-8") as f:
                while True:
                    r = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                                       capture_output=True, text=True)
                    f.write(f"{iso()} {r.stdout.strip()}\n")
                    f.flush()
                    time.sleep(5)
        threading.Thread(target=loop, daemon=True).start()

    def step(self, name, cwd, args):
        left = self.end - now()
        if left <= 60:
            self.fail(f"no time left before {name}")
        self.log(f"{name} start")
        t0 = now()
        with open(self.kit / "logs" / f"{name}.log", "a", encoding="utf-8") as out:
            try:
                rc = subprocess.run([sys.executable, *args], cwd=cwd, env=self.env, stdout=out, stderr=subprocess.STDOUT,
                                    timeout=left).returncode
            except subprocess.TimeoutExpired:
                rc = "timeout"
        secs = now() - t0
        self.log(f"{name} exit={rc} seconds={secs:.0f}")
        if rc != 0:
            self.fail(f"STOP after failed step {name}")
        return secs

    def train(self, arm, seed):
        k = self.kit / "kits" / f"{arm}_s{seed}"
        if (k / "out" / "sft" / "adapter_model.safetensors").exists():
            self.log(f"{arm} s{seed} already trained, skipped")
            return None
        (k / "split").mkdir(parents=True, exist_ok=True)
        for f in ("training_runtime.py", "z18inv_train.py"):
            shutil.copy2(self.kit / f, k / f)
        shutil.copy2(self.kit / "data" / f"{arm.lower()}_train.jsonl", k / "split" / "train.jsonl")
        (k / "run.json").write_text(json.dumps({"base_model": BASE}) + "\n", encoding="utf-8")
        t = self.step(f"tok_{arm}_s{seed}", k, ["z18inv_train.py", "--stage", "sft", "--tokenizer-only"])
        t += self.step(f"train_{arm}_s{seed}", k, ["z18inv_train.py", *TRAIN_ARGS, "--seed", str(seed)])
        return t

    def infer(self, mode, adapter, name, items):
        done = self.kit / "out" / f"{name}.done"
        if done.exists():
            self.log(f"{name} already done")
            return None
        t = self.step(name, self.kit, ["z18inv_infer.py", mode, BASE, str(adapter), str(self.kit / "out" / f"{name}.jsonl"),
                                       *[str(self.kit / i) for i in items]])
        done.write_text(iso() + "\n", encoding="utf-8")
        return t

    def b_seed(self, seed):
        adapter = self.kit / "kits" / f"B_s{seed}" / "out" / "sft"
        tt = self.train("B", seed)
        ti = self.infer("inv", adapter, f"inv_B_s{seed}", BENCH_ITEMS)
        ts = self.infer("invshuf", adapter, f"invshuf_B_s{seed}", BENCH_ITEMS)
        return tt, ti, ts

    def run(self):
        self.log(f"slot start, end {iso(self.end)}")
        self.check_pins()
        self.check_host()
        self.memory_logger()
        sys.path.insert(0, str(self.kit))
        import z18inv_infer as I
        inv_calls = len(I.work_list("inv", [self.kit / i for i in BENCH_ITEMS]))
        cc_calls = len(I.work_list("reader", [self.kit / "items" / "items_cc.jsonl"]))

        tt, ti, ts = self.b_seed(1)
        proj_path = self.kit / "out" / "projection.json"
        if proj_path.exists():
            proj = json.loads(proj_path.read_text(encoding="utf-8"))
            self.log("projection exists, reused")
        else:
            if None in (tt, ti, ts):
                self.fail("B s1 was not measured in this run and no projection.json exists: coordinator's decision")
            proj = plan(self.end - now(), tt, ti, ts, inv_calls, cc_calls)
            proj["measured_B_s1"] = {"train_s": tt, "inv_s": ti, "invshuf_s": ts, "inv_calls": inv_calls, "cc_calls": cc_calls}
            proj["at"] = iso()
            proj_path.write_text(json.dumps(proj, indent=2), encoding="utf-8")
            self.log(f"projection {json.dumps(proj)}")
        if proj["stop"]:
            self.fail(f"STOP by projection: {proj.get('verdict')}")
        for s in (2, 3):
            self.b_seed(s)
        for s in proj["k_seeds"]:
            self.train("K", s)
            self.infer("invshuf", self.kit / "kits" / f"K_s{s}" / "out" / "sft", f"invshuf_K_s{s}", BENCH_ITEMS)
        if proj["cc"]:
            for s in (1, 2, 3):
                self.infer("reader", self.kit / "z18" / f"R1.7_s{s}", f"cc_R1.7_s{s}", ["items/items_cc.jsonl"])
        outs = sorted((self.kit / "out").glob("*.jsonl")) + sorted((self.kit / "kits").glob("*/out/sft/adapter_model.safetensors"))
        for p in outs:
            self.log(f"sha256 {sha(p)}  {p.relative_to(self.kit).as_posix()}")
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
        lines = build_kit(*argv[1:])
        print(f"{len(lines)} files pinned")
        return 0
    if len(argv) in (3, 4) and argv[0] == "run":
        hard_end = datetime.strptime(argv[2], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
        return Slot(argv[1], hard_end, float(argv[3]) if len(argv) == 4 else 12.0).run()
    raise SystemExit(__doc__)


if __name__ == "__main__":
    raise SystemExit(main())
