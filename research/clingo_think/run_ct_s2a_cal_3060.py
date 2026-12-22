"""A2-cal runner for the RTX 3060 (Windows, venv23: torch 2.7.1+cu128, clingo 5.8.3): the UNSCORED step calibration of the
small-model arm A2 of PREREG_CT_S2 (coordinator's go and the user's push OK, 28.11.2026). Runs from the repo's ct-s2a-cal/ dir:
1. checks the sha256 of the code (code.sha256) and the clingo version;
2. unpacks data/*.jsonl.gz and checks every file against data/DATA_S2ACAL.sha256 (stops on a mismatch);
3. SMOKE: arm Diter, seed 90, 200 steps, evaluation of 20 calT7 items (depth 7, the slowest D-iter eval); logs its seconds
   (train and eval apart) and pushes results/ct-s2a-cal-3060/smoke/;
4. runs 8 jobs one at a time, in this order: seed 90 with 5,000-step D, 5,000-step Diter, 20,000-step D, 20,000-step Diter;
   then seed 91 in the same order. Train with s2a_train.py (part A recipe: cosine over the run's own step count), evaluate on
   calI and calT7 (s2a_eval.py);
5. after each job copies <arm>_k<steps/1000>_s<seed>.train.json, .eval.json.gz and the job log to
   results/ct-s2a-cal-3060/<name>/ with SHA256SUMS, commits and pushes (pull --rebase first). Weights stay local (runs/).
A file STOP-CT-S2A-CAL.md in the repo root ends the runner between jobs. A failed job is retried once from scratch (named in the
log). run_ct_s2a_cal.log: UTC times. Rerunning skips jobs whose result is already in results/ct-s2a-cal-3060/."""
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
RES = HERE.parent / "results" / "ct-s2a-cal-3060"
ARMS = ("D", "Diter")
JOBS = [(arm, steps, s) for s in (90, 91) for steps in (5000, 20000) for arm in ARMS]
CLINGO = "5.8.3"
LOG = HERE / "run_ct_s2a_cal.log"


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
    shutil.copy(LOG, RES / "run_ct_s2a_cal.log")
    git("add", str(RES)); git("commit", "-m", f"ct-s2a-cal-3060: {name} done")
    for _ in range(3):
        git("pull", "--rebase")
        r = git("push")
        if r.returncode == 0:
            log(f"pushed {name}"); return
    log(f"PUSH FAILED {name}: {r.stderr.strip()[:300]}")


def job(arm, seed, steps, out, eval_args, logfile):
    t0 = dt.datetime.now(dt.timezone.utc)
    rc = run(["s2a_train.py", "--data", "data", "--arm", arm, "--seed", str(seed), "--steps", str(steps), "--out", out,
              "--device", "cuda"], logfile)
    t1 = dt.datetime.now(dt.timezone.utc)
    if rc:
        return rc
    rc = run(["s2a_eval.py", "--data", "data", "--model", f"{out}/{arm}_s{seed}.final.pt", "--arm", arm,
              "--out", f"{out}/{arm}_s{seed}.eval.json", "--device", "cuda", *eval_args], logfile)
    log(f"timing {arm} s{seed} {steps} steps: train {(t1 - t0).total_seconds():.0f} s, eval "
        f"{(dt.datetime.now(dt.timezone.utc) - t1).total_seconds():.0f} s")
    return rc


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
    bad = check(data / "DATA_S2ACAL.sha256", data)
    if bad:
        log(f"HASH-MISMATCH data {bad}"); return
    log("data OK (DATA_S2ACAL.sha256)")
    if not (RES / "smoke" / "SHA256SUMS").exists():
        out = "runs_smoke"
        t0 = dt.datetime.now(dt.timezone.utc)
        rc = job("Diter", 90, 200, out, ["--sets", "calT7", "--max-items", "20"], HERE / "smoke.out")
        sec = (dt.datetime.now(dt.timezone.utc) - t0).total_seconds()
        log(f"SMOKE Diter s90 200 steps + 20 calT7 items: exit {rc}, {sec:.0f} s")
        if not rc:
            log(f"SMOKE eval counts {eval_counts(HERE / out / 'Diter_s90.eval.json')}")
        if rc:
            log("SMOKE FAILED — stopping before the scored jobs"); push("smoke", [(HERE / "smoke.out", "smoke.out")]); return
        push("smoke", [(HERE / out / "Diter_s90.train.json", "Diter_s90.train.json"),
                       (HERE / out / "Diter_s90.eval.json", "Diter_s90.eval.json.gz"),
                       (HERE / "smoke.out", "smoke.out")])
    for arm, steps, s in JOBS:
        git("pull", "--rebase")
        if (HERE.parent / "STOP-CT-S2A-CAL.md").exists():
            log("STOP file found"); break
        name = f"{arm}_k{steps // 1000}_s{s}"
        if (RES / name / "SHA256SUMS").exists():
            continue
        out = f"runs/{name}"
        for attempt in (1, 2):
            log(f"start {name} try {attempt}")
            logfile = HERE / out / "job.log"
            (HERE / out).mkdir(parents=True, exist_ok=True)
            rc = job(arm, s, steps, out, [], logfile)
            log(f"end {name} try {attempt} exit {rc}")
            if rc == 0:
                base = f"{arm}_s{s}"  # file names written by s2a_train / s2a_eval
                log(f"eval counts {name} {eval_counts(HERE / out / f'{base}.eval.json')}")
                push(name, [(HERE / out / f"{base}.train.json", f"{name}.train.json"),
                            (HERE / out / f"{base}.eval.json", f"{name}.eval.json.gz"), (logfile, "job.log")])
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
