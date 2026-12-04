"""Z13-4 arm runner (PREREG_Z13_4 on vi-mcp-z13 branch z13, interface of strand 40; amendment A1: arm L on the 35B).

One run over a question file, one JSON line per item, written and flushed as soon as the item is done. The arm decides nothing; it
records. The runner never prints question text: stdout carries counts only.

  --translator parser   the template parser (vi_mcp.inventory_translate.parse_template)
  --translator large    the Z13 stage A goal step (vi_mcp.inventory_rules.translate): a GBNF grammar per question, at most ROUNDS = 3
                        model calls, temperature 0, thinking off (chat_template_kwargs enable_thinking false), NO max_tokens /
                        n_predict (vi_mcp.inventory_shadow.model_client). One request in flight. Before each request the endpoint's
                        /slots is read; while a slot is busy the runner waits (poll every SLOT_POLL_S, at most SLOT_WAIT_MAX_S, the
                        wait recorded); /slots is read again after the request.

Both arms get the same offer: cands = [] — names via inventory_rules.names_for(kb, [], q), units and images via mentioned(). The type
check of a goal in the repair rounds runs over every page of the knowledge base (as gate d1).

usage: python scripts/z13_4_arm.py --kb KB.lp --questions Q.jsonl --out OUT.jsonl --translator {parser,large}
                                   [--endpoint https://HOST/PATH --model NAME] [--smoke]
--smoke allows another knowledge base (for a check with made-up questions) and is written into the meta lines."""
import argparse
import hashlib
import json
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

KB_SHA = "0dd7f5081a83be1e7b314d73a03659feb90a24dfa19dbfabb083aa85d6c3b9c9"  # PREREG_Z13_4 (strand 40)
SLOT_POLL_S = 2.0
SLOT_WAIT_MAX_S = 900.0
FILES = ["vi_mcp/inventory_rules.py", "vi_mcp/inventory_translate.py", "vi_mcp/inventory_facts.py", "vi_mcp/rules/inventory.lp"]


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def get_json(url: str, timeout: float = 15.0):
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with op.open(url, timeout=timeout) as r:
        return json.load(r)


def slots(base: str) -> dict:
    """{busy, states}: the endpoint's slots (is_processing per slot) — or the error that prevented reading them."""
    try:
        s = get_json(base + "/slots")
        states = [bool(x.get("is_processing")) for x in s] if isinstance(s, list) else None
        return {"busy": sum(states) if states is not None else None, "states": states}
    except Exception as e:  # noqa: BLE001 — recorded, never silent
        return {"busy": None, "states": None, "error": f"{type(e).__name__}: {str(e)[:120]}"}


def model_name(base: str) -> dict:
    out = {}
    for path, key in (("/props", "props"), ("/v1/models", "models")):
        try:
            d = get_json(base + path)
            out[key] = d.get("model_alias") or d.get("model_path") if key == "props" else [m.get("id") for m in d.get("data", [])]
        except Exception as e:  # noqa: BLE001
            out[key] = f"error: {type(e).__name__}"
    return out


def meta(args, kb_sha: str, base: str | None, phase: str) -> dict:
    head = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--untracked-files=no"],
                                capture_output=True, text=True).stdout.strip())
    m = {"kind": "meta", "phase": phase, "t": now(), "commit": head, "tree_dirty": dirty, "translator": args.translator,
         "files_sha256": {f: sha(ROOT / f) for f in FILES}, "script_sha256": sha(Path(__file__).resolve()), "kb_sha256": kb_sha,
         "smoke": bool(args.smoke)}
    if base:
        m["endpoint"] = base
        m["model"] = model_name(base)
        m["model_requested"] = args.model
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kb", required=True, type=Path)
    ap.add_argument("--questions", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--translator", required=True, choices=["parser", "large"])
    ap.add_argument("--endpoint")
    ap.add_argument("--model")
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    from vi_mcp import inventory_facts as F
    from vi_mcp import inventory_rules as R
    from vi_mcp import inventory_shadow as S
    from vi_mcp import inventory_translate as T
    kb_sha = sha(a.kb)
    if kb_sha != KB_SHA and not a.smoke:
        sys.exit(f"knowledge base sha256 {kb_sha} is not the pinned {KB_SHA}")
    if a.translator == "large" and not a.endpoint:
        sys.exit("--translator large needs --endpoint")
    base = a.endpoint.rstrip("/") if a.endpoint else None
    kb = F.Kb(sorted(set(x.strip() for x in a.kb.read_text().splitlines() if x.strip())))
    pages, every = F.Pages({}), list(kb.by_page)
    items = [json.loads(x) for x in a.questions.read_text().splitlines() if x.strip()]
    call = None
    if a.translator == "large":
        raw = S.model_client({"url": base + "/v1", "model": a.model})
        log: list[dict] = []

        def call(messages, grammar):  # noqa: F811 — the /slots rule around every request, recorded per round
            t_wait = time.monotonic()
            before = slots(base)
            while before.get("busy") and time.monotonic() - t_wait < SLOT_WAIT_MAX_S:
                time.sleep(SLOT_POLL_S)
                before = slots(base)
            wait = round(time.monotonic() - t_wait, 3)
            r = raw(messages, grammar)
            log.append({"slots_before": before, "slots_after": slots(base), "wait_s": wait,
                        "wait_cap_reached": bool(before.get("busy")), "completion_tokens": r.get("completion_tokens"),
                        "text": r.get("text")})
            return r
    counts = {"items": 0, "final_atom": 0, "final_none": 0, "final_null": 0}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "a", encoding="utf-8") as f:
        def put(obj):
            f.write(json.dumps(obj, ensure_ascii=False) + "\n")
            f.flush()
        start = meta(a, kb_sha, base, "start")
        put(start)
        for it in items:
            q, t0 = it["q"], now()
            names = R.names_for(kb, [], q)
            units, images = R.mentioned(q, kb.known_units()), R.mentioned(q, kb.known_images())
            row = {"id": it["id"], "lang": it.get("lang"), "translator": a.translator,
                   "sizes": {"names": len(names), "units": len(units), "images": len(images)}}
            try:
                if a.translator == "parser":
                    goal, reason = T.parse_template(q, names, units, images)
                    row.update(final=T.atom_str(goal), final_error=None, rounds=[], parser_reason=reason or None)
                else:
                    log.clear()
                    rounds, _sizes = R.translate(kb, pages, [], q, call, check=every)
                    out = []
                    for k, rd in enumerate(rounds):
                        extra = log[k] if k < len(log) else {}
                        atom = None if rd.get("error") == "parse_error" else T.atom_str(rd.get("goal"))
                        out.append({"atom": atom, "error": rd.get("error"), "s": rd.get("s"), "prompt_tokens": rd.get("prompt_tokens"),
                                    "finish": rd.get("finish"), "grammar": rd.get("grammar"), **extra})
                    last = rounds[-1] if rounds else {}
                    ok = bool(rounds) and last.get("error") is None
                    row.update(final=T.atom_str(last.get("goal")) if ok else None,
                               final_error=None if ok else (last.get("error") or "no_round"), rounds=out)
            except Exception as e:  # noqa: BLE001 — a technical failure of this item: recorded, the run goes on
                row.update(final=None, final_error="exception", error=f"{type(e).__name__}: {str(e)[:200]}", rounds=row.get("rounds", []))
            row.update(t0=t0, t1=now())
            put(row)
            counts["items"] += 1
            counts["final_null" if row["final"] is None else "final_none" if row["final"] == "goal(none)." else "final_atom"] += 1
        end = meta(a, kb_sha, base, "end")
        if base:  # a different model at the end than at the start is a technical failure of the run (strand 40)
            end["model_changed"] = start.get("model") != end["model"]
        end["counts"] = counts
        put(end)
    print(json.dumps(counts))


if __name__ == "__main__":
    main()
