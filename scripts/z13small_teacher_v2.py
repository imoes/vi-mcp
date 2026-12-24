#!/usr/bin/env python3
"""Z13 small, deviation D3 (docs/DEVIATIONS_Z13_SMALL.md): regenerate named families with a stricter teacher, then merge.

The prompts, name sets, schema, temperature and model call are imported from z13small_teacher.py (eb1c7799), so they are the same as
in the first run by construction. Only the checks are stricter. A string, whether phrasing or contrast, is rejected when it contains
a brace, a newline or no letter, or is longer than 300 chars. A phrasing must also contain its names verbatim. A family is re-asked
while fewer than PER_FAMILY phrasings survive, at most 3 times; the attempt with the most surviving phrasings is kept, the earlier on a
tie.

  TEACHER_URL=... python3 -I z13small_teacher_v2.py run FIRST_RUN_DIR OUT_DIR --families F1,F2,... --model qwen4-35b-a3b --deadline ISO
  python3 -I z13small_teacher_v2.py run FIRST_RUN_DIR OUT_DIR --families ... --dry-run
  python3 -I z13small_teacher_v2.py merge FIRST_RUN_DIR/rows.jsonl OUT_DIR/rows_regen.jsonl OUT_DIR/rows_v2.jsonl
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import threading
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z13small_teacher as t1  # noqa: E402 — the first run's prompts, names and call

MAX_CHARS, MAX_CALLS, SEED_OFFSET = 300, 4, 1000


def string_reason(q) -> str | None:
    if not isinstance(q, str):
        return "not_string"
    if "{" in q or "}" in q:
        return "brace"
    if "\n" in q or "\r" in q:
        return "newline"
    if not any(ch.isalpha() for ch in q):
        return "no_letter"
    if len(q) > MAX_CHARS:
        return "too_long"
    return None


def example_prompt(f: dict, names: list[dict], example: str | None) -> list[dict]:
    """D3b: the first run's prompt, with only the template example replaced by a filled example (and its placeholder note removed)."""
    msgs = t1.prompt(f, names)
    if not example:
        return msgs
    old = f"\"{f['template']}\" (the braces are placeholders)."
    text = msgs[0]["content"]
    if text.count(old) != 1:
        raise SystemExit(f"D3b: the template example occurs {text.count(old)} times in the prompt of {f['id']}, expected 1")
    return [{**msgs[0], "content": text.replace(old, f"\"{example}\".")}]


def judge(f: dict, names: list[dict], qs: list, cs: list, copy_names: tuple = ()) -> tuple[list[dict], dict]:
    rows, drops = [], {}
    def copied(q):
        return isinstance(q, str) and any(n.casefold() in q.casefold() for n in copy_names)
    for i, q in enumerate(qs):
        why = string_reason(q) or ("example_copy" if copied(q) else None)
        if not why:
            want = list(names[i].values()) if i < len(names) else None
            if want is None:
                why = "no_name_set"
            elif not all(v in q for v in want):
                why = "name_not_verbatim"
        if why:
            drops[f"phrasing/{why}"] = drops.get(f"phrasing/{why}", 0) + 1
            continue
        lab = {"kind": f["kind"], **(dict(names[i]) if f["kind"] != "none" else {})}
        rows.append({"family": f["id"], "split": f["split"], "lang": f["lang"], "question": q, "label": lab, "source": "phrasing"})
    for q in cs:
        why = string_reason(q) or ("example_copy" if copied(q) else None)
        if why:
            drops[f"contrast/{why}"] = drops.get(f"contrast/{why}", 0) + 1
            continue
        rows.append({"family": f["id"], "split": f["split"], "lang": f["lang"], "question": q, "label": {"kind": "none"},
                     "source": "contrast"})
    return rows, drops


def cmd_run(a) -> int:
    first, out = Path(a.first), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    fams = {f["id"]: f for f in json.loads((first / "families.json").read_text())}
    wanted = [x for x in a.families.split(",") if x]
    unknown = [x for x in wanted if x not in fams]
    if unknown:
        print(json.dumps({"stop": "unknown families", "families": unknown}))
        return 3
    overrides = json.loads(Path(a.example_override).read_text()) if a.example_override else {}
    if set(overrides) - set(wanted):
        print(json.dumps({"stop": "override for a family not requested", "families": sorted(set(overrides) - set(wanted))}))
        return 3
    for fid, ov in overrides.items():
        missing = [n for n in ov.get("copy_names", []) if n not in ov.get("example", "")]
        if missing:
            print(json.dumps({"stop": "copy name not in the example", "family": fid, "names": missing}))
            return 3
    url = None if a.dry_run else os.environ["TEACHER_URL"]
    pin = {}
    if not a.dry_run:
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
    call = t1.call_fake if a.dry_run else t1.call_real
    deadline = datetime.fromisoformat(a.deadline.replace("Z", "+00:00")) if a.deadline else None
    lock, state = threading.Lock(), {"row": 0, "stop": None}
    report = {"calls": 0, "failed_calls": 0, "families": {}}
    kept_rows: dict[str, list] = {}

    def work(fid):
        f = fams[fid]
        slots = t1.SLOTS[f["kind"]] if f["kind"] != "none" else t1.OUT_OF_SCOPE[f["pattern"]][1]
        names = t1.names_for(f["id"], slots, t1.PER_FAMILY)
        ov = overrides.get(fid, {})
        msgs = example_prompt(f, names, ov.get("example"))
        copy_names = tuple(ov.get("copy_names", ()))
        psha = hashlib.sha256(json.dumps(msgs, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        base_seed = int(hashlib.sha256(f["id"].encode()).hexdigest()[:8], 16)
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
                data = json.loads(r["text"])
                qs, cs = list(data["questions"]), list(data["contrasts"])
                rows, drops = judge(f, names, qs, cs, copy_names)
                n_phr = sum(x["source"] == "phrasing" for x in rows)
                rec.update(ok=True, s=r["s"], usage=r["usage"], questions=qs, contrasts=cs, kept_phrasings=n_phr,
                           kept_contrasts=len(rows) - n_phr, drops=drops)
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
            attempts.append({k2: rec.get(k2) for k2 in ("attempt", "seed", "ok", "kept_phrasings", "kept_contrasts", "drops", "error")})
            if rec["ok"] and (best is None or rec["kept_phrasings"] > best[0]):
                best = (rec["kept_phrasings"], k + 1, rows)
            if best and best[0] >= t1.PER_FAMILY:
                break
        with lock:
            report["families"][fid] = {"split": f["split"], "attempts": attempts, "chosen_attempt": best[1] if best else None,
                                       "phrasings": best[0] if best else 0,
                                       "contrasts": (len(best[2]) - best[0]) if best else 0}
            kept_rows[fid] = best[2] if best else []

    with ThreadPoolExecutor(t1.CONCURRENCY) as ex:
        list(ex.map(work, wanted))
    with open(out / "rows_regen.jsonl", "w") as fh:
        for fid in wanted:  # family order as given, rows in the kept attempt's order
            for r in kept_rows.get(fid, []):
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    report.update(requested=wanted, example_override=overrides, stop=state["stop"], model=a.model, pin=pin, dry_run=a.dry_run,
                  below_planned=sorted(fid for fid, v in report["families"].items() if v["phrasings"] < t1.PER_FAMILY),
                  zero=sorted(fid for fid in wanted if report["families"].get(fid, {}).get("phrasings", 0) == 0),
                  ended=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
    summary = {k: v for k, v in report.items() if k != "families"}
    summary["per_family"] = {fid: (v["phrasings"], v["contrasts"], v["chosen_attempt"], len(v["attempts"]))
                             for fid, v in report["families"].items()}
    print(json.dumps(summary, ensure_ascii=False))
    return 0 if not state["stop"] or state["stop"] == "deadline" else 2


def cmd_merge(a) -> int:
    with open(a.rows) as f:
        rows = [json.loads(line) for line in f]
    with open(a.regen) as f:
        regen = [json.loads(line) for line in f]
    fams = {r["family"] for r in regen}
    report = json.loads((Path(a.regen).parent / "report.json").read_text())
    fams |= set(report["requested"])  # a requested family with no kept row still loses its old rows
    with open(a.out, "w") as fh:
        n_old = 0
        for i, r in enumerate(rows):
            if r["family"] not in fams:
                fh.write(json.dumps({"src_row": i, **r}, ensure_ascii=False) + "\n")
                n_old += 1
        for r in regen:
            fh.write(json.dumps({"src_row": None, "regen": True, **r}, ensure_ascii=False) + "\n")
    print(json.dumps({"kept_old_rows": n_old, "replaced_old_rows": len(rows) - n_old, "regen_rows": len(regen),
                      "rows_v2": n_old + len(regen), "families_replaced": len(fams),
                      "sha256": hashlib.sha256(Path(a.out).read_bytes()).hexdigest()}))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("first")
    r.add_argument("out")
    r.add_argument("--families", required=True)
    r.add_argument("--model", default="qwen4-35b-a3b")
    r.add_argument("--deadline", default=None)
    r.add_argument("--dry-run", action="store_true")
    r.add_argument("--example-override", help="D3b: JSON {family: {example, copy_names}} — only the prompt example changes")
    m = sub.add_parser("merge")
    m.add_argument("rows")
    m.add_argument("regen")
    m.add_argument("out")
    a = ap.parse_args()
    return cmd_run(a) if a.cmd == "run" else cmd_merge(a)


if __name__ == "__main__":
    sys.exit(main())
