"""qread3 stage 2 (PREREG_qread3_stage2): writer W, an OpenAI model through the Codex CLI, isolated by its own switches.
NOT TO BE RUN before the prereg is frozen and the coordinator has checked the frozen version.

usage: write_w_s2.py WORLDS.jsonl PROMPTS.jsonl OUT_DIR WORK_DIR [PARALLEL]     (resumable: worlds already decided in OUT_DIR are skipped)

Every call is exactly CMD (below) with the world's prompt on stdin, run in its own new empty directory under WORK_DIR (not under a
repository, no AGENTS.md above it). The CLI version must be CLI_VERSION. The writer prompt passes name_scan as a logged check only (the user
allowed names to leave, 10.12.2026); a hit is counted in the log, it does not stop the call.
A reply (the CLI's last message, -o) that fails the parse or the code check is an attempt; at most ATTEMPTS per world, then the world is
excluded. A failed call (non-zero exit, no last message, a "turn.failed" event, a timeout) is not an attempt: it is retried after PAUSE_S,
at most FAILS times per world; then the run stops (exit 4) without deciding that world, and a new run resumes it.
The --json events of every call are kept (they show tool calls, if any; the stream does not name the model).
OUT_DIR/replies_W.jsonl  {id, attempt, utc, reply, usage, tool_items, name_scan_hits}
OUT_DIR/texts_W.jsonl    {id, rung, writer: "W", sentences, attempts}
OUT_DIR/failed_W.jsonl   {id, rung, writer: "W", why, attempts}
Exit: 0 every world decided; 2 refused (CLI version); 4 stopped by failed calls."""
import json
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s2_common as C  # noqa: E402

CLI_VERSION = "codex-cli 0.169.0"
MODEL = "gpt-6.1-sol"
CMD = ["codex", "exec", "--ignore-user-config", "--ignore-rules", "--ephemeral", "--skip-git-repo-check", "-s", "read-only", "-m", MODEL, "--json"]
ATTEMPTS, FAILS, PAUSE_S, TIMEOUT_S = 3, 5, 30, 900
LOCK = threading.Lock()


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def put(path, row):
    with LOCK, path.open("a", newline="\n") as f:
        f.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def rows(path):
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()] if path.exists() else []


def call(prompt, work):
    """(reply, usage, tool_items) or raises RuntimeError with a class name"""
    d = Path(tempfile.mkdtemp(dir=work))
    last = d.parent / (d.name + ".last.txt")
    try:
        p = subprocess.run(CMD + ["-C", str(d), "-o", str(last), "-"], input=prompt, capture_output=True, text=True, timeout=TIMEOUT_S, cwd=d)
    except subprocess.TimeoutExpired as e:
        raise RuntimeError("timeout") from e
    events = []
    for line in p.stdout.splitlines():
        try:
            events.append(json.loads(line))
        except ValueError:
            pass
    (d.parent / (d.name + ".events.jsonl")).write_text(p.stdout)
    if p.returncode or any(e.get("type") == "turn.failed" for e in events) or not last.exists() or not last.read_text().strip():
        raise RuntimeError(f"call failed (exit {p.returncode})")
    usage = next((e.get("usage") for e in events if e.get("type") == "turn.completed"), None)
    tools = sum(1 for e in events if e.get("type") == "item.completed" and e.get("item", {}).get("type") not in ("agent_message", "reasoning"))
    return last.read_text(), usage, tools


def one(w, p, out, work, prior):
    attempt, fails, why = prior, 0, None
    if attempt >= ATTEMPTS:
        return "attempts used up before a resume"
    while attempt < ATTEMPTS:
        try:
            reply, usage, tools = call(p["prompt"], work)
        except RuntimeError as e:
            fails += 1
            print(now(), p["id"], str(e), flush=True)
            if fails >= FAILS:
                return "endpoint"
            time.sleep(PAUSE_S)
            continue
        attempt += 1
        put(out / "replies_W.jsonl", {"id": p["id"], "attempt": attempt, "utc": now(), "reply": reply, "usage": usage, "tool_items": tools,
                                      "name_scan_hits": len(C.name_scan(p["prompt"]))})
        sentences, why = C.parse_writer(reply)
        if sentences is not None:
            why = C.check_text(w, sentences)
        if why is None:
            put(out / "texts_W.jsonl", {"id": p["id"], "rung": p["rung"], "writer": "W", "sentences": sentences, "attempts": attempt})
            return None
        print(now(), p["id"], "attempt", attempt, "fails the check:", why, flush=True)
    put(out / "failed_W.jsonl", {"id": p["id"], "rung": p["rung"], "writer": "W", "why": why, "attempts": attempt})
    return why


def main():
    worlds, prompts, out, work = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
    parallel = int(sys.argv[5]) if len(sys.argv) > 5 else 1
    v = subprocess.run(["codex", "--version"], capture_output=True, text=True).stdout.strip()
    if v != CLI_VERSION:
        print(f"refused: the CLI is {v!r}, not {CLI_VERSION!r}", file=sys.stderr)
        sys.exit(2)
    out.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    world = {w["id"]: w for w in rows(worlds)}
    done = {r["id"] for r in rows(out / "texts_W.jsonl") + rows(out / "failed_W.jsonl")}
    prior = {}
    for r in rows(out / "replies_W.jsonl"):
        prior[r["id"]] = prior.get(r["id"], 0) + 1
    todo = [p for p in rows(prompts) if p["id"] not in done]
    print(now(), "start", len(todo), "worlds, version", v, "model", MODEL, flush=True)
    with ThreadPoolExecutor(parallel) as ex:
        results = list(ex.map(lambda p: one(world[p["id"]], p, out, work, prior.get(p["id"], 0)), todo))
    if "endpoint" in results:
        print(now(), "stopped: failed calls; run again to resume", flush=True)
        sys.exit(4)
    print(now(), "done", flush=True)


if __name__ == "__main__":
    main()
