"""Z13-2 rule path, arm S (PREREG_Z13_2 §4): the model translates the question into one goal atom (per-question grammar), the
fetch loop and clingo answer.

  python3 scripts/z13_2_goal.py --items I --searches S --kb KB --db DB --out OUT.jsonl [--window A/B] [--limit N] [--oracle]
                                [--unrestricted]
  The model URL comes from Z13_2_LLM_URL. --oracle uses the item's goal instead of a model (arm O; no model call).
Every item is written as soon as it is done (resume skips done ids).
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from z13_feasibility import place  # noqa: E402
from z13_2_kb import Kb2  # noqa: E402
from z13_2_llm import BATCH, call, guard, parse_window  # noqa: E402
from z13_2_solve import Pages, run, score  # noqa: E402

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
TYPES_ENT = ("count_guests", "count_stopped", "count_containers", "agree")
ATOM = re.compile(r'goal\((?:none|([a-z_]+),"([^"]+)",(?:"([^"]+)"|none))\)\.')
HOSTLIKE = re.compile(r"[a-z0-9][a-z0-9-]*")


def normalise(reply: str) -> str:
    parts = re.split(r'("[^"]*")', (reply or "").strip())
    s = "".join(x if x.startswith('"') else re.sub(r"\s+", "", x) for x in parts)
    return s if s.endswith(".") else s + "."


def parse(reply: str):
    m = ATOM.fullmatch(normalise(reply))
    if not m:
        return None, "parse_error"
    if m.group(1) is None:
        return None, None
    t, a, b = m.group(1), m.group(2), m.group(3)
    two = t in ("absent_unit", "with_image")
    if t not in TYPES_ENT + ("absent_unit", "with_image", "node_os") or two != (b is not None):
        return None, "type_outside_vocabulary"
    return (t, a, b), None


def mentioned(text: str, gazetteer) -> list[str]:
    """Gazetteer entries (units, images) that occur in the question as a whole word, longest first. A hyphen may follow the
    entry (development change 6: German compounds "{image}-Container" hid the image, so the grammar lacked it)."""
    out = []
    for g in sorted(gazetteer, key=len, reverse=True):
        if re.search(r"(?<![A-Za-z0-9_-])" + re.escape(g) + r"(?![A-Za-z0-9_])", text, re.I):
            out.append(g)
    return out


def in_question(name: str, question: str) -> bool:
    """The name occurs in the question as a whole word; a hyphen may follow it (as for units and images, change 6)."""
    return re.search(r"(?<![a-z0-9-])" + re.escape(name.lower()) + r"(?![a-z0-9])", question.lower()) is not None


def names_for(kb: Kb2, cands, question, restrict=True):
    known = kb.known_names()
    words = [w for w in dict.fromkeys(HOSTLIKE.findall(question.lower()))
             if (re.search(r"\d", w) and re.search(r"[a-z]", w)) or w in known]
    cand = []
    for o in cands:
        if o in kb.short_of:
            s = kb.short_of[o]
            cand += [s] + [g for _v, g, _st in kb.guests[s]]
    names = list(dict.fromkeys(words + cand))
    # development change 8 (user decision 28.11.2026): when the question names at least one of the names, the grammar offers only
    # those. The small model picked a listed name the question does not contain in 10 of 193 development items.
    if not restrict:
        return names                                    # arm S_unres: the grammar before change 8 (descriptive)
    named = [n for n in names if in_question(n, question)]
    return named or names


def gbnf(names, units, images) -> str:
    alt = []
    q = lambda xs: " | ".join(json.dumps(json.dumps(x, ensure_ascii=False)) for x in xs)  # noqa: E731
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
    rules = ['root ::= "goal(" ( "none" | body ) ")."', "body ::= " + " | ".join(alt)]
    if names:
        rules.append(f"ent ::= {q(names)}")
    if units:
        rules.append(f"unit ::= {q(units)}")
    if images:
        rules.append(f"img ::= {q(images)}")
    return "\n".join(rules)


def feedback(err) -> str:
    if err == "parse_error":
        return "The reply is not a goal atom of the required form. Write exactly one goal atom."
    if err == "type_outside_vocabulary":
        return "The TYPE or its arguments do not match the list. Write the goal atom again."
    if err == "count_of_a_non_node":
        return "The solver reports: the named machine is not a Proxmox node with a guest table. Check the name."
    return "The solver reports an error. Write the goal atom again."


def translate(url, kb, item, cands, restrict=True):
    names = names_for(kb, cands, item["question"], restrict)
    units, images = mentioned(item["question"], kb.known_units()), mentioned(item["question"], kb.known_images())
    grammar = gbnf(names, units, images)
    msgs = [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"Names: {', '.join(names)}\nUnits: {', '.join(units)}\nImages: {', '.join(images)}\n"
                                        f"Question: {item['question']}"}]
    rounds = []
    for _ in range(3):
        reply, s, fp, ptok, fin = call(url, msgs, grammar)
        goal, err = parse(reply)
        if err is None and goal is not None:
            te = run(kb, PAGES, cands, goal, cap=0).get("type_error") or []
            err = te[0] if te else None
        rounds.append({"reply": reply, "goal": goal, "error": err, "s": s, "fp": fp, "prompt_tokens": ptok, "finish": fin})
        if err is None:
            break
        msgs += [{"role": "assistant", "content": reply}, {"role": "user", "content": feedback(err)}]
    return rounds, {"names": len(names), "units": len(units), "images": len(images)}


PAGES = None


def main(argv=None):
    global PAGES
    ap = argparse.ArgumentParser()
    for x in ("items", "searches", "kb", "db", "out"):
        ap.add_argument("--" + x, required=True)
    ap.add_argument("--window")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--oracle", action="store_true")
    ap.add_argument("--unrestricted", action="store_true",
                    help="arm S_unres: entity names not restricted to the question (the grammar before development change 8)")
    ap.add_argument("--no-candidates", action="store_true",
                    help="start the fetch from no page (arm O_min: the minimal page set the rules need; R_f's pages)")
    a = ap.parse_args(argv)
    url = None if a.oracle else os.environ["Z13_2_LLM_URL"]
    window = parse_window(a.window)
    kb, PAGES = Kb2(a.kb), Pages.from_db(a.db)
    items = [json.loads(x) for x in open(a.items)][: a.limit or None]
    srch = {r["id"]: r for r in map(json.loads, open(a.searches)) if r.get("valid")}
    out = Path(a.out)
    done = {json.loads(x)["id"] for x in out.read_text().splitlines()} if out.exists() else set()
    todo = [i for i in items if i["id"] in srch and i["id"] not in done]
    log = lambda m: print(datetime.now(timezone.utc).strftime("%H:%M:%S"), m, flush=True)  # noqa: E731
    log(f"{'oracle' if a.oracle else 'model'}: {len(items)} items, {len(done)} done, {len(todo)} to run")
    with out.open("a") as f:
        for n, it in enumerate(todo):
            if url and n % BATCH == 0:
                log(f"{n}/{len(todo)} probe {guard(url, 'short', window, log)} s")
            cands = [] if a.no_candidates else [o for o in place(srch[it["id"]]["ranked"], srch[it["id"]]["plan"]) if o in kb.by_page]
            row = {"id": it["id"], "type": it["type"], "lang": it["lang"], "form": it["form"], "candidates": len(cands)}
            want = tuple(it["goal"])
            if a.oracle:
                rounds, sizes = [{"goal": list(want), "error": None}], {}
            else:
                try:
                    rounds, sizes = translate(url, kb, it, cands, not a.unrestricted)
                except RuntimeError as e:
                    row.update(valid=False, error=str(e))
                    f.write(json.dumps(row) + "\n")
                    f.flush()
                    continue
            goal = tuple(rounds[-1]["goal"]) if rounds[-1]["goal"] else None
            row.update(valid=True, rounds=rounds, sizes=sizes, goal=goal,
                       goal_right=goal == want, goal_right_first=(tuple(rounds[0]["goal"]) if rounds[0]["goal"] else None) == want,
                       final_error=rounds[-1]["error"])
            res = run(kb, PAGES, cands, goal) if not rounds[-1]["error"] else {"state": "no_goal", "pages": cands, "rounds": 0}
            row["result"] = {k: res.get(k) for k in ("state", "answer", "coverage", "needs", "truncated", "rounds", "fetched",
                                                     "stats", "pages")}
            row["score"] = score(it, res, it["reference"])
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
    log("done")


if __name__ == "__main__":
    main()
