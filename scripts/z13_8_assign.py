"""Z13-8 assignments (PREREG_Z13_8 §3): stratified needs for the writers, drawn from the frozen kb with fixed seeds z13-8/….

Strata (sizes fixed in the prereg; the script refuses other sizes):
- P: with_image and node_os on path images whose last segment equals a bare kb image or a kb unit (gain exposure);
- B: with_image and node_os on bare images that equal such a last segment (image cost exposure);
- U: absent_unit on units that equal such a last segment (unit cost exposure);
- G: a seeded sample of the rows the Z13-6 procedure (scripts/z13_6_assign.py, copied below with the seed prefix z13-8/g/) gives.
Every row keeps the intended atom in assignments.jsonl; the writer files carry only id, language and need, as in Z13-6.

  python3 -I scripts/z13_8_assign.py estimate KB.lp NEEDS.json           # kb only: pool sizes and exposure, writes nothing
  python3 -I scripts/z13_8_assign.py write KB.lp NEEDS.json OUTDIR       # refuses to overwrite; prints counts and shas, never names
"""
import hashlib
import json
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from z13_2_items import Kb2, anchors  # noqa: E402
from z13_6_assign import PLACE, TYPES, atom, fill, langs, round_robin, single  # noqa: E402

WRITERS = 6
# P/with_image is 54, not 60: its pool holds 27 eligible pairs, each used at most once per language (estimate 2026-12-16);
# G takes the 6 freed rows, so the total stays 360.
SIZES = {"P": {"with_image": 54, "node_os": 60}, "B": {"with_image": 40, "node_os": 40}, "U": {"absent_unit": 60}, "G": 106}
N_TYPE_G, N_NEAR_G = 60, 20   # the Z13-6 procedure, before the G sample is drawn from it


def repo(e: str) -> str:
    """An image without its tag (the part after the last colon when no "/" follows it)."""
    name, colon, tag = e.rpartition(":")
    return name if colon and "/" not in tag else e


def exposure(kb) -> dict:
    """Bare images, units and path images that can produce a drop under the Z13-7 rule (kb only)."""
    imgs = sorted(kb.known_images())
    units = sorted({u for us in kb.units.values() for u in us})
    last = {}
    for p in imgs:
        if "/" in repo(p):
            last.setdefault(repo(p).rsplit("/", 1)[1].lower(), set()).add(p)
    bare = {b for b in imgs if "/" not in repo(b) and repo(b).lower() in last}
    unit = {u for u in units if u.lower() in last}
    paths_unit = {p for u in unit for p in last[u.lower()]}
    paths_bare = {p for b in bare for p in last[repo(b).lower()]}
    return {"bare": bare, "unit": unit, "paths": paths_unit | paths_bare, "paths_unit": paths_unit}


def draw(pairs_by_node, n, rnd):
    """n draws of (node, x): round robin over nodes when enough distinct pairs exist, else every pair once and the rest a second
    time in the other language (single); fails if fewer than n/2 pairs exist."""
    total = sum(len(v) for v in pairs_by_node.values())
    if total >= n:
        return round_robin(pairs_by_node, n, rnd)
    if 2 * total < n:
        raise SystemExit(f"pool too small: {total} pairs for {n} draws")
    return single(sorted(p for v in pairs_by_node.values() for p in v), n, rnd)


def pools(kb, out, ex):
    amb = set(kb.ambiguous)
    ok = lambda *xs: not (set(xs) & amb)  # noqa: E731

    def by_node(t, keep):
        by = {}
        for a in out[t]:
            n, x = a[3][1], a[3][2]
            if keep(x) and ok(n, x):
                by.setdefault(n, set()).add((n, x))
        return by

    def images(keep):
        return {"img": {(i, None) for i in sorted({a[3][1] for a in out["node_os"]}) if keep(i) and ok(i)}}

    return {
        ("P", "with_image"): by_node("with_image", lambda x: x in ex["paths"]),
        ("P", "node_os"): images(lambda i: i in ex["paths"]),
        ("B", "with_image"): by_node("with_image", lambda x: x in ex["bare"]),
        ("B", "node_os"): images(lambda i: i in ex["bare"]),
        ("U", "absent_unit"): by_node("absent_unit", lambda x: x in ex["unit"]),
    }


def general_rows(kb, needs, out) -> list[dict]:
    """The Z13-6 row procedure (scripts/z13_6_assign.py main, rows part), copied with the seed prefix z13-8/g/."""
    amb = set(kb.ambiguous)
    ok = lambda *xs: not (set(xs) & amb)  # noqa: E731
    rows = []
    for t in TYPES:
        rnd = random.Random(f"z13-8/g/{t}")
        pool = [a for a in out[t] if ok(*[x for x in a[3][1:] if x])]
        if t in ("absent_unit", "with_image"):
            by = {}
            for a in pool:
                by.setdefault(a[3][1], set()).add(a[3][1:])
            draws = round_robin(by, N_TYPE_G, rnd)
            items = [((t, n, x), l) for (n, x), l in draws]
        else:
            draws = single(sorted({a[3][1] for a in pool}), N_TYPE_G, rnd)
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
    imgs = sorted({a[3][1] for a in out["node_os"] if ok(a[3][1])})
    near = {
        "near1": (nodes, lambda e: {"N": e}), "near2": (node_unit, lambda e: {"N": e[0], "U": e[1]}),
        "near3": (hosts, lambda e: {"H": e}), "near4": (hosts, lambda e: {"H": e}), "near5": (cont_hosts, lambda e: {"H": e}),
        "near6": ([None] * N_NEAR_G, lambda e: {}), "near7": (host_unit, lambda e: {"H": e[0], "U": e[1]}),
        "near8": (imgs, lambda e: {"I": e}), "near9": (nodes, lambda e: {"N": e}),
    }
    for k, (pool, nm) in near.items():
        rnd = random.Random(f"z13-8/g/{k}")
        draws = list(zip(pool, langs(N_NEAR_G, rnd))) if k == "near6" else single(pool, N_NEAR_G, rnd)
        for e, l in draws:
            rows.append({"class": k, "lang": l, "need": fill(needs[k], nm(e)), "intended": "goal(none)."})
    return rows


def strata_rows(kb, needs, out, ex) -> list[dict]:
    rows = []
    for (s, t), by in pools(kb, out, ex).items():
        n = SIZES[s][t]
        rnd = random.Random(f"z13-8/{s}/{t}")
        if t == "node_os":
            draws = draw({"img": by["img"]}, n, rnd)
            for (i, _none), l in draws:
                rows.append({"class": t, "stratum": s, "lang": l, "need": fill(needs[t], {"I": i}),
                             "intended": atom(t, i, None)})
        else:
            draws = draw(by, n, rnd)
            for (nd, x), l in draws:
                names = {"N": nd, "U": x} if t == "absent_unit" else {"N": nd, "I": x}
                rows.append({"class": t, "stratum": s, "lang": l, "need": fill(needs[t], names), "intended": atom(t, nd, x)})
    return rows


def unit_path_rows(rows, ex) -> int:
    """Pre-data estimate of the unit-drop exposure: P rows whose image is a path whose last segment is a kb unit. A drop needs the
    writer to keep at least one path component before that segment; this count is the ceiling, not a prediction."""
    return sum(1 for r in rows if r.get("stratum") == "P" and any(f'"{p}"' in r["intended"] for p in ex["paths_unit"]))


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def estimate(kb_path, needs_path):
    kb = Kb2(kb_path)
    out, _ = anchors(kb)
    ex = exposure(kb)
    pl = pools(kb, out, ex)
    sizes = {f"{s}/{t}": (len(v["img"]) if t == "node_os" else sum(len(x) for x in v.values())) for (s, t), v in pl.items()}
    try:
        ceiling = unit_path_rows(strata_rows(kb, json.load(open(needs_path, encoding="utf-8")), out, ex), ex)
    except SystemExit as e:
        ceiling = f"not drawn: {e}"
    return {"sizes_requested": SIZES, "exposure": {"bare_images": len(ex["bare"]), "units": len(ex["unit"]), "path_images": len(ex["paths"]),
                         "path_images_with_unit_last_segment": len(ex["paths_unit"]),
                         "ambiguous_excluded": {"bare": len(ex["bare"] & set(kb.ambiguous)),
                                                "unit": len(ex["unit"] & set(kb.ambiguous)),
                                                "paths": len(ex["paths"] & set(kb.ambiguous))}},
            "eligible_pairs": sizes, "P_rows_on_unit_paths_ceiling": ceiling,
            "eligible_P_pairs_on_unit_paths": {
                "with_image": sum(1 for v in pl[("P", "with_image")].values() for _n, x in v if x in ex["paths_unit"]),
                "node_os": sum(1 for i, _ in pl[("P", "node_os")]["img"] if i in ex["paths_unit"])},
            "inputs": {"kb": sha(kb_path), "needs": sha(needs_path), "script": sha(__file__)}}


def write(kb_path, needs_path, outdir):
    kb = Kb2(kb_path)
    needs = json.load(open(needs_path, encoding="utf-8"))
    out, _ = anchors(kb)
    ex = exposure(kb)
    rows = strata_rows(kb, needs, out, ex)
    g = general_rows(kb, needs, out)
    random.Random("z13-8/g/sample").shuffle(g)
    rows += [dict(r, stratum="G") for r in g[:SIZES["G"]]]
    random.Random("z13-8/deal").shuffle(rows)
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
    return {"rows": len(rows), "per_stratum": dict(sorted(Counter(r["stratum"] for r in rows).items())),
            "per_stratum_class": dict(sorted(Counter(f"{r['stratum']}/{r['class']}" for r in rows).items())),
            "per_lang": dict(Counter(r["lang"] for r in rows)),
            "per_writer": dict(sorted(Counter(r["writer"] for r in rows).items())),
            "P_rows_on_unit_paths_ceiling": unit_path_rows(rows, ex),
            "unfilled_placeholders": sum(1 for r in rows if PLACE.search(r["need"])), "sha256": shas,
            "inputs": {"kb": sha(kb_path), "needs": sha(needs_path), "script": sha(__file__)}}


if __name__ == "__main__":
    mode = sys.argv[1]
    res = estimate(*sys.argv[2:4]) if mode == "estimate" else write(*sys.argv[2:5]) if mode == "write" else sys.exit("mode?")
    print(json.dumps(res, indent=1))
