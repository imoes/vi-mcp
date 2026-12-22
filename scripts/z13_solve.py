"""Z13 solver path (PREREG_Z13 §4): candidate facts in the fixed vocabulary → clingo (scripts/z13_rules.lp) → one named state.

Library:
  Kb(path)                       inventory facts (vi-facts kb.lp form: kb/3, kb_src/3, kb_ip/2, kb_guest/5) indexed by page object
  Kb.facts(candidates)           the vocabulary facts of the candidate pages (page/2, short/2, attr/4, ip/3, guest/3) + refusals
  solve(facts, goal)             {"state", "answer", "why", "missing", "type_error", "stats"}; goal = (rel, "host_of"|"self", short)
                                 or None (no goal)
Command (development check, oracle goal — must reproduce scripts/z13_feasibility.py):
  python3 scripts/z13_solve.py oracle --questions Q --searches S --kb KB --out OUT.json
"""
import argparse
import hashlib
import json
import re
import time
from collections import Counter, defaultdict
from pathlib import Path

import clingo

RULES = Path(__file__).with_name("z13_rules.lp")
FACT = re.compile(r'^(kb|kb_src|kb_ip|kb_guest)\((.*)\)\.$')
KEYS = ("os", "gateway", "type", "pve_role", "pve_host", "it_site")
RELATIONS = ("os", "gateway", "ip", "type", "pve_role", "pve_host", "it_site")
STATES = ("answered", "contradiction", "unknown_host", "unknown_entity", "unknown_attr", "no_goal")


def q(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)  # a clingo string literal (same escaping as vi-facts quote)


class Kb:
    def __init__(self, path):
        self.by_page = defaultdict(list)   # object id -> fact strings (vocabulary)
        self.host_of = {}
        rows = defaultdict(list)
        for line in Path(path).read_text().splitlines():
            m = FACT.match(line.strip())
            if m:
                rows[m.group(1)].append(json.loads("[" + m.group(2) + "]"))
        self.refused = Counter()
        for h, o, _c in rows["kb_src"]:
            self.host_of[o] = h
        page_of = {h: o for o, h in self.host_of.items()}
        for h, k, v in rows["kb"]:
            if k in KEYS and h in page_of:
                self.by_page[page_of[h]].append(f"attr({q(h)},{q(k)},{q(v)},{q(page_of[h])}).")
            else:
                self.refused[f"kb_key_{k}" if k not in KEYS else "kb_without_page"] += 1
        for h, v in rows["kb_ip"]:
            self.by_page[page_of[h]].append(f"ip({q(h)},{q(v)},{q(page_of[h])}).")
        for n, _vmid, _typ, g, _state in rows["kb_guest"]:
            self.by_page[page_of[n]].append(f"guest({q(n)},{q(g)},{q(page_of[n])}).")
        for o, h in self.host_of.items():
            self.by_page[o] += [f"page({q(o)},{q(h)}).", f"short({q(h)},{q(h.split('.')[0])})."]

    def known_names(self) -> frozenset:
        """Every short name of the store: page hosts and guest-table rows (the goal translator's gazetteer)."""
        if not hasattr(self, "_known"):
            names = {h.split(".")[0] for h in self.host_of.values()}
            for fl in self.by_page.values():
                names |= {json.loads("[" + f[6:-2] + "]")[1] for f in fl if f.startswith("guest(")}
            self._known = frozenset(names)
        return self._known

    def facts(self, candidates) -> list[str]:
        out = []
        for o in dict.fromkeys(candidates):
            out += self.by_page.get(o, [])
        return out

    def entities(self, candidates) -> list[str]:
        """Short names the goal may name: candidate page hosts and the guests their tables list (input-dependent grammar)."""
        names = []
        for o in dict.fromkeys(candidates):
            if o in self.host_of:
                names.append(self.host_of[o].split(".")[0])
            names += [json.loads("[" + f[6:-2] + "]")[1] for f in self.by_page.get(o, []) if f.startswith("guest(")]
        return list(dict.fromkeys(names))


def goal_fact(goal) -> str:
    if goal is None:
        return "goal_none."
    rel, mode, short = goal
    if rel not in RELATIONS or mode not in ("host_of", "self"):
        raise ValueError(f"goal outside the vocabulary: {goal!r}")
    return f"goal({q(rel)},{mode},{q(short)})."


def solve(facts, goal) -> dict:
    ctl = clingo.Control(["--warn=none"])
    ctl.load(str(RULES))
    ctl.add("base", [], "\n".join(facts) + "\n" + goal_fact(goal))
    t = time.perf_counter()
    ctl.ground([("base", [])])
    tg = time.perf_counter() - t
    models = []
    ctl.solve(on_model=lambda m: models.append([str(s) for s in m.symbols(shown=True)]))
    ts = time.perf_counter() - t - tg
    if len(models) != 1:
        return {"state": "invalid", "reason": f"{len(models)} answer sets (the rules are stratified: exactly 1 expected)"}
    syms = [clingo.parse_term(s) for s in models[0]]
    by = defaultdict(list)
    for s in syms:
        by[s.name].append(s)
    states = [s.arguments[0].name for s in by["st"]]
    if len(states) != 1:
        return {"state": "invalid", "reason": f"states {sorted(states)} (exactly one expected)"}
    return {"state": states[0],
            "answer": sorted(s.arguments[0].string for s in by["answer"]),
            "why": sorted([s.arguments[0].string, str(s.arguments[1]).strip('"'), s.arguments[2].string] for s in by["why"]),
            "missing": sorted(str(s.arguments[0]) for s in by["missing"]),
            "type_error": sorted(s.arguments[0].name for s in by["type_error"]),
            "stats": {"ground_s": round(tg, 4), "solve_s": round(ts, 4), "facts": len(facts),
                      "rules": int(ctl.statistics["problem"]["lp"]["rules"])}}


def reference(kb: Kb, node: str, rel: str) -> list[str]:
    """The relation's value(s) of the record's node over ALL inventory facts (PREREG_Z13 §5)."""
    page = next((o for o, h in kb.host_of.items() if h == node), None)
    if not page:
        return []
    key = "ip(" if rel == "ip" else "attr("
    vals = []
    for f in kb.by_page[page]:
        if f.startswith(key):
            a = json.loads("[" + f[len(key):-2] + "]")
            if rel == "ip" or a[1] == rel:
                vals.append(a[1] if rel == "ip" else a[2])
    return sorted(set(vals))


def score(res, ref) -> str:
    if res["state"] != "answered":
        return res["state"]
    return "right" if ref and res["answer"] == ref else "wrong"


def oracle(a):
    from z13_feasibility import place  # same directory
    kb = Kb(a.kb)
    qs = {r["id"]: r for r in map(json.loads, open(a.questions))}
    rows = [r for r in map(json.loads, open(a.searches)) if r.get("valid")]
    cuts = {"k4": 4, "k10": 10, "all": None}
    res, stats = {c: Counter() for c in cuts}, defaultdict(list)
    for r in rows:
        qq = qs[r["id"]]
        on = place(r["ranked"], r["plan"])
        ref = reference(kb, qq["node"], qq["relation"])
        for c, k in cuts.items():
            cand = on[:k] if k else on
            out = solve(kb.facts(cand), (qq["relation"], "host_of", qq["vm"].split(".")[0]))
            res[c][score(out, ref)] += 1
            res[c]["n"] += 1
            if "stats" in out:
                stats[c].append(out["stats"])
    summary = {c: {"ground_s_max": max(s["ground_s"] for s in v), "solve_s_max": max(s["solve_s"] for s in v),
                   "facts_max": max(s["facts"] for s in v), "rules_max": max(s["rules"] for s in v)} for c, v in stats.items()}
    sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()  # noqa: E731
    out = {"inputs": {"questions": sha(a.questions), "searches": sha(a.searches), "kb": sha(a.kb), "rules": sha(RULES),
                      "script": sha(__file__), "clingo": clingo.__version__},
           "refused": dict(kb.refused), "valid_rows": len(rows), "cuts": {c: dict(sorted(v.items())) for c, v in res.items()},
           "clingo_stats": summary}
    Path(a.out).write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    o = sub.add_parser("oracle")
    for x in ("questions", "searches", "kb", "out"):
        o.add_argument("--" + x, required=True)
    a = ap.parse_args(argv)
    {"oracle": oracle}[a.cmd](a)


if __name__ == "__main__":
    main()
