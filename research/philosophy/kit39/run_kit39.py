"""Kit 39 runner (PREREG_kit39): answers eval_kit39.jsonl with each adapter through phil_answers_k38.py (unchanged, sha256 f329607b...)
and logs the GPU every 60 s.

usage (in the kit directory):
  python run_kit39.py [--out DIR] [--gpu-logger SCRIPT.ps1] NAME=ADAPTER_DIR [NAME=ADAPTER_DIR ...]
NAME is run34, run35 or run35s43. DIR defaults to results/kit39-<first NAME>; it is created if missing.

For each adapter, in the order given:
- checks the sha256 of ADAPTER_DIR/adapter_model.safetensors against ADAPTERS (below); on a mismatch nothing runs;
- runs `python phil_answers_k38.py ADAPTER_DIR eval_kit39.jsonl DIR/answers_NAME.jsonl` (resumable: run the same command again);
- writes every line the script prints to DIR/times_NAME.txt, prefixed with the UTC time;
- appends "NAME start|end <UTC> exit <code>" to DIR/times.txt.
GPU log (DIR/gpu_log.csv, one row per 60 s, UTC times): it starts before the first adapter and stops after the last, and it never
gates a run.
- --gpu-logger SCRIPT.ps1: the host's logger, started as `powershell -NoProfile -ExecutionPolicy Bypass -File SCRIPT.ps1 -Out
  DIR/gpu_log.csv -Interval 60 -StopFile DIR/gpu_log.stop`; stopped by creating the stop file, then waiting up to 90 s, then
  killing it. If SCRIPT.ps1 is missing, "GPU LOG MISSING" is printed and written to times.txt, and the built-in logger runs.
- Built-in logger (default): queries nvidia-smi for the fields chosen from GPU_FIELDS; a failed query is a row with the error
  text, never skipped.
DIR/gpu.txt gets the GPU name. The logger is stopped before SHA256SUMS is written, so the sums cover the finished log.
SHA256SUMS lists every answers_*.jsonl, times*.txt, gpu_log.csv and gpu.txt in DIR. Times come from the clock only."""
import csv
import datetime as dt
import hashlib
import subprocess
import sys
import threading
from pathlib import Path

ADAPTERS = {"run34": "c9c356cb6285e0d272ece43e4cd1ab30add5a2f782f07c52dc29dd29dc595367",
            "run35": "1483f832d1bc3dd7d869cc52effe25cd8c32ddd09b11ff15ee58c997853fec7a",
            "run35s43": "c32395fcb6a02015f5871030613bf6163bde17287bfed705846af26e2860ca86"}
GPU_FIELDS = ["pstate", "clocks.sm", "clocks.mem", "clocks.gr", "clocks.max.sm", "utilization.gpu", "utilization.memory",
              "temperature.gpu", "power.draw", "power.limit", "memory.used", "memory.total", "clocks_throttle_reasons.active"]
# the throttle field may have another name in other driver versions; the first list nvidia-smi accepts is used
FIELD_CHOICES = (GPU_FIELDS, GPU_FIELDS[:-1] + ["clocks_event_reasons.active"], GPU_FIELDS[:-1])
INTERVAL = 60


def utc():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def query(fields):
    return subprocess.run(["nvidia-smi", "--query-gpu=" + ",".join(fields), "--format=csv,noheader,nounits"],
                          capture_output=True, text=True, timeout=30)


def choose_fields():
    for fields in FIELD_CHOICES:
        try:
            if query(fields).returncode == 0:
                return fields
        except Exception:  # noqa: BLE001 - no nvidia-smi: the log rows will carry the error
            pass
    return GPU_FIELDS


def gpu_logger(stop, fields, path):
    new = not path.exists()
    with open(path, "a", newline="") as f:
        w = csv.writer(f)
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
            if stop.wait(INTERVAL):
                return


def write_sums(out):
    files = sorted(set(out.glob("answers_*.jsonl")) | set(out.glob("times*.txt")) | {out / "gpu_log.csv", out / "gpu.txt"})
    (out / "SHA256SUMS").write_text("".join(f"{sha(p)}  {p.name}\n" for p in files if p.exists()))
    print(f"{out / 'SHA256SUMS'} written ({sum(p.exists() for p in files)} files)", flush=True)


def start_logger(script, out):
    """returns a stop() function; the logger never gates a run"""
    if script is not None and Path(script).is_file():
        flag = out / "gpu_log.stop"
        flag.unlink(missing_ok=True)
        proc = subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script),
                                 "-Out", str(out / "gpu_log.csv"), "-Interval", str(INTERVAL), "-StopFile", str(flag)])

        def stop():
            flag.write_text(utc() + "\n")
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
    th = threading.Thread(target=gpu_logger, args=(ev, choose_fields(), out / "gpu_log.csv"), daemon=True)
    th.start()

    def stop():
        ev.set()
        th.join()
    return stop


def note(out, text):
    with open(out / "times.txt", "a") as tt:
        tt.write(f"{text} {utc()}\n")


def main():
    args, out, script = sys.argv[1:], None, None
    while args and args[0].startswith("--"):
        a = args.pop(0)
        if a == "--out":
            out = Path(args.pop(0))
        elif a == "--gpu-logger":
            script = args.pop(0)
        else:
            sys.exit(f"unknown option {a}")
    runs = [a.split("=", 1) for a in args]
    if not runs or any(len(r) != 2 or r[0] not in ADAPTERS for r in runs):
        sys.exit(f"usage: run_kit39.py [--out DIR] [--gpu-logger SCRIPT.ps1] NAME=ADAPTER_DIR ...  (NAME one of {', '.join(ADAPTERS)})")
    out = out or Path("results") / f"kit39-{runs[0][0]}"
    out.mkdir(parents=True, exist_ok=True)
    for n, d in runs:
        got = sha(Path(d) / "adapter_model.safetensors")
        if got != ADAPTERS[n]:
            sys.exit(f"{n}: adapter sha256 {got} != {ADAPTERS[n]}; nothing was run")
    name = subprocess.run(["nvidia-smi", "--query-gpu=name", "--format=csv"], capture_output=True, text=True)
    (out / "gpu.txt").write_text(name.stdout)
    stop = start_logger(script, out)
    try:
        for n, d in runs:
            note(out, f"{n} start")
            with open(out / f"times_{n}.txt", "a") as log:
                p = subprocess.Popen([sys.executable, "phil_answers_k38.py", d, "eval_kit39.jsonl", str(out / f"answers_{n}.jsonl")],
                                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
                for line in p.stdout:
                    log.write(f"{utc()} {line}")
                    log.flush()
                    print(f"{n} {line}", end="", flush=True)
                code = p.wait()
            note(out, f"{n} end exit {code}")
            if code != 0:
                print(f"{n}: exit {code}; stopping", flush=True)
                break
    finally:
        stop()
        write_sums(out)


if __name__ == "__main__":
    main()
