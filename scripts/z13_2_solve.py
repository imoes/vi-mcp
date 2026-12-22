"""Z13-2 solver path (PREREG_Z13_2 §4): goal → clingo over the facts of the pages at hand → the rules name what they miss →
the fetcher gets it without a model → again, for at most CAP rounds.

Library:
  Pages(db)                       the inventory pages' stored text from a copy (opened mode=ro), for the mention search and the
                                  readers; or Pages.from_dict({object: text}) in tests
  solve(facts, goal)              one clingo call → {"state", "needs", "answer", "coverage", "truncated", "type_error", "stats"}
  run(kb, pages, cands, goal)     the fetch loop → the final result plus "rounds", "fetched" and the final page list ("pages")
  score(item, res, ref)           right | wrong | the named state
Goals are tuples (type, a, b) as in z13_2_rules.lp, or None for goal_none.
"""
import json
import re
import sqlite3
import time
from collections import defaultdict
from pathlib import Path

import clingo

from z13_2_kb import Kb2, q

RULES = Path(__file__).with_name("z13_2_rules.lp")
CAP = 3            # fetch rounds (PREREG_Z13_2 §4 step 3)
MENTION_MAX = 50   # pages per mention search
TYPES = ("count_guests", "count_stopped", "count_containers", "absent_unit", "with_image", "agree", "node_os")


class Pages:
    def __init__(self, texts: dict):
        self.text = texts

    @classmethod
    def from_db(cls, db):
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        try:
            rows = con.execute(
                "select o.id, json_extract(o.data, '$.content') from object o join tag t on t.object_id = o.id "
                "where t.tag = 'label:kb-inventar' and o.mode not in ('archiv', 'archive', 'quarantaene', 'quarantine') "
                "order by o.id").fetchall()
        finally:
            con.close()
        return cls({o: c or "" for o, c in rows})

    def mention(self, term: str):
        """Inventory pages whose text names TERM as a whole word (case-insensitive), in object-id order; (pages, truncated)."""
        pat = re.compile(r"(?<![A-Za-z0-9_-])" + re.escape(term) + r"(?![A-Za-z0-9_-])", re.I)
        hits = [o for o in sorted(self.text) if pat.search(self.text[o])]
        return hits[:MENTION_MAX], len(hits) > MENTION_MAX


def goal_facts(goal) -> str:
    if goal is None:
        return "goal_none."
    t, a, b = goal
    if t not in TYPES:
        raise ValueError(f"goal outside the vocabulary: {goal!r}")
    return f"goal({t},{q(a)},{q(b) if b is not None else 'none'})."


def solve(facts, goal) -> dict:
    ctl = clingo.Control(["--warn=none"])
    ctl.load(str(RULES))
    ctl.add("base", [], "\n".join(facts) + "\n" + goal_facts(goal))
    t = time.perf_counter()
    ctl.ground([("base", [])])
    tg = time.perf_counter() - t
    models = []
    ctl.solve(on_model=lambda m: models.append(list(m.symbols(shown=True))))
    ts = time.perf_counter() - t - tg
    if len(models) != 1:
        return {"state": "invalid", "reason": f"{len(models)} answer sets"}
    by = defaultdict(list)
    for s in models[0]:
        by[s.name].append(s)
    states = sorted(s.arguments[0].name for s in by["st"])
    if len(states) != 1:
        return {"state": "invalid", "reason": f"states {states}"}
    needs = sorted((s.arguments[0].name, s.arguments[0].arguments[0].string) for s in by["need"])
    ans = None
    if by["answer_n"]:
        ans = by["answer_n"][0].arguments[0].number
    elif by["answer_label"]:
        ans = by["answer_label"][0].arguments[0].name
    elif states[0] == "answered" and goal and goal[0] in ("absent_unit", "with_image", "node_os"):
        ans = sorted(s.arguments[0].string for s in by["answer_set"])
    return {"state": states[0], "needs": needs, "answer": ans,
            "coverage": {s.arguments[0].name: s.arguments[1].number for s in by["cov"]},
            "truncated": sorted(s.arguments[0].string for s in by["truncated_search"]),
            "type_error": sorted(s.arguments[0].name for s in by["type_error"]),
            "stats": {"ground_s": round(tg, 4), "solve_s": round(ts, 4), "facts": len(facts),
                      "rules": int(ctl.statistics["problem"]["lp"]["rules"])}}


def run(kb: Kb2, pages: Pages, cands, goal, cap=CAP) -> dict:
    have = list(dict.fromkeys(o for o in cands if o in kb.by_page))
    extra, fetched, rounds = [], [], 0
    while True:
        res = solve(kb.facts(have) + extra, goal)
        if res["state"] != "fetch":
            break
        if rounds == cap:
            res["state"] = "fetch_cap_reached"
            break
        rounds += 1
        got = []
        for kind, term in res["needs"]:
            if kind == "title":
                if term in kb.page:
                    got.append(kb.page[term])
                else:
                    extra.append(f"{'ambiguous' if term in kb.ambiguous else 'no_page'}({q(term)}).")
            else:
                hits, trunc = pages.mention(term)
                got += hits
                extra.append(f"searched({q(term)}).")
                if trunc:
                    extra.append(f"truncated({q(term)}).")
        new = [o for o in dict.fromkeys(got) if o not in have and o in kb.by_page]
        fetched.append({"round": rounds, "needs": len(res["needs"]), "pages": len(new)})
        have += new
    res.update({"rounds": rounds, "fetched": fetched, "pages": have})
    return res


def score(item, res, ref) -> str:
    if "state" in ref:          # the reference itself is a named state (not scored as right/wrong; counted as reference drift)
        return "reference_state"
    if res["state"] != "answered":
        return res["state"]
    if res["answer"] != ref["answer"]:
        return "wrong"
    if ref.get("coverage") is not None and res.get("coverage") != ref["coverage"]:
        return "wrong_coverage"
    return "right"


def main():
    import argparse
    ap = argparse.ArgumentParser(description="oracle check: rules with the oracle goal over all pages = the Python reference")
    ap.add_argument("--kb", required=True)
    ap.add_argument("--db", required=True)
    ap.add_argument("--items", required=True)
    ap.add_argument("--cands", choices=("all", "none"), default="all")
    a = ap.parse_args()
    from collections import Counter
    from z13_2_kb import reference
    kb, pages = Kb2(a.kb), Pages.from_db(a.db)
    out = Counter()
    for it in map(json.loads, open(a.items)):
        cands = list(kb.by_page) if a.cands == "all" else []
        res = run(kb, pages, cands, tuple(it["goal"]))
        s = score(it, res, reference(kb, it))
        out[(it["type"], s)] += 1
    print(json.dumps({f"{t}/{s}": n for (t, s), n in sorted(out.items())}, indent=1))


if __name__ == "__main__":
    main()
