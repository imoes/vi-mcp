"""PREREG_CT_Z12_L1 §4-§5: the lever-1 data directory from the frozen CT-S2 data (setting c2) and the wording pool.
- Training: the 10,000 S2 training items and the S2 row files (train_D, train_G, train_GR) are kept; only the English sentences of the
  rules, the target and the question are drawn again, per item with random.Random("ct-z12-l1:wording:<id>"), uniformly from the
  slot's families 0-2 plus its kept pool sentences. Each row's prompt contains its item's problem exactly once (checked); that
  substring is replaced. Facts, gold programs, derivations, masks and reports are unchanged.
- Tests: testI, testT7, testD5, testD7, testA5 are copied unchanged from S2. testD7F4 and testD5F4 are new items (setting c2,
  distribution main, item seeds "ct-z12-l1:testD7F4" / "ct-z12-l1:testD5F4") worded in phrasing family 4 (z12_pool.FAMILY4).
usage: z12_l1_data.py --s2 S2_DATA_DIR --pool pool.json --out OUT_DIR"""
import argparse
import hashlib
import json
import random
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import s2_data as SD  # noqa: E402
import z12_pool as P  # noqa: E402

NAME = re.compile(r"\bs\d{2}\b")


def rows(p):
    return [json.loads(x) for x in open(p, encoding="utf-8")]


def write(p, rs):
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.writelines(json.dumps(r) + "\n" for r in rs)


def split_problem(problem):
    head, rest = problem.split("\nRules:\n", 1)
    lines = rest.split("\n")
    assert lines[0] == SD.READING, "the reading line must open the rules"
    return head, lines[1:-1], lines[-1]


def reword(item, pools, rnd):
    """the same item with every rule, target and question sentence drawn from pools[slot] (a list of templates)"""
    R = item["rules"]
    by_name = {r["name"]: r for r in [R["L1"], R["L2"]] + R["distract"]}
    head, sents, question = split_problem(item["problem"])
    new = []
    for s in sents:
        names = set(NAME.findall(s))
        if R["T"] in names:
            new.append(rnd.choice(pools["target"]).format(T=R["T"], L1=R["L1"]["name"], L2=R["L2"]["name"]))
        else:
            assert len(names) == 1, s
            r = by_name[names.pop()]
            new.append(rnd.choice(pools[r["form"]]).format(R=r["name"], A=r["a"], B=r["b"], C=r["c"]))
    q = rnd.choice(pools["question"]).format(A=R["src"], T=R["T"], C=R["k"])
    problem = head + "\nRules:\n" + "\n".join([SD.READING] + new) + "\n" + q
    old_names = set(NAME.findall(item["problem"])); new_names = set(NAME.findall(problem))
    assert old_names == new_names, (item["id"], old_names ^ new_names)
    return problem


def train_pools(pool):
    out = {}
    for slot in P.SLOTS:
        out[slot] = [P.family(slot, i) for i in range(3)] + [k["s"] for k in pool["slots"][slot]["kept"]]
    return out


def new_tests(name, depth, n=600):
    rnd = random.Random(f"ct-z12-l1:{name}")
    f4 = {slot: [P.FAMILY4[slot]] for slot in P.SLOTS}
    out = []
    while len(out) < n:
        it = SD.make_item(rnd, depth, "c2", "main", SD.HELD_OUT, f"{name}-{len(out)}")
        if it is None or SD.clingo_answers(it["G"] + it["facts_prog"]) != [[it["answer"]]]:
            continue
        it["problem"] = reword(it, f4, random.Random(f"ct-z12-l1:wording:{it['id']}"))
        it["templates"] = "family4"
        out.append(it)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--s2", required=True); ap.add_argument("--pool", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    s2, out = Path(a.s2), Path(a.out); out.mkdir(parents=True, exist_ok=False)
    pool = json.loads(Path(a.pool).read_text())
    pools = train_pools(pool)
    items = rows(s2 / "train_items.jsonl")
    new_problem = {}
    for it in items:
        new_problem[it["id"]] = reword(it, pools, random.Random(f"ct-z12-l1:wording:{it['id']}"))
    old_problem = {it["id"]: it["problem"] for it in items}
    for it in items:
        it["problem"] = new_problem[it["id"]]
    write(out / "train_items.jsonl", items)
    counts = {}
    for arm in ("D", "G", "GR"):
        rs = rows(s2 / f"train_{arm}.jsonl")
        for r in rs:
            base = r["id"][:-4] if r["id"].endswith("-rep") else r["id"]
            assert r["prompt"].count(old_problem[base]) == 1, r["id"]
            r["prompt"] = r["prompt"].replace(old_problem[base], new_problem[base])
        write(out / f"train_{arm}.jsonl", rs); counts[f"rows_{arm}"] = len(rs)
    for t in ("testI", "testT7", "testD5", "testD7", "testA5"):
        shutil.copyfile(s2 / f"{t}.jsonl", out / f"{t}.jsonl")
    for name, depth in (("testD7F4", 7), ("testD5F4", 5)):
        write(out / f"{name}.jsonl", new_tests(name, depth))
    pool_sha = hashlib.sha256(Path(a.pool).read_bytes()).hexdigest()
    used = {slot: len(v) for slot, v in pools.items()}
    (out / "manifest.json").write_text(json.dumps({"setting": "c2", "train": len(items), **counts, "pool_sha256": pool_sha,
                                                   "wordings_per_slot": used, "tests": 600}, indent=1))
    print(json.dumps({"train": len(items), **counts, "wordings_per_slot": used}))


if __name__ == "__main__":
    main()
