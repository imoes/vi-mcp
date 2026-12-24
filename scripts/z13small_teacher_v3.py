#!/usr/bin/env python3
"""Z13 small, deviation D5 (docs/DEVIATIONS_Z13_SMALL.md): regenerate the CONTRASTS of all families; the phrasings are not asked again.

From z13small_teacher.py (eb1c7799) it takes the families' types and patterns, the styles, names_for, the slots, the temperature (0.8),
the health checks of a call and the split (families.json of the first run). From z13small_teacher_v2.py it takes the string rule
(brace, newline, no letter, > 300 chars). New: the contrast prompt below, a schema of CONTRASTS_ASK strings, and the checks of the
filter's rules j, k and l on every contrast before it is kept. The first CONTRASTS (5) that survive, in the reply's order, are kept;
the others are counted (surplus) and stay in raw.jsonl. A family is asked again while fewer than MIN_KEEP (3) survive, at most
MAX_CALLS (4) calls; the attempt with the most survivors is kept, the earlier on a tie. Seeds: sha256(family id)[:8] + SEED_OFFSET + k.

  TEACHER_URL=... python3 -I z13small_teacher_v3.py run FIRST_RUN_DIR OUT_DIR --model qwen4-35b-a3b --deadline ISO
  python3 -I z13small_teacher_v3.py run FIRST_RUN_DIR OUT_DIR --dry-run
  python3 -I z13small_teacher_v3.py prompt FIRST_RUN_DIR FAMILY_ID      print one family's prompt and its sha256
  python3 -I z13small_teacher_v3.py merge CLEAN_V6.jsonl OUT_DIR/rows_contrasts.jsonl OUT_DIR/rows_v5.jsonl
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z13small_filter as flt  # noqa: E402 — rules j, k and l
import z13small_teacher as t1  # noqa: E402 — families, styles, names, types
import z13small_teacher_v2 as t2  # noqa: E402 — the string rule

CONTRASTS, CONTRASTS_ASK, MIN_KEEP, MAX_CALLS, SEED_OFFSET = 5, 8, 3, 4, 3000
COUNT_KINDS = ("count_guests", "count_stopped", "count_containers")
SCHEMA = {"type": "object", "properties": {
    "contrasts": {"type": "array", "items": {"type": "string"}, "minItems": CONTRASTS_ASK, "maxItems": CONTRASTS_ASK}},
    "required": ["contrasts"]}


def contrast_names(f: dict) -> list[dict]:
    """One name set per contrast, from its own sub-seed (not the phrasings' sets)."""
    slots = t1.SLOTS[f["kind"]] if f["kind"] != "none" else t1.OUT_OF_SCOPE[f["pattern"]][1]
    return t1.names_for(f"{f['id']}|d5-contrasts", slots, CONTRASTS_ASK)


def prompt(f: dict, names: list[dict]) -> list[dict]:
    style = t1.STYLES[f["style"]]
    if f["kind"] != "none":
        lang = {"en": "English", "de": "German"}[f["lang"]]
        task = (f"This question type is about a Proxmox server inventory: {t1.TYPES[f['kind']]}.\nOne example of such a question: "
                f"\"{f['template']}\" (the braces are placeholders).\n"
                f"Write {CONTRASTS_ASK} contrast questions in {lang}, in this style: {style}. Each looks similar to the type but asks "
                "something that no answer of the seven types below settles.\n")
        german = f["lang"] == "de"
    else:
        desc, _ = t1.OUT_OF_SCOPE[f["pattern"]]
        task = (f"This kind of question is about a server inventory: {desc}.\nWrite {CONTRASTS_ASK} contrast questions (the first "
                f"{CONTRASTS_ASK // 2} in German, the rest in English), in this style: {style}. Each looks similar but asks "
                "something else, and something that no answer of the seven types below settles.\n")
        german = True
    kinds = ["has against does NOT have, asked as a list of the OTHER guests (which guests DO run the unit, which guests do NOT "
             "run the image)"]
    if f["kind"] in COUNT_KINDS:
        kinds.append("a list instead of the number (which guests, not how many)")
    kinds += ["running only instead of all", "an extra condition the type does not have (memory, CPU, owner, age, production only)"]
    if german:
        kinds.append("a negation scope inside a list question — in German use \"nicht alle\", \"keine\" and \"nicht mehr\"")
    task += "Use these kinds of change, spread over the questions: " + "; ".join(kinds) + ".\n"
    task += ("Rules for every contrast question: ask with a question word (which, what, where, who; welche, was, wo, wer) for a list "
             "or a fact. Never a yes/no question, never \"whether\", \"if\" or \"ob\", never \"is there\" or \"gibt es\""
             + ("" if f["kind"] in COUNT_KINDS else ", and never a count (\"how many\", \"wie viele\", \"number of\", \"Anzahl\")")
             + ".\nThey must not ask any of these: " + "; ".join(t1.TYPES.values()) + ".\n")
    sets = "\n".join(f"{i + 1}: " + ", ".join(f"{k}={v}" for k, v in s.items()) for i, s in enumerate(names))
    task += (f"Contrast question i must use the names of set i, written exactly as given:\n{sets}\n" if names and names[0] else "")
    task += "Return JSON only: {\"contrasts\": [...]}."
    return [{"role": "user", "content": task}]


def judge(f: dict, cs: list) -> tuple[list[dict], dict]:
    """Every contrast in reply order: the string rule, then rules j, k, l. The first CONTRASTS survivors are kept."""
    rows, drops = [], {}
    for q in cs:
        why = t2.string_reason(q)
        if not why and flt.wrong_language(q, f["lang"]):
            why = "j_wrong_language"
        if not why:
            why = flt.contrast_rule(q, f["id"], f["lang"])
        if not why and len(rows) >= CONTRASTS:
            why = "surplus"
        if why:
            drops[why] = drops.get(why, 0) + 1
            continue
        rows.append({"family": f["id"], "split": f["split"], "lang": f["lang"], "question": q, "label": {"kind": "none"},
                     "source": "contrast", "regen5": True})
    return rows, drops


def call_real(url: str, model: str, messages: list[dict], seed: int) -> dict:
    """As z13small_teacher.call_real (temperature 0.8, thinking off, no token cap, finite logprobs, finish 'stop'), with SCHEMA."""
    body = {"messages": messages, "model": model, "temperature": 0.8, "seed": seed, "chat_template_kwargs": {"enable_thinking": False},
            "json_schema": SCHEMA, "logprobs": True, "top_logprobs": 1}  # no token cap (project rule)
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    t = time.time()
    with op.open(req, timeout=900) as r:
        d = json.load(r)
    c = (d.get("choices") or [{}])[0]
    lp = (c.get("logprobs") or {}).get("content")
    if not lp or any(x.get("logprob") is None or not math.isfinite(float(x["logprob"])) for x in lp):
        raise t1.Failed("logprobs missing or not finite")
    if c.get("finish_reason") != "stop":
        raise t1.Failed(f"finish {c.get('finish_reason')}")
    return {"text": (c.get("message") or {}).get("content") or "", "s": round(time.time() - t, 2), "usage": d.get("usage") or {}}


def call_fake(_url, _model, messages, seed) -> dict:
    """No network: CONTRASTS_ASK list questions in the family's language, the first a yes/no (so the checks are exercised)."""
    if "contrast questions in German" in messages[0]["content"]:
        cs = ["Gibt es etwas auf fake-host?"] + [f"Welche Gäste auf fake-host {i} haben mehr als {seed % 7 + i} GB Speicher?"
                                                 for i in range(CONTRASTS_ASK - 1)]
    else:
        cs = ["Is there anything on fake-host?"] + [f"Which fake guests number {i} have more than {seed % 7 + i} GB memory?"
                                                    for i in range(CONTRASTS_ASK - 1)]
    return {"text": json.dumps({"contrasts": cs}), "s": 0.0, "usage": {}}


def check_pin(url: str, model: str) -> dict:
    base = url.split("/v1/")[0]
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    ids = [m.get("id") for m in json.load(op.open(base + "/v1/models", timeout=30)).get("data", [])]
    if model not in ids:
        raise SystemExit(json.dumps({"stop": "model check", "expected": model, "reported": ids}))
    try:
        return {"ids": ids, "build": json.load(op.open(base + "/props", timeout=30)).get("build_info")}
    except Exception:  # noqa: BLE001 — the build is recorded when offered
        return {"ids": ids, "build": None}


def cmd_run(a) -> int:
    first, out = Path(a.first), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    fams = json.loads((first / "families.json").read_text())
    url = None if a.dry_run else os.environ["TEACHER_URL"]
    pin = {} if a.dry_run else check_pin(url, a.model)
    call = call_fake if a.dry_run else call_real
    deadline = datetime.fromisoformat(a.deadline.replace("Z", "+00:00")) if a.deadline else None
    lock, state = threading.Lock(), {"row": 0, "stop": None}
    report = {"calls": 0, "failed_calls": 0, "families": {}}
    kept: dict[str, list] = {}

    def work(f):
        fid = f["id"]
        names = contrast_names(f)
        msgs = prompt(f, names)
        psha = hashlib.sha256(json.dumps(msgs, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        base_seed = int(hashlib.sha256(fid.encode()).hexdigest()[:8], 16)
        best, attempts = None, []
        for k in range(MAX_CALLS):
            if state["stop"]:
                break
            if deadline and datetime.now(timezone.utc) >= deadline:
                state["stop"] = "deadline"
                break
            seed = base_seed + SEED_OFFSET + k
            rec = {"family": fid, "prompt_sha256": psha, "attempt": k + 1, "seed": seed,
                   "ts": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            try:
                r = call(url, a.model, msgs, seed)
                cs = list(json.loads(r["text"])["contrasts"])
                rows, drops = judge(f, cs)
                rec.update(ok=True, s=r["s"], usage=r["usage"], contrasts=cs, kept=len(rows), drops=drops)
            except Exception as e:  # noqa: BLE001 — every failure is named and counted
                rec.update(ok=False, error=f"{type(e).__name__}: {e}"[:300])
            with lock:
                report["calls"] += 1
                with open(out / "raw.jsonl", "a") as fh:
                    fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                if not rec["ok"]:
                    report["failed_calls"] += 1
                    state["row"] += 1
                    if state["row"] >= 3:
                        state["stop"] = "3 failed calls in a row"
                else:
                    state["row"] = 0
            attempts.append({x: rec.get(x) for x in ("attempt", "seed", "ok", "kept", "drops", "error")})
            if rec["ok"] and (best is None or rec["kept"] > best[0]):
                best = (rec["kept"], k + 1, rows)
            if best and best[0] >= MIN_KEEP:
                break
        with lock:
            report["families"][fid] = {"split": f["split"], "attempts": attempts, "chosen_attempt": best[1] if best else None,
                                       "contrasts": best[0] if best else 0}
            kept[fid] = best[2] if best else []

    with ThreadPoolExecutor(t1.CONCURRENCY) as ex:
        list(ex.map(work, fams))
    with open(out / "rows_contrasts.jsonl", "w") as fh:
        for f in fams:  # family order of families.json, rows in the kept attempt's order
            for r in kept.get(f["id"], []):
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    per = report["families"]
    report.update(model=a.model, pin=pin, dry_run=a.dry_run, stop=state["stop"], seed_offset=SEED_OFFSET,
                  families_planned=len(fams), families_done=len(per),
                  below_min_keep=sorted(fid for fid, v in per.items() if v["contrasts"] < MIN_KEEP),
                  not_reached=sorted(f["id"] for f in fams if f["id"] not in per),
                  contrasts_total=sum(v["contrasts"] for v in per.values()),
                  ended=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                  rows_sha256=hashlib.sha256((out / "rows_contrasts.jsonl").read_bytes()).hexdigest())
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in report.items() if k != "families"}, ensure_ascii=False))
    return 0 if not state["stop"] else 2


def cmd_prompt(a) -> int:
    fams = {f["id"]: f for f in json.loads((Path(a.first) / "families.json").read_text())}
    msgs = prompt(fams[a.family], contrast_names(fams[a.family]))
    print(msgs[0]["content"])
    print("sha256", hashlib.sha256(json.dumps(msgs, ensure_ascii=False, sort_keys=True).encode()).hexdigest())
    return 0


def cmd_merge(a) -> int:
    """rows_v5 = the phrasings of clean_v6, unchanged and in order, then the new contrasts. Every old contrast is left out and counted."""
    with open(a.clean_v6) as f:
        old = [json.loads(line) for line in f]
    with open(a.contrasts) as f:
        new = [json.loads(line) for line in f]
    phr = [r for r in old if r["source"] == "phrasing"]
    bad = [r for r in new if r["source"] != "contrast" or not r.get("regen5")]
    if bad:
        raise SystemExit(json.dumps({"stop": "the contrast file holds rows that are not D5 contrasts", "n": len(bad)}))
    with open(a.out, "w") as fh:
        for r in phr:
            fh.write(json.dumps({"v6_row": r["row"], **{k: v for k, v in r.items() if k != "row"}}, ensure_ascii=False) + "\n")
        for r in new:
            # src_row None: rule h (rows 951 and 1484 of the first run) must not read the new row's own index as a first-run index
            fh.write(json.dumps({"v6_row": None, "src_row": None, **r}, ensure_ascii=False) + "\n")
    print(json.dumps({"phrasings_kept": len(phr), "old_contrasts_left_out": len(old) - len(phr), "new_contrasts": len(new),
                      "rows_v5": len(phr) + len(new), "sha256": hashlib.sha256(Path(a.out).read_bytes()).hexdigest()}))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("first")
    r.add_argument("out")
    r.add_argument("--model", default="qwen4-35b-a3b")
    r.add_argument("--deadline", default=None)
    r.add_argument("--dry-run", action="store_true")
    p = sub.add_parser("prompt")
    p.add_argument("first")
    p.add_argument("family")
    m = sub.add_parser("merge")
    m.add_argument("clean_v6")
    m.add_argument("contrasts")
    m.add_argument("out")
    a = ap.parse_args()
    return {"run": cmd_run, "prompt": cmd_prompt, "merge": cmd_merge}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
