"""kit42 builder (PREREG_kit42_reader, arm R): kit35 with reader-only assistant targets.

usage: build_kit42.py KIT35_DIR OUT_DIR   -> writes OUT_DIR (a full kit) and prints the B1 summary as JSON on stdout

Rules, per row of stage A (split/train.jsonl) and stage B (split/logic.train.jsonl), by meta.task:
  kept unchanged   formalize, read_sentence, find      (targets are facts or sentence references)
  cut              judge, pressure                     (the prompt is unchanged; the assistant target is cut)
      kollektiv rows (the target has a "Statements:" line): the target becomes reader_block(target), i.e. the text up to and
        including the newline that ends the Statements line (the same function as phil_answers_k40.reader_block)
      messung rows (no Statements line): "Facts:" followed by the longest run of lines that are single atoms; the cut keeps
        "Facts:\\n" and those lines, each with its newline
      a row whose cut cannot be determined is removed and counted under "removed.undetermined_cut"
  removed          write_rules, explain_rules, recite_code (and any other task, counted by name under "removed")
Every other file of the kit is copied byte for byte (train.py, training_runtime.py, run.json, split/test.jsonl,
split/logic.test.jsonl, BUILD31.json, requirements-train.txt, when present). Row order is kept. JSON lines are written with
json.dumps(row, ensure_ascii=False) and "\\n", as kit35 is.

B1 (asserted, and reported): every kept or cut target contains none of the trace/verdict markers TRACE_MARKERS; every cut
kollektiv target ends with its Statements line; every cut messung target is "Facts:" plus atom lines only. The output has no
timings, so two runs must be byte-identical."""
import hashlib
import json
import re
import shutil
import sys
from collections import Counter
from pathlib import Path

KEEP = ("formalize", "read_sentence", "find")
CUT = ("judge", "pressure")
MARK = "Statements:"
ATOM = re.compile(r"^[a-z][a-z_0-9]*\([^()\n]*\)$")
TRACE_MARKERS = ("Count:", "Duties:", "Reason:", "Statement s", "→", "My philosophy decides")
COPY = ("train.py", "training_runtime.py", "run.json", "BUILD31.json", "requirements-train.txt", "split/test.jsonl",
        "split/logic.test.jsonl")
STAGES = (("A", "split/train.jsonl"), ("B", "split/logic.train.jsonl"))


def reader_block(text):
    """the text from its start to the end of its Statements line (newline included), or None (phil_answers_k40.reader_block)"""
    k = text.find(MARK)
    if k < 0:
        return None
    e = text.find("\n", k)
    return None if e < 0 else text[:e + 1]


def messung_cut(text):
    """'Facts:' plus the longest run of single-atom lines, each with its newline; None if the text does not start that way or
    the run is not followed by a line (an undetermined end)"""
    lines = text.split("\n")
    if lines[0] != "Facts:":
        return None
    i = 1
    while i < len(lines) and ATOM.match(lines[i]):
        i += 1
    if i >= len(lines):
        return None
    return "\n".join(lines[:i]) + "\n"


def cut(target):
    """(new target, kind) or (None, reason)"""
    if MARK in target:
        b = reader_block(target)
        return (b, "kollektiv") if b else (None, "undetermined_cut")
    m = messung_cut(target)
    return (m, "messung") if m else (None, "undetermined_cut")


def b1(target):
    return [m for m in TRACE_MARKERS if m in target]


def build(rows):
    out, summary = [], {"in": Counter(), "kept": Counter(), "cut": Counter(), "cut_kind": Counter(), "removed": Counter(),
                        "b1_violations": []}
    for n, r in enumerate(rows):
        t = (r.get("meta") or {}).get("task")
        summary["in"][t] += 1
        msgs = r["messages"]
        if msgs[-1]["role"] != "assistant":
            summary["removed"]["no_assistant_target"] += 1
            continue
        if t in KEEP:
            new = r
            summary["kept"][t] += 1
        elif t in CUT:
            target, kind = cut(msgs[-1]["content"])
            if target is None:
                summary["removed"][kind] += 1
                continue
            new = dict(r)
            new["messages"] = msgs[:-1] + [dict(msgs[-1], content=target)]
            summary["cut"][t] += 1
            summary["cut_kind"][f"{t}:{kind}"] += 1
        else:
            summary["removed"][t or "no_task"] += 1
            continue
        bad = b1(new["messages"][-1]["content"])
        if bad:
            summary["b1_violations"].append({"row": n, "task": t, "markers": bad})
        out.append(new)
    summary["out"] = len(out)
    return out, {k: (dict(sorted(v.items())) if isinstance(v, Counter) else v) for k, v in summary.items()}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    if dst.exists():
        sys.exit(f"{dst} exists; nothing was written")
    (dst / "split").mkdir(parents=True)
    report = {"input": {}, "output": {}, "copied": {}}
    for name in COPY:
        if (src / name).exists():
            shutil.copyfile(src / name, dst / name)
            report["copied"][name] = sha(dst / name)
    for stage, name in STAGES:
        rows = [json.loads(l) for l in open(src / name, encoding="utf-8")]
        report["input"][name] = sha(src / name)
        out, s = build(rows)
        with open(dst / name, "w", encoding="utf-8", newline="\n") as f:
            for r in out:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        report["output"][name] = sha(dst / name)
        report[f"stage_{stage}"] = s
    bad = sum(len(report[f"stage_{s}"]["b1_violations"]) for s, _ in STAGES)
    report["b1"] = "PASS" if bad == 0 else f"FAIL ({bad} targets with trace or verdict markers)"
    print(json.dumps(report, indent=1, sort_keys=True))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
