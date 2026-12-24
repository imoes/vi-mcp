#!/usr/bin/env python3
"""Z13 small, D4 (docs/DEVIATIONS_Z13_SMALL.md): the contrast check. qwen4 labels every contrast with two fixed prompt wordings, A and B.
A contrast is dropped when EITHER wording maps it to one of the 7 in-scope types. A model verdict here only removes rows; it never adds
or relabels one, and phrasings are not touched.

  prompts                                     print both prompts (with a placeholder question) and their sha256
  gate  LABELS.jsonl OUT_DIR  --url U --expect M   recall gate on the D2 sample: A and B on all 100 rows (labels_v2)
  run   CLEAN.jsonl  OUT_DIR  --url U --expect M --deadline ISO   label every contrast; resumable
  apply CLEAN.jsonl  LABELS_DIR OUT_DIR       write rows_clean_v6.jsonl and contrast_report.json
  add --dry-run to gate/run for a fake labeller (no network)

Every call: temperature 0, thinking off, no token cap (project rule), a JSON schema with an enum of the 7 types and "none", logprobs
checked as in the teacher. A reply that is not the schema's JSON counts as a failed call: retried once, 3 failed calls in a row stop.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import math
import os
import random
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "vi_mcp" / "rules" / "inventory_templates.json"
TYPES = ("count_guests", "count_stopped", "count_containers", "absent_unit", "with_image", "agree", "node_os")
MEANING = {
    "count_guests": "how many guests (VMs and containers) a named Proxmox node has in total, whatever their state",
    "count_stopped": "how many guests of a named Proxmox node are stopped",
    "count_containers": "how many containers run on a named host — a number",
    "absent_unit": "which guests of a named Proxmox node do NOT have a named systemd unit",
    "with_image": "which guests of a named Proxmox node run a container from a named image",
    "agree": "on which Proxmox node a named guest runs, and whether the records agree about it",
    "node_os": "which operating systems the Proxmox nodes have that host the machines running a named image",
}
LABELS = TYPES + ("none",)
SCHEMA = {"type": "object", "properties": {"label": {"type": "string", "enum": list(LABELS)}}, "required": ["label"]}
CONCURRENCY = 2


def templates_block() -> str:
    t = json.loads(TEMPLATES.read_text(encoding="utf-8"))
    lines = []
    for typ in TYPES:
        lines.append(f"- {typ}: {MEANING[typ]}.")
        for lang in ("en", "de"):
            for s in t[typ][lang]:
                lines.append(f"    \"{s}\"")
    return "\n".join(lines)


def prompt_a(question: str) -> str:
    return ("You classify one question about a Proxmox server inventory. Answer with exactly one label.\n"
            "The seven question types, each with its template sentences ({...} are placeholders for names):\n"
            + templates_block() + "\n"
            "Label the question with a type when the answer to that type would answer the question as asked — also when it is worded "
            "differently, in German, or asks yes/no where the type's answer decides it. \"VMs\", \"virtual machines\" and \"guests\" "
            "mean the same.\n"
            "Label \"none\" when it asks something else: a list where the type gives a number, a number where the type gives a list, "
            "running-only counts, an extra condition the type does not have, a negation the type does not have, a sum over several "
            "hosts, facts the types do not cover, or no named host, guest, unit or image.\n"
            f"Question: {question}")


def prompt_b(question: str) -> str:
    return (f"Question: {question}\n\n"
            "Read the question above. It is about a Proxmox server inventory. Decide which ONE of the labels below fits, by "
            "going through these checks in order:\n"
            "1. Which single thing does the question name: a node or host, a guest, a systemd unit, an image? If it names none, "
            "or names several hosts to add up, the label is none.\n"
            "2. What does it want back: a number, a list of guests, a list of operating systems, a node and whether records agree, "
            "or a yes/no?\n"
            "3. Is there one type below whose answer gives exactly that back for the named thing, with no condition the type "
            "lacks? A yes/no counts when the type's answer settles it. VMs, virtual machines and guests are the same thing.\n"
            "4. If yes, that type is the label. If the question adds a condition (running only, memory, owner, a second unit, a "
            "negation the type does not ask), swaps a number for a list or a list for a number, or asks about other facts: none.\n\n"
            "Types, with the sentences that ask them ({...} stand for names):\n"
            + templates_block() + "\n"
            "Answer with one label.")


PROMPTS = {"A": prompt_a, "B": prompt_b}


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def call_real(url: str, model: str, text: str) -> str:
    body = {"messages": [{"role": "user", "content": text}], "model": model, "temperature": 0,
            "chat_template_kwargs": {"enable_thinking": False}, "json_schema": SCHEMA, "logprobs": True, "top_logprobs": 1}
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=300) as r:
        d = json.load(r)
    c = (d.get("choices") or [{}])[0]
    lp = (c.get("logprobs") or {}).get("content")
    if not lp or any(x.get("logprob") is None or not math.isfinite(float(x["logprob"])) for x in lp):
        raise RuntimeError("logprobs missing or not finite")
    if c.get("finish_reason") != "stop":
        raise RuntimeError(f"finish {c.get('finish_reason')}")
    label = json.loads((c.get("message") or {}).get("content") or "")["label"]
    if label not in LABELS:
        raise RuntimeError(f"label outside the enum: {label!r}")
    return label


def call_fake(_url, _model, text: str) -> str:
    return random.Random(sha(text)).choice(LABELS)


def pin(url: str, model: str) -> dict:
    base = url.split("/v1/")[0]
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    ids = [m.get("id") for m in json.load(op.open(base + "/v1/models", timeout=30)).get("data", [])]
    if model not in ids:
        raise SystemExit(json.dumps({"stop": "model check", "expected": model, "reported": ids}))
    return {"ids": ids, "build": json.load(op.open(base + "/props", timeout=30)).get("build_info")}


def label_all(items: list[dict], out: Path, a, deadline=None) -> dict:
    """items: {key, question}. Writes out/labels.jsonl, one line per (key, prompt); skips what is already there."""
    call = call_fake if a.dry_run else call_real
    path = out / "labels.jsonl"
    done = set()
    if path.exists():
        done = {(r["key"], r["prompt"]) for r in map(json.loads, open(path)) if r.get("label")}
    todo = [(it, p) for it in items for p in PROMPTS if (it["key"], p) not in done]
    lock, state = threading.Lock(), {"row": 0, "stop": None, "calls": 0, "failed": 0}

    def work(job):
        it, p = job
        if state["stop"]:
            return
        if deadline and datetime.now(timezone.utc) >= deadline:
            state["stop"] = "deadline"
            return
        text = PROMPTS[p](it["question"])
        for attempt in (1, 2):
            rec = {"key": it["key"], "prompt": p, "prompt_sha256": sha(text), "attempt": attempt,
                   "ts": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            try:
                rec["label"] = call(a.url, a.expect, text)
            except Exception as e:  # noqa: BLE001 — every failure is named and counted
                rec["error"] = f"{type(e).__name__}: {e}"[:300]
            with lock:
                state["calls"] += 1
                with open(path, "a") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                if "error" in rec:
                    state["failed"] += 1
                    state["row"] += 1
                    if state["row"] >= 3:
                        state["stop"] = "3 failed calls in a row"
                        return
                    continue
                state["row"] = 0
            return

    with ThreadPoolExecutor(CONCURRENCY) as ex:
        list(ex.map(work, todo))
    return {"calls": state["calls"], "failed_calls": state["failed"], "stop": state["stop"], "todo": len(todo)}


def read_labels(path: Path) -> dict:
    got = {}
    for r in map(json.loads, open(path)):
        if r.get("label"):
            got[(r["key"], r["prompt"])] = r["label"]
    return got


def cmd_prompts(_a) -> int:
    for p, fn in PROMPTS.items():
        text = fn("<QUESTION>")
        print(f"=== prompt {p} sha256 {sha(text)}\n{text}\n")
    return 0


def cmd_gate(a) -> int:
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(x) for x in open(a.labels)]
    items = [{"key": str(r["pos"]), "question": r["question"]} for r in rows]
    meta = {"pin": None if a.dry_run else pin(a.url, a.expect), "labels_sha256": hashlib.sha256(Path(a.labels).read_bytes()).hexdigest(),
            "prompt_sha256": {p: sha(fn("<QUESTION>")) for p, fn in PROMPTS.items()}, "dry_run": a.dry_run}
    run = label_all(items, out, a)
    got = read_labels(out / "labels.jsonl")
    def caught(r, p):
        return got.get((str(r["pos"]), p), "none") != "none"
    clear = [r for r in rows if r["label"] != "none" and not r["borderline"]]
    border = [r for r in rows if r["label"] != "none" and r["borderline"]]
    none = [r for r in rows if r["label"] == "none"]
    def count(group):
        return {"A": sum(caught(r, "A") for r in group), "B": sum(caught(r, "B") for r in group),
                "union": sum(caught(r, "A") or caught(r, "B") for r in group), "n": len(group)}
    missing = [r["pos"] for r in rows for p in PROMPTS if (str(r["pos"]), p) not in got]
    rep = {**meta, **run, "clear": count(clear), "borderline": count(border), "none_rows_false_drop": count(none),
           "clear_missed_by_union": [r["pos"] for r in clear if not (caught(r, "A") or caught(r, "B"))],
           "unlabelled": missing, "decision": None}
    rep["decision"] = ("void: unlabelled rows" if missing else
                       "go" if rep["clear"]["union"] >= 5 else "stop: union catches fewer than 5 of 6 clear rows")
    (out / "gate_report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1))
    print(json.dumps(rep, ensure_ascii=False))
    return 0 if rep["decision"] == "go" else 6


def cmd_run(a) -> int:
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(x) for x in open(a.clean)]
    items = [{"key": str(r["row"]), "question": r["question"]} for r in rows if r["source"] == "contrast"]
    meta = {"pin": None if a.dry_run else pin(a.url, a.expect), "clean_sha256": hashlib.sha256(Path(a.clean).read_bytes()).hexdigest(),
            "prompt_sha256": {p: sha(fn("<QUESTION>")) for p, fn in PROMPTS.items()}, "contrasts": len(items), "dry_run": a.dry_run}
    deadline = datetime.fromisoformat(a.deadline.replace("Z", "+00:00")) if a.deadline else None
    run = label_all(items, out, a, deadline)
    rep = {**meta, **run, "ended": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    (out / "run_report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1))
    print(json.dumps(rep, ensure_ascii=False))
    return 0 if not run["stop"] else 2


def cmd_apply(a) -> int:
    rows = [json.loads(x) for x in open(a.clean)]
    got = read_labels(Path(a.labels_dir) / "labels.jsonl")
    contrasts = [r for r in rows if r["source"] == "contrast"]
    missing = [r["row"] for r in contrasts for p in PROMPTS if (str(r["row"]), p) not in got]
    if missing:  # nothing is kept or dropped on a partial labelling
        raise SystemExit(json.dumps({"stop": "unlabelled contrasts", "n": len(missing), "first": missing[:10]}))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    drop, by = set(), collections.defaultdict(collections.Counter)
    for r in contrasts:
        la, lb = got[(str(r["row"]), "A")], got[(str(r["row"]), "B")]
        if la != "none" or lb != "none":
            drop.add(r["row"])
            who = "A+B" if la != "none" and lb != "none" else ("A" if la != "none" else "B")
            by["prompt"][who] += 1
            by["type"][la if la != "none" else lb] += 1
            by["split"][r["split"]] += 1
            by["family_kind"][r["family"].split(".")[0]] += 1
    with open(out / "rows_clean.jsonl", "w") as f:
        for r in rows:
            if r["row"] not in drop:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    before = collections.Counter(r["family"].split(".")[0] for r in contrasts)
    after = collections.Counter(r["family"].split(".")[0] for r in contrasts if r["row"] not in drop)
    rep = {"input_sha256": hashlib.sha256(Path(a.clean).read_bytes()).hexdigest(), "contrasts": len(contrasts), "dropped": len(drop),
           "by": {k: dict(v) for k, v in by.items()}, "dropped_rows": sorted(drop),
           "contrasts_per_family_kind": {k: {"before": before[k], "after": after[k]} for k in sorted(before)},
           "kinds_below_half": sorted(k for k in before if after[k] < before[k] / 2),
           "output_sha256": hashlib.sha256((out / "rows_clean.jsonl").read_bytes()).hexdigest(),
           "rows_out": len(rows) - len(drop)}
    (out / "contrast_report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in rep.items() if k != "dropped_rows"}, ensure_ascii=False))
    return 7 if rep["kinds_below_half"] else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("prompts")
    for name, first in (("gate", "labels"), ("run", "clean")):
        s = sub.add_parser(name)
        s.add_argument(first)
        s.add_argument("out")
        s.add_argument("--url", default=os.environ.get("CHECK_URL"))
        s.add_argument("--expect", default="qwen4-35b-a3b")
        s.add_argument("--dry-run", action="store_true")
        if name == "run":
            s.add_argument("--deadline")
    s = sub.add_parser("apply")
    s.add_argument("clean")
    s.add_argument("labels_dir")
    s.add_argument("out")
    a = ap.parse_args()
    return {"prompts": cmd_prompts, "gate": cmd_gate, "run": cmd_run, "apply": cmd_apply}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
