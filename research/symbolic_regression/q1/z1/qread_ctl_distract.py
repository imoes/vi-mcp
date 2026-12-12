"""Z1 distractor training (DRAFT_PREREG_Z1_distract.md): the test controls, built by code before any read. CPU, no model.
From the chain questions of the given (spent) sets, minus every id of the old controls in OLD_CTL_DIR (a/b/c.json):
  a3, c3   qread_rows.controls with a new seed (a: another first name for the bridge in paragraph 1, hand check; c: paragraph 1 dropped)
  d3       a rival HOP-2 paragraph (the hop-2 paragraph of another question with the same second relation), N_D questions
  e3       a rival HOP-1 paragraph (the start paragraph of another question with the same first relation), N_E questions; a kind the
           distractor rows do not train
Rivals: preferably sharing the replaced kind's last name word (qread_distract.surname); never a title of the question's own
paragraphs or named in the question; their title and text name neither the bridge (first object) nor the answer.
a3 also drops by code every item whose paragraph 1 still names the bridge by a Wikidata alias of at least two words (TABLE, the
stage-0 table of PREREG_Z1_bridge): "Richard D. James" for Aphex Twin cuts no chain. a2 had none (checked 10.12.2026).
usage: qread_ctl_distract.py RT OUT_DIR OLD_CTL_DIR TABLE.jsonl SET.json ...      (refuses any file named *fresh8*)"""
import collections
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qread_ctl_rival as R  # noqa: E402
import qread_rows as W  # noqa: E402
from qread_distract import surname  # noqa: E402
from qread_rows import CHAIN, gold_paras  # noqa: E402

SEED, N_D, N_E = "z1-distract-ctl-2026-12-10", 200, 100
norm = lambda s: " ".join("".join(c if c.isalnum() else " " for c in s.lower()).split())  # noqa: E731


def hop1(x):
    """(title, text, relation) of the start paragraph: the gold paragraph that hop2 does not return"""
    h = R.hop2(x)
    g = [(t, s) for t, s in gold_paras(x) if h and t != h[0]]
    return (g[0][0], g[0][1], x["evidences"][0][1]) if len(g) == 1 else None


def rivals(qs, which, n, rnd):
    """which: R.hop2 or hop1. Returns (items, why)."""
    by_rel, why = collections.defaultdict(dict), collections.Counter()
    for x in qs:
        h = which(x)
        if h:
            by_rel[h[2]].setdefault(h[0], (x["_id"], h[1]))
    out = []
    for x in rnd.sample(qs, len(qs)):
        h = which(x)
        if h is None:
            why["no such paragraph"] += 1; continue
        gold = gold_paras(x)
        own = {t for t, _ in gold}
        bad = [v for v in (norm(x["evidences"][0][2]), norm(x["answer"])) if v]
        cand = [(t, s) for t, (i, s) in by_rel[h[2]].items() if i != x["_id"] and t not in own and norm(t) not in norm(x["question"])
                and not any(t in y for _g, y in gold) and not any(f" {v} " in f" {norm(t + ' ' + s)} " for v in bad)]
        if not cand:
            why["no rival of that relation"] += 1; continue
        sn = surname(h[0])
        same = [c for c in cand if sn and surname(c[0]) == sn]
        t, s = rnd.choice(same or cand)
        paras = list(gold)
        paras.insert(rnd.randrange(len(paras) + 1), (t, s))
        out.append({"id": x["_id"], "type": x["type"], "question": x["question"], "paras": paras, "rival": t, "replaces": h[0], "same_last_name": bool(same)})
        if len(out) == n:
            break
    return out, why


def alias_cut(a, table_p):
    """a-items without a bridge alias (>= 2 words) left in paragraph 1"""
    names = {}
    for line in open(table_p):
        r = json.loads(line)
        names[r["title"]] = r["aliases"] + ([r["label"]] if r["label"] else [])
    keep = []
    for i in a:
        (t1, x1), = [(t, x) for t, x in i["paras"] if i["new"] in x]
        t2 = next(t for t, x in i["paras"] if i["new"] not in x)
        if not any(len(v.split()) >= 2 and f" {norm(v)} " in f" {norm(t1 + ' ' + x1)} " for v in names.get(t2, [])):
            keep.append(i)
    return keep


def build(rt_dir, out_dir, old_dir, table_p, sets):
    for p in sets:
        assert "fresh8" not in Path(p).name, "the reserved set is never read"
    old = {x["id"] for k in "abc" for x in json.load(open(Path(old_dir) / f"{k}.json"))}
    qs = sorted((x for p in sets for x in json.load(open(p)) if x["type"] in CHAIN and x["_id"] not in old), key=lambda x: x["_id"])
    o = Path(out_dir); o.mkdir(parents=True, exist_ok=True)
    pool = o / "pool.json"
    json.dump(qs, open(pool, "w"), ensure_ascii=False)
    W.SEED = SEED                                   # qread_rows.controls draws with SEED + "-controls"
    W.controls(rt_dir, str(o), [str(pool)])
    a = json.load(open(o / "a.json"))
    a_kept = alias_cut(a, table_p)
    json.dump(a_kept, open(o / "a.json", "w"), ensure_ascii=False)
    d, wd = rivals(qs, R.hop2, N_D, random.Random(SEED + "-d3"))
    e, we = rivals(qs, hop1, N_E, random.Random(SEED + "-e3"))
    json.dump(d, open(o / "d.json", "w"), ensure_ascii=False)
    json.dump(e, open(o / "e.json", "w"), ensure_ascii=False)
    rep = {"a3": len(a_kept), "a3_alias_dropped": len(a) - len(a_kept), "pool": len(qs), "old_ids_left_out": len(old), "d3": len(d), "d3_same_last_name": sum(i["same_last_name"] for i in d), "d3_excluded": wd,
           "e3": len(e), "e3_same_last_name": sum(i["same_last_name"] for i in e), "e3_excluded": we,
           "types": {k: dict(collections.Counter(i["type"] for i in v)) for k, v in (("d3", d), ("e3", e))}}
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:])
