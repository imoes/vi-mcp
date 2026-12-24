#!/usr/bin/env python3
"""Z13 small, D5 (docs/DEVIATIONS_Z13_SMALL.md): the contrast check of D4 with prompts A2 and B2.

A2 and B2 are A and B of z13small_contrast_check.py (2316bb23) with the D5 labelling guide: a count of the items in a list a type
returns is settled by that type (D4's A and B called "a number where the type gives a list" none), and the containers of a Proxmox
node are its guests too. Everything else — the model call (temperature 0, thinking off, no token cap, enum schema, logprob check),
resumable labelling, concurrency 2 — is D4's code, imported. A contrast is dropped when either prompt maps it in-scope.

  prompts                                       print A2 and B2 (placeholder question) with their sha256
  run   CLEAN.jsonl OUT_DIR --url U --expect M --deadline ISO   label every contrast with A2 and B2; resumable
  apply CLEAN.jsonl LABELS_DIR OUT_DIR          write rows_clean.jsonl and contrast_report.json (exit 7: a family kind below half)
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z13small_contrast_check as cc  # noqa: E402

OLD_A_NONE = "a list where the type gives a number, a number where the type gives a list, "
NEW_A_NONE = "a list where the type gives only a number, "
OLD_A_SCOPE = "or asks yes/no where the type's answer decides it. \"VMs\", \"virtual machines\" and \"guests\" mean the same."
NEW_A_SCOPE = ("or asks yes/no where the type's answer decides it, or asks how many items are in a list the type returns. \"VMs\", "
               "\"virtual machines\" and \"guests\" mean the same, and the containers of a Proxmox node are its guests too.")
OLD_B_3 = "A yes/no counts when the type's answer settles it. VMs, virtual machines and guests are the same thing."
NEW_B_3 = ("A yes/no counts when the type's answer settles it, and so does a count of the items in a list the type returns. VMs, "
           "virtual machines and guests are the same thing, and the containers of a Proxmox node are its guests too.")
OLD_B_4 = "swaps a number for a list or a list for a number, or asks about other facts: none."
NEW_B_4 = "asks for a list where the type gives only a number, or asks about other facts: none."


def _swap(text: str, pairs) -> str:
    for old, new in pairs:
        if text.count(old) != 1:  # the D4 wording must be there exactly once, or the derived prompt is not what D5 says
            raise SystemExit(f"D5 prompt: {old[:50]!r} occurs {text.count(old)} times, expected 1")
        text = text.replace(old, new)
    return text


def prompt_a2(question: str) -> str:
    return _swap(cc.prompt_a(question), ((OLD_A_NONE, NEW_A_NONE), (OLD_A_SCOPE, NEW_A_SCOPE)))


def prompt_b2(question: str) -> str:
    return _swap(cc.prompt_b(question), ((OLD_B_3, NEW_B_3), (OLD_B_4, NEW_B_4)))


PROMPTS = {"A2": prompt_a2, "B2": prompt_b2}


def use_d5_prompts() -> None:
    cc.PROMPTS = PROMPTS  # label_all and cmd_run of D4 read the module's PROMPTS at call time


def cmd_apply(a) -> int:
    rows = [json.loads(x) for x in open(a.clean)]
    got = cc.read_labels(Path(a.labels_dir) / "labels.jsonl")
    contrasts = [r for r in rows if r["source"] == "contrast"]
    missing = [r["row"] for r in contrasts for p in PROMPTS if (str(r["row"]), p) not in got]
    if missing:  # nothing is kept or dropped on a partial labelling
        raise SystemExit(json.dumps({"stop": "unlabelled contrasts", "n": len(missing), "first": missing[:10]}))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    drop, by = set(), collections.defaultdict(collections.Counter)
    for r in contrasts:
        lab = {p: got[(str(r["row"]), p)] for p in PROMPTS}
        hit = [p for p, la in lab.items() if la != "none"]
        if hit:
            drop.add(r["row"])
            by["prompt"]["+".join(hit)] += 1
            by["type"][lab[hit[0]]] += 1
            by["split"][r["split"]] += 1
            by["family_kind"][r["family"].split(".")[0]] += 1
    with open(out / "rows_clean.jsonl", "w") as f:
        for r in rows:
            if r["row"] not in drop:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    before = collections.Counter(r["family"].split(".")[0] for r in contrasts)
    after = collections.Counter(r["family"].split(".")[0] for r in contrasts if r["row"] not in drop)
    rep = {"input_sha256": hashlib.sha256(Path(a.clean).read_bytes()).hexdigest(), "contrasts": len(contrasts), "dropped": len(drop),
           "prompt_sha256": {p: cc.sha(fn("<QUESTION>")) for p, fn in PROMPTS.items()},
           "by": {k: dict(v) for k, v in by.items()}, "dropped_rows": sorted(drop),
           "contrasts_per_family_kind": {k: {"before": before[k], "after": after[k]} for k in sorted(before)},
           "kinds_below_half": sorted(k for k in before if after[k] < before[k] / 2),
           "output_sha256": hashlib.sha256((out / "rows_clean.jsonl").read_bytes()).hexdigest(), "rows_out": len(rows) - len(drop)}
    (out / "contrast_report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in rep.items() if k != "dropped_rows"}, ensure_ascii=False))
    return 7 if rep["kinds_below_half"] else 0


def cmd_prompts(_a) -> int:
    for p, fn in PROMPTS.items():
        text = fn("<QUESTION>")
        print(f"=== prompt {p} sha256 {cc.sha(text)}\n{text}\n")
    return 0


def main() -> int:
    use_d5_prompts()
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("prompts")
    s = sub.add_parser("run")
    s.add_argument("clean")
    s.add_argument("out")
    s.add_argument("--url", default=os.environ.get("CHECK_URL"))
    s.add_argument("--expect", default="qwen4-35b-a3b")
    s.add_argument("--dry-run", action="store_true")
    s.add_argument("--deadline")
    s = sub.add_parser("apply")
    s.add_argument("clean")
    s.add_argument("labels_dir")
    s.add_argument("out")
    a = ap.parse_args()
    return {"prompts": cmd_prompts, "run": cc.cmd_run, "apply": cmd_apply}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
