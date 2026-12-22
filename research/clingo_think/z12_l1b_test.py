"""PREREG_CT_Z12_L1B §4: the test. A local open model (Gemma) writes sentences for the five slots; code filters them; a fresh Claude agent
formalises each one without seeing its slot or gold; clingo keeps the equivalent ones. Each kept wording goes into 10 fresh depth-7 items in
which every other sentence is of families 0-2. W is the work directory, N the round (1-3).
  prompt SLOT             print the author prompt of a slot
  author W N URL MODEL    W/author_rN.json: one call per slot that still has fewer than 20 usable wordings
  filter W N              W/filtered_rN.json, W/verify_items_rN.json, W/verifier_prompt_rN.txt
  check W N               W/verify_rN.json (the agent's reply) -> W/checked_rN.json, W/kept.json; prints the slots that need another round
  build W OUT             W/kept.json -> OUT/testL1B.jsonl
The frozen functions of z12_pool (placeholders_ok, equivalent) and z12_l1_a2 (filter_slot, recursive, verifier prompt) are used unchanged."""
import hashlib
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
import z12_l1_a2 as A2  # noqa: E402
import z12_l1_data as D  # noqa: E402
import z12_pool as P  # noqa: E402

SLOTS = ("plain", "join", "inv", "neg", "target")
N_ASK, K, MIN_K, ROUNDS, ITEMS, MIN_SLOTS = 40, 20, 10, 3, 10, 3
SAMPLING = {"temperature": 1.0, "top_p": 0.95, "top_k": 64, "min_p": 0.0}  # model card; min_p off (llama.cpp's own default is 0.05)
A2_DIR = Path.home() / "Dev/data/ct/z12_l1/a2"
WORD = re.compile(r"[A-Za-z]+(?:['’-][A-Za-z]+)*")


def author_prompt(slot):
    keep = ", ".join(sorted({"{" + p + "}" for p in P.PLACEHOLDER.findall(P.family(slot, 0))}))
    two = " One sentence, or two short ones on the same line." if slot == "target" else " One sentence per line."
    return (
        "You are writing English test sentences for a study of how a small language model reads rules.\n\n"
        "Every test starts with this reading line, which you may rely on:\n"
        f"{SD.READING}\n\n"
        f"Write {N_ASK} different English sentences, each stating exactly this clingo rule (X, Y, Z are variables; 'not' means the fact is "
        f"absent):\n{A2.SLOT_RULES[slot]}\n\n"
        "Requirements:\n"
        f"- Keep the placeholders {keep} exactly as written, braces included; each of them appears at least once. They are replaced later by "
        "names such as p1 or s50. No other names, no variables such as X or Y, no round brackets, no clingo syntax, no digits.\n"
        "- Plain English.\n"
        "- Each sentence must mean exactly the rule, no more and no less. Which thing comes first and which comes second must be clear.\n"
        f"- Make the {N_ASK} sentences as different from each other as you can, in words and in structure. Avoid stock phrasings.\n\n"
        f"Reply with the sentences only, numbered 1 to {N_ASK}.{two}")


def seed(*parts):
    return int(hashlib.sha256(":".join(("ct-z12-l1b",) + tuple(map(str, parts))).encode()).hexdigest()[:8], 16)


def call(url, model, prompt, sampling, sd):
    """one chat call, thinking off, no token cap -> (text, finish reason, usage, seconds)"""
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "seed": sd,
            "chat_template_kwargs": {"enable_thinking": False}, **sampling}
    req = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=1800) as r:
        d = json.loads(r.read())
    c = d["choices"][0]
    return c["message"]["content"], c.get("finish_reason"), d.get("usage", {}), round(time.time() - t0, 1)


def numbered(text):
    """the numbered lines of a reply, without number, list marks, quotes or markdown emphasis; unnumbered lines are not sentences"""
    out = []
    for line in text.splitlines():
        m = re.match(r"^\s*[*_]*(\d+)[.)][*_]*\s+(.*)$", line)
        if m:
            s = m.group(2).strip().strip("*`\"“”").strip()
            if s:
                out.append(s)
    return out


def letters_ok(s):
    """outside the placeholders every word is plain English letters (hyphen and apostrophe inside a word are fine)"""
    t = re.sub(r"[.,;:!?\"‘“”–—]", " ", P.PLACEHOLDER.sub(" w ", s).replace(" w -", " w "))
    return all(WORD.fullmatch(w.strip("'’-")) for w in t.split() if w.strip("'’-"))


def format_ok(slot, s):
    try:
        return bool(s.format(**P.INST))
    except (KeyError, IndexError, ValueError):
        return False


def load(p, default=None):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def dump(p, x):
    assert not p.exists(), f"{p} exists"
    p.write_text(json.dumps(x, indent=1), encoding="utf-8")


def usable(w, upto):
    """slot -> [sentences that passed filters and check], rounds 1..upto in author order"""
    out = {s: [] for s in SLOTS}
    for n in range(1, upto + 1):
        c = load(w / f"checked_r{n}.json", {})
        for s in SLOTS:
            out[s] += [x["s"] for x in c.get(s, []) if x["ok"]]
    return out


def cmd_author(w, n, url, model):
    assert 1 <= n <= ROUNDS
    have = usable(w, n - 1)
    out = {}
    for slot in SLOTS:
        if n > 1 and len(have[slot]) >= K:
            continue
        prompt, sd = author_prompt(slot), seed("test", slot, n)
        text, fin, usage, sec = call(url, model, prompt, SAMPLING, sd)
        out[slot] = {"seed": sd, "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(), "finish": fin, "usage": usage, "seconds": sec,
                     "raw": text, "sentences": numbered(text)[:N_ASK]}
        print(slot, "finish", fin, "sentences", len(out[slot]["sentences"]), "seconds", sec, flush=True)
    dump(w / f"author_r{n}.json", out)


def cmd_filter(w, n):
    raw = load(w / f"author_r{n}.json")
    train, f34 = A2.train_wordings(), A2.heldout_family_bigrams()
    a2 = load(A2_DIR / "filtered.json")
    out, items = {}, []
    for slot in SLOTS:
        seen = {A2.norm(s) for s in a2[slot]["passed_filters"]}
        for k in range(1, n):
            seen |= {A2.norm(s) for s in (load(w / f"author_r{k}.json", {}).get(slot) or {"sentences": []})["sentences"]}
        sents, dropped = [], {}
        for s in (raw.get(slot) or {"sentences": []})["sentences"]:
            if not P.placeholders_ok(slot, s) or not format_ok(slot, s):
                dropped[s] = "placeholders or syntax"
            elif not A2.script_ok(s) or not letters_ok(s):
                dropped[s] = "letters: a word is not plain English letters"
            else:
                sents.append(s)
        kept, d = A2.filter_slot(slot, sents, train, f34, seen)
        dropped.update(d)
        out[slot] = {"passed_filters": kept, "dropped": dropped}
        items += [(slot, i, s) for i, s in enumerate(kept)]
    random.Random(f"ct-z12-l1b:verify-order:{n}").shuffle(items)
    ver = [{"n": k + 1, "slot": slot, "i": i, "s": s, "filled": s.format(**P.INST)} for k, (slot, i, s) in enumerate(items)]
    dump(w / f"filtered_r{n}.json", out)
    dump(w / f"verify_items_r{n}.json", ver)
    (w / f"verifier_prompt_r{n}.txt").write_text(
        A2.VERIFIER_PROMPT_HEAD + "\n".join(f"{v['n']}. {v['filled']}" for v in ver) + "\n", encoding="utf-8")
    print(json.dumps({s: {"passed": len(out[s]["passed_filters"]), "dropped": len(out[s]["dropped"])} for s in SLOTS}))


def verdict(slot, code):
    if not code:
        return False, "empty reply"
    ok, why = P.equivalent(slot, code)
    if ok and slot == "target" and not A2.recursive(code, "s60"):
        return False, "not recursive (an unrolled program only matches on bounded fact sets)"
    return ok, why


def cmd_check(w, n):
    ans = load(w / f"verify_r{n}.json")
    out = {s: [] for s in SLOTS}
    for v in sorted(load(w / f"verify_items_r{n}.json"), key=lambda v: (v["slot"], v["i"])):
        code = [x.strip() for x in ans.get(str(v["n"]), []) if isinstance(x, str) and x.strip()]
        ok, why = verdict(v["slot"], code)
        out[v["slot"]].append({"s": v["s"], "ok": ok, "why": why, "code": code})
    dump(w / f"checked_r{n}.json", out)
    have = usable(w, n)
    again = [s for s in SLOTS if len(have[s]) < K]
    written = {s: sum(len((load(w / f"author_r{k}.json", {}).get(s) or {"sentences": []})["sentences"]) for k in range(1, n + 1)) for s in SLOTS}
    status = {"round": n, "written": written, "usable": {s: len(v) for s, v in have.items()}, "another round": again if n < ROUNDS else []}
    if not again or n == ROUNDS:
        kept = {s: v[:K] for s, v in have.items() if len(v) >= MIN_K}
        status["slots left"] = list(kept)
        status["lever"] = "goes on" if len(kept) >= MIN_SLOTS else "STOPS: fewer than three slots"
        dump(w / "kept.json", {"slots": kept, "status": status})
    print(json.dumps(status))


def place(item, slot, sentence, rnd):
    """the item with the one sentence of `slot` replaced: the target sentence, or that of a link of this form (a seeded choice if both are)"""
    R = item["rules"]
    if slot == "target":
        name, new = R["T"], sentence.format(T=R["T"], L1=R["L1"]["name"], L2=R["L2"]["name"])
    else:
        r = rnd.choice([R[k] for k in ("L1", "L2") if R[k]["form"] == slot])
        name, new = r["name"], sentence.format(R=r["name"], A=r["a"], B=r["b"], C=r["c"])
    head, sents, question = D.split_problem(item["problem"])
    hit = [i for i, s in enumerate(sents) if (name in D.NAME.findall(s)) and (slot == "target" or R["T"] not in D.NAME.findall(s))]
    assert len(hit) == 1, (item["id"], slot, hit)
    sents[hit[0]] = new
    out = dict(item)
    out["problem"] = head + "\nRules:\n" + "\n".join([SD.READING] + sents) + "\n" + question
    assert set(D.NAME.findall(out["problem"])) == set(D.NAME.findall(item["problem"])), item["id"]
    out["l1b_name"], out["templates"] = name, "l1b"
    return out


def cmd_build(w, out):
    kept = load(w / "kept.json")["slots"]
    res, facts = [], set()
    for slot, sents in kept.items():
        for i, s in enumerate(sents):
            rnd, n = random.Random(f"ct-z12-l1b:test:{slot}:{i}"), 0
            while n < ITEMS:
                it = SD.make_item(rnd, 7, "c2", "main", "train", f"testL1B-{slot}-{i}-{n}")
                if it is None or (slot != "target" and slot not in (it["rules"]["L1"]["form"], it["rules"]["L2"]["form"])):
                    continue
                if SD.clingo_answers(it["G"] + it["facts_prog"]) != [[it["answer"]]]:
                    continue
                it = place(it, slot, s, rnd)
                it["l1b"] = [slot, i]
                assert it["facts_prog"] not in facts
                facts.add(it["facts_prog"]); res.append(it); n += 1
    out.mkdir(parents=True, exist_ok=True)
    assert not (out / "testL1B.jsonl").exists()
    D.write(out / "testL1B.jsonl", res)
    print(json.dumps({"items": len(res), "wordings": {s: len(v) for s, v in kept.items()}}))


def main():
    a = sys.argv[1:]
    if a[0] == "prompt":
        print(author_prompt(a[1]))
    elif a[0] == "author":
        cmd_author(Path(a[1]), int(a[2]), a[3], a[4])
    elif a[0] in ("filter", "check"):
        {"filter": cmd_filter, "check": cmd_check}[a[0]](Path(a[1]), int(a[2]))
    elif a[0] == "build":
        cmd_build(Path(a[1]), Path(a[2]))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
