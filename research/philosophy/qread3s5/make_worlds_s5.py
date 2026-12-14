"""qread3 stage 5 (PREREG_qread3_stage5): draws the worlds and writes the writer prompts. Calls no model.

usage:
  make_worlds_s5.py train PKG_1_2_0.py EVAL_V EVAL_T EVAL_M EVAL_N I5_P S2_WORLDS S3_WORLDS S4_WORLDS OUT_DIR
  make_worlds_s5.py test  PKG_1_2_0.py EVAL_V EVAL_T EVAL_M EVAL_N I5_P S2_WORLDS S3_WORLDS S4_WORLDS TRAIN_DIR TRAIN_SHA256 OUT_DIR

train: the training draw (seed TRAIN_SEED, TRAIN_PER_RUNG per rung) and the dev draw (DEV_SEED, DEV_PER_RUNG; it excludes the training
  worlds as well). OUT_DIR/worlds_train.jsonl, worlds_dev.jsonl, prompts_Q.jsonl (training worlds, stage 2's writer prompt unchanged),
  prompts_Q3.jsonl (training worlds, the prompt with Q3_LINE, in a seeded order: Q3 is written from the top until the shares hold),
  prompts_D.jsonl (dev worlds, stage 2's prompt).
test: the test draw (TEST_SEED, TEST_PER_RUNG; it excludes the training and dev worlds). TRAIN_DIR is the train step's output; its
  SHA256SUMS line of worlds_train.jsonl and worlds_dev.jsonl must hash to TRAIN_SHA256 (the frozen training data's record), so the test is
  drawn only after them. OUT_DIR/worlds.jsonl and prompts.jsonl (stage 2's prompt for the W5 writer).
Every prompt passes the name scan. EVAL_N is read only to exclude its worlds.
Refused: exit 2 clingo missing or usage; exit 3 an input not its pin, a prompt hitting the name scan, or
s3_common.FAILED_CAP verdicts failing in a draw. Run with python3.12 and the vi-mcp venv's site-packages on PYTHONPATH, never with -I."""
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

try:
    import clingo  # noqa: F401
except ImportError:
    sys.stderr.write("refused: clingo cannot be imported\n")
    sys.exit(2)

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import s5_common as S5  # noqa: E402
import make_worlds_s2 as MW  # noqa: E402

C, S3, S4 = S5.C, S5.S3, S5.S4


def refuse(why):
    print(f"refused: {why}", file=sys.stderr)
    sys.exit(3)


def old_exclusions(argv):
    """(pkg, keys of V T M N P and stages 2-4) after the pin checks; argv = PKG V T M N P S2 S3 S4"""
    pkg = C.load_pkg(argv[0])
    exclude = set()
    for name, path in zip(MW.PINS, argv[1:6]):
        if C.sha256(path) != MW.PINS[name]:
            refuse(f"{name} is not the pinned file")
        exclude |= {C.facts_key(x["meta"]["facts"].splitlines()) for x in MW.load(path)}
    for name, path in zip(("s2_worlds", "s3_worlds", "s4_worlds"), argv[6:9]):
        if C.sha256(path) != S5.SPENT_PINS[name]:
            refuse(f"{name} is not the pinned file")
        exclude |= {C.facts_key(w["facts"]) for w in MW.load(path)}
    return pkg, exclude


def prompts(ws, make):
    out = []
    for w in ws:
        p = make(w)
        if C.name_scan(p):
            refuse(f"the prompt of {w['id']} hits the name scan: {C.name_scan(p)}")
        out.append({"id": w["id"], "rung": w["rung"], "prompt": p})
    return out


def summary(ws):
    return {"worlds": dict(Counter(w["rung"] for w in ws)),
            "facts_per_world": {r: [min(len(w["facts"]) for w in ws if w["rung"] == r), max(len(w["facts"]) for w in ws if w["rung"] == r)]
                                for r in C.RUNGS if any(w["rung"] == r for w in ws)},
            "states": dict(sorted(Counter(w["gold"]["state"] for w in ws).items())),
            "fact_kinds": dict(sorted(Counter(re.match(r"\w+", f).group(0) for w in ws for f in w["facts"]).items()))}


def write(out, files):
    out.mkdir(parents=True, exist_ok=True)
    shas = {}
    for name, rs in files.items():
        (out / name).write_bytes(S5.dump(rs))
        shas[name] = C.sha256(out / name)
    (out / "SHA256SUMS").write_text("".join(f"{v}  {k}\n" for k, v in sorted(shas.items())))
    return shas


def train_shas_digest(train_dir):
    """sha256 over the SHA256SUMS lines of worlds_train.jsonl and worlds_dev.jsonl (each line re-checked against its file)"""
    lines = []
    for name in ("worlds_dev.jsonl", "worlds_train.jsonl"):
        got = C.sha256(train_dir / name)
        lines.append(f"{got}  {name}\n")
    sums = (train_dir / "SHA256SUMS").read_text()
    if any(x not in sums for x in lines):
        refuse("the training draw's SHA256SUMS does not match its files")
    return S5.sha256_bytes("".join(lines).encode())


def train(argv, per_rung=S5.TRAIN_PER_RUNG, dev_per_rung=S5.DEV_PER_RUNG):
    pkg, exclude = old_exclusions(argv[:9])
    out = Path(argv[9])
    tr, sk_tr = S5.worlds(pkg, exclude, S5.TRAIN_SEED, per_rung)
    ex_dev = exclude | {C.facts_key(w["facts"]) for w in tr}
    dev, sk_dev = S5.worlds(pkg, ex_dev, S5.DEV_SEED, dev_per_rung)
    q3 = prompts(tr, S5.q3_prompt)
    random.Random(f"{S5.TRAIN_SEED}:q3order").shuffle(q3)
    files = {"worlds_train.jsonl": tr, "worlds_dev.jsonl": dev, "prompts_Q.jsonl": prompts(tr, C.writer_prompt), "prompts_Q3.jsonl": q3,
             "prompts_D.jsonl": prompts(dev, C.writer_prompt)}
    shas = write(out, files)
    return {"train": summary(tr) | {"skipped": sk_tr}, "dev": summary(dev) | {"skipped": sk_dev}, "excluded_keys_old": len(exclude),
            "training_digest": train_shas_digest(out), "sha256": shas}


def test(argv, per_rung=S5.TEST_PER_RUNG):
    pkg, exclude = old_exclusions(argv[:9])
    train_dir, want, out = Path(argv[9]), argv[10], Path(argv[11])
    if train_shas_digest(train_dir) != want:
        refuse("the training draw is not the frozen one (TRAIN_SHA256)")
    tr, dev = MW.load(train_dir / "worlds_train.jsonl"), MW.load(train_dir / "worlds_dev.jsonl")
    new = {C.facts_key(w["facts"]) for w in tr + dev}
    ws, sk = S5.worlds(pkg, exclude | new, S5.TEST_SEED, per_rung)
    shas = write(out, {"worlds.jsonl": ws, "prompts.jsonl": prompts(ws, C.writer_prompt)})
    return {"test": summary(ws) | {"skipped": sk}, "excluded_keys": len(exclude | new), "sha256": shas,
            "statements_per_world": {r: dict(sorted(Counter(len(w["gold"]["subjects"]) for w in ws if w["rung"] == r).items()))
                                     for r in C.RUNGS}}


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "train" and len(sys.argv) == 12:
        res = train(sys.argv[2:])
    elif cmd == "test" and len(sys.argv) == 14:
        res = test(sys.argv[2:])
    else:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    print(json.dumps(res, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
