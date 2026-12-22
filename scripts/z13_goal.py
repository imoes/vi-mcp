"""Z13 goal translation (PREREG_Z13 §4.3): the model's only job — question → one goal atom over the fixed vocabulary.

  python3 scripts/z13_goal.py run --questions Q --searches S --kb KB --out OUT.jsonl --arm z|u [--limit N] [--repeat-of OUT]
    arm z: grammar-constrained (GBNF built per question), repair ≤ 2 rounds on solver type errors, scored on K = 4 and K = all
    arm u: same prompt, no grammar; the reply is parsed; parse errors and type errors get the same ≤ 2 repair rounds
  The model URL comes from Z13_LLM_URL (an OpenAI-compatible chat endpoint of llama.cpp). Temperature 0, thinking off, no token cap.

Guard (coordinator rule, 26.11.2026): one request in flight; before every 25 questions a production probe must answer in < 60 s,
else wait 5 min; no calls from 17:00 to 06:00 UTC (the night cap belongs to other strands) — the run stops and resumes later.
Every question is written to OUT as soon as it is done (resume skips done ids).
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from z13_feasibility import place  # noqa: E402
from z13_solve import RELATIONS, Kb, reference, score, solve  # noqa: E402

SYSTEM = """You translate one question about servers into ONE goal atom. Write nothing else.
Form: goal(RELATION,TARGET).
RELATION is one of:
  os        operating system
  gateway   default gateway
  ip        IPv4 addresses
  type      server type
  pve_role  Proxmox role (host or guest)
  pve_host  the Proxmox node a guest is recorded on
  it_site   the IT team responsible
TARGET is either "NAME" (a property of that machine itself) or host_of("NAME") (a property of the machine - Proxmox node,
hypervisor, host - on which NAME runs). NAME is one of the listed names, written exactly as listed.
If the question cannot be written in this form, write: goal(none)."""
ATOM = re.compile(r'goal\((?:none|([a-z_]+),(?:host_of\("([^"]+)"\)|"([^"]+)"))\)\.')
HOSTLIKE = re.compile(r"[a-z0-9][a-z0-9-]*")
PROBE = {"messages": [{"role": "user", "content": "Reply with the single word: ok"}]}
BATCH, PAUSE, PROBE_LIMIT, NIGHT = 25, 300, 60.0, (17, 6)


def question_names(text: str, known=frozenset()) -> list[str]:
    """Words of the question that name a machine: host-like (a digit AND a letter, the anchor's short-key rule) or a short name
    the store knows (any inventory page host or guest-table row — a mechanical gazetteer, development change 1: VM names without a
    digit were unlistable). The goal may so name an entity the candidates lack, and the solver says 'unknown' instead of the
    grammar forcing a wrong name."""
    return [w for w in dict.fromkeys(HOSTLIKE.findall(text.lower()))
            if (re.search(r"\d", w) and re.search(r"[a-z]", w)) or w in known]


def entity_list(kb: Kb, cands, question: str) -> list[str]:
    return list(dict.fromkeys(question_names(question, kb.known_names()) + kb.entities(cands)))


def gbnf(names) -> str:
    """Input-dependent grammar. With no names at all only goal(none) is possible (development change 2: an empty name made the
    model loop on host_of(""))."""
    if not names:
        return 'root ::= "goal(none)."'
    ent = " | ".join(json.dumps(json.dumps(n)) for n in names)
    rel = " | ".join(json.dumps(r) for r in RELATIONS)
    return "\n".join(['root ::= "goal(" ( "none" | rel "," target ) ")."',
                      f"rel ::= {rel}", 'target ::= ent | "host_of(" ent ")"', f"ent ::= {ent}"])


def normalise(reply: str) -> str:
    """Dev change 3 (PREREG §4): format noise is not meaning — drop whitespace outside quoted names, add a missing final period.
    The same for both arms; whether the raw reply was already exact is recorded per round (format_exact)."""
    parts = re.split(r'("[^"]*")', (reply or "").strip())
    s = "".join(x if x.startswith('"') else re.sub(r"\s+", "", x) for x in parts)
    return s if s.endswith(".") else s + "."


def parse(reply: str):
    """(goal or None for goal(none), error class or None). goal = (rel, 'host_of'|'self', name)."""
    m = ATOM.fullmatch(normalise(reply))
    if not m:
        return None, "parse_error"
    if m.group(1) is None:
        return None, None
    rel, ho, self_ = m.group(1), m.group(2), m.group(3)
    if rel not in RELATIONS:
        return None, "relation_outside_vocabulary"
    return ((rel, "host_of", ho) if ho is not None else (rel, "self", self_)), None


def chat(url, messages, grammar=None, timeout=120):
    body = {"model": "z13", "temperature": 0, "chat_template_kwargs": {"enable_thinking": False}, "messages": messages}
    if grammar:
        body["grammar"] = grammar
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    t = time.time()
    r = json.load(urllib.request.urlopen(req, timeout=timeout))
    return r["choices"][0]["message"]["content"], round(time.time() - t, 2), r.get("system_fingerprint")


def night() -> bool:
    h = datetime.now(timezone.utc).hour
    return h >= NIGHT[0] or h < NIGHT[1]


def guard(url, log):
    while True:
        if night():
            log("night window (17:00-06:00 UTC): stop, resume by day")
            raise SystemExit(3)
        try:
            _r, s, _f = chat(url, PROBE["messages"], timeout=PROBE_LIMIT)
            if s < PROBE_LIMIT:
                return s
            log(f"probe {s} s >= {PROBE_LIMIT} s: wait {PAUSE} s")
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            log(f"probe failed ({type(e).__name__}): wait {PAUSE} s")
        time.sleep(PAUSE)


def call(url, messages, grammar):
    last = None
    for attempt in range(3):
        try:
            return chat(url, messages, grammar)
        except (urllib.error.URLError, TimeoutError, OSError, KeyError, json.JSONDecodeError) as e:
            last = f"{type(e).__name__}: {e}"[:200]
            time.sleep(10 * (attempt + 1))
    raise RuntimeError(last)


def feedback(err, goal, kb: Kb, cands) -> str:
    name = goal[2] if goal else None
    if err == "parse_error":
        return "The reply is not a goal atom of the required form. Write exactly one goal atom."
    if err == "relation_outside_vocabulary":
        return "The relation is not in the list. Use one of: " + ", ".join(RELATIONS) + "."
    if err == "host_of_a_node":
        return f'The solver reports: "{name}" is a Proxmox node; no candidate records a machine it runs on. Check the target.'
    if err == "entity_without_facts":
        return f'The solver reports: no candidate holds facts about "{name}". Use a listed name exactly as written.'
    return "The solver reports an error. Write the goal atom again."


def translate(url, kb: Kb, q, cands_grammar, cands_check, arm):
    """Rounds of (reply, goal, error); repair only on parse/vocabulary/type errors, never on 'unknown'."""
    names = entity_list(kb, cands_grammar, q["question"])
    grammar = gbnf(names) if arm == "z" else None
    msgs = [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": "Names: " + ", ".join(names) + "\nQuestion: " + q["question"]}]
    rounds = []
    for _ in range(3):
        reply, s, fp = call(url, msgs, grammar)
        goal, err = parse(reply)
        if err is None and goal is not None:
            known = [f"known({json.dumps(goal[2], ensure_ascii=False)})."] if goal[2] in kb.known_names() else []
            te = solve(kb.facts(cands_check) + known, goal).get("type_error") or []
            err = te[0] if te else None
        rounds.append({"reply": reply, "format_exact": bool(ATOM.fullmatch((reply or "").strip())), "goal": goal, "error": err,
                       "s": s, "fp": fp})
        if err is None:
            break
        msgs += [{"role": "assistant", "content": reply}, {"role": "user", "content": feedback(err, goal, kb, cands_check)}]
    return rounds, len(names)


def run(a):
    url = os.environ["Z13_LLM_URL"]
    kb = Kb(a.kb)
    qs = [json.loads(x) for x in open(a.questions)][: a.limit or None]
    srch = {r["id"]: r for r in map(json.loads, open(a.searches)) if r.get("valid")}
    out = Path(a.out)
    done = {json.loads(x)["id"] for x in out.read_text().splitlines()} if out.exists() else set()
    todo = [q for q in qs if q["id"] in srch and q["id"] not in done]
    log = lambda m: print(datetime.now(timezone.utc).strftime("%H:%M:%S"), m, flush=True)  # noqa: E731
    log(f"arm {a.arm}: {len(qs)} questions, {len(done)} done, {len(todo)} to translate")
    with out.open("a") as f:
        for n, q in enumerate(todo):
            if n % BATCH == 0:
                log(f"{n}/{len(todo)} probe {guard(url, log)} s")
            on = place(srch[q["id"]]["ranked"], srch[q["id"]]["plan"])
            ref = reference(kb, q["node"], q["relation"])
            want = (q["relation"], "host_of", q["vm"].split(".")[0])
            row = {"id": q["id"], "arm": a.arm, "relation": q["relation"], "lang": q["lang"], "ref_n": len(ref)}
            try:
                # one translation per question over all placed candidates' names; repairs are checked against K = 4 facts
                rounds, n_names = translate(url, kb, q, on, on[:4], a.arm)
            except RuntimeError as e:
                row.update(valid=False, error=str(e))
                f.write(json.dumps(row) + "\n")
                f.flush()
                continue
            goal = rounds[-1]["goal"]
            row.update(valid=True, names=n_names, rounds=rounds, goal=goal, goal_first=rounds[0]["goal"],
                       goal_right=goal is not None and tuple(goal) == want,
                       goal_right_first=rounds[0]["goal"] is not None and tuple(rounds[0]["goal"]) == want,
                       final_error=rounds[-1]["error"])
            for cut, cands in (("k4", on[:4]), ("all", on)):
                res = solve(kb.facts(cands), tuple(goal) if goal else None) if not rounds[-1]["error"] else \
                    {"state": "no_goal", "answer": [], "why": [], "missing": [], "type_error": [rounds[-1]["error"]]}
                row[cut] = {"state": res["state"], "score": score(res, ref), "missing": res.get("missing"),
                            "why": res.get("why"), "stats": res.get("stats")}
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
    log("done")


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    for x in ("questions", "searches", "kb", "out"):
        r.add_argument("--" + x, required=True)
    r.add_argument("--arm", choices=("z", "u"), required=True)
    r.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)
    run(a)


if __name__ == "__main__":
    main()
