"""Z1 conversion levers (user decision 07.12.2026 "Alle vier"; lever 5 added by the coordinator after HANDREAD_Z1_readok.md).
DEVELOPMENT on the spent set fresh5 — every number this prints is a development number, never a test.

The frozen pipeline (reader_merge.pref, official_score.py `--title-anchor --tiebreak shortest`, q1_oracle.answer) is rebuilt in one
process from the frozen runtime's own modules; each lever is a switch. With every switch off, every per-question prediction must equal
the frozen per-question file (`selftest`) — otherwise no lever number counts.

Levers (all code; no model, no gold at answer time):
  L1  title-alias binding: a read name that equals no context title and joins none by q1_oracle.link's rule is rewritten to the one
      context title it matches by an alias rule — equal after a parenthetical is taken as its own form ("Gaius (Caligula)" ~
      "Caligula"; "Maria Alexandrovna (Marie of Hesse)" ~ "Marie of Hesse"), token subset with at least 2 name tokens on the smaller
      side and equal number/roman tokens, or difflib ratio >= 0.9 of the normalised forms. Two or more matching titles: unchanged.
  L2  conflict resolution: after the merge, for one subject (token-sharing group, as pref groups it) and one relation holding values
      that are not token-subset equivalent, the values whose object is not stated in their read paragraph are dropped, if at least
      one value is stated (stated_recall.stated). Otherwise unchanged.
  L3  merge losses: pref drops a secondary triple when the primary has the relation for a token-sharing subject; with L3 it is kept
      when its object is stated in its paragraph and none of the primary's values for that group is.
  B   conflict-checked linking: q1_oracle.link's fuzzy joins (token subset or Jaccard >= 0.75) are made one by one in the frozen order;
      a join is refused when the merged entity would hold two context titles that differ after normalisation, or when it adds a kin
      contradiction among the read father/mother/child/spouse/sibling facts (an entity related to itself, or two entities related by
      more than one of parent-of, child-of, spouse, sibling).
  C   bridge-end comparison: when the goal has a bridge relation, comparisons use only values of entities reached over the bridge,
      not the candidate's own values (COMPARE's reach(C,C) made the film itself a compared node).
  D   article before the lexicon: a value with a leading "the" is also looked up without it in the denote lexicon.
  v2, written after reading v1's losses (so tuned on fresh5 too):
  L1s L1, except that an object is never bound to the title of its own triple's subject (a binding must not relate an entity to itself)
  Bw  B, except that the kin check applies only to weak joins, where the shorter name has fewer than 3 name tokens; the two-titles rule
      always applies (a reader's wrong kin fact must not veto a long-name join)

usage: python -I z1_levers.py selftest W RT
       python -I z1_levers.py run W RT OUT.json      (every arm x the lever sets in SETS)
W = the step-1 work dir; RT = the frozen scorer runtime dir (its Python must have clingo).

The fresh-set test (PREREG_Z1_levers.md), with the frozen lever set FINAL = {L1s, Bw, C, D}:
       python -I z1_levers.py sample W6 RT           after the 0.6B reads: levered PREF on all questions -> W6/groups6.json (S =
                                                     levered-PREF-wrong + 100 levered-PREF-right, seed SEED_S) and
                                                     W6/teacher_order.json (S first, then the rest, sorted): the teacher's --ids
       python -I z1_levers.py score W6 RT OUT.json   after the teacher reads: mode, gate and descriptives of PREREG §5
W6 holds dev_fresh6_400.json, read_fresh6_r3r.jsonl, read_fresh6_base.jsonl and (for score) teacher8_P0.jsonl."""
import collections
import difflib
import json
import math
import os
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from stated_recall import stated  # noqa: E402

CMD, W, RT = sys.argv[1], Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()
OUT = sys.argv[4] if len(sys.argv) > 4 else None
sys.path.insert(0, str(RT))
sys.argv = [sys.argv[0], "--title-anchor", "--tiebreak", "shortest"]   # official_score reads its flags at import
_cwd = os.getcwd()
os.chdir(RT)
import goal_templates as GT  # noqa: E402
import official_score as S  # noqa: E402
import q1_oracle as Q  # noqa: E402
os.chdir(_cwd)

ARMS = {  # name: (teacher file or None, value-in-text filter, frozen per file)
    "PREF": (None, False, "pref/per_PREF.jsonl"),
    "8-P0 TFIRST": ("teacher8_P0.jsonl", False, "cells/8-P0_per_TFIRST.jsonl"),
    "8-P1 TFIRSTF": ("teacher8_P1.jsonl", True, "cells/8-P1_per_TFIRSTF.jsonl"),
    "L-P0 TFIRST": ("teacherL_P0.jsonl", False, "cells/L-P0_per_TFIRST.jsonl"),
    "L-P1 TFIRSTF": ("teacherL_P1.jsonl", True, "cells/L-P1_per_TFIRSTF.jsonl"),
}
SETS = [(), ("L1",), ("L2",), ("L3",), ("L2", "L3"), ("B",), ("L1", "B"), ("C",), ("D",), ("B", "C", "D"),
        ("L1", "L2", "L3"), ("L1", "B", "C", "D"), ("L1", "L3", "B", "C", "D"), ("L1", "L2", "L3", "B", "C", "D"),
        # v2 (written after reading the losses of v1; DEVELOPMENT): L1s = L1 that never binds an object to its own subject's title;
        # Bw = B whose kin check applies only to weak joins (the shorter name has fewer than 3 name tokens)
        ("L1s",), ("Bw",), ("L1s", "Bw"), ("Bw", "C", "D"), ("L1s", "Bw", "C", "D"), ("L1", "Bw", "C", "D"), ("L1s", "B", "C", "D")]
STOPW = {"of", "the", "and", "de", "von", "van", "der", "la", "y", "da", "di", "du", "le"}


def jl(p):
    return {json.loads(line)["id"]: json.loads(line) for line in open(p)}


def rnorm(s):                       # reader_merge.norm
    return re.sub(r"[^a-z0-9 ]", " ", s.lower()).split()


def para_of(q, title):
    ctx = {t: " ".join(x) for t, x in q["context"]}
    return ctx.get(title) or next((v for t, v in ctx.items() if Q.norm(t) == Q.norm(title)), "")


# ---------- merge (reader_merge.pref, + L3) and L2 ----------
def pref(a, b, q, F):
    have = [(set(rnorm(s)), p) for rd in a["reads"] for s, p, o in rd["triples"]]
    pstated = collections.defaultdict(bool)
    if "L3" in F:
        for rd in a["reads"]:
            para = para_of(q, rd["title"])
            for s, p, o in rd["triples"]:
                pstated[(frozenset(rnorm(s)), p)] |= stated(o, para)
    reads = list(a["reads"])
    for rd in b["reads"]:
        tr, para = [], para_of(q, rd["title"]) if "L3" in F else ""
        for s, p, o in rd["triples"]:
            hit = [s2 for s2, p2 in have if p == p2 and set(rnorm(s)) & s2]
            if hit and not ("L3" in F and stated(o, para) and not any(pstated[(frozenset(s2), p)] for s2 in hit)):
                continue
            tr.append([s, p, o])
        reads.append(dict(rd, triples=tr))
    return dict(a, reads=reads)


def equiv(o1, o2):
    a, b = set(Q.norm(o1).split()), set(Q.norm(o2).split())
    return bool(a) and bool(b) and (a <= b or b <= a)


def resolve_conflicts(r, q):
    """L2: per (subject group, relation) with non-equivalent values, keep the stated ones if any value is stated"""
    rows = [(k, n, rd["title"], s, p, o) for k, rd in enumerate(r["reads"]) for n, (s, p, o) in enumerate(rd["triples"])]
    drop = set()
    for i, (k, n, t, s, p, o) in enumerate(rows):
        grp = [x for x in rows if x[4] == p and set(rnorm(x[3])) & set(rnorm(s))]
        vals = [x[5] for x in grp]
        if all(equiv(v, vals[0]) for v in vals):
            continue
        st = {(x[0], x[1]): stated(x[5], para_of(q, x[2])) for x in grp}
        if any(st.values()) and not st[(k, n)]:
            drop.add((k, n))
    reads = [dict(rd, triples=[t for n, t in enumerate(rd["triples"]) if (k, n) not in drop]) for k, rd in enumerate(r["reads"])]
    return dict(r, reads=reads)


# ---------- L1 title-alias binding ----------
def alts(name):
    out = {Q.norm(name)}
    m = re.search(r"\(([^)]*)\)\s*$", name)
    if m:
        out.add(Q.norm(m.group(1)))
    return {a for a in out if a}


def marks(a):
    return {w for w in a.split() if any(ch.isdigit() for ch in w) or w in Q.ROMAN}


def alias_match(n, t):
    for a in alts(n):
        for b in alts(t):
            if a == b:
                return True
            if marks(a) != marks(b):
                continue
            ta, tb = set(a.split()) - STOPW, set(b.split()) - STOPW
            if min(len(ta), len(tb)) >= 2 and (ta <= tb or tb <= ta):
                return True
            if difflib.SequenceMatcher(None, a, b).ratio() >= 0.9:
                return True
    return False


def joins(a, b):
    """q1_oracle.link's pairwise join rule"""
    na, nb = Q.norm(a), Q.norm(b)
    if na == nb:
        return True
    ta, tb = set(na.split()), set(nb.split())
    if marks(na) != marks(nb):
        return False
    return bool(ta and tb and (len(ta & tb) / len(ta | tb) >= 0.75 or ta <= tb or tb <= ta))


def bind_titles(fev, titles, no_self=False):
    cache = {}

    def b(n):
        if n not in cache:
            if any(joins(n, t) for t in titles):
                cache[n] = n
            else:
                m = [t for t in titles if alias_match(n, t)]
                cache[n] = m[0] if len(m) == 1 else n
        return cache[n]
    out = []
    for s, r, o in fev:
        s2 = b(s)
        o2 = b(o) if r in Q.ENTITY_RELS else o
        if no_self and o2 != o and Q.norm(o2) == Q.norm(s2):      # L1s: a binding must not relate an entity to itself
            o2 = o
        out.append([s2, r, o2])
    return out


# ---------- B conflict-checked linking ----------
def kin_conflicts(kin, root):
    cls = collections.defaultdict(set)
    bad = 0
    for s, r, o in kin:
        u, v = root(s), root(o)
        if u == v:
            bad += 1; continue
        if r in ("father", "mother"):
            c = ("parent", v, u)
        elif r == "child":
            c = ("parent", u, v)
        else:
            c = (r,)
        cls[frozenset((u, v))].add(c)
    return bad + sum(len(c) - 1 for c in cls.values() if len(c) > 1)


def weak(a, b):
    """Bw: a join is weak when the shorter of the two names has fewer than 3 name tokens"""
    return min(len(set(Q.norm(a).split()) - STOPW), len(set(Q.norm(b).split()) - STOPW)) < 3


def link_checked(names, fev, titles, weak_only=False):
    ns = list(dict.fromkeys(names))
    parent = {n: n for n in ns}

    def root(x):
        while parent[x] != x:
            x = parent[x]
        return x
    tn = {Q.norm(t) for t in titles}
    kin = [(s, r, o) for s, r, o in fev if r in Q.BASE and s in parent and o in parent]
    fuzzy = False
    for i, a in enumerate(ns):
        for b in ns[i + 1:]:
            na, nb = Q.norm(a), Q.norm(b)
            if na == nb:
                parent[root(b)] = root(a); continue
            if not joins(a, b) or root(a) == root(b):
                continue
            ra, rb = root(a), root(b)
            members = {Q.norm(n) for n in ns if root(n) in (ra, rb)}
            if len(members & tn) > 1:
                continue
            before = kin_conflicts(kin, root)
            parent[rb] = ra
            if (not weak_only or weak(a, b)) and kin_conflicts(kin, root) > before:
                parent[rb] = rb; continue
            fuzzy = True
    ids = {}
    for n in ns:
        ids.setdefault(root(n), f"e{len(ids) + 1}")
    return {n: ids[root(n)] for n in ns}, fuzzy


# ---------- answer (q1_oracle.answer with switches B, C, D) ----------
COMPARE_C = Q.COMPARE.replace("reach(C,Y) :- reach(C,X), bridge(R), ev(X,R,Y).",
                              "reach(C,Y) :- reach(C,X), bridge(R), ev(X,R,Y).\nhasbridge :- bridge(_).\n"
                              "at(C,X) :- reach(C,X), not hasbridge.\nat(C,X) :- reach(C,X), hasbridge, X != C.\n#defined bridge/1.")
for _old, _new in (("val(C,V) :- not lifespan, not count, reach(C,X)", "val(C,V) :- not lifespan, not count, at(C,X)"),
                   ("val(C,L) :- lifespan, reach(C,X)", "val(C,L) :- lifespan, at(C,X)"),
                   ("reach(C1,X1), reach(C2,X2), attr(R), ev(X1,R,V1)", "at(C1,X1), at(C2,X2), attr(R), ev(X1,R,V1)"),
                   ("reach(C1,X1), reach(C2,X2), attr(R), ev(X1,R,_)", "at(C1,X1), at(C2,X2), attr(R), ev(X1,R,_)")):
    assert _old in COMPARE_C, _old
    COMPARE_C = COMPARE_C.replace(_old, _new)


def den_get(denote, v, F):
    d = denote.get(v, [])
    if not d and "D" in F:
        d = denote.get(re.sub(r"^the\s+", "", v, flags=re.I), [])
    return d


def answer(x, fev, gev, kin_prog, denote, F):
    typ = x["type"]
    gender = Q.GENDER.get(x["question"], {})
    names = [e[0] for e in fev + gev] + [e[2] for e in fev + gev if e[1] in Q.ENTITY_RELS] + list(gender)
    if "B" in F or "Bw" in F:
        ids, _fz = link_checked(names, fev, [t for t, _ in x["context"]], weak_only="Bw" in F)
    else:
        ids, _fz = Q.link(names)
    eid = lambda n: ids.get(n) or n  # noqa: E731
    q = Q.q
    facts = [f"ev({q(eid(s))},{q(r)},{q(eid(o))})." for s, r, o in fev]
    facts += [f"dv({q(eid(s))},{q(r)},{Q.day(o)})." for s, r, o in fev if Q.day(o) is not None and ("date" in r or r == "inception")]
    surface = {}
    for s, r, o in fev + gev:
        surface.setdefault(eid(s), s); surface.setdefault(eid(o), o)
    if typ == "compositional":
        if len(gev) != 2:
            return None
        prog = "\n".join(facts) + f"\nstart({q(eid(gev[0][0]))}).hop(1,{q(gev[0][1])}).hop(2,{q(gev[1][1])}).\n" + Q.CHAIN
        m = Q.solve(prog) or []
        return [surface.get(a, a) for a in (a[4:-1].strip('"') for a in m if a.startswith("ans("))]
    if typ == "inference":
        rel = next((k for k in Q.KIN if k in x["question"].lower()), None)
        if rel is None and len(gev) == 1:
            prog = "\n".join(facts) + f"\nstart({q(eid(gev[0][0]))}).hop(1,{q(gev[0][1])}).\nans(Y) :- start(E), hop(1,R), ev(E,R,Y).\n#show ans/1."
            m = Q.solve(prog) or []
            return [surface.get(a[4:-1].strip('"'), a[4:-1].strip('"')) for a in m if a.startswith("ans(")]
        if rel not in kin_prog:
            return None
        rows = [f"{r}({eid(s)}, {eid(o)})" for s, r, o in fev if r in Q.BASE] + [f"{g}({eid(n)})" for n, g in gender.items()]
        prog = kin_prog[rel]
        if ":-" in prog:
            got = frozenset(a.replace(" ", "") for a in (Q.solve("\n".join(r_.replace(" ", "") + "." for r_ in rows) + "\n" + prog + "\n#show target/2.") or []))
        else:
            got = Q.E.answers(prog, "\n".join(rows), {"target": 2}) or frozenset()
        subj = eid(gev[0][0])
        return [surface.get(a, a) for a in (a.split(",")[1].rstrip(")") for a in got if a.startswith(f"target({subj},"))]
    op, special = Q.operator(x["question"], [e[0] for e in gev])
    if op is None:
        return None
    objs = {eid(o) for _s, _r, o in gev}
    cands = list(dict.fromkeys(eid(s) for s, _r, _o in gev if eid(s) not in objs))
    bridges = {r for s, r, o in gev if eid(o) in {eid(s2) for s2, _r, _o in gev}}
    attrs = {r for _s, r, _o in gev} - bridges
    prog = "\n".join(facts) + "\n" + "".join(f"cand({q(c)})." for c in cands) + "".join(f"bridge({q(b)})." for b in bridges)
    vals = {o for _s, r, o in fev if r in attrs}
    prog += "".join(f"mean({q(v)},{Q.place_id(v)})." for v in vals)
    prog += "".join(f"mean({q(v)},{Q.place_id(p)})." for v in vals for p in den_get(denote, v, F))
    prog += "".join(f"attr({q(a)})." for a in attrs) + f"op({op})." + ("lifespan." if special == "lifespan" else "")
    prog += ("count." if special == "count" else "") + (COMPARE_C if "C" in F else Q.COMPARE)
    m = Q.solve(prog) or []
    if "yes" in m:
        return ["yes"]
    if "no" in m:
        return ["no"]
    return [surface.get(a[5:-1].strip('"'), a[5:-1]) for a in m if a.startswith("best(")]


# ---------- scoring (official_score.main, per question) ----------
class Runtime:
    def __init__(self):
        os.chdir(RT)
        self.dev = {x["_id"]: x for x in json.load(open("../q1data/dev.json"))}
        self.kin = Q.load_kin("kin_selected.jsonl")
        self.den = Q.load_denote("../q1data/denote2.jsonl", "typed")
        Q.load_gender("kin_inference_g2.json")
        self.matcher = GT.build(json.load(open("../q1data/train_sample_q1.json")))
        ans_id = {x["_id"]: x["answer_id"] for x in json.load(open("../ids/dev.json"))}
        al = {}
        for line in open("../ids/id_aliases.json"):
            r = json.loads(line); al[r["Q_id"]] = set(r["aliases"] + r["demonyms"])
        self.golds = {i: {x["answer"]} | al.get(ans_id.get(i), set()) for i, x in self.dev.items()}
        os.chdir(_cwd)

    def score(self, reads_by_id, order, F):
        Q.PLACES.clear()                       # a fresh scorer process per file, as in the frozen run
        out = {}
        for i in order:
            x = self.dev[i]
            fev = S.anchor(reads_by_id[i]["reads"])
            if "L1" in F or "L1s" in F:
                fev = bind_titles(fev, [t for t, _ in x["context"]], no_self="L1s" in F)
            mg = self.matcher(x["question"])
            goal = GT.skeleton(mg[0], GT.resolve(mg[1], fev)) if mg else None
            pred = (answer(x, fev, goal, self.kin, self.den, F) if goal is not None else None) or []
            if len(pred) > 1:
                s = min(pred, key=lambda v: len(Q.norm(v)))
                if all(Q.norm(s) in Q.norm(v) for v in pred):
                    pred = [s]
            p = pred[0] if len(pred) == 1 else ""
            out[i] = {"pred": p, "em_alias": max(float(S.normalize_answer(p) == S.normalize_answer(g)) for g in self.golds[i])}
        return out


def build_reads(arm, F, dev5, R, B, T, ids):
    t_file, filt, _ = ARMS[arm]
    out = {}
    for i in ids:
        q = dev5[i]
        if t_file is None:
            r = pref(R[i], B[i], q, F)
        else:
            t = T[i]
            if filt:
                t = dict(t, reads=[dict(rd, triples=[tr for tr in rd["triples"] if stated(tr[2], para_of(q, rd["title"]))]) for rd in t["reads"]])
            r = pref(pref(t, R[i], q, F), B[i], q, F)
        out[i] = resolve_conflicts(r, q) if "L2" in F else r
    return out


# ---------- the fresh-set test (PREREG_Z1_levers.md) ----------
FINAL = ("L1s", "Bw", "C", "D")
SEED_S = "q1-fresh6-S-2026-12-07"
COMPLETE_MIN, EM_MIN, HARM_MAX = 0.95, 0.80, 3.0
EMPTY = {"reads": []}


def mcnemar_one_sided(gained, lost):
    """exact sign test on the discordant questions: P(X >= gained | n = gained + lost, p = 1/2)"""
    n = gained + lost
    return sum(math.comb(n, k) for k in range(gained, n + 1)) / 2 ** n if n else 1.0


def fresh_inputs(w):
    dev6 = {q["_id"]: q for q in json.load(open(w / "dev_fresh6_400.json"))}
    R, B = jl(w / "read_fresh6_r3r.jsonl"), jl(w / "read_fresh6_base.jsonl")
    ids = sorted(dev6)
    order_r = [i for i in R if i in dev6] + [i for i in ids if i not in R]       # the frozen pipeline scores in the reads file order
    return dev6, R, B, ids, order_r


def merged(dev6, R, B, T, order, F):
    out = {}
    for i in order:
        q, r, b = dev6[i], R.get(i, EMPTY), B.get(i, EMPTY)
        out[i] = pref(r, b, q, F) if T is None else pref(pref(T.get(i, EMPTY), r, q, F), b, q, F)
    return out


def cmd_sample(w):
    dev6, R, B, ids, order_r = fresh_inputs(w)
    rt = Runtime()
    sc = rt.score(merged(dev6, R, B, None, order_r, set(FINAL)), order_r, set(FINAL))
    unread = {i for i in ids if i not in R or i not in B}
    wrong = sorted(i for i in ids if sc[i]["em_alias"] != 1 or i in unread)
    right_all = sorted(i for i in ids if i not in set(wrong))
    right = sorted(random.Random(SEED_S).sample(right_all, min(100, len(right_all))))
    s_ids = wrong + right
    json.dump({"wrong": wrong, "right": right, "levered_pref_right": len(right_all), "n": len(ids)}, open(w / "groups6.json", "w"))
    json.dump(s_ids + sorted(set(ids) - set(s_ids)), open(w / "teacher_order.json", "w"))
    print(json.dumps({"n": len(ids), "r3r_read": len(set(R) & set(ids)), "base_read": len(set(B) & set(ids)),
                      "levered_pref_right": len(right_all), "S_wrong": len(wrong), "S_right": len(right)}))


def cmd_score(w, out_p):
    dev6, R, B, ids, order_r = fresh_inputs(w)
    T = jl(w / "teacher8_P0.jsonl")
    n = len(ids)
    groups = json.load(open(w / "groups6.json"))
    s_ids = groups["wrong"] + groups["right"]
    comp = {"r3r": len(set(R) & set(ids)) / n, "base": len(set(B) & set(ids)) / n, "teacher_all": len(set(T) & set(ids)) / n,
            "teacher_S": len(set(T) & set(s_ids)) / len(s_ids)}
    if min(comp["r3r"], comp["base"]) < COMPLETE_MIN:
        mode = "UNDETERMINED"
    elif comp["teacher_all"] >= COMPLETE_MIN:
        mode = "measured"
    elif comp["teacher_S"] >= COMPLETE_MIN:
        mode = "estimator"
    else:
        mode = "UNDETERMINED"
    unread = {i for i in ids if i not in R or i not in B}
    order_t = [i for i in T if i in dev6] + [i for i in ids if i not in T]
    rt = Runtime()
    res = {"utc_note": "times from the caller's log", "completeness": comp, "mode": mode, "final": list(FINAL), "arms": {}}
    sc = {}
    for F in ((), FINAL):
        key = "+".join(F) or "none"
        sc[("PREF", key)] = rt.score(merged(dev6, R, B, None, order_r, set(F)), order_r, set(F))
        sc[("TFIRST", key)] = rt.score(merged(dev6, R, B, T, order_t, set(F)), order_t, set(F))
    for (arm, key), s in sc.items():
        ok = {i for i in ids if s[i]["em_alias"] == 1 and i not in unread and (arm == "PREF" or i in T)}
        res["arms"].setdefault(arm, {})[key] = {"right": len(ok), "em": round(len(ok) / n, 4),
                                                 "by_type": {t: sum(1 for i in ok if dev6[i]["type"] == t) for t in sorted({q["type"] for q in dev6.values()})}}
    for arm in ("PREF", "TFIRST"):
        b = {i for i in ids if sc[(arm, "none")][i]["em_alias"] == 1 and i not in unread and (arm == "PREF" or i in T)}
        l = {i for i in ids if sc[(arm, "+".join(FINAL))][i]["em_alias"] == 1 and i not in unread and (arm == "PREF" or i in T)}
        g, lo = sorted(l - b), sorted(b - l)
        res["arms"][arm]["lever_effect"] = {"gained": len(g), "lost": len(lo), "gained_ids": g, "lost_ids": lo,
                                             "lost_per_100_unlevered_right": round(100 * len(lo) / max(1, len(b)), 2),
                                             "mcnemar_one_sided_p": round(mcnemar_one_sided(len(g), len(lo)), 6)}
    lev = "+".join(FINAL)
    if mode == "measured":
        em = res["arms"]["TFIRST"][lev]["em"]
        harm = res["arms"]["TFIRST"]["lever_effect"]["lost_per_100_unlevered_right"]
        res["primary"] = {"em": em, "lever_harm_per_100": harm}
    elif mode == "estimator":
        s_read = [i for i in s_ids if i in T]
        wr = [i for i in groups["wrong"] if i in T]; rr = [i for i in groups["right"] if i in T]
        lt = sc[("TFIRST", lev)]; ut = sc[("TFIRST", "none")]
        gain = sum(lt[i]["em_alias"] == 1 for i in wr); kept = sum(lt[i]["em_alias"] == 1 for i in rr)
        harm_rate = (len(rr) - kept) / len(rr)
        p_right = groups["levered_pref_right"]
        em = (p_right + gain / len(wr) * len(groups["wrong"]) - harm_rate * p_right) / n
        b = [i for i in s_read if ut[i]["em_alias"] == 1]
        lost = [i for i in b if lt[i]["em_alias"] != 1]
        harm = max(100 * harm_rate, 100 * len(lost) / max(1, len(b)))
        res["primary"] = {"estimated_em": round(em, 4), "gain": gain, "wrong_read": len(wr), "kept": kept, "right_read": len(rr),
                          "harm_vs_pref_per_100": round(100 * harm_rate, 2), "lever_harm_per_100": round(100 * len(lost) / max(1, len(b)), 2)}
        em = round(em, 4)
    if mode == "UNDETERMINED":
        res["outcome"] = "UNDETERMINED"
    elif em >= EM_MIN and harm <= HARM_MAX:
        res["outcome"] = "PASS"
    elif em >= EM_MIN:
        res["outcome"] = "FAIL-HARM"
    else:
        res["outcome"] = "FAIL"
    json.dump(res, open(out_p, "w"), indent=1)
    print(json.dumps({k: res[k] for k in ("completeness", "mode", "outcome")} | {"primary": res.get("primary")}, indent=1))


def main():
    dev5 = {q["_id"]: q for q in json.load(open(W / "dev_fresh5_400.json"))}
    R, B = jl(W / "read_fresh5_r3r.jsonl"), jl(W / "read_fresh5_base.jsonl")
    groups = json.load(open(W / "pref/groups.json"))
    rt = Runtime()
    order400 = list(jl(W / "pref/per_PREF.jsonl"))
    sets = [()] if CMD == "selftest" else SETS
    res = {"note": "DEVELOPMENT on spent fresh5", "arms": {}}
    base = {}
    for arm, (t_file, _f, per_file) in ARMS.items():
        T = jl(W / t_file) if t_file else None
        frozen = jl(W / per_file)
        order = list(frozen)
        for F in sets:
            reads = build_reads(arm, set(F), dev5, R, B, T, order)
            sc = rt.score(reads, order, set(F))
            key = "+".join(F) or "none"
            if not F:
                diff = [i for i in order if sc[i]["pred"] != frozen[i]["pred"] or sc[i]["em_alias"] != frozen[i]["em_alias"]]
                res["arms"].setdefault(arm, {})["selftest"] = {"n": len(order), "differ": len(diff), "first": diff[:5]}
                base[arm] = sc
            b = base[arm]
            gained = sorted(i for i in order if sc[i]["em_alias"] == 1 and b[i]["em_alias"] != 1)
            lost = sorted(i for i in order if sc[i]["em_alias"] != 1 and b[i]["em_alias"] == 1)
            row = {"right": sum(sc[i]["em_alias"] == 1 for i in order), "n": len(order), "gained": len(gained), "lost": len(lost),
                   "gained_ids": gained, "lost_ids": lost}
            if t_file:
                wr = [i for i in groups["wrong"] if i in sc]; rr = [i for i in groups["right"] if i in sc]
                gain = sum(sc[i]["em_alias"] == 1 for i in wr); kept = sum(sc[i]["em_alias"] == 1 for i in rr)
                harm = (len(rr) - kept) / len(rr)
                p_right = len(order400) - len(groups["wrong"])
                row |= {"gain_of_wrong": gain, "kept_of_right": kept,
                        "estimated_em": round((p_right + gain / len(wr) * len(groups["wrong"]) - harm * p_right) / len(order400), 4)}
            else:
                row["em"] = round(row["right"] / row["n"], 4)
            res["arms"][arm][key] = row
            print(arm, key, {k: v for k, v in row.items() if not k.endswith("_ids")}, flush=True)
    if CMD == "selftest":
        print(json.dumps({a: v["selftest"] for a, v in res["arms"].items()}, indent=1))
    if OUT:
        json.dump(res, open(OUT, "w"), indent=1)


if __name__ == "__main__":
    if CMD in ("selftest", "run"):
        main()
    elif CMD == "sample":
        cmd_sample(W)
    elif CMD == "score":
        cmd_score(W, OUT)
    else:
        print(__doc__); sys.exit(2)
