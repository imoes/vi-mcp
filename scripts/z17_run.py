"""Z17 run driver (stage 2 dev runs; stage 3 test runs use the same code, pinned). PREREG_Z17 §4, frozen ebcc8705 + Amendment 1.

Parts, per item and language (de, en):
  g   arm G text -> back-translator -> exact set vs the target                                  (H1/H2)
  t   arm T text -> back-translator                                                              (descriptive)
  m1  M1-mutated item rendered by G -> back-translator: the removed atom and edge must be absent (§4.3)
  m2  M2-mutated item rendered by G -> back-translator: because(H,-N) present, because_not(H,N) absent
  s0  the aux model writes a text from the atoms -> back-translator                              (descriptive)
  s5  arm T text -> the aux model rewrites it -> back-translator                                  (descriptive)
  jg/jt/jn  the judge on the G text, the T text and the N text (one mechanical error)               (H4/H5, validity)
Back-translator = --bt endpoint; judge, S0, S5 = --aux endpoint (a different model; PREREG §3.3 table). Every call: temperature 0,
thinking off, NO token cap, one request in flight. Each result is written as soon as it exists (resumable by key). --dry uses fakes.
Endpoints are arguments, never in the repository.

Server health (R.health): both endpoints are probed before the first item and after every item. An item's rows reach results.jsonl only
after the probe behind them says ok. Otherwise, or on a repeated-character reply, they go to quarantine.jsonl with the reason, the run
stops, and a resumed run does the item again.

  python -I scripts/z17_run.py --lex LEX --items ITEMS --out DIR --parts g,t,m1,m2,s0,s5,jg,jt,jn [--bt URL --aux URL | --dry]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import z17_grammar as G  # noqa: E402
import z17_roundtrip as R  # noqa: E402

CORRUPT = re.compile(r"(.)\1{19,}|333")


def props(base: str) -> dict:
    """What the server says about itself. media_marker is random per server process (llama.cpp get_media_marker), so a new value is a
    restarted server. Speculative decoding is read from /slots: /props names the request default ("none") also when the server drafts."""
    def get(path):
        return json.load(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(base.rstrip("/") + path, timeout=10))
    try:
        p = get("/props")
        spec = sorted({str((x.get("params") or {}).get("speculative.types", x.get("speculative"))) for x in get("/slots")})
        return {"model_path": p.get("model_path"), "build_info": p.get("build_info"), "media_marker": p.get("media_marker"),
                "total_slots": p.get("total_slots"), "slots_speculative": spec}
    except Exception as e:  # recorded, never hidden
        return {"error": f"{type(e).__name__}: {str(e)[:120]}"}


TAU: dict = {}  # --tau
IDENTITY = ("model_path", "build_info", "media_marker")


def done_keys(path: str) -> set:
    if not os.path.exists(path):
        return set()
    return {(r["part"], r["id"], r["lang"]) for r in (json.loads(l) for l in open(path, encoding="utf-8") if l.strip())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lex", required=True)
    ap.add_argument("--items", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--parts", default="g,t,m1,m2,s0,s5,jg,jt,jn")
    ap.add_argument("--langs", default="de,en")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--bt")
    ap.add_argument("--aux")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--server-note", help="required for a real run: the server settings no API shows (MTP n-max of both servers, how read)")
    ap.add_argument("--seed", default="z17/run")
    ap.add_argument("--stop-at", help="no request after this time, e.g. 2026-12-06T23:30:00Z")
    ap.add_argument("--hard-stop", help="no request's timeout reaches past this time")
    ap.add_argument("--bt-prompt", default="v2", choices=["v1", "v2", "v3", "v3e"])
    ap.add_argument("--judge", default="v2s", choices=["v1", "v2", "v2s", "v2p"], help="v2p: v2s with the probability of yes/no and a threshold; v2s: the judge sees each sentence; a text is grammatical iff all are")
    ap.add_argument("--tau", help="threshold of --judge v2p per language, e.g. de=-1.5,en=0")
    ap.add_argument("--part2", help="German participles of the lexicon ({pred: form})")
    ap.add_argument("--c1", help="the blind writer's texts for part c1, one {id, lang, text} per line")
    ap.add_argument("--first", type=int, default=1, help="skip the items before this one (1 = none)")
    ap.add_argument("--sample", default="", help="seeded samples per part, e.g. m1=200,m2=100,jt=300,jn=300")
    ap.add_argument("--logprobs", action="store_true", help="ask for logprobs in every scored call (the equivalence check, pass C)")
    ap.add_argument("--arm-timeout", type=float, default=600, help="wall-clock limit of an S0/S5 call (not a token cap)")
    a = ap.parse_args()
    lex = G.load_lexicon(a.lex, a.part2)
    items = [json.loads(l) for l in open(a.items, encoding="utf-8") if l.strip()]
    items = items[a.first - 1:]
    if a.limit:
        items = items[:a.limit]
    c1 = {}
    for l in open(a.c1, encoding="utf-8") if a.c1 else []:
        r = json.loads(l)
        c1[r["id"], r["lang"]] = r["text"]
    TAU.update({k: float(v) for k, v in (x.split("=") for x in (a.tau or "").split(",") if x)})
    if a.judge == "v2p" and set(TAU) != set(a.langs.split(",")):
        sys.exit("--judge v2p needs --tau for every language")
    R.CLASS_PREDS = {e["pred"] for e in lex["entries"] if e["kind"] == "noun"}
    R.BT_VERSION, R.JUDGE_VERSION = a.bt_prompt, a.judge
    os.makedirs(a.out, exist_ok=True)
    res_path = os.path.join(a.out, "results.jsonl")
    done = done_keys(res_path)
    parts = a.parts.split(",")
    base = G.lexicon_facts(lex)

    if a.dry:
        current = {}
        bt = lambda m, g: {"text": R.as_rules(current["expected"]) if a.bt_prompt.startswith("v3") else "\n".join(sorted(current["expected"])), "finish": "dry", "s": 0.0, "usage": None}
        aux = lambda m, g: {"text": ("ja" if "ja" in (g or "") else "yes") if g else m[-1]["content"].split("\n\n")[-1],
                            "finish": "dry", "s": 0.0, "usage": None, "top": [("ja", -0.01), ("yes", -0.01), ("no", -5.0), ("nein", -5.0)]}
    else:
        if not (a.bt and a.aux) or a.bt.rstrip("/") == a.aux.rstrip("/"):
            sys.exit("--bt and --aux must be two different endpoints (PREREG_Z17 §3.3)")
        st = R.iso_ts(a.stop_at) if a.stop_at else None
        hs = R.iso_ts(a.hard_stop) if a.hard_stop else None
        bt, aux = R.client(a.bt, st, hs, guard=R.guard_bt3 if a.bt_prompt.startswith("v3") else R.guard_bt, logprobs=int(a.logprobs)), R.client(a.aux, st, hs, logprobs=20 if a.judge == "v2p" else int(a.logprobs))
        aux_arm = R.client(a.aux, st, hs, timeout=a.arm_timeout, guard=R.guard_arm, logprobs=int(a.logprobs))
        current = {}
        if not (a.server_note or "").strip():
            sys.exit("--server-note is required: the MTP n-max of both servers is in no API field")
    if a.dry:
        aux_arm = aux
    meta = {"bt_prompt": a.bt_prompt, "judge": a.judge, "arm_timeout": a.arm_timeout, "start": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "parts": parts, "items": len(items), "first": a.first, "tau": TAU, "sample": a.sample, "part2": a.part2, "c1_texts": len(c1), "logprobs": a.logprobs, "dry": a.dry, "server_note": a.server_note,
            "props_bt": None if a.dry else props(a.bt), "props_aux": None if a.dry else props(a.aux)}
    with open(os.path.join(a.out, "meta_start.json"), "w") as f:
        json.dump(meta, f, indent=1)

    def log_servers(event, bt_props, aux_props):
        """One line per start and end, appended: a resumed run overwrites meta_*.json, and a server may be recreated in between."""
        n = sum(1 for _ in open(res_path, encoding="utf-8")) if os.path.exists(res_path) else 0
        with open(os.path.join(a.out, "servers.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"event": event, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "rows": n, "note": a.server_note,
                                "bt": bt_props, "aux": aux_props}) + "\n")

    if not a.dry:
        log_servers("start", meta["props_bt"], meta["props_aux"])

    out = open(res_path, "a", encoding="utf-8")
    rnd_m1, rnd_n = R.rng(a.seed + "/m1"), R.rng(a.seed + "/n")

    pending = []  # the rows of the current item, until the probe behind them

    def write(recs, f):
        for rec in recs:
            f.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")
        f.flush()

    probes = {"ok": 0}

    def unhealthy():
        """None, or why the servers must not be used (StopWindow passes through: a probe is a request too)."""
        if a.dry:
            return None
        for name, url in (("bt", a.bt), ("aux", a.aux)):
            h = R.health(url, st, hs)
            now = props(url)
            if h == "ok" and [now.get(k) for k in IDENTITY] != [meta["props_" + name].get(k) for k in IDENTITY]:
                h = "server_changed"
            probes[h] = probes.get(h, 0) + 1
            if h != "ok":
                return f"unhealthy {name}: {h}"
        return None

    def back(item_for_prompt, text, expected):
        current["expected"] = expected
        if R.BT_VERSION.startswith("v3"):
            g = R.gbnf_bt_v3(lex, item_for_prompt)
            rs = [bt(R.bt_messages_v3(lex, item_for_prompt, text, s), g) for s in R.sentences(text)]
            ex = [R.expand(r["text"]) for r in rs]
            got = set().union(*(x[0] for x in ex)) if ex else set()
            return {"bt_text": "\n".join(sorted(got)), "bt_raw": [r["text"] for r in rs], "bt_finish": [r["finish"] for r in rs],
                    "bt_s": round(sum(r["s"] for r in rs), 3), "bt_guard": next((r["guard"] for r in rs if r.get("guard")), None),
                    "bt_draft": [r.get("draft") for r in rs], "bad_lines": [b for x in ex for b in x[1]],
                    "corrupt": any(CORRUPT.search(r["text"] or "") for r in rs), **R.score(expected, got)}
        r = bt(R.bt_messages(lex, item_for_prompt, text), R.gbnf_bt(lex, item_for_prompt))
        got, bad = R.parse_bt(r["text"])
        return {"bt_text": r["text"], "bt_finish": r["finish"], "bt_s": r["s"], "bt_usage": r.get("usage"), "bt_guard": r.get("guard"), "bt_draft": r.get("draft"), "bad_lines": bad,
                "corrupt": bool(CORRUPT.search(r["text"] or "")), **R.score(expected, got)}

    m1s = {it["id"]: R.m1_item(it, rnd_m1) for it in items} if "m1" in parts else {}
    m2s = {it["id"]: R.m2_item(it) for it in items} if "m2" in parts else {}
    sample = {}
    for part, n in (x.split("=") for x in a.sample.split(",") if x):
        pool = sorted(i["id"] for i in items if {"m1": m1s, "m2": m2s}.get(part, {i["id"]: 1}).get(i["id"]))
        sample[part] = set(R.rng(f"{a.seed}/sample/{part}").sample(pool, min(int(n), len(pool))))
    try:
        stopped = unhealthy()
    except R.StopWindow:
        stopped = "window stop before the first probe"
    for it in items if not stopped else []:
        m1, m2 = m1s.get(it["id"]), m2s.get(it["id"])
        takes = lambda part: part not in sample or it["id"] in sample[part]
        for lang in a.langs.split(","):
            gm = G.solve_item(lang, base + "\n" + G.item_facts(it))
            g_text = G.print_text(gm[0]) if gm else None
            t_text = R.render_t(lex, it, lang)
            exp = R.target_set(it)
            jobs = []
            if "g" in parts:
                jobs.append(("g", lambda: {"text": g_text, "no_output": g_text is None, **(back(it, g_text, exp) if g_text else {})}))
            if "t" in parts:
                jobs.append(("t", lambda: {"text": t_text, **back(it, t_text, exp)}))
            if "c1" in parts and (it["id"], lang) in c1:
                jobs.append(("c1", lambda txt=c1.get((it["id"], lang)): {"text": txt, **back(it, txt, exp)}))
            if "m1" in parts and m1 and takes("m1"):
                def j_m1(m1=m1):
                    txt = G.print_text(G.solve_item(lang, base + "\n" + G.item_facts(m1))[0])
                    r = back(it, txt, R.target_set(m1))
                    return {"text": txt, "removed": m1["m1_removed"], **r,
                            "detected": not any(x + "." in R.parse_bt(r["bt_text"])[0] for x in m1["m1_removed"])}
                jobs.append(("m1", j_m1))
            if "m2" in parts and m2 and takes("m2"):
                def j_m2(m2=m2):
                    txt = G.print_text(G.solve_item(lang, base + "\n" + G.item_facts(m2))[0])
                    r = back(it, txt, R.target_set(m2))
                    h, n = m2["m2_swapped"]
                    got = R.parse_bt(r["bt_text"])[0]
                    return {"text": txt, "swapped": m2["m2_swapped"], **r,
                            "recovered": f"because({h},-{n})." in got and f"because_not({h},{n})." not in got}
                jobs.append(("m2", j_m2))
            if "s0" in parts:
                def j_s0():
                    s = aux_arm(R.s0_messages(lex, it, lang), None)
                    return {"arm_text": s["text"], "arm_finish": s["finish"], "arm_s": s["s"], "arm_guard": s.get("guard"), "arm_draft": s.get("draft"),
                            "arm_corrupt": bool(CORRUPT.search(s["text"] or "")), **back(it, s["text"], exp)}
                jobs.append(("s0", j_s0))
            if "s5" in parts:
                def j_s5():
                    s = aux_arm(R.s5_messages(t_text, lang), None)
                    return {"arm_text": s["text"], "arm_finish": s["finish"], "arm_s": s["s"], "arm_guard": s.get("guard"), "arm_draft": s.get("draft"),
                            "arm_corrupt": bool(CORRUPT.search(s["text"] or "")), **back(it, s["text"], exp)}
                jobs.append(("s5", j_s5))
            for part, txt in (("jg", g_text), ("jt", t_text)):
                if part in parts and txt and takes(part):
                    jobs.append((part, lambda txt=txt: {"text": txt, **judge(aux, txt, lang)}))
            if "jn" in parts and g_text and takes("jn"):
                inj = R.inject_error(g_text, lang, lex, rnd_n)
                if inj:
                    jobs.append(("jn", lambda inj=inj: {"text": inj[0], "error_type": inj[1], **judge(aux, inj[0], lang)}))
            for part, fn in jobs:
                if (part, it["id"], lang) in done:
                    continue
                t0 = time.time()
                try:
                    rec = {"part": part, "id": it["id"], "lang": lang, **fn(), "wall_s": round(time.time() - t0, 3)}
                except R.StopWindow:
                    stopped = f"window stop before {part} {it['id']} {lang}"
                    break
                except Exception as e:  # a failed call is its own class, never a model answer
                    rec = {"part": part, "id": it["id"], "lang": lang, "error": f"{type(e).__name__}: {str(e)[:200]}",
                           "wall_s": round(time.time() - t0, 3)}
                pending.append(rec)
                if rec.get("corrupt") or rec.get("arm_corrupt"):
                    stopped = f"corrupt reply in {part} {it['id']} {lang}"
                    break
            if stopped:
                break
        if pending and not stopped:
            try:
                stopped = unhealthy()
            except R.StopWindow:
                stopped = f"window stop before the probe after {it['id']}"
        if stopped:
            if pending:
                with open(os.path.join(a.out, "quarantine.jsonl"), "a", encoding="utf-8") as qf:
                    write([{**r, "quarantine": stopped} for r in pending], qf)
            break
        write(pending, out)
        pending.clear()
    out.close()
    meta["stopped"], meta["probes"], meta["quarantined"] = stopped, probes, len(pending)
    meta.update({"end": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                 "props_bt_end": None if a.dry else props(a.bt), "props_aux_end": None if a.dry else props(a.aux)})
    if not a.dry:
        log_servers("end", meta["props_bt_end"], meta["props_aux_end"])
    with open(os.path.join(a.out, "meta_end.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print(json.dumps(summary(res_path)))


def judge(aux, text, lang):
    if R.JUDGE_VERSION in ("v2s", "v2p"):  # one call per sentence; the text is grammatical iff every sentence is
        rs = [aux(R.judge_messages(s, lang), R.JUDGE_GBNF[lang]) for s in R.sentences(text)]
        vs = [(r["text"] or "").strip() for r in rs]
        flagged = [v for v in vs if v not in ("ja", "yes")]
        scores = [R.judge_score(r["top"], lang) if r.get("top") else None for r in rs]
        if R.JUDGE_VERSION == "v2p":
            if None in scores:
                raise RuntimeError("no yes/no probability")
            flagged = [v for v, x in zip(vs, scores) if x > TAU[lang]]
        return {"verdict": vs, "scores": scores, "grammatical": not flagged, "error_class": flagged[0].split(": ", 1)[-1] if flagged else None,
                "judge_finish": [r["finish"] for r in rs], "judge_draft": [r.get("draft") for r in rs],
                "judge_s": round(sum(r["s"] for r in rs), 3), "corrupt": any(CORRUPT.search(v) for v in vs)}
    r = aux(R.judge_messages(text, lang), R.JUDGE_GBNF[lang])
    v = (r["text"] or "").strip()
    ok = v in ("ja", "yes")
    return {"verdict": v, "grammatical": ok, "error_class": None if ok else v.split(": ", 1)[-1], "judge_finish": r["finish"], "judge_s": r["s"], "judge_draft": r.get("draft"),
            "corrupt": bool(CORRUPT.search(v))}


def summary(path: str) -> dict:
    rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    s = {}
    for r in rows:
        k = f"{r['part']}_{r['lang']}"
        d = s.setdefault(k, {"n": 0})
        d["n"] += 1
        if "bt_text" in r and "missing" in r:  # the proposed reader closure, counted beside the raw score (not a measure yet)
            got = R.parse_bt(r["bt_text"])[0]
            exp = (got - set(r["extra"])) | set(r["missing"])
            d["exact_closed"] = d.get("exact_closed", 0) + int(R.close(got) == exp)
        for f in ("exact", "detected", "recovered", "grammatical", "no_output", "corrupt", "arm_corrupt", "error"):
            if f in r:
                d[f] = d.get(f, 0) + int(bool(r[f]))
    return s


if __name__ == "__main__":
    main()
