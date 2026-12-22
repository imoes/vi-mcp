"""Z13-6 runner (PREREG_Z13_6): a copy of scripts/z13_lv_dev.py at 2808d897 (sha 97afa616…) with ONE change — the goal step's type
check calls inventory_rules.type_check (logic tree 3de7a36b and later: the solver's type errors plus unknown machine, unit or image),
so the Z13-6 arm is LVc with the offer fix and the entity check. Sentences, contrast sentence, prompts and grammar are byte-identical
(lvc_sha256 04fa92a8…). The original docstring follows.

Z13 LV dev step (coordinator approval 04.12.2026, after the Z13-4 GATE FAIL): canonical-sentence goal step and a same/different
gloss check, on Z13-4's 600 items as SPENT DEV MATERIAL — never a gate. Arms:

  LVa  the goal step writes one of 7 fixed English sentences (slots filled from the offer) or "none of these" under a GBNF grammar;
       the sentence maps mechanically to the goal atom; the type check over every kb page and the repair rounds are as in arm L.
  LVb  arm L's recorded final atom (from arm_L.jsonl, read with --from-L; no new goal call), then one check call: the question and the
       atom's canonical sentence in English AND German; grammar `same` | `different`; the goal is kept only on `same`.
  LV   LVa, then the check of LVb on its final goal.
  LVc  (added after the LV dev result, coordinator ~22:03Z) LV plus one positive contrast sentence "… that DO have the systemd unit
       {U}" that maps to goal(none) with no type check, and a check prompt that names the polarity (SYSTEM_GOAL_C, SYSTEM_CHECK_C;
       meta field lvc_sha256). LVa, LVb and LV are unchanged.

Every call: temperature 0, thinking off, NO max_tokens / n_predict (vi_mcp.inventory_shadow.model_client), one request in flight, the
/slots rule of the Z13-4 arm runner (wait while a slot is busy, poll 2 s, at most 900 s; recorded before and after). Output: one JSON
line per item, in the fields the Z13-4 score script reads (`final`, `rounds[].atom`), plus `check`. Meta lines at start and end with
both commits, file and script shas and the model name (a different model at the end = technical failure).

The runner never reads the gold. `--selftest` (no model call) checks that every sentence the grammar can write parses back to exactly
one goal, that the GBNF text and the parser agree, and — with --gold — that every gold atom renders and parses back to itself.
`--dry` runs the whole loop with a fake model (no network) to exercise parsing, type check, check step and output.

  python -I scripts/z13_lv_dev.py --logic VI_LOGIC_TREE --kb KB.lp --questions Q.jsonl --out OUT.jsonl --arm {LVa,LVb,LV,LVc}
         [--from-L arm_L.jsonl] [--endpoint URL --model NAME | --dry]
  python -I scripts/z13_lv_dev.py --logic VI_LOGIC_TREE --kb KB.lp --questions Q.jsonl --selftest [--gold gold.jsonl]
"""
import argparse
import hashlib
import itertools
import json
import re
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
KB_SHA = "0dd7f5081a83be1e7b314d73a03659feb90a24dfa19dbfabb083aa85d6c3b9c9"
SLOT_POLL_S = 2.0
SLOT_WAIT_MAX_S = 900.0
ROUNDS = 3
LOGIC_FILES = ["vi_mcp/inventory_rules.py", "vi_mcp/inventory_facts.py", "vi_mcp/inventory_shadow.py", "vi_mcp/rules/inventory.lp"]

# ── the 7 canonical sentences (fixed before any call; the capitalised words carry the distinction a near miss differs in) ──────────
# slot letters: N node, H host, G guest (all from the offered names), U unit, I image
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

# ── arm LVc (coordinator 04.12.2026 ~22:03Z, after the LV dev result; fixed and committed before any LVc call) ─────────────────────
# LV plus ONE positive contrast sentence that maps to goal(none) (the near2 polarity: "guests that DO have unit U" is not a goal of
# the vocabulary), and a check prompt that names the polarity explicitly. LVa, LVb and LV are unchanged by this block.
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


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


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


# ── model access with the /slots rule (as scripts/z13_4_arm.py at c7f0bfd5) ──────────────────────────────────────────────────────────
def get_json(url: str, timeout: float = 15.0):
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with op.open(url, timeout=timeout) as r:
        return json.load(r)


def slots(base: str) -> dict:
    try:
        s = get_json(base + "/slots")
        states = [bool(x.get("is_processing")) for x in s] if isinstance(s, list) else None
        return {"busy": sum(states) if states is not None else None, "states": states}
    except Exception as e:  # noqa: BLE001 — recorded, never silent
        return {"busy": None, "states": None, "error": f"{type(e).__name__}: {str(e)[:120]}"}


def model_name(base: str) -> dict:
    out = {}
    for path, key in (("/props", "props"), ("/v1/models", "models")):
        try:
            d = get_json(base + path)
            out[key] = d.get("model_alias") or d.get("model_path") if key == "props" else [m.get("id") for m in d.get("data", [])]
        except Exception as e:  # noqa: BLE001
            out[key] = f"error: {type(e).__name__}"
    return out


def make_call(base, model, S):
    raw = S.model_client({"url": base + "/v1", "model": model})

    def call(messages, grammar):
        t_wait = time.monotonic()
        before = slots(base)
        while before.get("busy") and time.monotonic() - t_wait < SLOT_WAIT_MAX_S:
            time.sleep(SLOT_POLL_S)
            before = slots(base)
        wait = round(time.monotonic() - t_wait, 3)
        r = raw(messages, grammar)
        return {**r, "slots_before": before, "slots_after": slots(base), "wait_s": wait, "wait_cap_reached": bool(before.get("busy"))}
    return call


def fake_call(messages, grammar):
    """--dry: no network. Goal step: the first sentence the grammar allows (first value of each slot); check: 'same'."""
    if grammar == CHECK_GBNF:
        text = "same"
    else:
        rx_rules = dict(line.split(" ::= ", 1) for line in grammar.splitlines())
        first = split_top(rx_rules["root"], "|")[0].strip()
        if first.startswith('"'):
            text = json.loads(first)
        else:
            text = ""
            for tok in tokens(rx_rules[first]):
                text += json.loads(tok) if tok.startswith('"') else json.loads(split_top(rx_rules[tok], "|")[0].strip())
    return {"text": text, "s": 0.0, "prompt_tokens": None, "completion_tokens": None, "finish": "dry", "grammar": True}


# ── the arms ───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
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


def git_head(tree: Path) -> tuple[str, bool]:
    head = subprocess.run(["git", "-C", str(tree), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "-C", str(tree), "status", "--porcelain", "--untracked-files=no"],
                                capture_output=True, text=True).stdout.strip())
    return head, dirty


def meta(a, kb_sha, base, phase) -> dict:
    h, d = git_head(HERE)
    lh, ld = git_head(a.logic)
    m = {"kind": "meta", "phase": phase, "t": now(), "arm": a.arm, "dev_only": True, "dry": bool(a.dry),
         "commit": h, "tree_dirty": d, "logic_commit": lh, "logic_tree_dirty": ld, "script_sha256": sha(Path(__file__).resolve()),
         "logic_files_sha256": {f: sha(a.logic / f) for f in LOGIC_FILES}, "kb_sha256": kb_sha,
         "from_L_sha256": sha(a.from_L) if a.from_L else None,
         "sentences_sha256": hashlib.sha256(json.dumps([SENT, NONE_EN, SYSTEM_GOAL, SYSTEM_CHECK, CHECK_GBNF],
                                                       ensure_ascii=False).encode()).hexdigest(),
         "lvc_sha256": hashlib.sha256(json.dumps([CONTRAST, CONTRAST_SLOTS, ORDER_C, SYSTEM_GOAL_C, SYSTEM_CHECK_C],
                                                 ensure_ascii=False).encode()).hexdigest()}
    if base:
        m.update(endpoint=base, model=model_name(base), model_requested=a.model)
    return m


def selftest(R, F, kb, items, gold_path, contrast: bool = False) -> dict:
    rep = {"items": 0, "sentences_checked": 0, "grammar_parser_disagree": 0, "roundtrip_fail": 0, "gold_checked": 0,
           "gold_roundtrip_fail": 0, "gold_not_offered": 0, "cap_items": 0}
    gold = {}
    if gold_path:
        for x in Path(gold_path).read_text().splitlines():
            if x.strip():
                r = json.loads(x)
                gold[r["id"]] = r
    for it in items:
        q = it["q"]
        names = R.names_for(kb, [], q)
        units, images = R.mentioned(q, kb.known_units()), R.mentioned(q, kb.known_images())
        grammar = gbnf_goal(names, units, images, contrast)
        grx = re.compile(gbnf_regex(grammar))
        rep["items"] += 1
        cands = [None]
        p = pools(names, units, images)
        for t in allowed(names, units, images, contrast):
            combos = list(itertools.product(*[p[s] for s in slots_of(t)]))
            if len(combos) > 400:
                combos, rep["cap_items"] = combos[:400], rep["cap_items"] + 1
            cands += [(t, c[0], c[1] if len(c) > 1 else None) for c in combos]
        for g in cands:
            s = render(g)
            rep["sentences_checked"] += 1
            if not grx.fullmatch(s):
                rep["grammar_parser_disagree"] += 1
            back, err = parse_sentence(s, names, units, images, contrast)
            if err or back != g:
                rep["roundtrip_fail"] += 1
        if it["id"] in gold:
            for atom in gold[it["id"]]["gold"] if isinstance(gold[it["id"]]["gold"], list) else [gold[it["id"]]["gold"]]:
                g, err = R.parse_goal(atom)
                if err:
                    continue
                rep["gold_checked"] += 1
                if g is not None and g not in cands:
                    rep["gold_not_offered"] += 1
                    continue
                back, err2 = parse_sentence(render(g), names, units, images, contrast)
                if err2 or back != g:
                    rep["gold_roundtrip_fail"] += 1
    return rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--logic", required=True, type=Path)
    ap.add_argument("--kb", required=True, type=Path)
    ap.add_argument("--questions", required=True, type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--arm", choices=["LVa", "LVb", "LV", "LVc"])
    ap.add_argument("--from-L", dest="from_L", type=Path)
    ap.add_argument("--endpoint")
    ap.add_argument("--model")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--gold", type=Path)
    a = ap.parse_args()
    sys.path.insert(0, str(a.logic.resolve()))
    from vi_mcp import inventory_facts as F
    from vi_mcp import inventory_rules as R
    from vi_mcp import inventory_shadow as S
    kb_sha = sha(a.kb)
    if kb_sha != KB_SHA:
        sys.exit(f"knowledge base sha256 {kb_sha} is not the pinned {KB_SHA}")
    kb = F.Kb(sorted(set(x.strip() for x in a.kb.read_text().splitlines() if x.strip())))
    pages, every = F.Pages({}), list(kb.by_page)
    items = [json.loads(x) for x in a.questions.read_text().splitlines() if x.strip()]
    if a.selftest:
        print(json.dumps({"plain": selftest(R, F, kb, items, a.gold), "contrast_LVc": selftest(R, F, kb, items, a.gold, True)}))
        return
    if not a.arm or not a.out:
        sys.exit("--arm and --out are needed")
    if a.arm == "LVb" and not a.from_L:
        sys.exit("--arm LVb needs --from-L (arm L's recorded finals)")
    if not a.dry and not a.endpoint:
        sys.exit("an endpoint is needed unless --dry")
    if a.out.exists():
        sys.exit(f"{a.out} exists: every run writes a NEW file")
    base = a.endpoint.rstrip("/") if a.endpoint else None
    call = fake_call if a.dry else make_call(base, a.model, S)
    fromL = {}
    if a.from_L:
        for x in a.from_L.read_text().splitlines():
            r = json.loads(x)
            if r.get("kind") != "meta":
                fromL[r["id"]] = r.get("final")
    counts = {"items": 0, "final_atom": 0, "final_none": 0, "final_null": 0, "check_same": 0, "check_different": 0, "check_other": 0}
    with open(a.out, "x", encoding="utf-8") as f:
        def put(obj):
            f.write(json.dumps(obj, ensure_ascii=False) + "\n")
            f.flush()
        start = meta(a, kb_sha, base, "start")
        put(start)
        for it in items:
            q, t0 = it["q"], now()
            names = R.names_for(kb, [], q)
            units, images = R.mentioned(q, kb.known_units()), R.mentioned(q, kb.known_images())
            row = {"id": it["id"], "lang": it.get("lang"), "arm": a.arm,
                   "sizes": {"names": len(names), "units": len(units), "images": len(images)}, "rounds": [], "check": None}
            try:
                if a.arm == "LVb":
                    pre = fromL.get(it["id"])
                    goal, err = R.parse_goal(pre) if pre else (None, "missing_in_L")
                    ok = pre is not None and err is None
                    row["pre_check_final"] = pre
                    row["rounds"] = [{"atom": pre, "error": err, "from_L": True}]
                else:
                    rounds, ok = goal_step(R, kb, pages, every, q, names, units, images, call, contrast=a.arm == "LVc")
                    row["rounds"] = rounds
                    goal = None
                    if ok:
                        goal, _ = R.parse_goal(rounds[-1]["atom"])
                    row["pre_check_final"] = rounds[-1]["atom"] if ok else None
                if not ok:
                    row.update(final=None, final_error=row["rounds"][-1].get("error") or "no_round")
                elif goal is None or a.arm == "LVa":
                    row.update(final=atom_str(goal), final_error=None)
                else:
                    c = check_step(q, goal, call, SYSTEM_CHECK_C if a.arm == "LVc" else SYSTEM_CHECK)
                    row["check"] = c
                    counts["check_" + (c["verdict"] or "other")] += 1
                    row.update(final=atom_str(goal) if c["verdict"] == "same" else "goal(none).", final_error=None)
            except Exception as e:  # noqa: BLE001 — a technical failure of this item: recorded, the run goes on
                row.update(final=None, final_error="exception", error=f"{type(e).__name__}: {str(e)[:200]}")
            row.update(t0=t0, t1=now())
            put(row)
            counts["items"] += 1
            counts["final_null" if row["final"] is None else "final_none" if row["final"] == "goal(none)." else "final_atom"] += 1
        end = meta(a, kb_sha, base, "end")
        if base:
            end["model_changed"] = start.get("model") != end["model"]
        end["counts"] = counts
        put(end)
    print(json.dumps(counts))


if __name__ == "__main__":
    main()
