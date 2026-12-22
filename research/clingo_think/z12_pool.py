"""PREREG_CT_Z12_L1 §4: the wording pool. A teacher writes new English wordings of every slot; a held-out lexicon filter keeps them
apart from phrasing families 3 and 4; a separate teacher call formalises each remaining wording, and clingo keeps it only if that
formalisation is equivalent to the slot's gold clauses on 20 random fact sets.

Slots: the six link forms (plain, join, filter, inv, union, neg), the target (reach) and the question. Family 0 (s2_data.py) is the
sentence shown to the teacher; families 1-4 and the reading line are never shown in the generation prompt.
Teacher: an OpenAI-compatible chat endpoint (TEACHER_URL), one request at a time, thinking off, no token cap.
usage: z12_pool.py --url URL --model NAME --out pool.json [--calls-per-slot 6] [--slots a,b] [--seed-tag ct-z12-l1:pool]"""
import argparse
import hashlib
import itertools
import json
import random
import re
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import s2_data as SD  # noqa: E402

FAMILY4 = {
    "plain": "Wherever {A} leads, {R} leads too.",
    "join": "Taking an {A} step and then a {B} step makes an {R} step from the first place to the last.",
    "filter": "An {A} step that lands on something {C} is an {R} step.",
    "inv": "Each {A} step, taken in the opposite direction, is an {R} step.",
    "union": "{R} leads wherever {A} leads and wherever {B} leads.",
    "neg": "An {A} step that does not land on something {C} is an {R} step.",
    "target": "An {T} trip begins with exactly one {L1} step and may go on with {L2} steps as often as wanted, also never; it goes "
              "from where it begins to where it stops.",
    "question": "Question: which {C} thing can {A} get to by an {T} trip?",
}
FORMS = ("plain", "join", "filter", "inv", "union", "neg")
SLOTS = FORMS + ("target", "question")
STOP = set("""a an the of to from in on at by for with and or but not no nor as is are be been being it its this that these those
there their them they he she we you one ones other another some something any each every all both either neither which what who whom
whose when where whenever wherever if then than so such also too only just again more most less very own same
do does did done has have had can could may might will would shall should must""".split())
PLACEHOLDER = re.compile(r"\{(A|B|C|R|T|L1|L2)\}")
INST = {"A": "p1", "B": "p2", "C": "q1", "R": "s50", "T": "s60", "L1": "s51", "L2": "s52"}
INST_Q = {"A": "e1", "C": "q1", "T": "s60"}
GEN_SAMPLING = {"temperature": 0.7, "top_p": 0.8, "top_k": 20}


def family(slot, i):
    if slot in FORMS:
        return SD.T_FORM_P[slot][i]
    if slot == "target":
        return SD.T_TARGET_P["reach"][i]
    return SD.T_QUESTION_P[i]


def gold_clauses(slot):
    if slot in FORMS:
        return SD.clauses("s50", slot, "p1", "p2", "q1"), "s50", 2
    if slot == "target":
        return ["s60(X,Y) :- s51(X,Y).", "s60(X,Y) :- s60(X,Z), s52(Z,Y)."], "s60", 2
    return ["answer(Y) :- s60(e1,Y), q1(Y)."], "answer", 1


def words(s):
    return re.findall(r"[a-z]+", PLACEHOLDER.sub(" ", s.lower()))


def content(s):
    return [w for w in words(s) if w not in STOP]


def bigrams(s):
    c = content(s)
    return set(zip(c, c[1:]))


def lexicon():
    fam012 = [family(s, i) for s in SLOTS for i in range(3)]
    fam34 = [family(s, 3) for s in SLOTS] + list(FAMILY4.values())
    held = set(itertools.chain.from_iterable(content(s) for s in fam34)) - set(itertools.chain.from_iterable(content(s) for s in fam012))
    big = set().union(*[bigrams(s) for s in fam34])
    return held, big


def placeholders_ok(slot, s):
    want = sorted(PLACEHOLDER.findall(family(slot, 0)))
    got = sorted(PLACEHOLDER.findall(s))
    if set(got) != set(want):
        return False  # the same placeholders, each at least once
    if re.search(r"\b[XYZ]\b|:-|\(", PLACEHOLDER.sub("", s)):
        return False  # variables, clingo syntax or brackets
    if slot == "question":
        return s.startswith("Question:") and s.rstrip().endswith("?")
    return True


def chat(url, model, prompt, sampling, seed):
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "seed": seed,
            "chat_template_kwargs": {"enable_thinking": False}, **sampling}
    req = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=900) as r:
        d = json.loads(r.read())
    return d["choices"][0]["message"]["content"], d.get("usage", {}), round(time.time() - t0, 2)


def gen_prompt(slot):
    gold, _h, _a = gold_clauses(slot)
    keep = ", ".join(sorted(set("{" + p + "}" for p in PLACEHOLDER.findall(family(slot, 0)))))
    kind = "question" if slot == "question" else "rule"
    extra = ' Every sentence must start with "Question:" and end with "?".' if slot == "question" else ""
    return (f"Here is an English {kind} with placeholders in braces, and what it means as a clingo rule (placeholders filled in as "
            f"examples).\n\nSentence: {family(slot, 0)}\nMeaning: {' '.join(gold)}\n\n"
            f"Write 10 different English sentences that mean exactly the same. Vary the words and the sentence structure. Keep the "
            f"placeholders {keep} exactly as written; use each of them at least once. Plain English only: no clingo, no "
            f"variables such as X or Y, no brackets.{extra} One sentence per line, numbered 1 to 10.")


def verify_prompt(slot, sentence):
    filled = sentence.format(**(INST_Q if slot == "question" else INST))
    head = {"target": "s60", "question": "answer"}.get(slot, "s50")
    what = ("one clingo rule with head answer(Y) that finds the things the question asks for" if slot == "question" else
            f"the clingo rule or rules that define {head}(X,Y)")
    return (SD.READING + "\n" + "Relations such as p1, p2, s51 and s52 are given as facts of this form.\n\n"
            f"Sentence: {filled}\n\nWrite {what}. Use only the names in the sentence. Output only the clingo code, nothing else.")


def extract_code(text):
    text = re.sub(r"```[a-z]*", "", text)
    return [l.strip() for l in text.splitlines() if l.strip().endswith(".") and ":-" in l]


def random_facts(rnd, slot):
    ents = [f"e{i}" for i in range(1, 13)]
    preds = ["p1", "p2"] + (["s51", "s52"] if slot in ("target", "question") else [])
    out = set()
    for _ in range(rnd.randint(10, 30)):
        out.add(f"{rnd.choice(preds)}({rnd.choice(ents)},{rnd.choice(ents)})")
    if slot == "question":
        for _ in range(rnd.randint(3, 10)):
            out.add(f"s60({rnd.choice(['e1'] + ents)},{rnd.choice(ents)})")
    for _ in range(rnd.randint(2, 8)):
        out.add(f"q1({rnd.choice(ents)})")
    return "".join(f + ".\n" for f in sorted(out))


def extension(program, head, arity):
    import clingo  # noqa: PLC0415
    ctl = clingo.Control(["--warn=none", "-n", "2"])
    ctl.add("base", [], program)
    ctl.ground([("base", [])])
    models = []
    ctl.solve(on_model=lambda m: models.append(sorted(str(s) for s in m.symbols(atoms=True)
                                                     if s.name == head and len(s.arguments) == arity)))
    return models


def equivalent(slot, code, k=20):
    gold, head, arity = gold_clauses(slot)
    if slot == "target" and any(re.match(r"\s*s5[12]\s*\(", l) for l in code):
        return False, "redefines a given relation"
    rnd = random.Random(f"ct-z12-l1:verify:{slot}:{hashlib.sha256(' '.join(code).encode()).hexdigest()[:12]}")
    for _ in range(k):
        f = random_facts(rnd, slot)
        if slot == "question":  # s60 is given as facts here; the rule must not redefine it
            if any(re.match(r"\s*s60\s*\(", l) for l in code):
                return False, "redefines a given relation"
        try:
            g = extension("\n".join(gold) + "\n" + f, head, arity)
            m = extension("\n".join(code) + "\n" + f, head, arity)
        except RuntimeError as e:
            return False, f"clingo error: {str(e)[:120]}"
        if g != m:
            return False, "not equivalent"
    return True, "equivalent"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True); ap.add_argument("--model", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--calls-per-slot", type=int, default=6); ap.add_argument("--slots", default=",".join(SLOTS))
    ap.add_argument("--seed-tag", default="ct-z12-l1:pool")
    a = ap.parse_args()
    held, held_big = lexicon()
    out_p = Path(a.out)
    res = json.loads(out_p.read_text()) if out_p.exists() else {"held_lexicon": sorted(held), "slots": {}, "calls": []}
    for slot in a.slots.split(","):
        rec = res["slots"].setdefault(slot, {"generated": [], "dropped": {}, "kept": [], "rejected": []})
        seen = set(rec["generated"])
        for c in range(a.calls_per_slot):
            seed = int(hashlib.sha256(f"{a.seed_tag}:{slot}:{c}".encode()).hexdigest()[:8], 16)
            text, usage, sec = chat(a.url, a.model, gen_prompt(slot), GEN_SAMPLING, seed)
            res["calls"].append({"kind": "generate", "slot": slot, "call": c, "seed": seed, "seconds": sec, "usage": usage})
            for line in text.splitlines():
                s = re.sub(r"^\s*\d+[.)]\s*", "", line).strip()
                if not s or s in seen:
                    continue
                seen.add(s); rec["generated"].append(s)
            out_p.write_text(json.dumps(res, indent=1))
        for s in rec["generated"]:
            if s in {x["s"] for x in rec["kept"] + rec["rejected"]} or s in rec["dropped"]:
                continue
            try:
                ok_ph = placeholders_ok(slot, s) and verify_prompt(slot, s) is not None
            except (KeyError, IndexError, ValueError):
                ok_ph = False
            if not ok_ph:
                rec["dropped"][s] = "placeholders or syntax"; continue
            hw = sorted(set(content(s)) & held)
            if hw:
                rec["dropped"][s] = "held-out word: " + ",".join(hw); continue
            hb = sorted(bigrams(s) & held_big)
            if hb:
                rec["dropped"][s] = "held-out bigram: " + ",".join(" ".join(b) for b in hb); continue
            seed = int(hashlib.sha256(f"{a.seed_tag}:verify:{slot}:{s}".encode()).hexdigest()[:8], 16)
            text, usage, sec = chat(a.url, a.model, verify_prompt(slot, s), {"temperature": 0.0}, seed)
            res["calls"].append({"kind": "verify", "slot": slot, "seconds": sec, "usage": usage})
            code = extract_code(text)
            ok, why = equivalent(slot, code) if code else (False, "no clingo rule in the reply")
            (rec["kept"] if ok else rec["rejected"]).append({"s": s, "code": code, "why": why})
            out_p.write_text(json.dumps(res, indent=1))
        print(slot, "generated", len(rec["generated"]), "dropped", len(rec["dropped"]), "kept", len(rec["kept"]),
              "rejected", len(rec["rejected"]), flush=True)
    out_p.write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
