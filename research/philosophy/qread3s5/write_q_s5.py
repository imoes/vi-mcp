"""qread3 stage 5 (PREREG_qread3_stage5): the training writer and auditor, Qwen4 on a running llama.cpp server. Changes no server setting.
NOT TO BE RUN before the prereg is frozen, the coordinator has checked it and booked the window.

usage:
  write_q_s5.py write TAG WORLDS.jsonl PROMPTS.jsonl OUT_DIR BASE_URL UNTIL_UTC MODEL BUILD [PARALLEL [LIMIT]]
  write_q_s5.py audit TAG WORLDS.jsonl OUT_DIR BASE_URL UNTIL_UTC MODEL BUILD [PARALLEL]
TAG: Q (training worlds, prompts_Q), Q3 (training worlds, prompts_Q3; LIMIT = how many from the top of its seeded order), D (dev worlds).
Both are resumable: what OUT_DIR already holds is skipped.

write: the prompt as the only user message; thinking off; no token cap; sampling as Qwen's model card recommends without thinking
(SAMPLING), with a seed per world and attempt, so an attempt after a failed one is a new draw. A reply that fails stage 2's parse or code
check is an attempt; at most ATTEMPTS per world, then the world is failed. A failed call (HTTP error, timeout, finish not "stop") is not an
attempt: retried after PAUSE_S, at most FAILS per world, then the run stops (exit 4) without deciding that world.
  OUT_DIR/replies_<TAG>.jsonl {id, attempt, utc, seed, reply, usage, wall_s}; texts_<TAG>.jsonl {id, rung, writer, sentences, attempts};
  failed_<TAG>.jsonl {id, rung, writer, why, attempts}
audit: stage 2's audit prompt (texts_s2.audit_prompt) for every text of texts_<TAG>.jsonl; temperature 0, seed 0, thinking off, no token
cap. An unreadable answer is asked once more with SAMPLING (seed 1); two unreadable answers make the world "unreadable" (dropped like a
fail). TAG Q is refused unless OUT_DIR/sample.txt exists (build_kit_s5.py sample: Claude's check sample drawn before any audit verdict).
  OUT_DIR/audit_replies_<TAG>.jsonl {id, ask, utc, reply}; audit_<TAG>.jsonl {id, writer, audit}
The server is pinned (MODEL in /v1/models, BUILD in /props) at the start and at the end; the run stops at UNTIL_UTC (exit 5).
Exit: 0 done; 2 refused before any call; 4 failed calls; 5 the window is over."""
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import s5_common as S5  # noqa: E402
import texts_s2 as TX  # noqa: E402
import run_qread2 as R  # noqa: E402

C = S5.C
TAGS = {"Q": "prompts_Q.jsonl", "Q3": "prompts_Q3.jsonl", "D": "prompts_D.jsonl"}
SAMPLING = {"temperature": 0.7, "top_p": 0.8, "top_k": 20, "min_p": 0}
ATTEMPTS, FAILS, PAUSE_S, TIMEOUT_S, AUDIT_ASKS = 3, 5, 30, 600, 2
LOCK = threading.Lock()


class Stop(Exception):
    pass


def put(path, row):
    with LOCK, path.open("a", newline="\n") as f:
        f.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def have(path):
    return S5.rows(path) if path.exists() else []


def seed_of(wid, tag, attempt):
    return int(S5.sha256_bytes(f"{wid}|{tag}|{attempt}".encode())[:8], 16)


def pin(base, model, build):
    try:
        got = {"model": [m.get("id") for m in R.get(base + "/v1/models")["data"]], "build": R.get(base + "/props").get("build_info")}
    except Exception as e:  # noqa: BLE001 - named
        raise Stop(f"server not readable: {type(e).__name__}") from e
    if got != {"model": [model], "build": build}:
        raise Stop(f"not the pinned server: {got}")
    return got


def chat(base, model, prompt, params):
    """(text, usage, wall_s); raises RuntimeError for a failed call"""
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "stream": False, "cache_prompt": False,
            "chat_template_kwargs": {"enable_thinking": False}} | params
    t = time.monotonic()
    try:
        import urllib.request
        req = urllib.request.Request(base + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
        with R.OPEN(req, timeout=TIMEOUT_S) as r:
            d = json.load(r)
        c = d["choices"][0]
    except Exception as e:  # noqa: BLE001 - a failed call, named by class
        raise RuntimeError(f"failed call: {type(e).__name__}") from e
    if c.get("finish_reason") != "stop":
        raise RuntimeError(f"reply did not end by itself: {c.get('finish_reason')}")
    return (c["message"].get("content") or "").strip(), d.get("usage"), round(time.monotonic() - t, 2)


def write_one(ctx, w, p, prior):
    attempt, fails, why = prior, 0, None
    while attempt < ATTEMPTS:
        if R.now() >= ctx["until"]:
            return "window"
        seed = seed_of(p["id"], ctx["tag"], attempt + 1)
        try:
            reply, usage, wall = chat(ctx["base"], ctx["model"], p["prompt"], SAMPLING | {"seed": seed})
        except RuntimeError as e:
            fails += 1
            print(R.now(), p["id"], str(e), flush=True)
            if fails >= FAILS:
                return "endpoint"
            time.sleep(PAUSE_S)
            continue
        attempt += 1
        put(ctx["out"] / f"replies_{ctx['tag']}.jsonl", {"id": p["id"], "attempt": attempt, "utc": R.now(), "seed": seed, "reply": reply,
                                                       "usage": usage, "wall_s": wall})
        sentences, why = C.parse_writer(reply)
        if sentences is not None:
            why = C.check_text(w, sentences)
        if why is None:
            put(ctx["out"] / f"texts_{ctx['tag']}.jsonl", {"id": p["id"], "rung": p["rung"], "writer": ctx["tag"], "sentences": sentences,
                                                         "attempts": attempt})
            return None
    put(ctx["out"] / f"failed_{ctx['tag']}.jsonl", {"id": p["id"], "rung": p["rung"], "writer": ctx["tag"], "why": why, "attempts": attempt})
    return None


def audit_one(ctx, t, asked):
    n = len(t["sentences"])
    prompt = TX.audit_prompt(t["sentences"])
    fails = 0
    while asked < AUDIT_ASKS:
        if R.now() >= ctx["until"]:
            return "window"
        params = {"temperature": 0, "seed": 0} if asked == 0 else SAMPLING | {"seed": 1}
        try:
            reply, _, _ = chat(ctx["base"], ctx["model"], prompt, params)
        except RuntimeError as e:
            fails += 1
            print(R.now(), t["id"], str(e), flush=True)
            if fails >= FAILS:
                return "endpoint"
            time.sleep(PAUSE_S)
            continue
        asked += 1
        put(ctx["out"] / f"audit_replies_{ctx['tag']}.jsonl", {"id": t["id"], "ask": asked, "utc": R.now(), "reply": reply})
        verdict = TX.read_audit(reply, n)
        if verdict:
            put(ctx["out"] / f"audit_{ctx['tag']}.jsonl", {"id": t["id"], "writer": ctx["tag"], "audit": verdict})
            return None
    put(ctx["out"] / f"audit_{ctx['tag']}.jsonl", {"id": t["id"], "writer": ctx["tag"], "audit": "unreadable"})
    return None


def finish(results, ctx):
    pin(ctx["base"], ctx["model"], ctx["build"])
    if "endpoint" in results:
        print(R.now(), "stopped: failed calls; run again to resume", flush=True)
        sys.exit(4)
    if "window" in results:
        print(R.now(), "stopped: the window is over; run again in the next window", flush=True)
        sys.exit(5)
    print(R.now(), "done", flush=True)


def main():
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ("write", "audit") or a[1] not in TAGS:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    cmd, tag = a[0], a[1]
    if cmd == "write" and not 9 <= len(a) <= 11 or cmd == "audit" and not 8 <= len(a) <= 9:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    world = {w["id"]: w for w in S5.rows(a[2])}
    if cmd == "write":
        prompts, out, base, until, model, build = Path(a[3]), Path(a[4]), a[5].rstrip("/"), a[6], a[7], a[8]
        parallel = int(a[9]) if len(a) > 9 else 1
        limit = int(a[10]) if len(a) > 10 else None
        if prompts.name != TAGS[tag]:
            print(f"refused: tag {tag} reads {TAGS[tag]}, not {prompts.name}", file=sys.stderr)
            sys.exit(2)
    else:
        out, base, until, model, build = Path(a[3]), a[4].rstrip("/"), a[5], a[6], a[7]
        parallel = int(a[8]) if len(a) > 8 else 1
        if tag == "Q" and not (out / "sample.txt").exists():
            print("refused: Claude's check sample (sample.txt) must be drawn before Qwen4's audit of Q", file=sys.stderr)
            sys.exit(2)
    out.mkdir(parents=True, exist_ok=True)
    ctx = {"tag": tag, "out": out, "base": base, "until": until, "model": model, "build": build}
    try:
        start = pin(base, model, build)
    except Stop as e:
        print(f"refused: {e}", file=sys.stderr)
        sys.exit(2)
    print(R.now(), cmd, tag, "pin", json.dumps(start), "sampling", json.dumps(SAMPLING), flush=True)
    if cmd == "write":
        done = {r["id"] for r in have(out / f"texts_{tag}.jsonl") + have(out / f"failed_{tag}.jsonl")}
        prior = {}
        for r in have(out / f"replies_{tag}.jsonl"):
            prior[r["id"]] = prior.get(r["id"], 0) + 1
        todo = S5.rows(prompts)[:limit]
        todo = [p for p in todo if p["id"] not in done]
        print(R.now(), "start", len(todo), "worlds", flush=True)
        with ThreadPoolExecutor(parallel) as ex:
            results = list(ex.map(lambda p: write_one(ctx, world[p["id"]], p, prior.get(p["id"], 0)), todo))
    else:
        done = {r["id"] for r in have(out / f"audit_{tag}.jsonl")}
        asked = {}
        for r in have(out / f"audit_replies_{tag}.jsonl"):
            asked[r["id"]] = asked.get(r["id"], 0) + 1
        todo = [t for t in S5.rows(out / f"texts_{tag}.jsonl") if t["id"] not in done]
        if any(t["id"] not in world for t in todo):
            print("refused: a text is not of these worlds", file=sys.stderr)
            sys.exit(2)
        print(R.now(), "start", len(todo), "audits", flush=True)
        with ThreadPoolExecutor(parallel) as ex:
            results = list(ex.map(lambda t: audit_one(ctx, t, asked.get(t["id"], 0)), todo))
    try:
        finish(results, ctx)
    except Stop as e:
        print(R.now(), f"VOID at the end pin: {e}", flush=True)
        sys.exit(4)


if __name__ == "__main__":
    main()
