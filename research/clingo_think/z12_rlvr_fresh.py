"""PREREG_CT_Z12_RLVR (draft) §3, candidate (2), PREPARATION ONLY (coordinator 07.12.2026: generate and check, do not train on it):
fresh deeper TRAINING items (depths 4-5) made by code, worded from the Z12 L1 training pool, with an overlap check against every test
file and the existing training items. Nothing here uses a language model (project rule of 06.12.2026).

- Items: s2_data.make_item(rnd, depth, "c2", "main", "train", id) with rnd = random.Random("ct-z12-rlvr:fresh:items"), kept only when
  clingo gives exactly the gold answer (as s2_data.main does). Ids "rlvr-fresh-D<depth>-<n>".
- Wording: z12_l1_data.reword with the TRAINING pools (families 0-2 plus the kept pool sentences; never family 3 = held-out or family 4
  = testD*F4), seeded per item with random.Random("ct-z12-rlvr:fresh:wording:<id>").
- Overlap check (fail closed): an item is dropped, and counted with its reason, if its id, its problem text, its facts program or its
  (gold program, facts program) pair occurs in any test file (test*.jsonl) or in train_items.jsonl of the data directory.
usage: z12_rlvr_fresh.py --data Z12_L1_DATA_DIR --pool pool.json --out OUT_DIR [--per-depth 1000] [--depths 4,5]"""
import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import s2_data as SD  # noqa: E402
import z12_l1_data as L  # noqa: E402

ITEM_TAG, WORD_TAG = "ct-z12-rlvr:fresh:items", "ct-z12-rlvr:fresh:wording:"


def keys(it):
    """the identities an item must not share with any test or existing training item"""
    return {("id", it["id"]), ("problem", it["problem"]), ("facts", it["facts_prog"]), ("G+facts", it["G"] + "\n" + it["facts_prog"])}


def forbidden(data_dir):
    """every key of every test file and of the existing training items -> {key: source file}"""
    out = {}
    files = sorted(Path(data_dir).glob("test*.jsonl")) + [Path(data_dir) / "train_items.jsonl"]
    for p in files:
        for line in open(p, encoding="utf-8"):
            for k in keys(json.loads(line)):
                out.setdefault(k, p.name)
    return out, [p.name for p in files]


def generate(depths, per_depth, pools, forbid):
    rnd = random.Random(ITEM_TAG)
    items, dropped = [], {"none_or_clingo": 0}
    for d in depths:
        n = 0
        while n < per_depth:
            idx = f"rlvr-fresh-D{d}-{n}"
            it = SD.make_item(rnd, d, "c2", "main", "train", idx)
            if it is None or SD.clingo_answers(it["G"] + it["facts_prog"]) != [[it["answer"]]]:
                dropped["none_or_clingo"] += 1
                continue
            it["problem"] = L.reword(it, pools, random.Random(WORD_TAG + it["id"]))
            it["templates"] = "z12-l1-train-pool"
            hit = sorted({k[0] + ":" + forbid[k] for k in keys(it) if k in forbid})
            if hit:
                for h in hit:
                    dropped[h] = dropped.get(h, 0) + 1
                continue
            items.append(it)
            n += 1
    return items, dropped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True); ap.add_argument("--pool", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--per-depth", type=int, default=1000); ap.add_argument("--depths", default="4,5")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=False)
    pools = L.train_pools(json.loads(Path(a.pool).read_text()))
    forbid, files = forbidden(a.data)
    items, dropped = generate([int(x) for x in a.depths.split(",")], a.per_depth, pools, forbid)
    p = out / "fresh_items.jsonl"
    L.write(p, items)
    rep = {"items": len(items), "per_depth": a.per_depth, "depths": a.depths, "dropped": dropped, "checked_against": files,
           "forbidden_keys": len(forbid), "item_tag": ITEM_TAG, "wording_tag": WORD_TAG,
           "pool_sha256": hashlib.sha256(Path(a.pool).read_bytes()).hexdigest(),
           "fresh_items_sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
    (out / "fresh_report.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep))


if __name__ == "__main__":
    main()
