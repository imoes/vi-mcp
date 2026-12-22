"""A2-cal2 data (PREREG_CT_S2_A2CAL2.md, gate run, UNSCORED): s2.gen_items (unchanged) with the gate's own seeds, setting c2.
Writes OUT/train_D.jsonl (prompt = problem, target = gold derivation, as s2.cmd_data writes arm D), OUT/train100.jsonl (the
first 100 training items, the in-sample set of the diagnostic), OUT/calI.jsonl (300, depths 1-3), OUT/calT7.jsonl (300,
depth 7, templates "train"), OUT/manifest.json and OUT/DATA_S2ACAL2.sha256. s2.py and s2_data.py are not changed.
Seeds: random.Random("ct-s2:s2-a2cal2:train"), "ct-s2:s2-a2cal2:calI", "ct-s2:s2-a2cal2:calT7" (s2.gen_items prefixes "ct-s2:").

usage: s2a_cal2_data.py OUT [--n-train 100000] [--overlap DIR ...]   (--overlap: data dirs whose problems must not recur)"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "symbolic_regression" / "z3"))
sys.path.insert(0, str(HERE))
import s2  # noqa: E402

TESTS = {"calI": ("1,2,3", "train", "main"), "calT7": ("7", "train", "main")}  # as s2.A2CAL_TESTS


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--n-train", type=int, default=100000); ap.add_argument("--n-test", type=int, default=300)
    ap.add_argument("--overlap", nargs="*", default=[])
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    train = s2.gen_items("s2-a2cal2:train", a.n_train, "1,2,3", "train", "c2", "main", "train")
    t_train = time.time() - t0
    s2.write(out / "train_D.jsonl", [{"id": it["id"], "prompt": it["problem"], "target": it["D"]} for it in train])
    s2.write(out / "train100.jsonl", train[:100])
    tests = {}
    for t, (ds, tp, dist) in TESTS.items():
        tests[t] = s2.gen_items(f"s2-a2cal2:{t}", a.n_test, ds, tp, "c2", dist, t)
        s2.write(out / f"{t}.jsonl", tests[t])
    probs = {}
    for name, its in [("train", train)] + list(tests.items()):
        for it in its:
            probs.setdefault(it["problem"], []).append(name)
    inside = sum(1 for v in probs.values() if len(v) > 1)
    other = {}
    for d in a.overlap:
        seen = set()
        for f in sorted(Path(d).glob("*.jsonl")):
            for line in open(f, encoding="utf-8"):
                r = json.loads(line)
                p = r.get("problem")
                if p is None and f.name.startswith("train_") and "-rej" not in r.get("id", "") and "-rep" not in r.get("id", ""):
                    p = r.get("prompt", "").split("\nSteps:\n")[0]
                if p:
                    seen.add(p)
        other[d] = sum(1 for p in probs if p in seen)
    man = {"setting": "c2", "a2cal2": True, "train": len(train), "rows_D": len(train), "tests": {t: len(v) for t, v in tests.items()},
           "overlap_within": inside, "overlap_with": {"/".join(Path(d).parts[-2:]): n for d, n in other.items()}}
    (out / "manifest.json").write_text(json.dumps(man, indent=1))
    (out / "gen_time.json").write_text(json.dumps({"seconds_train_items": round(t_train, 1),  # not hashed: varies per run
                                                   "seconds_total": round(time.time() - t0, 1)}))
    names = ["train_D.jsonl", "train100.jsonl", "calI.jsonl", "calT7.jsonl", "manifest.json"]
    (out / "DATA_S2ACAL2.sha256").write_text(
        "".join(f"{hashlib.sha256((out / n).read_bytes()).hexdigest()}  {n}\n" for n in names), newline="\n")
    print(json.dumps(man))


if __name__ == "__main__":
    main()
