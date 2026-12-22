"""A2-cal2 gate runner for the RTX 3060 (Windows, venv23: torch 2.7.1+cu128, clingo 5.8.3): the UNSCORED gate run of
PREREG_CT_S2_A2CAL2.md (frozen 2026-11-28 16:47:41 UTC, user decision "B2g: erst Gate-Lauf (Empfohlen)"). Runs from the repo's
ct-s2a-cal2/ dir:
1. checks the sha256 of the code (code.sha256), clingo and CUDA;
2. unpacks data/*.jsonl.gz and checks every file against data/DATA_S2ACAL2.sha256 (stops on a mismatch);
3. SMOKE: arm D, seed 90, 200 steps, evaluation of 20 calI items; OUTPUT CHECK; pushes results/ct-s2a-cal2-3060/smoke/;
4. the one gate job D_k20_s90: s2a_cal2_train.py (D only, 100,000 c2 items, 20,000 steps) under the WDDM spill guard
   (spill_guard.py), s2a_eval.py on calI and calT7 (300 each), OUTPUT CHECK, the diagnostic s2a_diag_3060.py on 100 held-out
   calI and 100 training items; writes gate.json (the counts, Wilson 95 % intervals and the rule as computed here; the
   coordinator recounts) and pushes results/ct-s2a-cal2-3060/D_k20_s90/.
OUTPUT CHECK (lesson of 28.11): a set whose generations are empty in more than 90 % of the items marks the run FAILED (logged
loudly, written into results, no gate decision). SPILL: the guard ends the job, SPILL.md is pushed, and the runner stops without
retry (the driver setting is checked first). A failed job (exit code) is retried once from scratch, both tries in the log.
A file STOP-CT-S2A-CAL2.md in the repo root ends the runner before the gate job. run_ct_s2a_cal2.log: UTC times."""
import datetime as dt
import gzip
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import traceback
from pathlib import Path

import spill_guard

HERE = Path(__file__).resolve().parent
PY = sys.executable
RES = HERE.parent / "results" / "ct-s2a-cal2-3060"
CLINGO = "5.8.3"
LOG = HERE / "run_ct_s2a_cal2.log"
NAME, ARM, SEED = "D_k20_s90", "D", 90
# test hooks only (the kit test on a Linux CPU): CT_TEST_STEPS / CT_TEST_DEVICE; both are logged when set, never set on the 3060
STEPS = int(os.environ.get("CT_TEST_STEPS", "20000"))
DEVICE = os.environ.get("CT_TEST_DEVICE", "cuda")
EMPTY_MAX = 0.9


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
    try:
        return subprocess.run(["git", *args], cwd=HERE.parent, capture_output=True, text=True)
    except OSError as e:  # no git on PATH: the push fails loudly in the log, the run goes on
        return subprocess.CompletedProcess(["git", *args], 1, "", f"git not runnable: {e!r}")


ENV = dict(os.environ, PYTHONUTF8="1", PYTHONUNBUFFERED="1", PYTORCH_CUDA_ALLOC_CONF="expandable_segments:True")


def run(cmd, logfile):
    """a job step under the spill guard; returns its exit code or spill_guard.SPILL_RC"""
    return spill_guard.run_guarded([PY, *cmd], logfile, cwd=HERE, env=ENV, note=log)


def gz(src, dst):
    with open(src, "rb") as fi, open(dst, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as fo:
        shutil.copyfileobj(fi, fo)


def push(name, files, msg=None):
    dst = RES / name
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True)
    for src, target in files:
        src = Path(src)
        if src.is_dir():
            shutil.copytree(src, dst / target)
        elif target.endswith(".gz") and not src.name.endswith(".gz"):
            gz(src, dst / target)
        else:
            shutil.copy(src, dst / target)
    out = sorted(p for p in dst.rglob("*") if p.is_file() and p.name != "SHA256SUMS")
    (dst / "SHA256SUMS").write_text("".join(f"{sha(p)}  {p.relative_to(dst).as_posix()}\n" for p in out), newline="\n")
    shutil.copy(LOG, RES / "run_ct_s2a_cal2.log")
    git("add", str(RES)); git("commit", "-m", msg or f"ct-s2a-cal2-3060: {name}")
    for _ in range(3):
        git("pull", "--rebase")
        r = git("push")
        if r.returncode == 0:
            log(f"pushed {name}"); return
    log(f"PUSH FAILED {name}: {r.stderr.strip()[:300]}")


def output_check(eval_path):
    """-> (ok, {set: empty share}); a set with more than EMPTY_MAX empty generations fails the check"""
    r = json.loads(Path(eval_path).read_text(encoding="utf-8"))
    share = {k: round(sum(1 for it in v["items"] if not (it.get("gen") or "").strip()) / max(1, len(v["items"])), 4)
             for k, v in r["sets"].items()}
    return all(s <= EMPTY_MAX for s in share.values()), share


def counts(eval_path):
    r = json.loads(Path(eval_path).read_text(encoding="utf-8"))
    return {k: {"n": v["n"], "solved": v["solved"], "budget_hits": v["budget_hits"]} for k, v in r["sets"].items()}


def wilson(k, n, z=1.959964):
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round((c - h) / d, 4), round((c + h) / d, 4)]


def job(steps, out, eval_args, logfile):
    t0 = dt.datetime.now(dt.timezone.utc)
    rc = run(["s2a_cal2_train.py", "--data", "data", "--arm", ARM, "--seed", str(SEED), "--steps", str(steps), "--out", out,
              "--device", DEVICE], logfile)
    t1 = dt.datetime.now(dt.timezone.utc)
    if rc:
        return rc
    rc = run(["s2a_eval.py", "--data", "data", "--model", f"{out}/{ARM}_s{SEED}.final.pt", "--arm", ARM,
              "--out", f"{out}/{ARM}_s{SEED}.eval.json", "--device", DEVICE, *eval_args], logfile)
    log(f"timing {ARM} s{SEED} {steps} steps: train {(t1 - t0).total_seconds():.0f} s, eval "
        f"{(dt.datetime.now(dt.timezone.utc) - t1).total_seconds():.0f} s")
    return rc


def spill_stop(name, logfile):
    (HERE / "SPILL.md").write_text(f"SPILL in {name} at {now()} UTC: see the job log. Check the driver setting "
                                   "'CUDA - Sysmem Fallback Policy' before any restart; the runner does not retry.\n", encoding="utf-8")
    log(f"SPILL {name}: job ended by the spill guard; stopping without retry")
    push(f"{name}-spill", [(logfile, "job.log"), (HERE / "SPILL.md", "SPILL.md")], f"ct-s2a-cal2-3060: {name} SPILL")


def main():
    os.chdir(HERE)
    log(f"start; python {sys.version.split()[0]}")
    if STEPS != 20000 or DEVICE != "cuda":
        log(f"TEST MODE: CT_TEST_STEPS={STEPS} CT_TEST_DEVICE={DEVICE} — not a gate run")
    if (HERE / "SPILL.md").exists():
        log("SPILL.md present from an earlier run: check the driver setting, then delete SPILL.md to restart"); return
    bad = check(HERE / "code.sha256", HERE)
    if bad:
        log(f"HASH-MISMATCH code {bad}"); return
    try:
        import clingo, torch  # noqa: E401
        gpu = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "none"
        log(f"torch {torch.__version__} cuda {torch.version.cuda} gpu {gpu} clingo {clingo.__version__}")
        if clingo.__version__ != CLINGO or (DEVICE == "cuda" and not torch.cuda.is_available()):
            log(f"ENV ERROR clingo {clingo.__version__} (need {CLINGO}) cuda {torch.cuda.is_available()}"); return
    except Exception as e:  # noqa: BLE001
        log(f"ENV ERROR {e!r}"); return
    data = HERE / "data"
    for g in sorted(data.glob("*.jsonl.gz")):
        target = data / g.name[:-3]
        if not target.exists():
            with gzip.open(g, "rb") as fi, open(target, "wb") as fo:
                shutil.copyfileobj(fi, fo)
    bad = check(data / "DATA_S2ACAL2.sha256", data)
    if bad:
        log(f"HASH-MISMATCH data {bad}"); return
    log("data OK (DATA_S2ACAL2.sha256)")
    if not (RES / "smoke" / "SHA256SUMS").exists():
        out = "runs_smoke"
        logfile = HERE / "smoke.out"
        t0 = dt.datetime.now(dt.timezone.utc)
        rc = job(200, out, ["--sets", "calI", "--max-items", "20"], logfile)
        sec = (dt.datetime.now(dt.timezone.utc) - t0).total_seconds()
        log(f"SMOKE D s90 200 steps + 20 calI items: exit {rc}, {sec:.0f} s")
        if rc == spill_guard.SPILL_RC:
            spill_stop("smoke", logfile); return
        if rc:
            log("SMOKE FAILED (exit code) — stopping before the gate job"); push("smoke", [(logfile, "smoke.out")]); return
        ok, share = output_check(HERE / out / f"{ARM}_s{SEED}.eval.json")
        log(f"SMOKE eval counts {counts(HERE / out / f'{ARM}_s{SEED}.eval.json')}; empty-gen share {share}")
        push("smoke", [(HERE / out / f"{ARM}_s{SEED}.train.json", f"{ARM}_s{SEED}.train.json"),
                       (HERE / out / f"{ARM}_s{SEED}.eval.json", f"{ARM}_s{SEED}.eval.json.gz"), (logfile, "smoke.out")])
        if not ok:
            log(f"SMOKE FAILED (OUTPUT CHECK: empty generations {share} > {EMPTY_MAX}) — stopping before the gate job"); return
    git("pull", "--rebase")
    if (HERE.parent / "STOP-CT-S2A-CAL2.md").exists():
        log("STOP file found"); return
    if (RES / NAME / "SHA256SUMS").exists():
        log(f"{NAME} already in results; nothing to do"); return
    out = f"runs/{NAME}"
    base = f"{ARM}_s{SEED}"
    for attempt in (1, 2):
        log(f"start {NAME} try {attempt}")
        logfile = HERE / out / "job.log"
        (HERE / out).mkdir(parents=True, exist_ok=True)
        rc = job(STEPS, out, [], logfile)
        log(f"end {NAME} try {attempt} exit {rc}")
        if rc == spill_guard.SPILL_RC:
            spill_stop(NAME, logfile); return
        if rc == 0:
            break
        shutil.rmtree(HERE / out, ignore_errors=True)  # retry from scratch
    else:
        log(f"FAILED twice {NAME}"); return
    ev = HERE / out / f"{base}.eval.json"
    c = counts(ev)
    ok, share = output_check(ev)
    log(f"eval counts {NAME} {c}; empty-gen share {share}")
    rc = run(["s2a_diag_3060.py", "--kit", ".", "--data-sha", "DATA_S2ACAL2.sha256", "--train100", "data/train100.jsonl",
              "--own-sha", "data/DATA_S2ACAL2.sha256", "--models", NAME, "--res", str(HERE / out / "diag"), "--no-push",
              "--device", DEVICE],
             HERE / out / "diag.out")
    diag_rc = rc
    log(f"diag exit {diag_rc}" + ("" if diag_rc == 0 else " — DIAG FAILED (see diag.out); the gate counts below come from s2a_eval"))
    vi, vt = c["calI"]["solved"]["valid"], c["calT7"]["solved"]["valid"]
    gate = {"rule": "B2 only if D trace-valid on calI >= 150/300 AND calT7 valid >= 1/300 (PREREG_CT_S2_A2CAL2.md)",
            "output_check_ok": ok, "empty_gen_share": share, "diag_exit": diag_rc,
            "calI": {"valid": vi, "n": c["calI"]["n"], "wilson95": wilson(vi, c["calI"]["n"])},
            "calT7": {"valid": vt, "n": c["calT7"]["n"], "wilson95": wilson(vt, c["calT7"]["n"])},
            "computed_here": ("NO DECISION: output check failed" if not ok else
                              ("B2" if vi >= 150 and vt >= 1 else "B1")) + " (the coordinator recounts)"}
    (HERE / out / "gate.json").write_text(json.dumps(gate, indent=1), encoding="utf-8")
    log(f"GATE {json.dumps(gate)}")
    if not ok:
        log(f"FAILED: OUTPUT CHECK, empty generations {share} > {EMPTY_MAX} in a set; no gate decision")
    files = [(HERE / out / f"{base}.train.json", f"{NAME}.train.json"), (ev, f"{NAME}.eval.json.gz"), (logfile, "job.log"),
             (HERE / out / "gate.json", "gate.json"), (HERE / out / "diag.out", "diag.out")]
    if (HERE / out / "diag").exists():
        files.append((HERE / out / "diag", "diag"))
    push(NAME, files, f"ct-s2a-cal2-3060: {NAME} done ({'output check FAILED' if not ok else 'gate computed'})")
    log("ALL DONE")


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001  — never end silently: the traceback goes to a file and into the log
        tb = traceback.format_exc()
        (HERE / "runner_traceback.txt").write_text(tb, encoding="utf-8")
        log("RUNNER CRASH: " + tb.strip().splitlines()[-1] + " (full traceback in runner_traceback.txt)")
        raise
