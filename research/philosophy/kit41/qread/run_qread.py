"""kit41 qread (DRAFT_PREREG_kit41_qread): asks the running Qwen4 server the prompts, one request at a time. Changes no server setting.
NOT TO BE RUN before the user has agreed and the coordinator has given a window.

usage: run_qread.py BASE_URL PROMPTS.jsonl PROMPTS_SHA256 OUT_DIR       (BASE_URL/v1/chat/completions, BASE_URL/props, BASE_URL/v1/models)

Each request: the prompt's messages, temperature 0, seed 0, thinking off. No token cap of any kind is sent. A request that takes
longer than TIMEOUT_S is dropped by the client and stored as finish "timeout"; there is no retry, except one after a connection error.
Stored before the first and after the last request: /v1/models and /props (server_start.json, server_end.json), and the pinned part
(model id, build, slots, context). Exit 3 before any item if the model id or build is not the pinned one; exit 4 at the end if the
pinned part changed in between (the run is then void). Resumable: rows already in answers.jsonl are skipped. After the last item the
first REPEAT prompts of each arm and set are asked again into repeat.jsonl (are the answers the same?)."""
import datetime as dt
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

MODEL, BUILD, TIMEOUT_S, REPEAT = "qwen4-35b-a3b", "b12977", 300, 5


def utc():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def get(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.load(r)


def server(base):
    models, props = get(base + "/v1/models"), get(base + "/props")
    pin = {"model": [m.get("id") for m in models.get("data", [])], "build": props.get("build_info"), "slots": props.get("total_slots"),
           "n_ctx": (props.get("default_generation_settings") or {}).get("n_ctx")}
    return {"utc": utc(), "pin": pin, "models": models, "props": props}


def body(row):
    return {"model": MODEL, "messages": row["messages"], "temperature": 0, "seed": 0, "stream": False,
            "chat_template_kwargs": {"enable_thinking": False}}


def ask(base, row, retry=True):
    req = urllib.request.Request(base + "/v1/chat/completions", json.dumps(body(row)).encode(), {"Content-Type": "application/json"})
    t0, start = time.monotonic(), utc()
    out = {k: row[k] for k in ("arm", "set", "id")} | {"utc_start": start}
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
            d = json.load(r)
    except (TimeoutError, urllib.error.URLError, ConnectionError) as e:
        if isinstance(e, TimeoutError) or isinstance(getattr(e, "reason", None), TimeoutError):
            return out | {"tuned": "", "finish": "timeout", "wall_s": round(time.monotonic() - t0, 2)}
        if retry:
            time.sleep(10)
            return ask(base, row, retry=False)
        raise
    c = d["choices"][0]
    return out | {"tuned": (c["message"].get("content") or "").strip(), "finish": c.get("finish_reason"), "usage": d.get("usage"),
                  "wall_s": round(time.monotonic() - t0, 2)}


def main():
    base, prompts, sha, out = sys.argv[1].rstrip("/"), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
    data = prompts.read_bytes()
    if hashlib.sha256(data).hexdigest() != sha:
        sys.exit("refused: the prompt file is not the pinned one")
    rows = [json.loads(x) for x in data.decode().splitlines()]
    out.mkdir(parents=True, exist_ok=True)
    s0 = server(base)
    start = out / "server_start.json"
    first = json.loads(start.read_text())["pin"] if start.exists() else s0["pin"]
    if MODEL not in s0["pin"]["model"] or BUILD not in str(s0["pin"]["build"]) or s0["pin"] != first:
        print("refused: not the pinned server", s0["pin"], file=sys.stderr)
        sys.exit(3)
    if not start.exists():
        start.write_text(json.dumps(s0, indent=1, sort_keys=True))
    ans = out / "answers.jsonl"
    done = {(r["arm"], r["id"]) for r in map(json.loads, ans.read_text().splitlines())} if ans.exists() else set()
    with ans.open("a", newline="\n") as f:
        for k, row in enumerate(rows, 1):
            if (row["arm"], row["id"]) not in done:
                f.write(json.dumps(ask(base, row), ensure_ascii=False) + "\n")
                f.flush()
                print(f"{k}/{len(rows)}", flush=True)
    seen, rep = {}, []
    for row in rows:
        key = row["arm"], row["set"]
        seen[key] = seen.get(key, 0) + 1
        if seen[key] <= REPEAT:
            rep.append(row)
    (out / "repeat.jsonl").write_text("".join(json.dumps(ask(base, r), ensure_ascii=False) + "\n" for r in rep))
    s1 = server(base)
    (out / "server_end.json").write_text(json.dumps(s1, indent=1, sort_keys=True))
    if s1["pin"] != first:
        print("void: the server changed during the run", first, s1["pin"], file=sys.stderr)
        sys.exit(4)


if __name__ == "__main__":
    main()
