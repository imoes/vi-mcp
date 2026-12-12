"""Z1 distractor training (DRAFT_PREREG_Z1_distract.md): the GPU kit for arm A1 and the reads of both arms. CPU, no model.
KIT/split/train.jsonl          A1's rows (qread_distract.py)
KIT/smoke/split/train.jsonl    300 of them: the 40 longest plus 260 seeded, as the A0 smoke run (seed z1-distract-smoke)
KIT/{qread_train,training_runtime,qread_read,qread_rows}.py   copies, byte-equal to A0's kit (checked here)
KIT/items_gate.json, KIT/controls/{a,c,d,e}.json               the test items
KIT/expected_distract.sha256   pins of everything above (checked by z1_slot_distract.sh before any step)
usage: distract_kit.py KIT_DIR A0_KIT_DIR A1_TRAIN.jsonl ITEMS_GATE.json CONTROLS_DIR"""
import hashlib
import json
import random
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODE = ("qread_train.py", "training_runtime.py", "qread_read.py", "qread_rows.py")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(kit, a0_kit, a1_rows, items, ctl):
    k, a0 = Path(kit), Path(a0_kit)
    (k / "split").mkdir(parents=True, exist_ok=True); (k / "smoke/split").mkdir(parents=True, exist_ok=True); (k / "controls").mkdir(exist_ok=True)
    for f in CODE:
        src = HERE / f if (HERE / f).exists() else a0 / f
        assert sha(src) == sha(a0 / f), f"{f} differs from A0's kit"
        shutil.copy(src, k / f)
    for f in ("qread_train.py", "training_runtime.py"):
        shutil.copy(k / f, k / "smoke" / f)
    shutil.copy(a1_rows, k / "split/train.jsonl")
    r = open(k / "split/train.jsonl", encoding="utf-8").readlines()
    longest = sorted(r, key=lambda line: -sum(len(m["content"]) for m in json.loads(line)["messages"]))[:40]
    (k / "smoke/split/train.jsonl").write_text("".join(longest + random.Random("z1-distract-smoke").sample(r, 260)), encoding="utf-8")
    run = json.load(open(a0 / "run.json")) | {"kit": "Z1 distractor training, arm A1", "rows": len(r)}
    for p in (k / "run.json", k / "smoke/run.json"):
        p.write_text(json.dumps(run))
    shutil.copy(items, k / "items_gate.json")
    for c in "acde":
        shutil.copy(Path(ctl) / f"{c}.json", k / "controls" / f"{c}.json")
    pins = [*CODE, "split/train.jsonl", "smoke/split/train.jsonl", "smoke/qread_train.py", "smoke/training_runtime.py", "run.json", "smoke/run.json",
            "items_gate.json", *(f"controls/{c}.json" for c in "acde")]
    (k / "expected_distract.sha256").write_text("".join(f"{sha(k / p)}  {p}\n" for p in pins))
    print(json.dumps({"rows": len(r), "smoke_rows": 300, "pins": len(pins), "expected_sha256": sha(k / "expected_distract.sha256")}))


if __name__ == "__main__":
    main(*sys.argv[1:6])
