"""Examiner artifact for Z13, Z13-2 and Z13-2P (user decision 29.11.2026): pseudonymised item-level rows that the FROZEN scorers read
unchanged and score to byte-identical outputs.

  python3 z13_artifact_build.py Z13_TEST_DIR Z6_TEST_QUESTIONS Z13_2_DATA_DIR OUT_RESULTS_DIR [Z13_2P_DATA_DIR]

What is kept: ids (rewritten where they hold a name), types, languages, forms, every outcome field a scorer reads, counts, and
hashes of free text (raw replies, parsed answers), so identity of two strings is kept and their content is not.
What is replaced: every entity name (hosts, units, images, values, object ids) by a pseudonym. Host and image pseudonyms keep the
sort order of the original names, so the scorers' clustered bootstraps resample the same clusters in the same order.
What is dropped: question texts, answers, page texts, search scores, latency is kept (numbers only).
The mapping is never written. Each strand (Z13, Z13-2) has its own pseudonym space.
"""
import json
import re
import sys
from pathlib import Path


def jl(p):
    return [json.loads(x) for x in open(p)]


def wjl(p, rows):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


class Seq:
    """Sequential ids per distinct string: identity kept, content not recoverable. An unsalted hash of a low-entropy string
    (a host name in a known scheme, an OS string, a count) could be reversed by enumeration (coordinator review 29.11.2026),
    so no hash of internal text is written. Ids follow first appearance in a fixed file order."""

    def __init__(self):
        self.m = {}

    def __call__(self, s):
        if s not in self.m:
            self.m[s] = "t%06d" % (len(self.m) + 1)
        return self.m[s]


class Names:
    """Rank-preserving pseudonyms per class: build(class, strings) first, then get(class, s)."""

    def __init__(self):
        self.m, self.extra = {}, {}

    def build(self, cls, strings, fmt):
        for k, s in enumerate(sorted(set(strings))):
            self.m[(cls, s)] = fmt % (k + 1)

    def get(self, cls, s):
        if s is None:
            return None
        if (cls, s) in self.m:
            return self.m[(cls, s)]
        key = ("x", s)
        if key not in self.extra:
            self.extra[key] = "x%04d" % (len(self.extra) + 1)
        return self.extra[key]

    def any(self, s, order=("host", "image", "unit", "val")):
        for c in order:
            if (c, s) in self.m:
                return self.m[(c, s)]
        return self.get("x", s)

    def quoted(self, text, order=("host", "image", "unit", "val")):
        return re.sub(r'"([^"]*)"', lambda m: '"' + self.any(m.group(1), order) + '"', text)


# ---------------------------------------------------------------- Z13
def z13(test_dir, questions, out):
    T = Path(test_dir)
    qs = jl(questions)
    srch = jl(T / "test_z6.jsonl")
    rows = {a: jl(T / f) for a, f in (("z", "test_z.jsonl"), ("u", "test_u.jsonl"), ("rep", "test_z_repeat20.jsonl"))}
    N = Names()
    short = lambda f: f.split(".")[0]  # noqa: E731
    vms = sorted({q["vm"] for q in qs})
    N.build("vmfqdn", vms, "vm%03d.example.org")
    vm_tok = {short(v): N.get("vmfqdn", v).split(".")[0] for v in vms}
    hosts = {short(q["node"]) for q in qs}
    vals, objs = set(), set()
    for q in qs:
        objs |= set(q["gold"])
    for r in srch:
        objs |= set(r.get("ranked") or [])
        for p in r.get("plan") or []:
            objs |= {p["anchor"], *p["hops"]}
            hosts.add(p["word"])
    for rr in rows.values():
        for r in rr:
            for c in ("k4", "all"):
                for w in (r.get(c) or {}).get("why") or []:
                    vals.add(w[0])
                    objs |= {w[1], w[2]}
                for v in (r.get(c) or {}).get("answer") or []:
                    vals.add(v)
    N.build("host", hosts - set(vm_tok), "h%04d")
    N.build("val", vals, "val%04d")
    N.build("obj", objs - {"none"}, "obj%05d")
    name = lambda s: vm_tok.get(s) or N.any(s, ("host", "val"))  # noqa: E731
    obj = lambda o: o if o == "none" else N.get("obj", o)  # noqa: E731
    qid = lambda i: (lambda p: ":".join([p[0], name(p[1]), *p[2:]]))(i.split(":"))  # noqa: E731
    out_q = [{"id": qid(q["id"]), "vm": N.get("vmfqdn", q["vm"]), "node": name(short(q["node"])) + ".example.org",
              "relation": q["relation"], "lang": q["lang"], "gold": [obj(o) for o in q["gold"]]} for q in qs]
    out_s = [{"id": qid(r["id"]), "valid": r.get("valid"), "ranked": [obj(o) for o in r.get("ranked") or []],
              "plan": [{"word": name(p["word"]), "anchor": obj(p["anchor"]), "hops": [obj(o) for o in p["hops"]]}
                       for p in r.get("plan") or []]} for r in srch]

    def cut(c):
        if c is None:
            return None
        o = {"state": c.get("state"), "score": c.get("score"),
             "missing": [re.sub(r'"([^"]*)"', lambda m: '"' + name(m.group(1)) + '"', x) for x in c.get("missing") or []],
             "why": [[N.get("val", w[0]), obj(w[1]), obj(w[2])] for w in c.get("why") or []]}
        if c.get("answer") is not None:
            o["answer"] = [N.get("val", v) for v in c["answer"]]
        return o

    def goal(g):
        return None if g is None else [g[0], g[1], name(g[2])]
    for a, rr in rows.items():
        wjl(Path(out) / "z13" / f"{a}.jsonl",
            [{"id": qid(r["id"]), "arm": r.get("arm"), "relation": r.get("relation"), "lang": r.get("lang"),
              "ref_n": r.get("ref_n"), "valid": r.get("valid"),
              "rounds": [{"format_exact": x["format_exact"]} if "format_exact" in x else {} for x in r.get("rounds") or []],
              "goal": goal(r.get("goal")), "goal_first": goal(r.get("goal_first")), "goal_right": r.get("goal_right"),
              "goal_right_first": r.get("goal_right_first"), "final_error": "error" if r.get("final_error") else None,
              "k4": cut(r.get("k4")), "all": cut(r.get("all"))} for r in rr])
    wjl(Path(out) / "z13" / "questions.jsonl", out_q)
    wjl(Path(out) / "z13" / "searches.jsonl", out_s)
    return {"questions": len(out_q), "vms": len(vms), "unmapped_names": len(N.extra)}


# ---------------------------------------------------------------- Z13-2
S_FILES = ("test_s", "test_s_unres", "test_o", "test_omin", "test_s_small", "test_s_rep1", "test_s_rep2", "test_s_rep3",
           "test_s_rep3_procA")
R_FILES = ("test_rf", "test_rk", "test_rf_small", "test_rf_rep1", "test_rk_rep1", "test_rf_rep2", "test_rk_rep2", "test_rf_rep3",
           "test_rk_rep3")
HOST_ARGS, HOST_ANSWER = ("node", "host", "guest"), ("absent_unit", "with_image")


def z13_2_names(items):
    """The Z13-2 pseudonym space; Z13-2P asks the same items, so it uses the same space."""
    N = Names()
    hosts, units, images, vals = set(), set(), set(), set()
    for it in items:
        for k, v in it["args"].items():
            (hosts if k in HOST_ARGS else units if k == "unit" else images).add(v)
        a = it["reference"].get("answer")
        if isinstance(a, list):
            (hosts if it["type"] in HOST_ANSWER else vals).update(a)
    N.build("host", hosts, "h%04d")
    N.build("unit", units, "u%04d")
    N.build("image", images, "img%04d")
    N.build("val", vals, "os%03d")
    return N


def g_of(N):
    return lambda goal: None if goal is None else [goal[0], *[None if x is None else N.any(x) for x in goal[1:]]]


def s_row(N, r, extra=False):
    g = g_of(N)
    res = r.get("result") or {}
    row = {"id": r["id"], "valid": r.get("valid"), "score": r.get("score"), "goal": g(r.get("goal")),
           "goal_right": r.get("goal_right"), "goal_right_first": r.get("goal_right_first"),
           "rounds": len(r.get("rounds") or []),
           "result": {"state": res.get("state"),
                      "needs": [N.quoted(x) if isinstance(x, str) else x for x in res.get("needs") or []]
                      if res.get("needs") else res.get("needs")}}
    if extra:   # Z13-2P only: the first round's goal and every round's check code (fixed codes such as count_of_a_non_node)
        rr = r.get("rounds") or []
        row["goal_first"] = g(rr[0].get("goal")) if rr else None
        row["round_errors"] = [x.get("error") for x in rr]
    return row


def r_row(seq, r, typ):
    return {"id": r["id"], "type": typ, "arm": r.get("arm"), "valid": r.get("valid"),
            "score": r.get("score"), "truncated": r.get("truncated"), "pages": r.get("pages"),
            "pages_kept": r.get("pages_kept"),
            "rounds": [{"reply": seq(x.get("reply") or ""), "finish": x.get("finish"), "s": x.get("s"),
                        "prompt_tokens": x.get("prompt_tokens")} for x in r.get("rounds") or []],
            "parsed": None if r.get("parsed") is None else seq("parsed:" + json.dumps(r["parsed"], sort_keys=True))}


def z13_2(data_dir, out):
    D = Path(data_dir)
    items = jl(D / "items/test_items.jsonl")
    srows = {f: jl(D / "test" / f"{f}.jsonl") for f in S_FILES}
    rrows = {f: jl(D / "test" / f"{f}.jsonl") for f in R_FILES}
    N = z13_2_names(items)
    g = g_of(N)
    by_type = {it["id"]: it["type"] for it in items}

    def ref(it):
        r = dict(it["reference"])
        a = r.get("answer")
        if isinstance(a, list):     # element by element; the pseudonyms keep the order, so a sorted list stays sorted
            r["answer"] = [N.get("host" if it["type"] in HOST_ANSWER else "val", x) for x in a]
        return r

    out_items = [{"id": it["id"], "type": it["type"], "lang": it["lang"], "form": it["form"],
                  "args": {k: N.get("host" if k in HOST_ARGS else "unit" if k == "unit" else "image", v)
                           for k, v in it["args"].items()},
                  "goal": g(it["goal"]), "anchor": "|".join(N.any(x) for x in it["anchor"].split("|")), "side": it["side"],
                  "reference": ref(it)} for it in items]
    wjl(Path(out) / "z13_2" / "test_items.jsonl", out_items)
    rep_ids = [json.loads(x)["id"] for x in open(D / "test/test_repeat_items.jsonl")]
    wjl(Path(out) / "z13_2" / "test_repeat_items.jsonl", [{"id": i} for i in rep_ids])
    for f, rr in srows.items():
        wjl(Path(out) / "z13_2" / f"{f}.jsonl", [s_row(N, r) for r in rr])
    seq = Seq()
    for f, rr in rrows.items():
        wjl(Path(out) / "z13_2" / f"{f}.jsonl", [r_row(seq, r, by_type.get(r["id"])) for r in rr])
    return {"items": len(out_items), "unmapped_names": len(N.extra)}


# ---------------------------------------------------------------- Z13-2P (PREREG_Z13_2P; same items, same pseudonym space)
P_S_FILES = ("test_s_t", "test_s_p1", "test_s_p2", "test_s_small_p1", "test_s_small_p2")
P_R_FILES = ("test_rf_t", "test_rf_p1", "test_rf_p2", "test_rf_small_p1", "test_rf_small_p2")


def z13_2p(data_dir, data_dir_2p, out):
    """Question texts, cards and card ids are dropped; a level file keeps only which items it asks (the scorer reads its ids)."""
    D, P = Path(data_dir), Path(data_dir_2p)
    items = jl(D / "items/test_items.jsonl")
    N = z13_2_names(items)
    by_type = {it["id"]: it["type"] for it in items}
    for lv in ("p1", "p2"):
        wjl(Path(out) / "z13_2p" / f"test_items_{lv}.jsonl",
            [{"id": r["id"], "type": r["type"], "lang": r["lang"], "form": r["form"], "level": r["z13_2p"]["level"]}
             for r in jl(P / "test" / f"test_items_{lv}.jsonl")])
    for f in P_S_FILES:
        wjl(Path(out) / "z13_2p" / f"{f}.jsonl", [s_row(N, r, extra=True) for r in jl(P / "test/arms" / f"{f}.jsonl")])
    seq = Seq()
    for f in P_R_FILES:
        wjl(Path(out) / "z13_2p" / f"{f}.jsonl", [r_row(seq, r, by_type.get(r["id"])) for r in jl(P / "test/arms" / f"{f}.jsonl")])
    return {"items": len(items), "unmapped_names": len(N.extra)}


if __name__ == "__main__":
    z13_dir, z6q, z13_2_dir, out = sys.argv[1:5]
    rep = {"z13": z13(z13_dir, z6q, out), "z13_2": z13_2(z13_2_dir, out)}
    if len(sys.argv) > 5:   # optional: Z13_2P_DATA_DIR
        rep["z13_2p"] = z13_2p(z13_2_dir, sys.argv[5], out)
    print(json.dumps(rep))
