"""Z1: where the chain questions (compositional, inference) still fail once S is in (PLAN_Z1_chain.md). CPU, cached answers of plan B's reader, spent sets.
Every chain question that configuration S gets wrong or leaves empty falls into exactly one class, the first that applies:
  shape        the gold evidence is not a chain of two facts
  unsupported  SAFE's public check calls the question noisy
  goal         the question's goal (template, kinship rule) does not ask for the two gold relations
  form         the answer names the gold entity in another form (token containment either way)
  hop1 none    no value for the first gold relation at the start entity
  hop1 wrong   values, but none names the entity in between
  hop2 none    hop 1 right, and no fact with the second gold relation was read in the second paragraph about its entity
  hop2 wrong   the same, with values, but none is the gold answer
  join         both facts were read; the name from hop 1 does not lead to the entity of hop 2
  several      both facts were read and joined; the answer is empty or another one (a second value competes)
"Names": token containment, or equal to a Wikidata alias. The entity in between is known by its gold names and its paragraph's title.
Beside the class (description): hop2_right = the second fact is read right although hop 1 fails; place_pair = the wrong value and an accepted answer stand side by side in the
paragraph, "Del Norte, Colorado"; planB = is plan B's cached answer to the failing hop right (None: never asked).
usage: chain_errors.py DEV R3R BASE RT NAME MODEL_DIR CACHE OUT.json SAFE.txt IDS_DEV.json ID_ALIASES.json"""
import collections
import json
import re
import sys
from pathlib import Path

SAFE, IDS, ALIAS = sys.argv[9:12]
sys.argv = sys.argv[:9]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ask_pipeline as P  # noqa: E402
L, Q, GT, S, AB = P.L, P.Q, P.GT, P.S, P.AB
OUT = P.OUT
tok = lambda s: set(Q.norm(s).split()) - L.STOPW  # noqa: E731


def names(v, forms):
    t = tok(v)
    return bool(t) and any((u := tok(f)) and (t <= u or u <= t) for f in forms)


def main():
    dev = {q["_id"]: q for q in json.load(open(P.DEVP))}
    R, B = L.jl(P.RP), L.jl(P.BP)
    order, rt, ask = list(R), L.Runtime(), P.Reader()
    ids = {q["_id"]: q for q in json.load(open(IDS)) if q["_id"] in dev}
    alias = {}
    for line in open(ALIAS):
        d = json.loads(line); alias[d["Q_id"]] = d["aliases"] + d["demonyms"]
    bad = {" ".join(x.split()) for x in open(SAFE) if x.strip()}
    pred, _n, _d, reads = P.run(rt, dev, L.merged(dev, R, B, None, order, P.F), order, "S", ask)
    rows = []
    for i in order:
        x, y = dev[i], ids[i]
        if x["type"] not in ("compositional", "inference") or pred[i]["em_alias"] == 1:
            continue
        ev, eid_ = x["evidences"], y["evidences_id"]
        p = pred[i]["pred"]
        sup = list(dict.fromkeys(t for t, _ in x["supporting_facts"]))
        title = dict(zip([q for q in y["entity_ids"].split("_") if q], sup))

        def classify():
            if len(ev) != 2 or len(eid_) != 2 or eid_[1][0] not in title:
                return "shape", {}
            if " ".join(x["question"].split()) in bad:
                return "unsupported", {}
            (s1, r1, o1), (s2, r2, _o2) = ev
            T2 = title[eid_[1][0]]
            mid = [o1, s2, T2] + alias.get(eid_[0][2], []) + alias.get(eid_[1][0], [])
            gold = rt.golds[i]
            titles = [t for t, _ in x["context"]]
            fev = L.bind_titles(S.anchor(reads[i]), titles, no_self=True)
            mg = rt.matcher(x["question"])
            gev = GT.skeleton(mg[0], GT.resolve(mg[1], fev)) if mg else None
            if gev is None:
                return "goal", {}
            rel = next((k for k in Q.KIN if k in x["question"].lower()), None) if x["type"] == "inference" else None
            chains = (AB.kin_chains(rt.kin[rel]) if rel in rt.kin else []) if rel else [tuple(r for _s, r, _o in gev)]
            if (r1, r2) not in chains:
                return "goal", {}
            if p and names(p, gold):
                return "form", {}
            nm = [e[0] for e in fev + gev] + [e[2] for e in fev + gev if e[1] in Q.ENTITY_RELS] + list(Q.GENDER.get(x["question"], {}))
            link, _ = L.link_checked(nm, fev, titles, weak_only=True)
            eid = lambda n: link.get(n) or n  # noqa: E731
            start = eid(gev[0][0])
            v1 = [o for s, r, o in fev if r == r1 and eid(s) == start]
            # facts of the second paragraph about its own entity, wherever the link went
            v2 = [o for rd in reads[i] if rd["title"] == T2 or rd["title"] in mid for s, r, o in rd["triples"] if r == r2 and (names(s, mid) or S.name_tokens(s) & S.name_tokens(T2))]
            ok2 = any(names(o, gold) for o in v2)
            ctx = {t: " ".join(z) for t, z in x["context"]}
            nt = " " + " ".join(re.sub(r"[^\w,]+", " ", ctx.get(T2, "").lower()).replace(",", " , ").split()) + " "
            flat = lambda z: " ".join(re.sub(r"[^\w]+", " ", z.lower()).split())  # noqa: E731
            pair = any(f" {flat(a)} , {flat(b)} " in nt for o in v2 for g in gold if flat(o) and flat(g) for a, b in ((o, g), (g, o)))

            def planb(rel_, t, good):
                a = ask.cache.get((P.ASK[rel_].format(P.entity(t)), ctx.get(t))) if rel_ in P.ASK else None
                return None if a is None else bool(a["answered"] and names(a["span"], good))
            T1 = title.get(eid_[0][0])
            info = {"hop1": v1, "hop2": v2, "hop2_right": ok2, "second_paragraph": T2, "place_pair": pair, "rel1": r1, "rel2": r2, "planB_hop1": planb(r1, T1, mid), "planB_hop2": planb(r2, T2, gold)}
            if not v1:
                return "hop1 none", info
            good = [o for o in v1 if names(o, mid)]
            if not good:
                return "hop1 wrong", info
            if not v2:
                return "hop2 none", info
            if not ok2:
                return "hop2 wrong", info
            second = {eid(s) for rd in reads[i] if rd["title"] == T2 for s, r, o in rd["triples"] if r == r2} | {eid(T2)}
            joined = any(eid(o) == e for o in good for e in second) or any(eid(s) in {eid(o) for o in good} for s, r, _o in fev if r == r2)
            return ("several" if joined else "join"), info

        c, info = classify()
        rows.append({"id": i, "set": P.NAME, "type": x["type"], "class": c, "question": x["question"], "gold": x["answer"], "pred": p, "evidences": ev} | info)
    json.dump(rows, open(OUT, "w"), indent=1, ensure_ascii=False)
    print(P.NAME, len(rows), dict(collections.Counter(r["class"] for r in rows)))


main()
