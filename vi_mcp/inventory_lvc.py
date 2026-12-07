"""Z13 stage C: the LVc goal step that passed Z13-6 (docs/RESULT_Z13_6.md on the research branch: 4 wrong goals of 599, one-sided 95 %
Clopper–Pearson 1.52 % <= 2 %, coverage 218/403). Every constant and function below is a BYTE COPY of the research runner
scripts/z13_6_run.py (sha256 32d9dba3…, z13 1a12744a = 933c152c); tests/test_inventory_lvc.py pins the sha256 of each piece's source
and reproduces the run meta's sentences_sha256 (d91bd7d1…) and lvc_sha256 (04fa92a8…) with the runner's json.dumps call.
Do not edit a copied piece: a change is a new logic for a new test (the user's decision of 07.12.2026, "Genau den geprüften Code
einschalten").

What is not copied, because it changes no final: the runner's meta, selftest and main, its /slots wait (make_call) and its dry-run
fake model. The call it gets is inventory_shadow.model_client (temperature 0, thinking off, no token cap, a GBNF grammar per request),
wrapped by inventory_auto for the daily cap; a round the endpoint answered WITHOUT the grammar (model_client's HTTP-400 retry) is
outside the passed state, and inventory_auto falls back to the plain search for it.

The runner's flow, as inventory_auto runs it (runner main(), arm LVc):
  names = R.names_for(kb, [], q); units, images = R.mentioned(q, kb.known_units()), R.mentioned(q, kb.known_images())
  rounds, ok = goal_step(R, kb, pages, every, q, names, units, images, call, contrast=True)     # every = list(kb.by_page)
  not ok → no final; ok and goal(none) → goal(none); else check_step(q, goal, call, SYSTEM_CHECK_C): "same" → the goal, else goal(none)
"""
from __future__ import annotations

import itertools
import json
import re

ROUNDS = 3

# ── byte copies of scripts/z13_6_run.py (in the runner's order) ──────────────────────────────────────────────────────────────────
SENT = {
    "count_guests": ("count ALL guests that Proxmox node {N} lists, whatever their state",
                     "zähle ALLE Gäste, die der Proxmox-Knoten {N} führt, egal in welchem Zustand"),
    "count_stopped": ("count only the guests of Proxmox node {N} that are STOPPED, not the running ones",
                      "zähle nur die GESTOPPTEN Gäste des Proxmox-Knotens {N}, nicht die laufenden"),
    "count_containers": ("give the NUMBER of containers on host {H}, a count, not a list",
                         "gib die ANZAHL der Container auf Host {H} an, eine Zahl, keine Liste"),
    "absent_unit": ("list the guests of Proxmox node {N} that do NOT have the systemd unit {U}",
                    "liste die Gäste des Proxmox-Knotens {N}, die die systemd-Unit {U} NICHT haben"),
    "with_image": ("list the guests of Proxmox node {N} that DO run a container from image {I}",
                   "liste die Gäste des Proxmox-Knotens {N}, die einen Container aus dem Image {I} betreiben"),
    "agree": ("name the Proxmox node that guest {G} runs on, and whether the pages agree on it",
              "nenne den Proxmox-Knoten, auf dem der Gast {G} läuft, und ob die Seiten darin übereinstimmen"),
    "node_os": ("name the operating systems of the Proxmox nodes that host the machines running image {I}",
                "nenne die Betriebssysteme der Proxmox-Knoten, auf denen die Maschinen mit dem Image {I} laufen"),
}


NONE_EN = "none of these"


SLOTS = {"count_guests": "N", "count_stopped": "N", "count_containers": "H", "agree": "G", "absent_unit": "NU", "with_image": "NI",
         "node_os": "I"}


ORDER = ("count_guests", "count_stopped", "count_containers", "absent_unit", "with_image", "agree", "node_os")


SYSTEM_GOAL = """You restate one question about servers as exactly ONE of the sentences below, with the names filled in. Write nothing else.
The capitalised words matter: choose a sentence only if the question asks for exactly that (ALL guests or only STOPPED ones; a NUMBER
or a list; do NOT have or DO run). If no sentence asks for exactly what the question asks, write: none of these.
Sentences:
""" + "\n".join("  " + SENT[t][0].replace("{N}", "NODE").replace("{H}", "HOST").replace("{G}", "GUEST").replace("{U}", "UNIT")
                .replace("{I}", "IMAGE") for t in ORDER) + """
NODE, HOST and GUEST are names from the list "Names", UNIT from "Units", IMAGE from "Images", written exactly as listed."""


SYSTEM_CHECK = """You compare a question about servers with a sentence that restates it. Answer "same" only if the sentence asks for
exactly what the question asks: the same kind of answer (a number or a list; all guests or only some), the same condition (stopped
or running; has or does not have) and the same names. Otherwise answer "different". Write only one word."""


CHECK_GBNF = 'root ::= "same" | "different"'


CONTRAST = {"has_unit": ("list the guests of Proxmox node {N} that DO have the systemd unit {U}",
                         "liste die Gäste des Proxmox-Knotens {N}, die die systemd-Unit {U} HABEN")}


CONTRAST_SLOTS = {"has_unit": "NU"}


ORDER_C = ("count_guests", "count_stopped", "count_containers", "absent_unit", "has_unit", "with_image", "agree", "node_os")


def _tmpl(s: str) -> str:
    return s.replace("{N}", "NODE").replace("{H}", "HOST").replace("{G}", "GUEST").replace("{U}", "UNIT").replace("{I}", "IMAGE")


SYSTEM_GOAL_C = """You restate one question about servers as exactly ONE of the sentences below, with the names filled in. Write nothing else.
The capitalised words matter: choose a sentence only if the question asks for exactly that (ALL guests or only STOPPED ones; a NUMBER
or a list; do NOT have or DO have a unit; DO run). If no sentence asks for exactly what the question asks, write: none of these.
Sentences:
""" + "\n".join("  " + _tmpl((SENT.get(t) or CONTRAST[t])[0]) for t in ORDER_C) + """
NODE, HOST and GUEST are names from the list "Names", UNIT from "Units", IMAGE from "Images", written exactly as listed."""


SYSTEM_CHECK_C = """You compare a question about servers with a sentence that restates it. Answer "same" only if the sentence asks for
exactly what the question asks: the same kind of answer (a number or a list; all guests or only some), the same condition (stopped
or running; has or does not have) and the same names. Otherwise answer "different". Polarity matters: a question about guests that
HAVE, RUN or are WITH a unit or service is "different" from a sentence about guests that do NOT have it, and a question about guests
WITHOUT a unit is "different" from a sentence about guests that DO have it. Write only one word."""


def lit(x: str) -> str:
    return json.dumps(x, ensure_ascii=False)


def pools(names, units, images) -> dict:
    return {"N": names, "H": names, "G": names, "U": units, "I": images}


def tmpl_of(t: str):
    return SENT.get(t) or CONTRAST[t]


def slots_of(t: str) -> str:
    return SLOTS.get(t) or CONTRAST_SLOTS[t]


def allowed(names, units, images, contrast: bool = False) -> list[str]:
    """The types the grammar may write — the same conditions as inventory_rules.gbnf (LVc: plus the contrast sentence has_unit,
    under absent_unit's condition)."""
    t = []
    if names:
        t += ["count_guests", "count_stopped", "count_containers", "agree"]
        if units:
            t.append("absent_unit")
            if contrast:
                t.append("has_unit")
        if images:
            t.append("with_image")
    if images:
        t.append("node_os")
    return [x for x in (ORDER_C if contrast else ORDER) if x in t]


def pieces(template: str):
    """[(literal text | None, slot letter | None)] in order."""
    out, pos = [], 0
    for m in re.finditer(r"\{([NHGUI])\}", template):
        out.append((template[pos:m.start()], None))
        out.append((None, m.group(1)))
        pos = m.end()
    out.append((template[pos:], None))
    return [p for p in out if p != ("", None)]


def gbnf_goal(names, units, images, contrast: bool = False) -> str:
    ts = allowed(names, units, images, contrast)
    rules = ["root ::= " + " | ".join([f"s-{t.replace('_', '-')}" for t in ts] + [lit(NONE_EN)])]
    used = set()
    for t in ts:
        seq = []
        for text, slot in pieces(tmpl_of(t)[0]):
            if slot:
                seq.append(f"v-{slot}")
                used.add(slot)
            else:
                seq.append(lit(text))
        rules.append(f"s-{t.replace('_', '-')} ::= " + " ".join(seq))
    p = pools(names, units, images)
    for s in sorted(used):
        rules.append(f"v-{s} ::= " + " | ".join(lit(x) for x in p[s]))
    return "\n".join(rules)


def render(goal, lang: int = 0) -> str:
    """goal (type, a, b) → its canonical sentence (lang 0 = EN, 1 = DE); None → the none sentence."""
    if goal is None:
        return NONE_EN if lang == 0 else "keiner davon"
    t, a, b = goal
    vals = [a] + ([b] if b is not None else [])
    s, k = tmpl_of(t)[lang], 0
    for slot in slots_of(t):
        s = s.replace("{" + slot + "}", vals[k], 1)
        k += 1
    return s


def parse_sentence(text: str, names, units, images, contrast: bool = False):
    """(goal or None, error): exactly one parse among the allowed types; 'none of these' → (None, None)."""
    s = (text or "").strip()
    if s == NONE_EN:
        return None, None
    p = pools(names, units, images)
    found = set()
    for t in allowed(names, units, images, contrast):
        # every slot combination is rendered and compared, so an ambiguous reading is found, not hidden by a regex's first match
        slots = slots_of(t)
        for combo in itertools.product(*[p[x] for x in slots]):
            if render((t, combo[0], combo[1] if len(combo) > 1 else None)) == s:
                found.add((t, combo[0], combo[1] if len(combo) > 1 else None))
    if len(found) == 1:
        return found.pop(), None
    return None, "parse_error" if not found else "ambiguous_sentence"


def gbnf_regex(grammar: str) -> str:
    """The (non-recursive) GBNF written by gbnf_goal as one Python regex — to check grammar and parser agree."""
    rules = {}
    for line in grammar.splitlines():
        name, body = line.split(" ::= ", 1)
        rules[name] = body

    def expand(body: str) -> str:
        alts = []
        for alt in split_top(body, "|"):
            seq = ""
            for tok in tokens(alt.strip()):
                seq += re.escape(json.loads(tok)) if tok.startswith('"') else "(?:" + expand(rules[tok]) + ")"
            alts.append(seq)
        return "|".join(alts)
    return expand(rules["root"])


def tokens(seq: str):
    out, i = [], 0
    while i < len(seq):
        if seq[i] == " ":
            i += 1
        elif seq[i] == '"':
            j = i + 1
            while seq[j] != '"':
                j += 2 if seq[j] == "\\" else 1
            out.append(seq[i:j + 1])
            i = j + 1
        else:
            j = i
            while j < len(seq) and seq[j] != " ":
                j += 1
            out.append(seq[i:j])
            i = j
    return out


def split_top(body: str, sep: str):
    parts, cur, inq, esc = [], "", False, False
    for ch in body:
        if inq:
            cur += ch
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                inq = False
        elif ch == '"':
            inq, cur = True, cur + ch
        elif ch == sep:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    parts.append(cur)
    return parts


def goal_step(R, kb, pages, every, q, names, units, images, call, contrast: bool = False):
    grammar = gbnf_goal(names, units, images, contrast)
    msgs = [{"role": "system", "content": SYSTEM_GOAL_C if contrast else SYSTEM_GOAL},
            {"role": "user", "content": f"Names: {', '.join(names)}\nUnits: {', '.join(units)}\nImages: {', '.join(images)}\n"
                                        f"Question: {q}"}]
    rounds = []
    for _ in range(ROUNDS):
        r = call(msgs, grammar)
        goal, err = parse_sentence(r.get("text") or "", names, units, images, contrast)
        hit_contrast = err is None and goal is not None and goal[0] in CONTRAST
        if hit_contrast:
            goal = None  # the contrast sentence names no goal of the vocabulary: it maps to goal(none), no type check
        if err is None and goal is not None:
            te = R.type_check(kb, pages, every, goal)
            err = te[0] if te else None
        rounds.append({"atom": None if err in ("parse_error", "ambiguous_sentence") else atom_str(goal), "goal": goal, "error": err,
                       **({"contrast": hit_contrast} if contrast else {}),
                       **{k: r.get(k) for k in ("s", "prompt_tokens", "completion_tokens", "finish", "grammar", "text", "slots_before",
                                                "slots_after", "wait_s", "wait_cap_reached")}})
        if err is None:
            break
        fb = R.feedback(err) if err != "ambiguous_sentence" else "The sentence can be read in more than one way. Write it again."
        msgs += [{"role": "assistant", "content": r.get("text") or ""}, {"role": "user", "content": fb}]
    for rd in rounds:
        rd.pop("goal")
    return rounds, rounds[-1]["error"] is None


def check_step(q, goal, call, system: str = SYSTEM_CHECK) -> dict:
    msgs = [{"role": "system", "content": system},
            {"role": "user", "content": f"Question: {q}\nSentence (EN): {render(goal, 0)}\nSatz (DE): {render(goal, 1)}"}]
    r = call(msgs, CHECK_GBNF)
    verdict = (r.get("text") or "").strip()
    return {"verdict": verdict if verdict in ("same", "different") else None,
            **{k: r.get(k) for k in ("s", "prompt_tokens", "completion_tokens", "finish", "grammar", "text", "slots_before",
                                     "slots_after", "wait_s", "wait_cap_reached")}}


def atom_str(goal) -> str:
    if goal is None:
        return "goal(none)."
    t, a, b = goal
    return f"goal({t},{lit(a)},{'none' if b is None else lit(b)})."
