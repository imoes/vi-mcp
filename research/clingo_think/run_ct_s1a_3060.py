"""PREREG_CT_S1 part A runner for the RTX 3060 (Windows, venv23: torch 2.7.1+cu128, clingo 5.8.3). Runs from the repo's ct-s1a/ dir:
1. checks the sha256 of the code (code.sha256) and the clingo version;
2. unpacks data/*.jsonl.gz and checks every file against data/DATA_S1A.sha256 (stops on a mismatch);
3. SMOKE (not scored): arm G, seed 0, 200 steps, evaluation of 50 testD5 items; writes smoke seconds to the log and pushes
   results/ct-s1a-3060/smoke/;
4. runs the scored jobs one at a time (Amendment 2): D, G, GR for seed 0, then seed 1, ... seed 9 (30 jobs), then the descriptive
   arm F for seeds 0-9 (10 jobs, optional block): train 5,000 steps, then
   evaluate on testI, testD5, testD7 (s1a_eval.py, all conditions of the arm);
5. after each job copies <arm>_s<seed>.train.json, .eval.json.gz and the job log to results/ct-s1a-3060/<arm>_s<seed>/ with
   SHA256SUMS, commits and pushes (pull --rebase first). Weights stay local (runs/), they are not pushed.
A file STOP-CT-S1A.md in the repo root ends the runner between jobs. A failed job is retried once from scratch (named in the log).
run_ct_s1a.log: UTC times. Rerunning skips jobs whose result is already in results/ct-s1a-3060/."""
import datetime as dt
import gzip
import json
import traceback
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = sys.executable
RES = HERE.parent / "results" / "ct-s1a-3060"
ARMS = ("D", "F", "G", "GR")
# Amendment 2: 5,000 steps; the hypothesis arms D, G, GR seed by seed first, the descriptive arm F last (optional block)
STEPS = 5000
JOBS = [(arm, s) for s in range(10) for arm in ("D", "G", "GR")] + [("F", s) for s in range(10)]
CLINGO = "5.8.3"
LOG = HERE / "run_ct_s1a.log"


def now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")


def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{now()} {msg}\n")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def check(listfile, base):
    bad = []
    for line in Path(listfile).read_text().splitlines():
        h, name = line.split()
        if not (base / name).exists() or sha(base / name) != h:
            bad.append(name)
    return bad


def git(*args):
    return subprocess.run(["git", *args], cwd=HERE.parent, capture_output=True, text=True)


def run(cmd, logfile):
    env = dict(os.environ, PYTHONUTF8="1", PYTHONUNBUFFERED="1", PYTORCH_CUDA_ALLOC_CONF="expandable_segments:True")
    with open(logfile, "a", encoding="utf-8") as f:
        return subprocess.run([PY, *cmd], cwd=HERE, stdout=f, stderr=subprocess.STDOUT, env=env).returncode


def gz(src, dst):
    # gzip.open() has no mtime argument (the TypeError that ended the 83bc6ed runner silently after its smoke); GzipFile has
    with open(src, "rb") as fi, open(dst, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as fo:
        shutil.copyfileobj(fi, fo)


def eval_counts(path):
    try:
        r = json.loads(Path(path).read_text())
        return {k: {"n": v["n"], "solved": v["solved"], "budget_hits": v["budget_hits"]} for k, v in r["sets"].items()}
    except Exception as e:  # noqa: BLE001
        return f"unreadable: {e!r}"


def push(name, files):
    dst = RES / name
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True)
    for src, target in files:
        if target.endswith(".gz"):
            gz(src, dst / target)
        else:
            shutil.copy(src, dst / target)
    out = sorted(p for p in dst.rglob("*") if p.is_file() and p.name != "SHA256SUMS")
    (dst / "SHA256SUMS").write_text("".join(f"{sha(p)}  {p.relative_to(dst).as_posix()}\n" for p in out), newline="\n")
    shutil.copy(LOG, RES / "run_ct_s1a.log")
    git("add", str(RES)); git("commit", "-m", f"ct-s1a-3060: {name} done")
    for _ in range(3):
        git("pull", "--rebase")
        r = git("push")
        if r.returncode == 0:
            log(f"pushed {name}"); return
    log(f"PUSH FAILED {name}: {r.stderr.strip()[:300]}")


def job(arm, seed, steps, out, eval_args, logfile):
    rc = run(["s1a_train.py", "--data", "data", "--arm", arm, "--seed", str(seed), "--steps", str(steps), "--out", out,
              "--device", "cuda"], logfile)
    if rc:
        return rc
    return run(["s1a_eval.py", "--data", "data", "--model", f"{out}/{arm}_s{seed}.final.pt", "--arm", arm,
                "--out", f"{out}/{arm}_s{seed}.eval.json", "--device", "cuda", *eval_args], logfile)


def main():
    os.chdir(HERE)
    log(f"start; python {sys.version.split()[0]}")
    bad = check(HERE / "code.sha256", HERE)
    if bad:
        log(f"HASH-MISMATCH code {bad}"); return
    try:
        import clingo, torch  # noqa: E401
        log(f"torch {torch.__version__} cuda {torch.version.cuda} gpu {torch.cuda.get_device_name(0)} clingo {clingo.__version__}")
        if clingo.__version__ != CLINGO or not torch.cuda.is_available():
            log(f"ENV ERROR clingo {clingo.__version__} (need {CLINGO}) cuda {torch.cuda.is_available()}"); return
    except Exception as e:  # noqa: BLE001
        log(f"ENV ERROR {e!r}"); return
    data = HERE / "data"
    for g in sorted(data.glob("*.jsonl.gz")):
        target = data / g.name[:-3]
        if not target.exists():
            with gzip.open(g, "rb") as fi, open(target, "wb") as fo:
                shutil.copyfileobj(fi, fo)
    bad = check(data / "DATA_S1A.sha256", data)
    if bad:
        log(f"HASH-MISMATCH data {bad}"); return
    log("data OK (DATA_S1A.sha256)")
    if not (RES / "smoke" / "SHA256SUMS").exists():
        out = "runs_smoke"
        t0 = dt.datetime.now(dt.timezone.utc)
        rc = job("G", 0, 200, out, ["--sets", "testD5", "--max-items", "50"], HERE / "smoke.out")
        sec = (dt.datetime.now(dt.timezone.utc) - t0).total_seconds()
        log(f"SMOKE (not scored) G s0 200 steps + 50 testD5 items: exit {rc}, {sec:.0f} s")
        if not rc:
            log(f"SMOKE eval counts {eval_counts(HERE / out / 'G_s0.eval.json')}")
        if rc:
            log("SMOKE FAILED — stopping before the scored jobs"); push("smoke", [(HERE / "smoke.out", "smoke.out")]); return
        push("smoke", [(HERE / out / "G_s0.train.json", "G_s0.train.json"), (HERE / out / "G_s0.eval.json", "G_s0.eval.json.gz"),
                       (HERE / "smoke.out", "smoke.out")])
    for arm, s in JOBS:
        git("pull", "--rebase")
        if (HERE.parent / "STOP-CT-S1A.md").exists():
            log("STOP file found"); break
        name = f"{arm}_s{s}"
        if (RES / name / "SHA256SUMS").exists():
            continue
        out = f"runs/{name}"
        for attempt in (1, 2):
            log(f"start {name} try {attempt}")
            logfile = HERE / out / "job.log"
            (HERE / out).mkdir(parents=True, exist_ok=True)
            rc = job(arm, s, STEPS, out, [], logfile)
            log(f"end {name} try {attempt} exit {rc}")
            if rc == 0:
                log(f"eval counts {name} {eval_counts(HERE / out / f'{name}.eval.json')}")
                push(name, [(HERE / out / f"{name}.train.json", f"{name}.train.json"),
                            (HERE / out / f"{name}.eval.json", f"{name}.eval.json.gz"), (logfile, "job.log")])
                break
            shutil.rmtree(HERE / out, ignore_errors=True)  # retry from scratch
        else:
            log(f"FAILED twice {name}")
    log("ALL DONE")


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001  — never end silently: the traceback goes to a file and into the log
        tb = traceback.format_exc()
        (HERE / "runner_traceback.txt").write_text(tb, encoding="utf-8")
        log("RUNNER CRASH: " + tb.strip().splitlines()[-1] + " (full traceback in runner_traceback.txt)")
        raise
