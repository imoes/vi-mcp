"""PREREG_CT_EI_DRAFT P8: the blind sets, made by code, deduplicated against everything the students saw, sealed by sha256.
Nobody reads them before the runs end: this script prints only counts, drop classes and hashes, and spot-checks gold programs with
ei_verifier.verify (code, no reading).

Stage A (from-scratch CT S1A students): the S1A rule library (library seed "ct:lib:s1", PREREG_CT_S1.md "Data (s1a_data.py,
seed s1)"), so every predicate name is in the students' closed vocabulary; NEW item seeds "ct-ei:blind:A:<band>:<depth>". One set
per candidate band of pre-check P3: depths 1-3 (cycled), 4, 5. Dropped: any item whose prompt, problem text or (facts, goal) occurs
in the S1A data (train_G, dev, testI, testD5, testD7) or in another blind set; any item clingo does not determine.
Stage B (Qwen3-0.6B CT-S2 GR students): family-4 wording (z12_pool.FAMILY4, as testD5F4/testD7F4), held-out templates, depths 5 and
7 (half each), item seeds "ct-ei:blind:B:F4:<depth>". Dropped: any item sharing problem text, facts or G+facts with any .jsonl file
under the given CT-S2/Z12 data roots (z12_rlvr_fresh.keys), or whose gold program clingo does not answer uniquely.
Only the band that P3 selects is used; the others stay sealed and unread.
usage: ei_blind.py OUT_DIR --s1a-data DIR --s2-roots DIR[,DIR...] [--n 1000] [--spot 100]"""
import argparse
import gzip
import hashlib
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "symbolic_regression" / "z3"))
sys.path.insert(0, str(HERE))
import ct_items as CI  # noqa: E402
import ei_verifier as V  # noqa: E402
import gen_traces_synth as G  # noqa: E402
import s1a_data  # noqa: E402
import s2_data as SD  # noqa: E402
import z12_l1_data as L  # noqa: E402
import z12_pool as P  # noqa: E402
from z12_rlvr_fresh import keys as s2_keys  # noqa: E402

BANDS_A = (("A13", (1, 2, 3)), ("A4", (4,)), ("A5", (5,)))


def _rows(p):
    op = gzip.open if p.suffix == ".gz" else open
    with op(p, "rt", encoding="utf-8") as f:
        for line in f:
            yield json.loads(line)


def forbid_a(s1a_dir, extra=()):
    texts, pairs = set(), set()
    files = [p for p in sorted(Path(s1a_dir).glob("*.jsonl*"))
             if not (p.name.startswith("train_") and not p.name.startswith("train_G."))]  # train_D/F/GR share train_G's prompts
    for p in files + [Path(x) for x in extra]:
        for r in _rows(p):
            texts.add(r.get("problem") or r.get("prompt"))
            if "facts" in r:
                g = re.search(r"Goal: (.*)", r["problem"])
                pairs.add((tuple(r["facts"]), g.group(1) if g else None))
    return texts, pairs


def stage_a(n, s1a_dir, tag="blind", extra=(), bands=None):
    """tag "blind" reproduces the sealed blind sets; another tag (e.g. "p3") makes other items, deduplicated also against `extra`"""
    lib = G.library(random.Random("ct:lib:s1"))
    texts, pairs = forbid_a(s1a_dir, extra)
    out, stats = {}, {}
    for band, depths in BANDS_A:
        if bands and band not in bands:
            continue
        rnds = {d: random.Random(f"ct-ei:{tag}:A:{band}:{d}") for d in depths}
        rows, k, st = [], 0, {"overlap_dropped": 0, "undetermined_dropped": 0, "gen_fail": 0}
        while len(rows) < n:
            d = depths[k % len(depths)]
            it = G.item(rnds[d], lib, d, "ctx")
            if it is None:
                st["gen_fail"] += 1
                continue
            problem, _rules, _goal = CI.render(it, "sym")
            key = (tuple(it["facts"]), re.search(r"Goal: (.*)", it["prompt"]).group(1))
            if problem in texts or it["prompt"] in texts or key in pairs:
                st["overlap_dropped"] += 1
                continue
            full, gprog, facts = s1a_data.programs(it)
            ok, _ = CI.determined(full, it["answer"])
            if not ok:
                st["undetermined_dropped"] += 1
                continue
            texts.update((problem, it["prompt"]))
            pairs.add(key)
            rows.append({"id": f"ei-{tag}-{band}-{len(rows)}", "depth": d, "problem": problem, "answer": it["answer"],
                         "facts": it["facts"], "G": gprog, "facts_prog": facts})
            k += 1
        out[band], stats[band] = rows, st
    return out, stats


def stage_b(n, roots, tag="blind"):
    forbid = {}
    files = []
    for root in roots:
        for p in sorted(Path(root).rglob("*.jsonl")):
            files.append(str(p))
            for r in _rows(p):
                if "problem" in r and "facts_prog" in r and "G" in r:
                    for k in s2_keys(r):
                        if k[0] != "id":
                            forbid.setdefault(k, p.name)
    f4 = {slot: [P.FAMILY4[slot]] for slot in P.SLOTS}
    rows, st = [], {"none_or_clingo": 0}
    for d in (5, 7):
        rnd, m = random.Random(f"ct-ei:{tag}:B:F4:{d}"), 0
        while m < n // 2:
            it = SD.make_item(rnd, d, "c2", "main", SD.HELD_OUT, f"ei-{tag}-BF4-D{d}-{m}")
            if it is None or SD.clingo_answers(it["G"] + it["facts_prog"]) != [[it["answer"]]]:
                st["none_or_clingo"] += 1
                continue
            it["problem"] = L.reword(it, f4, random.Random(f"ct-ei:{tag}:B:wording:{it['id']}"))
            it["templates"] = "family4"
            hit = sorted({k[0] + ":" + forbid[k] for k in s2_keys(it) if k in forbid})
            if hit:
                for h in hit:
                    st[h] = st.get(h, 0) + 1
                continue
            for k in s2_keys(it):
                if k[0] != "id":
                    forbid[k] = "blind"
            rows.append(it)
            m += 1
    return {"BF4": rows}, {"BF4": st, "checked_files": len(files)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--s1a-data", required=True); ap.add_argument("--s2-roots", required=True)
    ap.add_argument("--n", type=int, default=1000); ap.add_argument("--spot", type=int, default=100)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    sets_a, st_a = stage_a(a.n, a.s1a_data)
    sets_b, st_b = stage_b(a.n, a.s2_roots.split(","))
    rep = {"engine": V.check_engine(), "stats": {**st_a, **st_b}, "files": {}}
    for name, rows in {**sets_a, **sets_b}.items():
        p = out / f"blind_{name}.jsonl"
        p.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows), encoding="utf-8")
        spot = random.Random(f"ct-ei:blind:spot:{name}").sample(rows, min(a.spot, len(rows)))
        acc = sum(V.verify(r, r["G"])["accept"] for r in spot)
        rep["files"][p.name] = {"items": len(rows), "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                                "gold accepted by verify (spot sample)": f"{acc}/{len(spot)}"}
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
