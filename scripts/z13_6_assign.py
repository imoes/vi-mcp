"""Z13-6 assignments (PREREG_Z13_6 §3): a copy of scripts/z13_4_assign.py whose only change is the seed prefix z13-6/ (was z13-4/).
Original docstring: Z13-4 assignments (PREREG_Z13_4 §3.1, frozen 644b8f36): 600 needs for the writers, drawn from the frozen kb with fixed seeds.

7 types × 60 (30 de, 30 en) from Z13-2's eligible pairs (z13_2_items.anchors); an entity at most twice per type, then in both
languages; absent_unit and with_image spread over their nodes round robin. 9 near-miss kinds × 20 (10 de, 10 en) from the pools of
the type they resemble. The intended atom stays in assignments.jsonl; the writer files carry only id, language and need.

  python3 -I scripts/z13_6_assign.py KB.lp NEEDS.json OUTDIR        # refuses to overwrite; prints counts and shas, never names
"""
import hashlib
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from z13_2_items import Kb2, anchors  # noqa: E402

N_TYPE, N_NEAR, WRITERS = 60, 20, 6
TYPES = ("count_guests", "count_stopped", "count_containers", "absent_unit", "with_image", "agree", "node_os")
PLACE = re.compile(r"\b([NHGUI])\b")


def atom(t, a, b) -> str:
    return f"goal({t},{json.dumps(a, ensure_ascii=False)},{json.dumps(b, ensure_ascii=False) if b else 'none'})."


def fill(sentence: str, names: dict) -> str:
    return PLACE.sub(lambda m: names[m.group(1)], sentence)


def langs(n: int, rnd: random.Random) -> list[str]:
    out = ["de", "en"] * (n // 2)
    rnd.shuffle(out)
    return out


def single(pool, n, rnd):
    """n draws from pool (list of entities): all distinct if the pool allows, else every entity once and the rest a second time
    in the other language; languages half and half."""
    pool = list(pool)
    rnd.shuffle(pool)
    if len(pool) >= n:
        return list(zip(pool[:n], langs(n, rnd)))
    first = list(zip(pool, ["de", "en"] * (len(pool) // 2) + ["de"] * (len(pool) % 2)))
    rest = n - len(first)
    by = {"de": [e for e, l in first if l == "de"], "en": [e for e, l in first if l == "en"]}
    want_de = n // 2 - sum(1 for _e, l in first if l == "de")   # repeats needed in de come from en-first entities
    rep = [(e, "de") for e in rnd.sample(by["en"], want_de)] + [(e, "en") for e in rnd.sample(by["de"], rest - want_de)]
    return first + rep


def round_robin(pairs_by_node, n, rnd):
    """n distinct (node, x) pairs spread over the nodes: shuffled nodes, one unused pair per node per round."""
    nodes = sorted(pairs_by_node)
    rnd.shuffle(nodes)
    left = {k: rnd.sample(sorted(v), len(v)) for k, v in pairs_by_node.items()}
    out = []
    while len(out) < n:
        took = False
        for k in nodes:
            if left[k] and len(out) < n:
                out.append(left[k].pop())
                took = True
        if not took:
            raise SystemExit("pool too small")
    return list(zip(out, langs(n, rnd)))


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(kb_path, needs_path, outdir):
    kb = Kb2(kb_path)
    needs = json.load(open(needs_path, encoding="utf-8"))
    out, _listed = anchors(kb)
    amb = set(kb.ambiguous)
    ok = lambda *xs: not (set(xs) & amb)  # noqa: E731
    rows = []

    for t in TYPES:
        rnd = random.Random(f"z13-6/{t}")
        pool = [a for a in out[t] if ok(*[x for x in a[3][1:] if x])]
        if t in ("absent_unit", "with_image"):
            by = {}
            for a in pool:
                by.setdefault(a[3][1], set()).add(a[3][1:])
            draws = round_robin(by, N_TYPE, rnd)
            items = [((t, n, x), l) for (n, x), l in draws]
        else:
            draws = single(sorted({a[3][1] for a in pool}), N_TYPE, rnd)
            items = [((t, e, None), l) for e, l in draws]
        key = {"count_guests": "N", "count_stopped": "N", "count_containers": "H", "agree": "G", "node_os": "I"}
        for (tt, a, b), l in items:
            names = {"N": a, "U": b} if t == "absent_unit" else {"N": a, "I": b} if t == "with_image" else {key[t]: a}
            rows.append({"class": t, "lang": l, "need": fill(needs[t], names), "intended": atom(tt, a, b)})

    nodes = sorted(n for n in kb.guests if kb.guests[n] and n in kb.page and ok(n))
    hosts = sorted(h for h in kb.page if ok(h))
    cont_hosts = sorted({a[3][1] for a in out["count_containers"] if ok(a[3][1])})
    node_unit = sorted({a[3][1:] for a in out["absent_unit"] if ok(*a[3][1:])})
    host_unit = sorted((h, u) for h in hosts for u in kb.units[h])
    images = sorted({a[3][1] for a in out["node_os"] if ok(a[3][1])})
    near = {
        "near1": (nodes, lambda e: {"N": e}),
        "near2": (node_unit, lambda e: {"N": e[0], "U": e[1]}),
        "near3": (hosts, lambda e: {"H": e}),
        "near4": (hosts, lambda e: {"H": e}),
        "near5": (cont_hosts, lambda e: {"H": e}),
        "near6": ([None] * N_NEAR, lambda e: {}),
        "near7": (host_unit, lambda e: {"H": e[0], "U": e[1]}),
        "near8": (images, lambda e: {"I": e}),
        "near9": (nodes, lambda e: {"N": e}),
    }
    for k, (pool, nm) in near.items():
        rnd = random.Random(f"z13-6/{k}")
        if k == "near6":
            draws = list(zip(pool, langs(N_NEAR, rnd)))
        else:
            draws = single(pool, N_NEAR, rnd)
        for e, l in draws:
            rows.append({"class": k, "lang": l, "need": fill(needs[k], nm(e)), "intended": "goal(none)."})

    random.Random("z13-6/deal").shuffle(rows)
    for i, r in enumerate(rows):
        r["id"] = f"q{i + 1:03d}"
        r["writer"] = i % WRITERS + 1
    od = Path(outdir)
    od.mkdir(parents=True, exist_ok=True)
    files = {"assignments.jsonl": rows}
    for w in range(1, WRITERS + 1):
        files[f"writer_{w}_lines.jsonl"] = [{"a": r["id"], "lang": r["lang"], "need": r["need"]} for r in rows if r["writer"] == w]
    shas = {}
    for name, rs in files.items():
        with open(od / name, "x", encoding="utf-8") as f:
            for r in rs:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        shas[name] = sha(od / name)
    unfilled = sum(1 for r in rows if PLACE.search(r["need"]))
    return {"rows": len(rows), "per_class": dict(sorted(Counter(r["class"] for r in rows).items())),
            "per_lang": dict(Counter(r["lang"] for r in rows)),
            "per_class_lang": dict(sorted(Counter(f"{r['class']}/{r['lang']}" for r in rows).items())),
            "per_writer": dict(sorted(Counter(r["writer"] for r in rows).items())),
            "max_repeat_per_type": max(Counter((r["class"], r["intended"], r["need"]) for r in rows if r["class"] in TYPES).values()),
            "max_entity_per_type": max(Counter((r["class"], r["intended"]) for r in rows if r["class"] in TYPES).values()),
            "unfilled_placeholders": unfilled, "sha256": shas,
            "inputs": {"kb": sha(kb_path), "needs": sha(needs_path), "script": sha(__file__)}}


if __name__ == "__main__":
    print(json.dumps(main(*sys.argv[1:4]), indent=1))
