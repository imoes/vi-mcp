"""PREREG_CT_Z12_L1B §3: new training wordings from Qwen4. Code gives 12 sentence frames per slot, filters, and draws; Qwen4 writes the sentences
and formalises each one in a fresh call; clingo decides. Two generation calls of 10 sentences per frame; a frame is verified until 5 are kept.
  run W OUT URL MODEL     W/kept.json (the test, only for its slots and bigrams) -> OUT (resumable: a finished frame is skipped)
  final OUT POOL          the link-noun cap and the minimum -> POOL
The server pin (model, build, speculative settings) and a probe (a one-word reply, no null logprob) are read at the start, every 50 calls and at
the end; a change or a failed probe ends the run."""
import json
import math
import re
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import s2_data as SD  # noqa: E402
import z12_l1_a2 as A2  # noqa: E402
import z12_l1b_test as T  # noqa: E402
import z12_pool as P  # noqa: E402
from z12_pool_a1 import GEN_SAMPLING_A1, chat, script_ok  # noqa: E402

FRAMES = {
    "active": "the new relation's placeholder is the subject, with an active verb such as 'connects', 'joins' or 'relates'",
    "movement": "the new relation's placeholder is the subject, with a verb of movement such as 'leads', 'takes' or 'runs'",
    "passive": "passive voice about the things that are connected, for example 'is joined to' or 'is reached from'",
    "if_then": "an if-then sentence about one thing and another thing",
    "whenever": "a sentence that begins with 'Whenever' and speaks of a source and a target",
    "definition": "a definition, for example with 'is defined as', 'means' or 'we say that'",
    "pairs": "relations as sets of ordered pairs, speaking of a pair's first and second member",
    "table": "relations as tables of rows, speaking of the first and the second column",
    "graph": "the language of graphs: nodes and edges of a given kind",
    "instruction": "an instruction in the imperative to someone who builds the new relation from the given facts",
    "two_sentences": "two short sentences on one line",
    "role": "the placeholders as role nouns, without a word of direction, for example 'the {A} of a thing' for what a thing's link leads to",
}
CALLS, CAP, MIN_KEPT, MIN_FRAMES, PROBE_EVERY = 2, 5, 30, 8, 50
LINK = re.compile(r"\blinks?\b", re.I)


class Stop(Exception):
    pass


def frame_text(frame, slot):
    return FRAMES[frame].replace("{A}", "{L1}" if slot == "target" else "{A}")


def gen_prompt(slot, frame, held):
    keep = ", ".join(sorted({"{" + p + "}" for p in P.PLACEHOLDER.findall(P.family(slot, 0))}))
    return (f"{SD.READING}\n\nA relation is defined by this clingo rule, with placeholders in braces:\n{A2.SLOT_RULES[slot]}\n\n"
            f"Write 10 different English sentences that each state exactly this rule, no more and no less, all in this style: "
            f"{frame_text(frame, slot)}.\n\n"
            f"- Keep the placeholders {keep} exactly as written, braces included; use each of them at least once in every sentence.\n"
            "- Plain English words only: no clingo, no variables such as X or Y, no round brackets, no digits.\n"
            "- It must be clear which thing comes first and which comes second.\n"
            "- Avoid the nouns 'link' and 'links'.\n"
            f"- Do not use any of these words: {', '.join(sorted(held))}.\n\n"
            "One per line, numbered 1 to 10.")


def get(url, path):
    with urllib.request.urlopen(url.rstrip("/") + path, timeout=60) as r:
        return json.loads(r.read())


def flat(x, pre=""):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from flat(v, f"{pre}.{k}")
    else:
        yield pre, x


def pin(url):
    m, p, s = get(url, "/v1/models")["data"][0], get(url, "/props"), get(url, "/slots")
    meta = m.get("meta") or {}
    spec = sorted({f"{k}={v}" for slot in s for k, v in flat(slot) if "spec" in k.lower() and "n_" not in k.lower().rsplit(".", 1)[-1]})
    return {"model": m["id"], "n_params": meta.get("n_params"), "size": meta.get("size"), "build": p.get("build_info"),
            "path": p.get("model_path"), "slots": len(s), "speculative (from /slots)": spec}


def probe(url, model):
    body = {"model": model, "messages": [{"role": "user", "content": "Reply with the single word OK."}], "temperature": 0, "logprobs": True,
            "chat_template_kwargs": {"enable_thinking": False}}
    req = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        c = json.loads(r.read())["choices"][0]
    toks = (c.get("logprobs") or {}).get("content") or []
    lp = [t.get("logprob") for t in toks]
    ok = "OK" in (c["message"]["content"] or "").upper() and bool(lp) and all(isinstance(x, (int, float)) and math.isfinite(x) for x in lp)
    return ok, {"reply": c["message"]["content"], "logprobs": lp}


def prepare(w):
    """slot -> banned content bigrams (families 3-4, A2's scored wordings and the new test's wordings of the slot); the held-out words"""
    test, a2 = T.load(w / "kept.json")["slots"], T.load(T.A2_DIR / "kept.json")["slots"]
    f34 = A2.heldout_family_bigrams()
    ban = {s: f34.union(*[A2.bigrams_a2(x) for x in test[s] + a2[s]["kept"]]) for s in test}
    norm = {s: {A2.norm(x) for x in test[s] + a2[s]["kept"]} | {A2.norm(x) for x in A2.train_wordings()[s]} for s in test}
    return ban, norm, P.lexicon()[0]


def why_drop(slot, s, ban, norm, held, seen):
    if not P.placeholders_ok(slot, s) or not T.format_ok(slot, s):
        return "placeholders or syntax"
    if not script_ok(s) or not T.letters_ok(s):
        return "letters: a word is not plain English letters"
    if A2.norm(s) in seen or A2.norm(s) in norm:
        return "duplicate"
    hw = sorted(set(A2.content_a2(s)) & held)
    if hw:
        return "held-out word: " + ",".join(hw)
    hb = sorted(" ".join(b) for b in A2.bigrams_a2(s) & ban)
    return "banned bigram: " + ",".join(hb) if hb else None


def cmd_run(w, out, url, model):
    ban, norm, held = prepare(w)
    res = T.load(out, {"pin": None, "probes": [], "calls": [], "slots": {}})
    first = pin(url)
    if res["pin"] is None:
        res["pin"] = first
    save = lambda: out.write_text(json.dumps(res, indent=1), encoding="utf-8")  # noqa: E731

    def check():
        now, (ok, rec) = pin(url), probe(url, model)
        res["probes"].append({"t": time.strftime("%FT%TZ", time.gmtime()), "after_calls": len(res["calls"]), "ok": ok, **rec}); save()
        if now != res["pin"]:
            raise Stop(f"the server changed: {now}")
        if not ok:
            raise Stop(f"the probe failed: {rec}")

    def ask(kind, slot, frame, prompt, sampling, sd):
        text, usage, sec = chat(url, model, prompt, sampling, sd)
        res["calls"].append({"kind": kind, "slot": slot, "frame": frame, "seed": sd, "seconds": sec, "usage": usage})
        if len(res["calls"]) % PROBE_EVERY == 0:
            check()
        return text

    check()
    for slot in ban:
        frames = res["slots"].setdefault(slot, {})
        for frame in FRAMES:
            if frames.get(frame, {}).get("done"):
                continue
            rec = frames[frame] = {"generated": [], "dropped": {}, "rejected": [], "kept": [], "done": False}
            for c in range(CALLS):
                rec["generated"] += T.numbered(ask("generate", slot, frame, gen_prompt(slot, frame, held), GEN_SAMPLING_A1,
                                                   T.seed("pool", slot, frame, c)))[:10]
            seen = {A2.norm(x["s"]) for f, r in frames.items() if f != frame for x in r["kept"] + r["rejected"]}
            for s in rec["generated"]:
                if len(rec["kept"]) >= CAP:
                    break
                why = why_drop(slot, s, ban[slot], norm[slot], held, seen)
                seen.add(A2.norm(s))
                if why:
                    rec["dropped"][s] = why; continue
                code = P.extract_code(ask("verify", slot, frame, P.verify_prompt(slot, s), {"temperature": 0.0}, T.seed("verify", slot, s)))
                ok, why = T.verdict(slot, code)
                (rec["kept"] if ok else rec["rejected"]).append({"s": s, "code": code, "why": why})
            rec["done"] = True; save()
            print(slot, frame, "kept", len(rec["kept"]), "rejected", len(rec["rejected"]), "dropped", len(rec["dropped"]), flush=True)
    check()


def finalize(res):
    out, short = {}, {}
    for slot, frames in res["slots"].items():
        rows = [(f, x["s"]) for f in FRAMES for x in frames[f]["kept"]]
        free = sum(1 for _, s in rows if not LINK.search(P.PLACEHOLDER.sub(" ", s)))
        left, keep = free // 3, {}  # at most a quarter of the slot's new sentences may use the noun "link"
        for f, s in rows:
            if LINK.search(P.PLACEHOLDER.sub(" ", s)):
                if left == 0:
                    continue
                left -= 1
            keep.setdefault(f, []).append(s)
        out[slot] = keep
        n = sum(map(len, keep.values()))
        if n < MIN_KEPT or len(keep) < MIN_FRAMES:
            short[slot] = {"kept": n, "frames": len(keep)}
    return {"slots": out, "short (the coordinator decides before any training)": short}


def main():
    a = sys.argv[1:]
    if a[0] == "run":
        try:
            cmd_run(Path(a[1]), Path(a[2]), a[3], a[4])
        except Stop as e:
            raise SystemExit(f"STOP {e}")
    elif a[0] == "final":
        res = T.load(Path(a[1]))
        assert all(r["done"] for fr in res["slots"].values() for r in fr.values()) and all(len(fr) == len(FRAMES) for fr in res["slots"].values())
        pool = finalize(res)
        T.dump(Path(a[2]), pool)
        print(json.dumps({s: {f: len(v) for f, v in fr.items()} for s, fr in pool["slots"].items()}), pool["short (the coordinator decides before any training)"])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
