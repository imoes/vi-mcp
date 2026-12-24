"""PREREG_Z13_SMALL §3.1: the teacher phrasings for the small translator. One call per family, resumable, never more than CONCURRENCY in
flight. The endpoint comes from the environment (TEACHER_URL), never from this file.

Families (§3.1):
- 42 Z13-2 template sentences (vi_mcp/rules/inventory_templates.json: 7 types × 2 languages × 3 forms) × 4 styles = 168 families;
- 8 out-of-scope patterns (§3.3) × 4 styles = 32 families, labelled "none", half German and half English.
Each family's call asks for PER_FAMILY phrasings and CONTRASTS minimal-pair contrasts ("none"). The hard negatives of §3.1, as read here:
has against does not have, a number against a list, and German negation scope ("nicht alle", "keine", "nicht mehr") are asked for by
name in the contrasts; ALL against STOPPED cannot be a "none" contrast (count_stopped is one of the seven types), so it is covered by
the paired type families count_guests / count_stopped themselves.
Names: every name set derives its sub-seed from the frozen seed string, as random.Random("z13small-names-v1|<family id>").
One approved night window: at the deadline the run stops; a second night is a named deviation and needs the coordinator and the user.

Split by family BEFORE generation, stratified by (type, language) — out-of-scope by pattern — with random.Random(20261210): in each
stratum round(0.3 × n) families go to dev, the rest to train.

Names are invented, from random.Random("z13small-names-v1"), in host-like shapes. Each phrasing gets its own name set. A phrasing
counts only if every name of its set appears verbatim in it (checked by code); every other row is dropped and counted.

Health (the inference host's model had NaN faults): every call asks for token log probabilities. A reply whose log probabilities are
missing, null or not finite, or that does not finish with "stop", or that is not the requested JSON, is a failed call: retried once
later; after 3 failed calls in a row the run stops and says so. Hard stop at DEADLINE (UTC, ISO), checked before every call.

Usage:
  TEACHER_URL=https://<host>/qwen4/v1/chat/completions python3 -I z13small_teacher.py OUT_DIR --model qwen4-35b-a3b --deadline 2026-12-16T06:45:00Z
  python3 -I z13small_teacher.py OUT_DIR --dry-run        # a fake teacher, no network: checks the plumbing
Writes OUT_DIR/families.json (the split, before any call), OUT_DIR/raw.jsonl (one line per call, with the prompt's sha256),
OUT_DIR/rows.jsonl (accepted rows with family, split, label), OUT_DIR/report.json.
"""
from __future__ import annotations

import argparse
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
STYLES = {
    "plain": "plain and complete, as a full sentence",
    "colloquial": "colloquial, as an admin would ask a colleague in chat",
    "terse": "terse, keyword style, as typed into a search box",
    "indirect": "indirect, embedded in a short work context (\"before I restart … can you tell me …\")",
}
TYPES = {
    "count_guests": "how many guests (VMs and containers) a named Proxmox node has in total, whatever their state",
    "count_stopped": "how many guests of a named Proxmox node are stopped",
    "count_containers": "how many containers run on a named host — a number",
    "absent_unit": "which guests of a named Proxmox node do NOT have a named systemd unit",
    "with_image": "which guests of a named Proxmox node run a container from a named image",
    "agree": "on which Proxmox node a named guest runs, and whether the records agree about it",
    "node_os": "which operating systems the Proxmox nodes have that host the machines running a named image",
}
SLOTS = {"count_guests": ("node",), "count_stopped": ("node",), "count_containers": ("host",), "absent_unit": ("node", "unit"),
         "with_image": ("node", "image"), "agree": ("guest",), "node_os": ("image",)}
OUT_OF_SCOPE = {  # §3.3, each with the slots its questions name
    "alias": ("an alias or abbreviation of a host instead of its name", ("node",)),
    "ip": ("an IP address instead of a host name", ()),
    "guest_node": ("the node of a named guest, used inside another question", ("guest",)),
    "sum_nodes": ("a sum over two named nodes", ("node", "node2")),
    "extra_filter": ("a count or list of a named node with an extra condition (memory, CPU, age, owner, production only)", ("node",)),
    "list_not_count": ("which containers run on a named host — a list, not a number", ("host",)),
    "running_only": ("how many guests of a named node are running (running only)", ("node",)),
    "other_facts": ("CPU, RAM, disks, versions, owners or uptime of a named host", ("host",)),
}
PER_FAMILY, CONTRASTS, CONCURRENCY = 20, 5, 2
SPLIT_SEED, NAME_SEED, DEV_SHARE = 20261210, "z13small-names-v1", 0.3


def families() -> list[dict]:
    t = json.loads(TEMPLATES.read_text())
    out = []
    for typ in TYPES:
        for lang in ("en", "de"):
            for form, sentence in enumerate(t[typ][lang]):
                for style in STYLES:
                    out.append({"id": f"{typ}.{lang}.{form}.{style}", "kind": typ, "lang": lang, "template": sentence, "style": style,
                                "stratum": f"{typ}.{lang}"})
    for pat in OUT_OF_SCOPE:
        for style in STYLES:
            out.append({"id": f"none.{pat}.{style}", "kind": "none", "lang": "de+en", "template": None, "style": style,
                        "pattern": pat, "stratum": f"none.{pat}"})
    rnd = random.Random(SPLIT_SEED)
    by: dict[str, list[dict]] = {}
    for f in out:
        by.setdefault(f["stratum"], []).append(f)
    for stratum in sorted(by):
        fs = sorted(by[stratum], key=lambda f: f["id"])
        dev = set(f["id"] for f in rnd.sample(fs, round(DEV_SHARE * len(fs))))
        for f in fs:
            f["split"] = "dev" if f["id"] in dev else "train"
    return out


def names_for(fid: str, slots: tuple, n: int) -> list[dict]:
    rnd = random.Random(f"{NAME_SEED}|{fid}")
    syl = ["kx", "node", "pve", "hv", "srv", "vm", "app", "db", "web", "gw", "lab", "core", "edge", "zt", "qa", "rx", "mx", "nova"]

    def host():
        s = f"{rnd.choice(syl)}{rnd.choice(['', '-'])}{rnd.randint(1, 99)}{rnd.choice(['', 'a', 'b', 'x'])}"
        return s + rnd.choice(["", "", ".lab.example", ".corp.example"])

    def unit():
        u = rnd.choice(["chronyd", "backup-agent", "node-exporter", "rsyslog", "fail2ban", "auditd", "zabbix-agent", "telegraf", "cron"])
        return u + rnd.choice(["", ".service"])

    def image():
        i = rnd.choice(["acme/webapp", "cachething", "corp/queue", "metrics-proxy", "example/api", "ledger", "nginx-edge"])
        return i + rnd.choice(["", ":7.2", ":latest", ":1.4.0"])

    make = {"node": host, "node2": host, "host": host, "guest": host, "unit": unit, "image": image}
    return [{s: make[s]() for s in slots} for _ in range(n)]


def prompt(f: dict, names: list[dict]) -> list[dict]:
    style = STYLES[f["style"]]
    if f["kind"] != "none":
        what = TYPES[f["kind"]]
        lang = {"en": "English", "de": "German"}[f["lang"]]
        task = (f"Write {PER_FAMILY} different questions in {lang} that ask exactly this: {what}.\nOne example of such a question: "
                f"\"{f['template']}\" (the braces are placeholders).\nStyle of every question: {style}.\n")
    else:
        desc, _ = OUT_OF_SCOPE[f["pattern"]]
        task = (f"Write {PER_FAMILY} different questions (the first {PER_FAMILY // 2} in German, the rest in English) about a server "
                f"inventory that ask about: {desc}.\nStyle of every question: {style}.\n")
    sets = "\n".join(f"{i + 1}: " + ", ".join(f"{k}={v}" for k, v in s.items()) for i, s in enumerate(names))
    task += (f"Question i must use the names of set i, written exactly as given:\n{sets}\n" if names and names[0] else "")
    german = f["lang"] in ("de", "de+en")
    task += (f"Then write {CONTRASTS} contrast questions, in the same language and style, that look similar but ask something "
             "else. Use these kinds of change: has against does NOT have (a unit, an image); a list instead of a number; running "
             "instead of all; an extra condition; a different negation scope"
             + (" — in German use the scopes \"nicht alle\", \"keine\" and \"nicht mehr\"" if german else "")
             + ". They must not ask any of these: " + "; ".join(TYPES.values())
             + ".\nReturn JSON only: {\"questions\": [...], \"contrasts\": [...]}.")
    return [{"role": "user", "content": task}]


SCHEMA = {"type": "object", "properties": {
    "questions": {"type": "array", "items": {"type": "string"}, "minItems": PER_FAMILY, "maxItems": PER_FAMILY},
    "contrasts": {"type": "array", "items": {"type": "string"}, "minItems": CONTRASTS, "maxItems": CONTRASTS}},
    "required": ["questions", "contrasts"]}


class Failed(Exception):
    pass


def call_real(url: str, model: str, messages: list[dict], seed: int) -> dict:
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
        raise Failed("logprobs missing or not finite")
    if c.get("finish_reason") != "stop":
        raise Failed(f"finish {c.get('finish_reason')}")
    return {"text": (c.get("message") or {}).get("content") or "", "s": round(time.time() - t, 2), "usage": d.get("usage") or {}}


def call_fake(_url, _model, messages, seed) -> dict:
    task = messages[0]["content"]
    import re
    sets = [m.group(2) for m in (re.match(r"^(\d+): (.*)$", line) for line in task.splitlines()) if m]
    qs = [f"fake question {i} about " + " ".join(kv.split("=", 1)[1] for kv in (sets[i].split(", ") if i < len(sets) else [])) for i in range(PER_FAMILY)]
    return {"text": json.dumps({"questions": qs, "contrasts": [f"fake contrast {i}" for i in range(CONTRASTS)]}), "s": 0.0, "usage": {}}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--model", default="qwen4-35b-a3b")
    ap.add_argument("--deadline", default=None, help="UTC ISO time; no call starts after it")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    fams = families()
    (out / "families.json").write_text(json.dumps(fams, ensure_ascii=False, indent=1)) if not (out / "families.json").exists() else None
    fams = json.loads((out / "families.json").read_text())  # the split is fixed by the first run
    url = None if a.dry_run else os.environ["TEACHER_URL"]
    pin = {}
    if not a.dry_run:  # the model check: the endpoint must report the pinned model id; its build is recorded
        base = url.split("/v1/")[0]
        op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        ids = [m.get("id") for m in json.load(op.open(base + "/v1/models", timeout=30)).get("data", [])]
        if a.model not in ids:
            print(json.dumps({"stop": "model check", "expected": a.model, "reported": ids}))
            return 3
        try:
            pin = {"ids": ids, "build": json.load(op.open(base + "/props", timeout=30)).get("build_info")}
        except Exception:  # noqa: BLE001 — the build is recorded when offered
            pin = {"ids": ids, "build": None}
    call = call_fake if a.dry_run else call_real
    deadline = datetime.fromisoformat(a.deadline.replace("Z", "+00:00")) if a.deadline else None
    done = set()
    if (out / "raw.jsonl").exists():
        done = {json.loads(l)["family"] for l in open(out / "raw.jsonl") if json.loads(l).get("ok")}
    lock, fails = threading.Lock(), {"row": 0, "stop": None}
    report = {"calls": 0, "failed_calls": 0, "accepted": 0, "dropped": {}}

    def work(f):
        if fails["stop"]:
            return
        if deadline and datetime.now(timezone.utc) >= deadline:
            fails["stop"] = "deadline"
            return
        slots = SLOTS[f["kind"]] if f["kind"] != "none" else OUT_OF_SCOPE[f["pattern"]][1]
        names = names_for(f["id"], slots, PER_FAMILY)
        msgs = prompt(f, names)
        psha = hashlib.sha256(json.dumps(msgs, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        seed = int(hashlib.sha256(f["id"].encode()).hexdigest()[:8], 16)
        for attempt in (1, 2):
            rec = {"family": f["id"], "prompt_sha256": psha, "attempt": attempt, "ts": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            try:
                r = call(url, a.model, msgs, seed + attempt - 1)
                data = json.loads(r["text"])
                qs, cs = list(data["questions"]), list(data["contrasts"])
                rec.update(ok=True, s=r["s"], usage=r["usage"], questions=qs, contrasts=cs)
            except Exception as e:  # noqa: BLE001 — every failure is named and counted
                rec.update(ok=False, error=f"{type(e).__name__}: {e}"[:300])
            with lock:
                report["calls"] += 1
                with open(out / "raw.jsonl", "a") as fh:
                    fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                if not rec["ok"]:
                    report["failed_calls"] += 1
                    fails["row"] += 1
                    if fails["row"] >= 3:
                        fails["stop"] = "3 failed calls in a row"
                        return
                    continue
                fails["row"] = 0
                with open(out / "rows.jsonl", "a") as fh:
                    for i, q in enumerate(qs):
                        want = [v for v in names[i].values()] if i < len(names) else []
                        if not all(v in q for v in want):
                            report["dropped"]["name_not_verbatim"] = report["dropped"].get("name_not_verbatim", 0) + 1
                            continue
                        lab = {"kind": f["kind"], **({k: v for k, v in names[i].items()} if f["kind"] != "none" else {})}
                        fh.write(json.dumps({"family": f["id"], "split": f["split"], "lang": f["lang"], "question": q, "label": lab,
                                             "source": "phrasing"}, ensure_ascii=False) + "\n")
                        report["accepted"] += 1
                    for q in cs:
                        fh.write(json.dumps({"family": f["id"], "split": f["split"], "lang": f["lang"], "question": q,
                                             "label": {"kind": "none"}, "source": "contrast"}, ensure_ascii=False) + "\n")
                        report["accepted"] += 1
                return

    todo = [f for f in fams if f["id"] not in done]
    with ThreadPoolExecutor(CONCURRENCY) as ex:
        list(ex.map(work, todo))
    report.update(families=len(fams), done_before=len(done), stop=fails["stop"], model=a.model, pin=pin, dry_run=a.dry_run,
                  ended=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
    print(json.dumps(report, ensure_ascii=False))
    return 0 if not fails["stop"] or fails["stop"] == "deadline" else 2


if __name__ == "__main__":
    sys.exit(main())
