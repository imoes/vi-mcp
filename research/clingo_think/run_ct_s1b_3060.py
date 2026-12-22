"""PREREG_CT_S1B (+ Amendments 1 and 2) runner for the RTX 3060 (Windows, venv23: torch 2.7.1+cu128, transformers 5.23.0,
peft 0.21.3, clingo 5.8.3). Amendment 2 puts seed 2 of every arm (D, G, GR) on this GPU; seeds 0 and 1 run on the RTX 3070.
Runs from the exchange repo's ct-s1b/ directory:
1. checks the sha256 of the code (code.sha256) and the exact library versions (stops with ENV ERROR otherwise);
2. unpacks data/*.jsonl.gz and checks every file against data/DATA_S1B.sha256 (stops on a mismatch);
3. PROBE (not scored): arm GR, seed 0, 3 steps on the 48 longest GR rows (memory check on this card), training only;
4. JOBS in order, one at a time: GR s2, G s2, D s2 — train 1 epoch (625 steps), then evaluate on testI/testD5/testD7 (1,800 items);
5. after each job copies train_done.json, train.log and eval.json(.gz) to ../results/ct-s1b-3060/<arm>_s2/ with SHA256SUMS,
   commits and pushes (pull --rebase first). The adapter stays local in runs/ (not pushed).
A file STOP-CT-S1B.md in the repo root ends the runner between jobs. A failed job is retried once from scratch (named in the log).
run_ct_s1b.log: UTC times. Rerunning skips jobs whose result is already in results/ct-s1b-3060/."""
import datetime as dt
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = sys.executable
RES = HERE.parent / "results" / "ct-s1b-3060"
JOBS = [("GR", 2), ("G", 2), ("D", 2)]  # PREREG_CT_S1B_AMEND2: seed 2 of every arm on the 3060
VERSIONS = {"torch": "2.7.1+cu128", "transformers": "5.23.0", "peft": "0.21.3", "clingo": "5.8.3"}
LOG = HERE / "run_ct_s1b.log"


def now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")


def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{now()} {msg}\n")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def check(listfile, base):
    bad = []
    for line in Path(listfile).read_text(encoding="utf-8").splitlines():
        h, name = line.split()
        if not (base / name).exists() or sha(base / name) != h:
            bad.append(name)
    return bad


def git(*args):
    return subprocess.run(["git", *args], cwd=HERE.parent, capture_output=True, text=True)


def run(cmd, logfile):
    env = dict(os.environ, PYTHONUTF8="1", PYTHONUNBUFFERED="1", HF_HUB_OFFLINE="1",
               PYTORCH_CUDA_ALLOC_CONF="expandable_segments:True")
    with open(logfile, "a", encoding="utf-8") as f:
        return subprocess.run([PY, *cmd], cwd=HERE, stdout=f, stderr=subprocess.STDOUT, env=env).returncode


def gz(src, dst):
    with open(src, "rb") as fi, open(dst, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as fo:
        shutil.copyfileobj(fi, fo)


def counts(path):
    try:
        r = json.loads(Path(path).read_text(encoding="utf-8"))
        return {k: (v["n"], v["solved"], v["budget_hits"]) for k, v in r["sets"].items()}, r.get("seconds"), r.get("oom_splits")
    except Exception as e:  # noqa: BLE001
        return f"unreadable: {e!r}"


def push(name, d):
    dst = RES / name
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True)
    shutil.copy(d / "train_done.json", dst / "train_done.json")
    shutil.copy(d / "train.log", dst / "train.log")
    gz(d / "eval.json", dst / "eval.json.gz")
    shutil.copy(d / "job.out", dst / "job.out")
    out = sorted(p for p in dst.rglob("*") if p.is_file() and p.name != "SHA256SUMS")
    (dst / "SHA256SUMS").write_text("".join(f"{sha(p)}  {p.relative_to(dst).as_posix()}\n" for p in out), newline="\n")
    shutil.copy(LOG, RES / "run_ct_s1b.log")
    git("add", str(RES)); git("commit", "-m", f"ct-s1b-3060: {name} done")
    for _ in range(3):
        git("pull", "--rebase")
        r = git("push")
        if r.returncode == 0:
            log(f"pushed {name}"); return
    log(f"PUSH FAILED {name}: {r.stderr.strip()[:300]}")


def main():
    os.chdir(HERE)
    log(f"start; python {sys.version.split()[0]}")
    bad = check(HERE / "code.sha256", HERE)
    if bad:
        log(f"HASH-MISMATCH code {bad}"); return
    try:
        import clingo, peft, torch, transformers  # noqa: E401
        got = {"torch": torch.__version__, "transformers": transformers.__version__, "peft": peft.__version__,
               "clingo": clingo.__version__}
        log(f"versions {got} cuda {torch.version.cuda} gpu {torch.cuda.get_device_name(0)}")
        if got != VERSIONS or not torch.cuda.is_available():
            log(f"ENV ERROR {got} != {VERSIONS} or no CUDA"); return
    except Exception as e:  # noqa: BLE001
        log(f"ENV ERROR {e!r}"); return
    data = HERE / "data"
    for g in sorted(data.glob("*.jsonl.gz")):
        target = data / g.name[:-3]
        if not target.exists():
            with gzip.open(g, "rb") as fi, open(target, "wb") as fo:
                shutil.copyfileobj(fi, fo)
    bad = check(data / "DATA_S1B.sha256", data)
    if bad:
        log(f"HASH-MISMATCH data {bad}"); return
    log("data OK (DATA_S1B.sha256)")
    if not (HERE / "runs" / "probe_ok").exists():
        (HERE / "runs").mkdir(exist_ok=True)
        rc = run(["s1b.py", "train", "--arm", "GR", "--seed", "0", "--data", "data", "--out", "runs/probe", "--max-steps", "3",
                  "--longest-probe"], HERE / "runs" / "probe.out")
        tail = (HERE / "runs" / "probe" / "train.log").read_text(encoding="utf-8").strip().splitlines()[-1:] \
            if (HERE / "runs" / "probe" / "train.log").exists() else []
        log(f"PROBE (not scored) GR 3 steps on the longest rows: exit {rc} {tail}")
        if rc:
            log("PROBE FAILED — stopping before the scored jobs"); return
        (HERE / "runs" / "probe_ok").write_text(now(), encoding="utf-8")
    for arm, s in JOBS:
        git("pull", "--rebase")
        if (HERE.parent / "STOP-CT-S1B.md").exists():
            log("STOP file found"); break
        name = f"{arm}_s{s}"
        if (RES / name / "SHA256SUMS").exists():
            continue
        d = HERE / "runs" / name
        for attempt in (1, 2):
            if d.exists():
                shutil.rmtree(d)  # from scratch
            d.mkdir(parents=True)
            log(f"start {name} try {attempt}")
            rc = run(["s1b.py", "train", "--arm", arm, "--seed", str(s), "--data", "data", "--out", f"runs/{name}"], d / "job.out") or \
                run(["s1b.py", "eval", "--arm", arm, "--adapter", f"runs/{name}/adapter", "--data", "data",
                     "--out", f"runs/{name}/eval.json"], d / "job.out")
            log(f"end {name} try {attempt} exit {rc}")
            if rc == 0:
                log(f"counts {name} {counts(d / 'eval.json')}")
                push(name, d); break
        else:
            log(f"FAILED twice {name}")
    log("ALL DONE")


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001  — never end silently
        tb = traceback.format_exc()
        (HERE / "runner_traceback.txt").write_text(tb, encoding="utf-8")
        log("RUNNER CRASH: " + tb.strip().splitlines()[-1] + " (full traceback in runner_traceback.txt)")
        raise
