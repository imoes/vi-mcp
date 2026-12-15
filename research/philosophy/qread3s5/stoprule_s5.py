"""qread3 stage 5, Amendment 3 addendum 2: the stop rule on role errors that the writer's own audit does not catch. No model.

usage:
  stoprule_s5.py classify WRITER_DIR OUT.json
      Before Qwen4's audit of Q exists (refused if WRITER_DIR/audit_Q.jsonl or audit_replies_Q.jsonl exists): every sample world
      (WRITER_DIR/sample.txt) gets Claude's class from claude_audit/replies.jsonl, read with stage 2's read_audit:
        pass        Claude passes the world
        strict      Claude fails it, and at least one of its "no" lines is a strict error (STRICT: anything not borderline)
        borderline  Claude fails it, and every "no" line is borderline (BORDERLINE below)
        unreadable  Claude's reply cannot be read (counted as strict: the rule only tightens)
      A "no" line is borderline if its reason is one of the two calls the auditors named, and is not a reversal or swap:
        topic      the origin given only as a topic: "regarding", "concerning", "only as a topic", "as topics"
        checked    a verified() fact half stated: "checked" with "passage" and no claim of reversal
      Every other "no" line is strict (swapped roles in line(), reversed authorship, wrong polarity, omissions, added facts).
  stoprule_s5.py decide CLASSES.json WRITER_DIR
      After Qwen4's audit of Q: r = (sample worlds Qwen4 passes that Claude failed strictly or unreadably) / (sample worlds Qwen4
      passes); the upper Wilson 95 % bound of r. stop if r > 0.10 (integer arithmetic: 10 * k > n). With no sample world passed by Qwen4,
      r cannot be computed and there is no stop (no such world enters a kit).
Exit: 0; 2 usage; 3 refused."""
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "qread3s2")]
import s5_common as S5  # noqa: E402
import texts_s2 as TX  # noqa: E402

LIMIT_NUM, LIMIT_DEN = 1, 10
Z = 1.959963984540054
NO_LINE = re.compile(r"\s*\[(\d+)\]\s*no\b[:\s]*(.*)", re.I)
REVERSAL = re.compile(r"revers|swap|invert|wrong direction|the other way", re.I)
TOPIC = re.compile(r"regarding|concerning|only as (a )?topics?|as topics", re.I)
CHECKED = re.compile(r"checked", re.I)
PASSAGE = re.compile(r"passage", re.I)


def refuse(why):
    print(f"refused: {why}", file=sys.stderr)
    sys.exit(3)


def line_class(reason):
    """'topic' or 'checked' (borderline), else 'strict'"""
    if REVERSAL.search(reason):
        return "strict"
    if TOPIC.search(reason):
        return "topic"
    if CHECKED.search(reason) and PASSAGE.search(reason):
        return "checked"
    return "strict"


def world_class(reply, n_sentences):
    v = TX.read_audit(reply, n_sentences)
    if v is None:
        return "unreadable", []
    if v == "pass":
        return "pass", []
    lines = [line_class(m.group(2)) for m in (NO_LINE.match(x) for x in reply.splitlines()) if m]
    if not lines:
        return "strict", ["strict"]
    return ("borderline" if all(x != "strict" for x in lines) else "strict"), lines


def classify(wdir, out):
    if (wdir / "audit_Q.jsonl").exists() or (wdir / "audit_replies_Q.jsonl").exists():
        refuse("Qwen4's audit of Q exists already: the classes must be fixed before it")
    ids = (wdir / "sample.txt").read_text().split()
    texts = {t["id"]: t for t in S5.rows(wdir / "texts_Q.jsonl")}
    replies = {}
    for r in S5.rows(wdir / "claude_audit" / "replies.jsonl"):
        replies.setdefault(r["key"], r["reply"])
    if any(f"Q|{i}" not in replies for i in ids):
        refuse("a sample world has no Claude reply")
    classes, lines = {}, Counter()
    for i in ids:
        c, ls = world_class(replies[f"Q|{i}"], len(texts[i]["sentences"]))
        classes[i] = c
        lines.update(ls)
    res = {"classes": classes, "counts": dict(sorted(Counter(classes.values()).items())), "no_lines": dict(sorted(lines.items())),
           "replies_sha256": S5.C.sha256(wdir / "claude_audit" / "replies.jsonl"), "sample_sha256": S5.C.sha256(wdir / "sample.txt")}
    Path(out).write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    return {k: v for k, v in res.items() if k != "classes"}


def wilson_upper(k, n):
    if n == 0:
        return None
    p = k / n
    d = 1 + Z * Z / n
    c = p + Z * Z / (2 * n)
    h = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n))
    return round((c + h) / d, 4)


def decide(classes_path, wdir):
    cl = json.loads(Path(classes_path).read_text())
    if cl["sample_sha256"] != S5.C.sha256(wdir / "sample.txt"):
        refuse("the classes are not of this sample")
    qwen = {a["id"]: a["audit"] for a in S5.rows(wdir / "audit_Q.jsonl")}
    ids = sorted(cl["classes"])
    if any(i not in qwen for i in ids):
        refuse("a sample world has no Qwen4 verdict")
    kept = [i for i in ids if qwen[i] == "pass"]
    k = sum(1 for i in kept if cl["classes"][i] in ("strict", "unreadable"))
    n = len(kept)
    stop = n > 0 and LIMIT_DEN * k > LIMIT_NUM * n
    return {"sample": len(ids), "qwen4_pass": n, "claude_strict_among_qwen4_pass": k,
            "claude_borderline_among_qwen4_pass": sum(1 for i in kept if cl["classes"][i] == "borderline"),
            "r": round(k / n, 4) if n else None, "wilson_upper_95": wilson_upper(k, n), "limit": f"{LIMIT_NUM}/{LIMIT_DEN}",
            "stop": stop,
            "verdict": ("training source invalid: role errors not caught by the writer's own audit" if stop else
                        "r cannot be computed: Qwen4 passes no sample world" if n == 0 else
                        "r within the limit: the stage runs as frozen; r and the miss rate are a named limit")}


def main():
    a = sys.argv[1:]
    if a[:1] == ["classify"] and len(a) == 3:
        res = classify(Path(a[1]), a[2])
    elif a[:1] == ["decide"] and len(a) == 3:
        res = decide(a[1], Path(a[2]))
    else:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    print(json.dumps(res, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
