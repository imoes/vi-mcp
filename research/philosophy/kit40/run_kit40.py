"""Kit 40 runner (PREREG_kit40) for the RTX 3060: training of the three new seeds, the two answer passes, a smoke test, GPU logging.

usage (in the kit directory, with the venv's python):
  python run_kit40.py train   --kit KIT35_DIR --seed N --out DIR [--gpu-logger SCRIPT.ps1]
  python run_kit40.py smoke   --out DIR NAME=ADAPTER_DIR
  python run_kit40.py answers --mode full|reader --out DIR [--gpu-logger SCRIPT.ps1] NAME=ADAPTER_DIR [...]

train (N is 44, 45 or 46): checks the kit's files against KIT_FILES and runs nothing on a mismatch. Then, with KIT35_DIR as the
  working directory, exactly the run-35 / 35-S43 recipe with only the seed changed:
    train.py --stage sft --preflight --fp32 --lora-rank 64 --epochs 2 --lr 2e-4 --seed N   (no training; construction check)
    train.py --stage sft   --fp32 --lora-rank 64 --epochs 2 --lr 2e-4 --seed N
    train.py --stage logic --fp32 --lora-rank 64 --epochs 2 --lr 2e-4 --seed N            (continues out/sft, the kit default)
  KIT35_DIR/out must be absent or carry this seed (out/SEED); a stage whose adapter_model.safetensors exists is skipped, an
  interrupted stage is deleted and run again from its start (no checkpoint resume). Afterwards out/ is renamed out_sN/, and
  DIR gets the stage reports (preparation_sN_<stage>.json), the logs, ADAPTER_sN.sha256 and SHA256SUMS. The GPU log interval is
  15 s during training (memory is tight: run 31 peaked at 12,087 of 12,288 MiB on this GPU).
smoke: answers the first two items of eval_kit40.jsonl with phil_answers_k40.py in full and in reader mode into DIR/smoke_*;
  PASS when both full answers stopped, both reader answers ended at the block, and each reader answer equals the full answer's
  text up to the end of its Statements line. Exit 0 on PASS, 1 on FAIL.
answers: for each adapter in the order given, runs phil_answers_k40.py MODE ADAPTER_DIR eval_kit40.jsonl
  DIR/answers_MODE_NAME.jsonl (resumable). NAME is run35, run35s43, s44, s45 or s46. run35 and run35s43 are checked against their
  known adapter sha256 and nothing runs on a mismatch; every adapter's sha256 is written to times.txt. GPU log interval 60 s.
GPU log (DIR/gpu_log.csv): the host's logger (--gpu-logger: powershell -NoProfile -ExecutionPolicy Bypass -File SCRIPT.ps1 -Out
  DIR/gpu_log.csv -Interval S -StopFile DIR/gpu_log.stop; stopped by the stop file, waited 90 s, then killed) or, if the script is
  missing ("GPU LOG MISSING" in times.txt) or not given, the built-in nvidia-smi logger. The logger never gates a run, and it is
  stopped before SHA256SUMS is written. Every file this runner writes has "\\n" line ends (kit 39's sums were CRLF).
KIT40_TEST_TRAIN (tests only): a stand-in script run instead of train.py; the kit's file checks still apply."""
import csv
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path

KNOWN = {"run35": "1483f832d1bc3dd7d869cc52effe25cd8c32ddd09b11ff15ee58c997853fec7a",
         "run35s43": "c32395fcb6a02015f5871030613bf6163bde17287bfed705846af26e2860ca86"}
NAMES = ("run35", "run35s43", "s44", "s45", "s46")
SEEDS = (44, 45, 46)
KIT_FILES = {"train.py": "d5acfc3b581d6c2565e739521735b3254014d0ce14ebb8e2d403428a4443432c",
             "training_runtime.py": "34e18797d8de617e6b710fdaeb9c671ee79d48d483a0893a1d3118eded35930b",
             "run.json": "6e5c2ae9cc5024cc8d9f375b0749d1c1852678032885ede252200ca0d3423ab3",
             "split/train.jsonl": "da1da2afb59c360f06a0039404bbfed2666564642afacc0dd23dfab82e9d4d04",
             "split/logic.train.jsonl": "863f69708e255f9806c1037ba04be69a6e8d9f69ea6662293f400642033f3c91"}
RECIPE = ["--fp32", "--lora-rank", "64", "--epochs", "2", "--lr", "2e-4"]
GPU_FIELDS = ["pstate", "clocks.sm", "clocks.mem", "clocks.gr", "clocks.max.sm", "utilization.gpu", "utilization.memory",
              "temperature.gpu", "power.draw", "power.limit", "memory.used", "memory.total", "clocks_throttle_reasons.active"]
FIELD_CHOICES = (GPU_FIELDS, GPU_FIELDS[:-1] + ["clocks_event_reasons.active"], GPU_FIELDS[:-1])
HERE = Path(__file__).resolve().parent


def utc():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_lf(path, text, mode="w"):
    with open(path, mode, encoding="utf-8", newline="\n") as f:
        f.write(text)


def note(out, text):
    write_lf(out / "times.txt", f"{text} {utc()}\n", "a")


def query(fields):
    return subprocess.run(["nvidia-smi", "--query-gpu=" + ",".join(fields), "--format=csv,noheader,nounits"],
                          capture_output=True, text=True, timeout=30)


def choose_fields():
    for fields in FIELD_CHOICES:
        try:
            if query(fields).returncode == 0:
                return fields
        except Exception:  # noqa: BLE001 - no nvidia-smi: the rows carry the error
            pass
    return GPU_FIELDS


def gpu_logger(stop, fields, path, interval):
    new = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        if new:
            w.writerow(["utc"] + fields + ["error"])
        while True:
            t = utc()
            try:
                out = query(fields)
                if out.returncode == 0 and out.stdout.strip():
                    w.writerow([t] + [x.strip() for x in out.stdout.strip().splitlines()[0].split(",")] + [""])
                else:
                    w.writerow([t] + [""] * len(fields) + [f"exit {out.returncode}: {(out.stderr or out.stdout).strip()[:200]}"])
            except Exception as e:  # noqa: BLE001 - a failed query is logged, never silent
                w.writerow([t] + [""] * len(fields) + [f"{type(e).__name__}: {e}"[:200]])
            f.flush()
            if stop.wait(interval):
                return


def start_logger(script, out, interval):
    """returns stop(); the logger never gates a run"""
    if script is not None and Path(script).is_file():
        flag = out / "gpu_log.stop"
        flag.unlink(missing_ok=True)
        proc = subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script),
                                 "-Out", str(out / "gpu_log.csv"), "-Interval", str(interval), "-StopFile", str(flag)])

        def stop():
            write_lf(flag, utc() + "\n")
            try:
                proc.wait(timeout=90)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                note(out, "gpu logger killed after 90 s")
        return stop
    if script is not None:
        print("GPU LOG MISSING:", script, "- using the built-in logger", flush=True)
        note(out, f"GPU LOG MISSING: {script}; built-in logger used")
    ev = threading.Event()
    th = threading.Thread(target=gpu_logger, args=(ev, choose_fields(), out / "gpu_log.csv", interval), daemon=True)
    th.start()

    def stop():
        ev.set()
        th.join()
    return stop


def write_sums(out):
    files = sorted(p for p in out.iterdir() if p.is_file() and p.name not in ("SHA256SUMS", "gpu_log.stop"))
    write_lf(out / "SHA256SUMS", "".join(f"{sha(p)}  {p.name}\n" for p in files))
    print(f"{out / 'SHA256SUMS'} written ({len(files)} files)", flush=True)


def gpu_name(out):
    r = subprocess.run(["nvidia-smi", "--query-gpu=name", "--format=csv"], capture_output=True, text=True)
    write_lf(out / "gpu.txt", r.stdout.replace("\r\n", "\n"))


def stream(cmd, log, prefix, cwd=None):
    """runs cmd, writes every output line with its UTC time to log; returns the exit code"""
    with open(log, "a", encoding="utf-8", newline="\n") as lf:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1, cwd=cwd)
        for line in p.stdout:
            lf.write(f"{utc()} {line.rstrip()}\n")
            lf.flush()
            print(f"{prefix} {line}", end="", flush=True)
        return p.wait()


def train(kit, seed, out, script):
    if seed not in SEEDS:
        sys.exit(f"seed {seed} is not one of {SEEDS}")
    for f, want in KIT_FILES.items():
        got = sha(kit / f) if (kit / f).exists() else "missing"
        if got != want:
            sys.exit(f"{f}: sha256 {got} != {want}; nothing was run")
    final = kit / f"out_s{seed}"
    if final.exists():
        sys.exit(f"{final} exists: seed {seed} is already trained")
    o = kit / "out"
    if o.exists() and (not (o / "SEED").exists() or (o / "SEED").read_text().strip() != str(seed)):
        sys.exit(f"{o} exists and belongs to another seed (or carries no SEED file); move it away first")
    o.mkdir(exist_ok=True)
    write_lf(o / "SEED", f"{seed}\n")
    out.mkdir(parents=True, exist_ok=True)
    gpu_name(out)
    stop = start_logger(script, out, 15)
    code = 0
    try:
        steps = [("preflight", ["--stage", "sft", "--preflight"]), ("sft", ["--stage", "sft"]), ("logic", ["--stage", "logic"])]
        for name, args in steps:
            if name != "preflight" and (o / name / "adapter_model.safetensors").exists():
                note(out, f"s{seed} {name} already done, skipped")
                continue
            if name == "preflight" and (o / "sft" / "adapter_model.safetensors").exists():
                continue
            if name != "preflight" and (o / name).exists():
                shutil.rmtree(o / name)
                note(out, f"s{seed} {name} incomplete output deleted, stage restarts from its start")
            note(out, f"s{seed} {name} start")
            code = stream([sys.executable, os.environ.get("KIT40_TEST_TRAIN", "train.py")] + args + RECIPE + ["--seed", str(seed)], out / f"train_s{seed}_{name}.log",
                          f"s{seed} {name}", cwd=kit)
            note(out, f"s{seed} {name} end exit {code}")
            rep = kit / (f"preflight-sft.json" if name == "preflight" else f"preparation-{name}.json")
            if rep.exists():
                shutil.copyfile(rep, out / f"preparation_s{seed}_{name}.json")
            if code != 0:
                print(f"s{seed} {name}: exit {code}; stopping (PREREG_kit40 stop rule 3)", flush=True)
                return code
        o.rename(final)
        write_lf(out / f"ADAPTER_s{seed}.sha256", "".join(
            f"{sha(final / st / 'adapter_model.safetensors')}  out_s{seed}/{st}/adapter_model.safetensors\n" for st in ("sft", "logic")))
        note(out, f"s{seed} adapter {final / 'logic'}")
    finally:
        stop()
        write_sums(out)
    return code


def answers(mode, runs, out, script):
    for n, d in runs:
        if n not in NAMES:
            sys.exit(f"{n} is not one of {NAMES}")
        if n in KNOWN and sha(Path(d) / "adapter_model.safetensors") != KNOWN[n]:
            sys.exit(f"{n}: adapter sha256 differs from {KNOWN[n]}; nothing was run")
    out.mkdir(parents=True, exist_ok=True)
    gpu_name(out)
    stop = start_logger(script, out, 60)
    code = 0
    try:
        for n, d in runs:
            note(out, f"{mode} {n} adapter sha256 {sha(Path(d) / 'adapter_model.safetensors')}")
            note(out, f"{mode} {n} start")
            code = stream([sys.executable, str(HERE / "phil_answers_k40.py"), mode, d, "eval_kit40.jsonl",
                           str(out / f"answers_{mode}_{n}.jsonl")], out / f"times_{mode}_{n}.txt", f"{mode} {n}")
            note(out, f"{mode} {n} end exit {code}")
            if code != 0:
                print(f"{n}: exit {code}; stopping", flush=True)
                break
    finally:
        stop()
        write_sums(out)
    return code


def smoke(run, out):
    n, d = run
    out.mkdir(parents=True, exist_ok=True)
    ev = out / "smoke_eval.jsonl"
    write_lf(ev, "".join(l if l.endswith("\n") else l + "\n" for l in open("eval_kit40.jsonl", encoding="utf-8").readlines()[:2]))
    for mode in ("full", "reader"):
        p = out / f"smoke_{mode}_{n}.jsonl"
        p.unlink(missing_ok=True)
        code = stream([sys.executable, str(HERE / "phil_answers_k40.py"), mode, d, str(ev), str(p)], out / f"smoke_{mode}_{n}.txt",
                      f"smoke {mode}")
        if code != 0:
            print(f"SMOKE FAIL: {mode} exit {code}")
            return 1
    sys.path.insert(0, str(HERE))
    import phil_answers_k40 as A
    full = [json.loads(l) for l in open(out / f"smoke_full_{n}.jsonl", encoding="utf-8")]
    read = [json.loads(l) for l in open(out / f"smoke_reader_{n}.jsonl", encoding="utf-8")]
    ok = len(full) == len(read) == 2
    for f, r in zip(full, read):
        blk = A.reader_block(f["tuned"])
        ok &= f["tuned_finish"] == "stop" and r["tuned_finish"] == "block_end" and blk is not None and blk.strip() == r["tuned"].strip()
        print(f["id"], "full", f["tuned_finish"], f["new_tokens"], round(f["gpu_wall_s"], 2), "| reader", r["tuned_finish"],
              r["new_tokens"], round(r["gpu_wall_s"], 2), "| peak MiB", (r["peak_mem_bytes"] or 0) >> 20)
    print("SMOKE PASS" if ok else "SMOKE FAIL")
    note(out, f"smoke {n} {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("train", "smoke", "answers"):
        sys.exit(__doc__)
    cmd, args = sys.argv[1], sys.argv[2:]
    opt = {}
    while args and args[0].startswith("--"):
        k = args.pop(0)
        opt[k] = args.pop(0)
    out = Path(opt.get("--out", f"results/kit40-{cmd}"))
    if cmd == "train":
        return train(Path(opt["--kit"]), int(opt["--seed"]), out, opt.get("--gpu-logger"))
    runs = [a.split("=", 1) for a in args]
    if not runs or any(len(r) != 2 for r in runs):
        sys.exit(__doc__)
    if cmd == "smoke":
        return smoke(runs[0], out)
    if opt.get("--mode") not in ("full", "reader"):
        sys.exit("--mode full|reader is required")
    return answers(opt["--mode"], runs, out, opt.get("--gpu-logger"))


if __name__ == "__main__":
    sys.exit(main())
