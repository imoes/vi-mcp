"""Z13 stage A: a structural inventory question → one goal atom (a language model, under a per-question grammar) → clingo over the
facts of the pages at hand → missing pages fetched without a model → exactly one named state.

Ported from the research (vi-mcp-z13 8c1632a2): `z13_2_goal.py` (SYSTEM prompt, grammar, parse, translate in at most 3 rounds),
`z13_2_solve.py` (solve, the fetch loop: CAP = 3 rounds, mention searches of at most Pages.MENTION_MAX pages) and `z13_2_rules.lp`
(now `vi_mcp/rules/inventory.lp`, with justification atoms added). The model call itself is the caller's: `translate(…, call)`
takes a function `(messages, grammar) -> {"text", "s", "prompt_tokens", "finish", "grammar"}`.

Named states (PLAN_Z13_IN_VI §4), exactly one per question — `state()`:
  answered            the rules derived the answer over the pages at hand and a complete enumeration
  incomplete          the enumeration stopped (IncompleteError), the fetch cap was reached, or a mention search was truncated
  both                the sources contradict each other (agree → disagree; a host placed on two nodes for node_os)
  unknown_entity · ambiguous_entity · no_goal
plus `invalid` (the rules gave not exactly one model or state — a defect of the rules, never expected) and the states of the shadow
run (inventory_shadow: skipped_cap, skipped_sample, no_model, model_error).
"""
from __future__ import annotations

import json
import re
import time
from collections import defaultdict
from pathlib import Path

from clingo_object.notation import IncompleteError

from .inventory_facts import Kb, Pages, q

RULES = Path(__file__).with_name("rules") / "inventory.lp"
CAP = 3                 # fetch rounds (research CAP)
ROUNDS = 3              # model rounds per question: one call and at most 2 repairs, only after a type error (research translate)
SOLVE_TIMEOUT_S = 5.0   # one clingo call; an enumeration that does not finish is `incomplete`, never an answer
TYPES = ("count_guests", "count_stopped", "count_containers", "absent_unit", "with_image", "agree", "node_os")
TYPES_ENT = ("count_guests", "count_stopped", "count_containers", "agree")
NAMED_STATES = ("answered", "incomplete", "both", "unknown_entity", "ambiguous_entity", "no_goal", "invalid")

_rules_text: str | None = None


def rules() -> str:
    global _rules_text
    if _rules_text is None:
        _rules_text = RULES.read_text(encoding="utf-8")
    return _rules_text


# ── goal atom: prompt, grammar, parse (research z13_2_goal.py, faf72a37) ───────────────────────────────────────────────────────────
SYSTEM = """You translate one question about servers into ONE goal atom. Write nothing else.
Form: goal(TYPE,ARG1,ARG2).
TYPE and its arguments:
  count_guests,"NODE",none          how many guests (VMs) a Proxmox node lists
  count_stopped,"NODE",none         how many of a Proxmox node's guests are stopped
  count_containers,"HOST",none      how many containers run on a host
  absent_unit,"NODE","UNIT"         which guests of a Proxmox node do not have a systemd unit (service)
  with_image,"NODE","IMAGE"         which guests of a Proxmox node run a container from an image
  agree,"GUEST",none                whether the pages agree on which Proxmox node a guest runs on
  node_os,"IMAGE",none              the operating systems of the Proxmox nodes that host the machines running an image
NODE, HOST and GUEST are names from the list "Names", UNIT from "Units", IMAGE from "Images", written exactly as listed.
If the question cannot be written in this form, write: goal(none)."""
ATOM = re.compile(r'goal\((?:none|([a-z_]+),"([^"]+)",(?:"([^"]+)"|none))\)\.')
HOSTLIKE = re.compile(r"[a-z0-9][a-z0-9-]*")


def normalise(reply: str) -> str:
    parts = re.split(r'("[^"]*")', (reply or "").strip())
    s = "".join(x if x.startswith('"') else re.sub(r"\s+", "", x) for x in parts)
    return s if s.endswith(".") else s + "."


def parse_goal(reply: str):
    """(goal, error): goal is (type, a, b) or None for goal(none); error is None, parse_error or type_outside_vocabulary."""
    m = ATOM.fullmatch(normalise(reply))
    if not m:
        return None, "parse_error"
    if m.group(1) is None:
        return None, None
    t, a, b = m.group(1), m.group(2), m.group(3)
    two = t in ("absent_unit", "with_image")
    if t not in TYPES or two != (b is not None):
        return None, "type_outside_vocabulary"
    return (t, a, b), None


def mentioned(text: str, gazetteer) -> list[str]:
    """Gazetteer entries (units, images) that occur in the question as a whole word, longest first; a hyphen may follow the entry
    (German compounds "{image}-Container"). An entry "name:tag" also matches when the question writes spaces or tabs instead of its
    LAST colon ("nginx alpine" for nginx:alpine): in Z13-4, 5 of 600 questions wrote the tag so, and the tagged image was never
    offered (Z13 LVc reading, 04.12.2026). Every other character of the entry must match as before."""
    out = []
    for e in sorted(gazetteer, key=len, reverse=True):
        name, colon, tag = e.rpartition(":")
        body = re.escape(name) + r"(?::|[ \t]+)" + re.escape(tag) if colon and name and tag else re.escape(e)
        if re.search(r"(?<![A-Za-z0-9_-])" + body + r"(?![A-Za-z0-9_])", text, re.I):
            out.append(e)
    return out


def in_question(name: str, question: str) -> bool:
    """The name occurs in the question as a whole word; a hyphen may follow it."""
    return re.search(r"(?<![a-z0-9-])" + re.escape(name.lower()) + r"(?![a-z0-9])", question.lower()) is not None


def question_names(kb: Kb, question: str) -> list[str]:
    """Words of the question that are host-like (a digit and a letter) or a name the inventory knows, in order."""
    known = kb.known_names()
    return [w for w in dict.fromkeys(HOSTLIKE.findall(question.lower()))
            if (re.search(r"\d", w) and re.search(r"[a-z]", w)) or w in known]


def names_for(kb: Kb, cands, question: str) -> list[str]:
    """The entity names the grammar offers: the question's names and the candidates' pages and guests; when the question names at
    least one of them, only those (research development change 8, the restricted arm)."""
    cand = []
    for o in cands:
        if o in kb.short_of:
            s = kb.short_of[o]
            cand += [s] + [gst for _v, gst, _st in kb.guests[s]]
    names = list(dict.fromkeys(question_names(kb, question) + cand))
    named = [n for n in names if in_question(n, question)]
    return named or names


def gbnf(names, units, images) -> str:
    alt = []

    def alts(xs):
        return " | ".join(json.dumps(json.dumps(x, ensure_ascii=False)) for x in xs)
    if names:
        alt += ['( "count_guests" | "count_stopped" | "count_containers" | "agree" ) "," ent ",none"']
        if units:
            alt.append('"absent_unit," ent "," unit')
        if images:
            alt.append('"with_image," ent "," img')
    if images:
        alt.append('"node_os," img ",none"')
    if not alt:
        return 'root ::= "goal(none)."'
    out = ['root ::= "goal(" ( "none" | body ) ")."', "body ::= " + " | ".join(alt)]
    if names:
        out.append(f"ent ::= {alts(names)}")
    if units:
        out.append(f"unit ::= {alts(units)}")
    if images:
        out.append(f"img ::= {alts(images)}")
    return "\n".join(out)


def feedback(err) -> str:
    if err == "parse_error":
        return "The reply is not a goal atom of the required form. Write exactly one goal atom."
    if err == "type_outside_vocabulary":
        return "The TYPE or its arguments do not match the list. Write the goal atom again."
    if err == "count_of_a_non_node":
        return "The solver reports: the named machine is not a Proxmox node with a guest table. Check the name."
    if err in ENTITY_ERRORS:
        return f"The inventory knows no {ENTITY_ERRORS[err]} of that name. Check the name against the list."
    return "The solver reports an error. Write the goal atom again."


class CapReached(Exception):
    """The caller's daily cap of model calls stopped a translation before its next round (counted by the caller)."""


def translate(kb: Kb, pages: Pages, cands, question: str, call, allow=lambda: True, check=None) -> tuple[list[dict], dict]:
    """The goal atom in at most ROUNDS model calls; a repair round only after a parse or type error. `allow()` is asked before
    every call (the daily cap) and raises CapReached through it when it says no. Returns (rounds, sizes). `check`: the pages the
    type check of a goal runs over (default: `cands`, as stage A; the Z13-4 arm passes every page while offering no candidates)."""
    names = names_for(kb, cands, question)
    units, images = mentioned(question, kb.known_units()), mentioned(question, kb.known_images())
    grammar = gbnf(names, units, images)
    msgs = [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"Names: {', '.join(names)}\nUnits: {', '.join(units)}\nImages: {', '.join(images)}\n"
                                        f"Question: {question}"}]
    rounds: list[dict] = []
    for _ in range(ROUNDS):
        if not allow():
            raise CapReached(len(rounds))
        r = call(msgs, grammar)
        goal, err = parse_goal(r.get("text") or "")
        if err is None and goal is not None:
            te = type_check(kb, pages, cands if check is None else check, goal)
            err = te[0] if te else None
        rounds.append({"goal": goal, "error": err, "s": r.get("s"), "prompt_tokens": r.get("prompt_tokens"),
                       "finish": r.get("finish"), "grammar": r.get("grammar", True)})
        if err is None:
            break
        msgs += [{"role": "assistant", "content": r.get("text") or ""}, {"role": "user", "content": feedback(err)}]
    return rounds, {"names": len(names), "units": len(units), "images": len(images)}


# ── clingo (research z13_2_solve.py, b5d35604) ──────────────────────────────────────────────────────────────────────────────────────
def goal_facts(goal) -> str:
    if goal is None:
        return "goal_none."
    t, a, b = goal
    if t not in TYPES:
        raise ValueError(f"goal outside the vocabulary: {goal!r}")
    return f"goal({t},{q(a)},{q(b) if b is not None else 'none'})."


def _term(s):
    """A shown argument as Python: a string, a number, or a constant / function term as text."""
    import clingo
    if s.type == clingo.SymbolType.String:
        return s.string
    if s.type == clingo.SymbolType.Number:
        return s.number
    return str(s)


def solve(facts, goal, timeout: float | None = None) -> dict:
    """One clingo call. Raises IncompleteError when the enumeration does not finish (time limit) or is not exhausted — what holds
    is then not known, so nothing is read from the models seen."""
    import clingo
    ctl = clingo.Control(["2", "--warn=none"])  # 2 models: a second one would show the rules are not stratified (invalid)
    ctl.add("base", [], rules() + "\n" + "\n".join(facts) + "\n" + goal_facts(goal))
    t = time.perf_counter()
    ctl.ground([("base", [])])
    tg = time.perf_counter() - t
    models: list[list] = []
    with ctl.solve(on_model=lambda m: models.append(list(m.symbols(shown=True))), async_=True) as h:
        finished = h.wait(SOLVE_TIMEOUT_S if timeout is None else timeout)
        if not finished:
            h.cancel()
        result = h.get()
    ts = time.perf_counter() - t - tg
    if not finished or not result.exhausted:
        raise IncompleteError(f"the enumeration stopped ({len(models)} answer set(s) seen; time limit "
                              f"{SOLVE_TIMEOUT_S if timeout is None else timeout} s or model limit) — no verdict")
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
            "why": sorted({(_term(s.arguments[0]), s.arguments[1].string) for s in by["why"]}, key=str),
            "cov_why": sorted({(s.arguments[0].name, s.arguments[1].string, s.arguments[2].string) for s in by["cov_why"]}),
            "claims": sorted({(s.arguments[0].string, s.arguments[1].string) for s in by["claim"]}),
            "two_nodes": sorted(s.arguments[0].string for s in by["two_nodes"]),
            "stats": {"ground_s": round(tg, 4), "solve_s": round(ts, 4), "facts": len(facts),
                      "rules": int(ctl.statistics["problem"]["lp"]["rules"])}}


ENTITY_ERRORS = {"unknown_name": "machine", "unknown_unit": "systemd unit", "unknown_image": "image"}


def entity_errors(kb: Kb, goal) -> list[str]:
    """Type check of the goal's arguments against the inventory (Z13-6 O5, 05.12.2026): a machine name, unit or image that the kb
    does not know is a type error, so the goal step repairs or abstains instead of answering about an entity that does not exist (Z13
    offer-fix regression: the tag token "v3" of "traefik v3.7" was offered as a host-like name and accepted). An ambiguous short name
    counts as known here: its own named state (ambiguous_entity) stays with run()."""
    if goal is None:
        return []
    t, a, b = goal
    if t == "node_os":
        return [] if a in kb.known_images() else ["unknown_image"]
    errs = [] if a in kb.known_names() else ["unknown_name"]
    if t == "absent_unit" and b not in kb.known_units():
        errs.append("unknown_unit")
    if t == "with_image" and b not in kb.known_images():
        errs.append("unknown_image")
    return errs


def run(kb: Kb, pages: Pages, cands, goal, cap: int | None = None) -> dict:
    """The fetch loop: solve over the pages at hand; the rules name what they miss (a title or a mention); the fetcher gets it
    without a model and reports what it found as facts (no_page, ambiguous, searched, truncated); at most `cap` rounds (CAP)."""
    cap = CAP if cap is None else cap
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


def type_check(kb: Kb, pages: Pages, check, goal) -> list[str]:
    """The goal step's type check: the solver's type errors over the pages `check` (run with cap 0, as before) plus the entity check
    of entity_errors(). run() itself is unchanged (its output stays equal to the research run's)."""
    te = run(kb, pages, check, goal, cap=0).get("type_error") or []
    return sorted(set(te) | set(entity_errors(kb, goal)))


def state(res: dict) -> tuple[str, str]:
    """The one named state of a run and its reason (PLAN §4). Never `answered` for a partial, contradicted or failed run."""
    s = res.get("state")
    if s == "fetch_cap_reached":
        return "incomplete", "fetch_cap_reached"
    if s == "answered":
        if res.get("truncated"):
            return "incomplete", "truncated"
        if res.get("answer") == "disagree":
            return "both", "the guest's own page and a node table name different nodes"
        if res.get("two_nodes"):
            return "both", "a host running the image is placed on two nodes"
        return "answered", ""
    if s in ("unknown_entity", "ambiguous_entity", "no_goal"):
        return s, ""
    return "invalid", str(res.get("reason") or s)


def answer(kb: Kb, pages: Pages, cands, goal) -> dict:
    """run() → its named state; clingo's IncompleteError becomes `incomplete` (reason enumeration), never an exception or answer."""
    try:
        res = run(kb, pages, cands, goal)
    except IncompleteError as e:
        return {"state": "incomplete", "reason": "enumeration", "detail": str(e)[:200], "answer": None, "pages": list(cands)}
    named, reason = state(res)
    res["raw_state"], res["state"], res["reason"] = res.get("state"), named, reason
    return res
