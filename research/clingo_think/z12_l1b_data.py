"""PREREG_CT_Z12_L1B §5: the training rows of the two arms, from lever 1's GR rows (worded as GR-P saw them). Only sentences of the lever's slots
change; items, facts, targets, row order and every other sentence are GR-P's.
- PR (GR-Pr, control): each such sentence is drawn again, uniformly over the slot's old sentences (families 0-2 and lever 1's pool, as in lever 1).
- PP (GR-P+): PR's sentence, replaced with probability 1/2 by a new one (a frame uniformly, then a sentence of that frame uniformly).
usage: z12_l1b_data.py L1_DATA POOL OUT"""
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import s2_data as SD  # noqa: E402
import z12_l1_a2 as A2  # noqa: E402
import z12_l1_data as D  # noqa: E402


def reword(item, old, new, count):
    """-> (control problem, plus problem); old[slot] a list, new[slot] {frame: list}; a slot absent from `new` keeps GR-P's sentence"""
    R = item["rules"]
    by_name = {r["name"]: r for r in [R["L1"], R["L2"]] + R["distract"]}
    head, sents, question = D.split_problem(item["problem"])
    ro, rn = random.Random(f"ct-z12-l1b:old:{item['id']}"), random.Random(f"ct-z12-l1b:new:{item['id']}")
    ctl, plus = [], []
    for s in sents:
        names = set(D.NAME.findall(s))
        if R["T"] in names:
            slot, fill = "target", {"T": R["T"], "L1": R["L1"]["name"], "L2": R["L2"]["name"]}
        else:
            assert len(names) == 1, s
            r = by_name[names.pop()]
            slot, fill = r["form"], {"R": r["name"], "A": r["a"], "B": r["b"], "C": r["c"]}
        if slot not in new:
            ctl.append(s); plus.append(s); continue
        o = ro.choice(old[slot]).format(**fill)
        ctl.append(o)
        take = rn.random() < 0.5
        n = rn.choice(new[slot][rn.choice(sorted(new[slot]))]).format(**fill)
        plus.append(n if take else o)
        c = count.setdefault(slot, [0, 0]); c[0] += 1; c[1] += take
    out = [head + "\nRules:\n" + "\n".join([SD.READING] + x) + "\n" + question for x in (ctl, plus)]
    for p in out:
        assert set(D.NAME.findall(p)) == set(D.NAME.findall(item["problem"])), item["id"]
    return out


def main():
    src, pool, out = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")), Path(sys.argv[3])
    old, new, count = A2.train_wordings(), pool["slots"], {}
    items = D.rows(src / "train_items.jsonl")
    was = {it["id"]: it["problem"] for it in items}
    now = {it["id"]: reword(it, old, new, count) for it in items}
    rows = D.rows(src / "train_GR.jsonl")
    for k, arm in enumerate(("PR", "PP")):
        res = []
        for r in rows:
            base = r["id"][:-4] if r["id"].endswith("-rep") else r["id"]
            assert r["prompt"].count(was[base]) == 1, r["id"]
            res.append({**r, "prompt": r["prompt"].replace(was[base], now[base][k])})
        (out / arm).mkdir(parents=True)
        D.write(out / arm / "train_GR.jsonl", res)
    print(json.dumps({"rows": len(rows), "sentences [drawn again, of these new in PP]": count}))


if __name__ == "__main__":
    main()
