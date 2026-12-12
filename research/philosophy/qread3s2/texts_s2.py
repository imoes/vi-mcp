"""qread3 stage 2 (PREREG_qread3_stage2): the K writer's batches, the code check of K's replies, and the audit of W and K. Calls no model:
the K texts and the audit verdicts are written by Claude subagents, each in its own empty directory, from the batch files made here.

usage:
  texts_s2.py k-batches PROMPTS.jsonl OUT_DIR N [IDS.txt]           -> OUT_DIR/k_batch_<i>.jsonl {id, prompt}   (IDS: only these worlds)
  texts_s2.py k-check WORLDS.jsonl OUT_DIR REPLIES.jsonl...          -> OUT_DIR/texts_K.jsonl, failed_K.jsonl, retry_K.txt
  texts_s2.py audit-batches WORLDS.jsonl OUT_DIR N TEXTS.jsonl...   -> OUT_DIR/audit_batch_<i>.jsonl {key, prompt}
  texts_s2.py audit-read OUT_DIR REPLIES.jsonl...                    -> OUT_DIR/audit.jsonl {id, writer, audit}, audit_retry.txt

K replies: {id, reply} per line, the reply in the writer answer form. A world's attempts are its replies in all files, in file order; a
reply that fails the parse or the code check is an attempt; at most ATTEMPTS, then the world is excluded (failed_K). retry_K.txt lists the
worlds with a failed reply and attempts left.
Audit replies: {key, reply}. "pass" if every sentence has "[i] yes", "fail" if one has "[i] no", and the audit prompt is asked again
(audit_retry.txt) if a sentence has no readable answer; after AUDIT_ASKS unreadable answers the world is "unreadable" and excluded like a
fail. The audit sees the sentences and their declared facts only: no reader output exists when it runs."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s2_common as C  # noqa: E402

ATTEMPTS, AUDIT_ASKS = 3, 2


def rows(path):
    return [json.loads(x) for x in Path(path).read_text().splitlines() if x.strip()]


def split(items, n):
    return [items[i::n] for i in range(n)]


def k_batches(prompts, out, n, ids=None):
    want = set(Path(ids).read_text().split()) if ids else None
    ps = [{"id": p["id"], "prompt": p["prompt"]} for p in rows(prompts) if want is None or p["id"] in want]
    for p in ps:
        if C.name_scan(p["prompt"]):
            sys.exit(f"refused: the prompt of {p['id']} hits the name scan")
    out.mkdir(parents=True, exist_ok=True)
    tag = "retry" if ids else "k"
    for i, b in enumerate(split(ps, n)):
        (out / f"{tag}_batch_{i}.jsonl").write_bytes(C.dump(b))
    return {"prompts": len(ps), "batches": n}


def k_check(worlds, out, replies):
    world = {w["id"]: w for w in rows(worlds)}
    tries = {}
    for path in replies:
        for r in rows(path):
            tries.setdefault(r["id"], []).append(r["reply"])
    texts, failed, retry = [], [], []
    for wid, w in world.items():
        got = tries.get(wid, [])
        result = None
        for k, reply in enumerate(got[:ATTEMPTS], 1):
            sentences, why = C.parse_writer(reply)
            why = why or C.check_text(w, sentences)
            if why is None:
                result = {"id": wid, "rung": w["rung"], "writer": "K", "sentences": sentences, "attempts": k}
                break
        if result:
            texts.append(result)
        elif len(got) >= ATTEMPTS:
            failed.append({"id": wid, "rung": w["rung"], "writer": "K", "why": why, "attempts": ATTEMPTS})
        else:
            retry.append(wid)
    out.mkdir(parents=True, exist_ok=True)
    (out / "texts_K.jsonl").write_bytes(C.dump(texts))
    (out / "failed_K.jsonl").write_bytes(C.dump(failed))
    (out / "retry_K.txt").write_text("".join(x + "\n" for x in retry))
    reasons = {}
    for f in failed:
        reasons[f["why"]] = reasons.get(f["why"], 0) + 1
    return {"passed": len(texts), "failed": len(failed), "retry": len(retry), "failed_by_reason": reasons,
            "extra_replies_ignored": sum(max(0, len(v) - ATTEMPTS) for v in tries.values())}


def audit_prompt(sentences):
    pairs = "\n".join(f"[{i}] {s['text']}\n    facts: {'; '.join(s['facts'])}" for i, s in enumerate(sentences, 1))
    return C.AUDIT_PROMPT.format(definitions=C.DEFINITIONS, pairs=pairs)


def audit_batches(worlds, out, n, texts):
    known = {w["id"] for w in rows(worlds)}
    items = []
    for path in texts:
        for t in rows(path):
            assert t["id"] in known and t["writer"] in ("W", "K")
            items.append({"key": f"{t['writer']}|{t['id']}", "prompt": audit_prompt(t["sentences"])})
    out.mkdir(parents=True, exist_ok=True)
    for i, b in enumerate(split(items, n)):
        (out / f"audit_batch_{i}.jsonl").write_bytes(C.dump(b))
    return {"texts": len(items), "batches": n}


def read_audit(reply, n):
    """'pass', 'fail' or None (unreadable): every one of n sentences needs one '[i] yes' or '[i] no...' line"""
    ans = {}
    for i, v in re.findall(r"^\s*\[(\d+)\]\s*(yes|no)\b", reply, re.M | re.I):
        if i in ans:
            return None
        ans[i] = v.lower()
    if set(ans) != {str(i) for i in range(1, n + 1)}:
        return None
    return "pass" if all(v == "yes" for v in ans.values()) else "fail"


def audit_read(out, replies):
    sizes = {}
    for b in sorted(out.glob("audit_batch_*.jsonl")):
        for r in rows(b):
            sizes[r["key"]] = len(re.findall(r"^\[\d+\] ", r["prompt"], re.M))
    asked = {}
    for path in replies:
        for r in rows(path):
            asked.setdefault(r["key"], []).append(r["reply"])
    result, retry = [], []
    for key, n in sizes.items():
        verdict = None
        for reply in asked.get(key, [])[:AUDIT_ASKS]:
            verdict = read_audit(reply, n)
            if verdict:
                break
        writer, wid = key.split("|")
        if verdict is None and len(asked.get(key, [])) < AUDIT_ASKS:
            retry.append(key)
            continue
        result.append({"id": wid, "writer": writer, "audit": verdict or "unreadable"})
    (out / "audit.jsonl").write_bytes(C.dump(result))
    (out / "audit_retry.txt").write_text("".join(x + "\n" for x in retry))
    counts = {}
    for r in result:
        counts[f"{r['writer']}:{r['audit']}"] = counts.get(f"{r['writer']}:{r['audit']}", 0) + 1
    return {"decided": len(result), "retry": len(retry), "counts": dict(sorted(counts.items()))}


def main():
    cmd, a = sys.argv[1], sys.argv[2:]
    if cmd == "k-batches":
        res = k_batches(a[0], Path(a[1]), int(a[2]), a[3] if len(a) > 3 else None)
    elif cmd == "k-check":
        res = k_check(a[0], Path(a[1]), a[2:])
    elif cmd == "audit-batches":
        res = audit_batches(a[0], Path(a[1]), int(a[2]), a[3:])
    elif cmd == "audit-read":
        res = audit_read(Path(a[0]), a[1:])
    else:
        sys.exit("usage: see the docstring")
    print(json.dumps(res, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
