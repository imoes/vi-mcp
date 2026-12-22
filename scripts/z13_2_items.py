"""Z13-2 items (PREREG_Z13_2 §3.4): anchors split by seed, items from the frozen templates, references from the full fact set.

  python3 scripts/z13_2_items.py --kb KB --templates scripts/z13_2_templates.json --out DIR
    → DIR/dev_items.jsonl, DIR/test_items.jsonl, DIR/items_meta.json (counts and sha256 only; nothing about item content)

Split (seed "z13-2-split"): Proxmox nodes (short names with a guest table) are split in halves; a guest, and a container host that
is a guest, follows its node (a guest listed by nodes on both sides is left out and counted); other container hosts and images are
split by the same seed on their own. Development gets 1 item per anchor (form and language rotate), at most DEV_CAP per type; test
gets 2 items per anchor (one per language, different forms), at most TEST_CAP per type. Sampling is stratified by answer size.
"""
import argparse
import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from z13_2_kb import Kb2, reference

SEED = "z13-2-split"
DEV_CAP, TEST_CAP = 30, 100
PER_NODE = 3          # absence / set: at most this many (node, unit|image) pairs per node and side


def split_half(keys, salt):
    keys = sorted(keys)
    random.Random(f"{SEED}/{salt}").shuffle(keys)
    return set(keys[: len(keys) // 2]), set(keys[len(keys) // 2:])


def strata(size):
    return "0" if size == 0 else "1" if size == 1 else "2-3" if size <= 3 else "4-9" if size <= 9 else "10+"


def anchors(kb: Kb2):
    """{type: [(anchor key, side-entity, args, goal, size)]} over the whole store (side decided later)."""
    out = defaultdict(list)
    nodes = sorted(n for n in kb.guests if kb.guests[n] and n in kb.page)
    for n in nodes:
        ng = len({v for v, _g, _s in kb.guests[n]})
        ns = len({v for v, _g, s in kb.guests[n] if s == "stopped"})
        out["count_guests"].append((n, ("node", n), {"node": n}, ("count_guests", n, None), ng))
        out["count_stopped"].append((n, ("node", n), {"node": n}, ("count_stopped", n, None), ns))
        members = sorted({g for _v, g, _s in kb.guests[n]})
        decided = [g for g in members if g in kb.page and kb.units[g]]
        if len(decided) >= 3:
            cnt = Counter(u for g in decided for u in kb.units[g])
            for u in sorted(u for u, c in cnt.items() if 0 < c < len(decided)):
                out["absent_unit"].append((f"{n}|{u}", ("node", n), {"node": n, "unit": u}, ("absent_unit", n, u),
                                           len(decided) - cnt[u]))
        imgs = Counter(i for g in members if g in kb.page for i in {i for _c, i in kb.containers[g]})
        for i, c in sorted(imgs.items()):
            out["with_image"].append((f"{n}|{i}", ("node", n), {"node": n, "image": i}, ("with_image", n, i), c))
    for h in sorted(s for s, cs in kb.containers.items() if cs):
        out["count_containers"].append((h, ("host", h), {"host": h}, ("count_containers", h, None),
                                        len({c for c, _i in kb.containers[h]})))
    listed = defaultdict(set)
    for n in nodes:
        for _v, g, _s in kb.guests[n]:
            listed[g].add(n)
    for g in sorted(set(listed) | {s for s in kb.page if kb.attr[s].get("pve_host")}):
        if g in kb.ambiguous:
            continue
        ref = reference(kb, {"type": "agree", "args": {"guest": g}})
        out["agree"].append((g, ("guest", g), {"guest": g}, ("agree", g, None), ref.get("answer")))
    for i in sorted(kb.known_images()):
        ref = reference(kb, {"type": "node_os", "args": {"image": i}})
        out["node_os"].append((i, ("image", i), {"image": i}, ("node_os", i, None), ref["coverage"]["nodes"]))
    return out, listed


def side_of(kb, key, listed, node_side, host_side, image_side):
    kind, v = key
    if kind == "node":
        return node_side.get(v)
    if kind in ("guest", "host"):
        sides = {node_side.get(n) for n in kb.nodes_of(v) | listed.get(v, set())} - {None}
        if len(sides) > 1:
            return "cross"
        return sides.pop() if sides else host_side.get(v)
    return image_side.get(v)


def build(kb, templates):
    out, listed = anchors(kb)
    nodes = sorted(n for n in kb.guests if kb.guests[n] and n in kb.page)
    dn, tn = split_half(nodes, "nodes")
    node_side = {**{n: "dev" for n in dn}, **{n: "test" for n in tn}}
    hosts = sorted({s for s, cs in kb.containers.items() if cs} | set(kb.page))
    dh, th = split_half(hosts, "hosts")
    host_side = {**{h: "dev" for h in dh}, **{h: "test" for h in th}}
    di, ti = split_half(kb.known_images(), "images")
    image_side = {**{i: "dev" for i in di}, **{i: "test" for i in ti}}
    items, account = {"dev": [], "test": []}, Counter()
    num = Counter()                                                   # item ids, counting left-out items too
    for typ in sorted(out):
        by_side = defaultdict(list)
        for a in out[typ]:
            s = side_of(kb, a[1], listed, node_side, host_side, image_side)
            account[f"{typ}/{s}"] += 1
            if s in ("dev", "test"):
                by_side[s].append(a)
        for side in ("dev", "test"):
            rnd = random.Random(f"{SEED}/{typ}/{side}")
            pool = by_side[side]
            if typ in ("absent_unit", "with_image"):                 # spread over nodes
                per = defaultdict(list)
                for a in pool:
                    per[a[1]].append(a)
                pool = [x for k in sorted(per) for x in rnd.sample(per[k], min(PER_NODE, len(per[k])))]
            groups = defaultdict(list)
            for a in pool:
                groups[a[4] if typ == "agree" else strata(a[4])].append(a)
            for g in groups.values():
                rnd.shuffle(g)
            per_item = 1 if side == "dev" else 2
            cap = (DEV_CAP if side == "dev" else TEST_CAP) // per_item
            chosen, order = [], sorted(groups)
            while len(chosen) < cap and any(groups.values()):            # round-robin over strata
                for k in order:
                    if groups[k] and len(chosen) < cap:
                        chosen.append(groups[k].pop())
            for j, a in enumerate(chosen):
                forms = rnd.sample(range(3), 2)
                langs = [("en", "de")[j % 2]] if side == "dev" else ["en", "de"]
                for li, lang in enumerate(langs):
                    form = forms[li] if side == "test" else (j % 3)
                    num[side] += 1
                    if typ == "agree" and a[2]["guest"] in kb.page and kb.attr[a[2]["guest"]].get("pve_role") == "host":
                        # development change 7: a Proxmox node is not a VM; its page names itself as "Proxmox-Host". The item is
                        # left out after sampling (its id stays unused), so every other item keeps its form, language and id.
                        account[f"agree/{side}/excluded_node_anchor"] += 1
                        continue
                    q = templates[typ][lang][form].format(**{k: v for k, v in a[2].items()})
                    item = {"id": f"{side}-{typ}-{num[side] - 1:04d}", "type": typ, "lang": lang, "form": form,
                            "question": q, "args": a[2], "goal": list(a[3]), "anchor": a[0], "side": side}
                    item["reference"] = reference(kb, item)
                    items[side].append(item)
    return items, account


def main(argv=None):
    ap = argparse.ArgumentParser()
    for x in ("kb", "templates", "out"):
        ap.add_argument("--" + x, required=True)
    a = ap.parse_args(argv)
    kb = Kb2(a.kb)
    templates = json.loads(Path(a.templates).read_text())
    items, account = build(kb, templates)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    meta = {"seed": SEED, "kb_sha256": hashlib.sha256(Path(a.kb).read_bytes()).hexdigest(),
            "templates_sha256": hashlib.sha256(Path(a.templates).read_bytes()).hexdigest(),
            "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "refused": dict(kb.refused), "anchors_by_type_side": dict(sorted(account.items()))}
    for side in ("dev", "test"):
        text = "".join(json.dumps(i, ensure_ascii=False) + "\n" for i in items[side])
        (out / f"{side}_items.jsonl").write_text(text)
        meta[f"{side}_items"] = len(items[side])
        meta[f"{side}_sha256"] = hashlib.sha256(text.encode()).hexdigest()
        meta[f"{side}_by_type_lang"] = dict(sorted(Counter(f"{i['type']}/{i['lang']}" for i in items[side]).items()))
    (out / "items_meta.json").write_text(json.dumps(meta, indent=1) + "\n")
    print(json.dumps({k: v for k, v in meta.items()}, indent=1))


if __name__ == "__main__":
    main()
