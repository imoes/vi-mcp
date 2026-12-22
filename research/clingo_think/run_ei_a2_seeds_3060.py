"""PREREG_CT_EI_A Amendment 2 (FROZEN only with PREREG_CT_EI_A_AMEND2.md; RTX 3060, Windows, venv23): ten more start checkpoints
G_s10 ... G_s19 for the stage-A rerun, trained exactly like G_s0 ... G_s9 (PREREG_CT_S1 + Amendment 2: arm G, s1a_train.py, 5,000
steps, batch 32, lr 1e-3, AdamW wd 0.01, 5 % warm-up then cosine, clip 1.0, fp32, the same S1A data; only --seed differs).

Order:
(1) stack check: G_s0 is retrained from scratch to step 201 in a scratch directory (never runs/G_s0) and its logged losses at
    steps 0, 100 and 200 are compared with the stored S1A record of G_s0; any |difference| > STACK_TOL ends the run (no seed is
    trained on a stack that does not reproduce the recipe);
(2) G_s10 ... G_s19, one at a time, into ct-s1a/runs/G_sN/ (the path run_ei_a1_3060.py reads);
(3) out/seeds_a2.json: per seed the sha256 of G_sN.final.pt, steps, seconds; its own sha256 goes into the log. These hashes are
    the pins of seeds 10-19 for run_ei_a1_3060.py (pre-check E logs the same file hash again).
No evaluation of the new seeds here: pre-check E of run_ei_a1_3060.py is the first and only look at them.
STOP-EI-A2S.md (next to the kit directory) ends the run between seeds; a rerun resumes (s1a_train.py resumes from its ckpt).
usage: run_ei_a2_seeds_3060.py [--seeds 10,...,19] [--steps 5000] [--device cuda]"""
import argparse
import datetime as dt
import gzip
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
S1A = ROOT / "ct-s1a"
OUT = HERE / "out"
STEPS, NEW_SEEDS = 5000, tuple(range(10, 20))
STACK_SEED, STACK_STOP, STACK_TOL = 0, 201, 0.05
G_S0_LOSSES = {0: 5.18505, 100: 0.73937, 200: 0.4265}  # G_s0.train.json of the published S1A run (RTX 3060, 25.11.2026)
S1A_CODE = {  # the trainer and its model, as in the published S1A run
    "s1a_train.py": "56ad2647f57fa836a69ae1df4673e02f369665e65054e4a33b1750a685ac65fb",
    "gpt.py": "76e53aaaf238bed0a1aa8e409e6b29a53e08d80d4b807221f1e0d5fa2139615a",
}
S1A_DATA = {  # DATA_S1A.sha256 (uncompressed); all eight files enter the closed vocabulary of s1a_train.build_vocab
    "dev.jsonl": "1e886f7dd37971e35521c0215b4c7d5c45d9c156acb8c3ddac39ed25149a0c75",
    "testD5.jsonl": "83bd81590a593cc40826ec272dd8eef1667eb24c5847e27b4060bea7d12c9aad",
    "testD7.jsonl": "8687ae17555342276d8b190630284c4ab015d448ccd9ee6338e6fb2164724570",
    "testI.jsonl": "69f624571826f0fefda44fd5139c90edc53cb8fcb3535a7f7da5c325e294d6d2",
    "train_D.jsonl": "4b5d5f41a6a340b21edd554ded8ec265a8d291594ffe58bebe43322249a86978",
    "train_F.jsonl": "7111e5cd1fe2a6a22d249889ad8fd3595f3719cd696e2d89e6c420b4896a74ff",
    "train_G.jsonl": "b97e2eee7001e5962a37909ddfe215938cb9c0f84c951e11f4169f1c3599305c",
    "train_GR.jsonl": "67c72ab44d26e30926f256f55379b9e712811b8a868c5a2470a126640fa53881",
}


def log(msg):
    OUT.mkdir(parents=True, exist_ok=True)
    line = f"{dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')} {msg}"
    print(line, flush=True)
    with open(OUT / "run_ei_a2_seeds.log", "a", encoding="utf-8", newline="\n") as f:
        f.write(line + "\n")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def sha_data(p):
    """sha256 of the uncompressed content of p, or of p.gz if only that exists; None if neither exists"""
    if not p.exists() and Path(str(p) + ".gz").exists():
        with gzip.open(str(p) + ".gz", "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    return sha(p) if p.exists() else None


def s1a_mismatches():
    bad = [n for n, h in S1A_CODE.items() if not (S1A / n).exists() or sha(S1A / n) != h]
    return bad + [n for n, h in S1A_DATA.items() if sha_data(S1A / "data" / n) != h]


def stopped():
    if (ROOT / "STOP-EI-A2S.md").exists():
        log("STOP-EI-A2S.md found; stopping between seeds")
        return True
    return False


def train(seed, steps, out, device, stop_at=0):
    cmd = [sys.executable, "s1a_train.py", "--data", "data", "--arm", "G", "--seed", str(seed), "--steps", str(steps),
           "--out", out, "--device", device]
    if stop_at:
        cmd += ["--stop-at", str(stop_at)]
    env = dict(os.environ, PYTHONUTF8="1", PYTHONUNBUFFERED="1", PYTORCH_CUDA_ALLOC_CONF="expandable_segments:True")
    with open(OUT / "s1a_train.log", "a", encoding="utf-8") as f:
        return subprocess.run(cmd, cwd=S1A, stdout=f, stderr=subprocess.STDOUT, env=env).returncode


def stack_diffs(losses, ref=G_S0_LOSSES):
    """per reference step the |difference| of the logged loss; a missing step counts as infinite"""
    got = {int(s): float(v) for s, v in losses}
    return {s: (abs(got[s] - v) if s in got else float("inf")) for s, v in ref.items()}


def stack_check(device):
    scratch = OUT / "stack_check"
    tj = scratch / f"G_s{STACK_SEED}.train.json"
    if not tj.exists():
        rc = train(STACK_SEED, STEPS, str(scratch), device, STACK_STOP)
        if rc:
            log(f"stack check: s1a_train.py exit {rc}"); return None
    rec = json.loads(tj.read_text())
    diffs = stack_diffs(rec["losses"])
    ok = all(d <= STACK_TOL for d in diffs.values())
    log(f"stack check G_s{STACK_SEED} to step {STACK_STOP}: |loss difference| at steps {diffs} (tolerance {STACK_TOL}): "
        f"{'PASS' if ok else 'FAIL'}")
    return {"seed": STACK_SEED, "stop_at": STACK_STOP, "reference": G_S0_LOSSES,
            "got": {int(s): v for s, v in rec["losses"]}, "abs_diff": diffs, "tolerance": STACK_TOL, "pass": ok}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default=",".join(map(str, NEW_SEEDS)))
    ap.add_argument("--steps", type=int, default=STEPS, help="frozen: 5,000; smaller only for a dry run")
    ap.add_argument("--device", default="cuda")
    a = ap.parse_args()
    seeds = [int(x) for x in a.seeds.split(",")]
    dry = a.steps != STEPS or tuple(seeds) != NEW_SEEDS
    log(f"start{' (DRY RUN, not a result)' if dry else ''}; python {sys.version.split()[0]}")
    bad = [line.split()[1] for line in (HERE / "code.sha256").read_text().splitlines() if sha(HERE / line.split()[1]) != line.split()[0]]
    if bad:
        log(f"HASH-MISMATCH code {bad}"); return
    bad = s1a_mismatches()
    if bad:
        log(f"HASH-MISMATCH S1A code/data {bad}"); return
    import torch  # noqa: PLC0415
    log(f"torch {torch.__version__} cuda {torch.version.cuda} device {a.device}"
        f"{' gpu ' + torch.cuda.get_device_name(0) if a.device == 'cuda' else ''}")
    if a.device == "cuda" and not torch.cuda.is_available():
        log("ENV ERROR"); return
    p = OUT / "seeds_a2.json"
    res = json.loads(p.read_text()) if p.exists() else {"recipe": "arm G, s1a_train.py, as G_s0..G_s9 (PREREG_CT_S1 Amendment 2)",
                                                        "steps": a.steps, "seeds": {}}
    if "stack_check" not in res:
        sc = stack_check(a.device)
        if sc is None:
            return
        res["stack_check"] = sc
        p.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    if not res["stack_check"]["pass"]:
        log("stack check FAILED: no seed is trained (Amendment 2 §1); the coordinator decides"); return
    for s in seeds:
        if str(s) in res["seeds"]:
            continue
        if stopped():
            break
        d = S1A / "runs" / f"G_s{s}"
        final = d / f"G_s{s}.final.pt"
        rec = json.loads((d / f"G_s{s}.train.json").read_text()) if (d / f"G_s{s}.train.json").exists() else {}
        if final.exists() and rec.get("complete") and rec.get("step") == a.steps:
            rc = 0
            log(f"G_s{s}: complete training found (an earlier attempt of this run ended before recording it); recorded, not retrained")
        else:
            log(f"G_s{s} start")
            rc = train(s, a.steps, f"runs/G_s{s}", a.device)
        rec = json.loads((d / f"G_s{s}.train.json").read_text()) if (d / f"G_s{s}.train.json").exists() else {}
        if rc or not rec.get("complete") or rec.get("step") != a.steps:
            log(f"G_s{s}: training failed (exit {rc}, record {{complete: {rec.get('complete')}, step: {rec.get('step')}}}); run ends")
            return
        res["seeds"][str(s)] = {"sha256": sha(final), "step": rec["step"], "seconds_train": rec["seconds_train"],
                                "device_name": rec["device_name"]}
        p.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
        log(f"G_s{s} done: {rec['seconds_train']} s, sha256 {res['seeds'][str(s)]['sha256']}")
    done = all(str(s) in res["seeds"] for s in seeds)
    log(f"{'all seeds trained' if done else 'not all seeds trained'}; seeds_a2.json sha256 {sha(p)}")


if __name__ == "__main__":
    main()
