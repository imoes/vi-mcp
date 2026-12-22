"""PREREG_CT_EI_DRAFT pre-checks P7 (stage A) and P3 (stage A) for the RTX 3060 (Windows, venv23: torch 2.7.1+cu128, clingo
5.8.3). Pre-checks only: nothing is trained. Released by the user on 2026-12-09 ("2 ja", relayed by the coordinator).
Runs from the kit dir ct-ei-p3a/ next to the existing ct-s1a/ (its code, data and runs/ are used read-only):
1. checks the kit's code.sha256, clingo 5.8.3 and CUDA;
2. P7: for N = 0..9 checks the sha256 of ct-s1a/runs/G_sN/G_sN.final.pt against the pins listed by the peer (09.12.2026), then
   re-runs the scored evaluation exactly as run_ct_s1a_3060.py did (s1a_eval.py --arm G, default sets testI/testD5/testD7,
   3 rounds) into out/p7/G_sN.eval.json and compares it with the published results/ct-s1a-3060/G_sN/G_sN.eval.json.gz
   (ei_p7_check.py: equal counts, >= 99 % equal first-try programs);
3. P3: on the first passing seed of (1, 9, 0) and of (4, 2, 8): per question of p3a_questions.jsonl one greedy program and
   K = 8 samples at T = 1.0 (ei_sample.py), written to out/p3a_sN.jsonl (no scoring here; the CPU host scores);
4. copies everything to results/ct-ei-p3a-3060/ with SHA256SUMS. Pushing is the peer's step (TASK file).
Log: out/run_ei_p3a.log (UTC). A file STOP-EI-P3A.md in the repo root ends the runner between steps."""
import argparse
import datetime as dt
import gzip
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
S1A = ROOT / "ct-s1a"
PUB = ROOT / "results" / "ct-s1a-3060"
RES = ROOT / "results" / "ct-ei-p3a-3060"
OUT = HERE / "out"
PY = sys.executable
CLINGO = "5.8.3"
K, TEMP = 8, 1.0
PINS = {  # sha256 of ct-s1a/runs/G_sN/G_sN.final.pt as listed read-only by the 3060 peer, 2026-12-09
    0: "61562163db840693311c7f65de204c22c6dc1d44255dde4d35902f146b29f69f",
    1: "58af9662e67b7badeb3f4ee66bf1066ec32d7b5ef8d0a49206f6f302fe3a3c5d",
    2: "3517ece602516c9655a7930c219268cf444d2db397c1a3638561f6dce0db2896",
    3: "90bff114043d30e0f6fbae2fc9794862463b86bee96c416700d9a97f68e9775d",
    4: "928896b3891cf35fd04839cba300c3932408426f981f57a9211f5201a4f5627b",
    5: "0ad60c33efd568950a77fd79c48b81d9645aa1623697fcb09413248da13ceac1",
    6: "5c5532b2935df7977e1feaf161cfb37bb4baeb558589d5d4ec17262a4ffb5748",
    7: "13bcf0f059b75ee4701e3fbe09c44c845ea385a54c5b697e4b4986e6f805d248",
    8: "ed1d655437c9e1d7220d8472f0c5f68d59ebd197ee8bcbd121a7b4355226c226",
    9: "41b9c2c262c508ff2f212b83bc72589f9a4dec0516277ee534302e825738cf77",
}
P3_SEEDS = ((1, 9, 0), (4, 2, 8))  # a weak and a strong seed (testI 53 / 285 of 300); fallbacks in order


def log(msg):
    OUT.mkdir(parents=True, exist_ok=True)
    line = f"{dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')} {msg}"
    print(line, flush=True)
    with open(OUT / "run_ei_p3a.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def stop():
    if (ROOT / "STOP-EI-P3A.md").exists():
        log("STOP file found, ending")
        return True
    return False


def check_code():
    bad = []
    for line in (HERE / "code.sha256").read_text().splitlines():
        h, name = line.split()
        if sha(HERE / name) != h:
            bad.append(name)
    return bad


def p7(seed):
    ck = S1A / "runs" / f"G_s{seed}" / f"G_s{seed}.final.pt"
    if not ck.exists():
        log(f"P7 s{seed}: checkpoint missing"); return False
    got = sha(ck)
    if got != PINS[seed]:
        log(f"P7 s{seed}: SHA-MISMATCH {got}"); return False
    out = OUT / "p7" / f"G_s{seed}.eval.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT / "p7" / f"G_s{seed}.eval.log", "w", encoding="utf-8") as lf:
        rc = subprocess.run([PY, "s1a_eval.py", "--data", "data", "--model", str(ck), "--arm", "G", "--out", str(out),
                             "--device", "cuda"], cwd=S1A, stdout=lf, stderr=subprocess.STDOUT).returncode
    if rc:
        log(f"P7 s{seed}: eval exit {rc}"); return False
    pub = PUB / f"G_s{seed}" / f"G_s{seed}.eval.json.gz"
    r = subprocess.run([PY, str(HERE / "ei_p7_check.py"), str(out), str(pub)], capture_output=True, text=True)
    (OUT / "p7" / f"G_s{seed}.check.json").write_text(r.stdout, encoding="utf-8")
    log(f"P7 s{seed}: {'PASS' if r.returncode == 0 else 'FAIL'}")
    return r.returncode == 0


def p3(seed, device="cuda", limit=0, ck_path=None):
    sys.path.insert(0, str(S1A))
    sys.path.insert(0, str(HERE))
    import torch  # noqa: PLC0415

    import ei_sample  # noqa: PLC0415
    import gpt  # noqa: PLC0415
    from s1a_common import detok  # noqa: PLC0415
    from s1a_train import load, tokens  # noqa: PLC0415
    ck = torch.load(ck_path or S1A / "runs" / f"G_s{seed}" / f"G_s{seed}.final.pt", map_location="cpu", weights_only=False)
    vocab, cfg = ck["vocab"], ck["cfg"]
    ix = {t: i for i, t in enumerate(vocab)}
    BOS, EOS, SEP = 1, 2, 4
    dev = torch.device(device)
    model = gpt.GPT(len(vocab), cfg["d"], cfg["layers"], cfg["heads"], cfg["maxlen"], "rope", 0).to(dev)
    model.load_state_dict(ck["model"])
    model.eval()
    # the scored evaluation's budget for arm G (s1a_eval.py): 2 x max(longest training target, longest gold G over dev and tests)
    gold_max = max(len(tokens(it["G"])) + 1 for sp in ("dev", "testI", "testD5", "testD7") for it in load(S1A / "data" / f"{sp}.jsonl"))
    max_new = 2 * max(ck["max_target"], gold_max)
    items = [json.loads(x) for x in open(HERE / "p3a_questions.jsonl", encoding="utf-8")]
    if limit:
        items = items[:limit]
    gold_p3 = max(len(tokens(it["G"])) + 1 for it in items)

    def enc(s):
        return [BOS] + [ix.get(t, 3) for t in tokens(s)] + [SEP]

    def text(ids):
        return detok([vocab[t] for t in ids if t != EOS])

    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"p3a_s{seed}.jsonl"
    with open(out, "w", encoding="utf-8") as fo:
        for b in range(0, len(items), 32):
            chunk = items[b:b + 32]
            prompts = [enc(it["problem"]) for it in chunk]
            g_ids, g_hit, g_ent = ei_sample.sample(model, prompts, EOS, max_new, temperature=0)
            ks = ei_sample.sample_k(model, prompts, EOS, max_new, k=K, temperature=TEMP, seed=seed * 1000 + b, batch=32)
            for it, gi, gh, ge, kk in zip(chunk, g_ids, g_hit, g_ent, ks):
                fo.write(json.dumps({"id": it["id"], "band": it["band"], "depth": it["depth"], "seed": seed,
                                     "greedy": {"text": text(gi), "budget_hit": gh, "entropy": round(ge, 6)},
                                     "samples": [{"text": text(si), "budget_hit": sh, "entropy": round(se, 6)} for si, sh, se in kk]})
                         + "\n")
            fo.flush()
    (OUT / f"p3a_s{seed}.meta.json").write_text(json.dumps({"seed": seed, "k": K, "temperature": TEMP, "max_new": max_new,
                                                            "longest_p3_gold_tokens": gold_p3, "items": len(items),
                                                            "checkpoint_sha256": sha(ck_path) if ck_path else PINS[seed]},
                                                           indent=1), encoding="utf-8")
    log(f"P3 s{seed}: wrote {out.name} ({len(items)} questions, max_new {max_new}, longest P3 gold {gold_p3})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-p3", type=int, default=None, help="test only: P3 sampling for one seed, no P7, no pins, no copy")
    ap.add_argument("--checkpoint", default=None); ap.add_argument("--device", default="cuda"); ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    if a.dry_p3 is not None:
        p3(a.dry_p3, a.device, a.limit, Path(a.checkpoint) if a.checkpoint else None)
        return
    log(f"start; python {sys.version.split()[0]}")
    bad = check_code()
    if bad:
        log(f"HASH-MISMATCH code {bad}"); return
    try:
        import clingo  # noqa: PLC0415
        import torch  # noqa: PLC0415
        log(f"torch {torch.__version__} cuda {torch.version.cuda} gpu {torch.cuda.get_device_name(0)} clingo {clingo.__version__}")
        if clingo.__version__ != CLINGO or not torch.cuda.is_available():
            log("ENV ERROR"); return
    except Exception as e:  # noqa: BLE001
        log(f"ENV ERROR {e!r}"); return
    for g in sorted((S1A / "data").glob("*.jsonl.gz")):  # as run_ct_s1a_3060.py: the evaluation reads unpacked files
        target = g.with_suffix("")
        if not target.exists():
            with gzip.open(g, "rb") as fi, open(target, "wb") as fo:
                shutil.copyfileobj(fi, fo)
    passed = []
    for s in range(10):
        if stop():
            return
        log(f"P7 s{s} start")
        if p7(s):
            passed.append(s)
    log(f"P7 passed seeds: {passed}")
    for group in P3_SEEDS:
        if stop():
            return
        seed = next((s for s in group if s in passed), None)
        if seed is None:
            log(f"P3: no seed of {group} passed P7; skipped"); continue
        p3(seed)
    RES.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in OUT.rglob("*") if p.is_file())
    for p in files:
        dst = RES / p.relative_to(OUT)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, dst)
    (RES / "SHA256SUMS").write_text("".join(f"{sha(RES / p.relative_to(OUT))}  {p.relative_to(OUT).as_posix()}\n" for p in files),
                                    encoding="utf-8")
    log("done; results copied with SHA256SUMS")


if __name__ == "__main__":
    main()
