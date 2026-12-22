"""PREREG_CT_Z12_L1_AMEND2B: one call of the frozen author prompt (z12_l1_a2.AUTHOR_PROMPT, unchanged) to a GPT model through the
ChatGPT Codex endpoint, with the OAuth token of the local chatgpt-codex-api skill (its _get_token: refresh when expired).
- Request: model "gpt-5.5" (the skill's default), instructions INSTRUCTIONS, one user message = the author prompt, store false,
  stream true. No output-token cap and no sampling parameter is sent (the endpoint's defaults apply and are recorded as such).
- Saved unchanged in W: gpt_stream.txt (every SSE line as received), author_raw.json (the parsed JSON reply), gpt_call.json
  (request without the token, the model name/version and response id the stream reports, date -u at start and end, sha256s).
- One call. A technical failure (HTTP or connection error, no parsable JSON) is recorded and not retried without the coordinator.
usage: z12_l1_a2b_gpt.py W"""
import hashlib
import importlib.util
import json
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import z12_l1_a2 as A  # noqa: E402

MODEL = "gpt-5.5"
INSTRUCTIONS = "You are a helpful assistant."
SKILL = Path.home() / "skills/chatgpt-codex-api/skill.py"


def utc():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def payload():
    return {"model": MODEL, "instructions": INSTRUCTIONS,
            "input": [{"type": "message", "role": "user", "content": [{"type": "input_text", "text": A.AUTHOR_PROMPT}]}],
            "store": False, "stream": True}


def parse_stream(lines):
    """text deltas joined; model and id from the response.created / response.completed events"""
    text, meta = "", {}
    for line in lines:
        if not line.startswith("data: ") or line[6:] == "[DONE]":
            continue
        try:
            ev = json.loads(line[6:])
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "response.output_text.delta":
            text += ev.get("delta", "")
        if ev.get("type") in ("response.created", "response.completed") and isinstance(ev.get("response"), dict):
            r = ev["response"]
            for k in ("id", "model", "created_at", "status", "reasoning", "usage", "temperature", "top_p", "max_output_tokens"):
                if k in r:
                    meta[f"{ev['type'].split('.')[1]}.{k}"] = r[k]
    return text, meta


def main():
    w = Path(sys.argv[1]); w.mkdir(parents=True, exist_ok=True)
    assert not (w / "author_raw.json").exists(), "one call only: author_raw.json exists"
    spec = importlib.util.spec_from_file_location("codex_skill", SKILL); sk = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sk)
    body = json.dumps(payload()).encode()
    rec = {"amendment": "PREREG_CT_Z12_L1_AMEND2B", "request": payload(), "endpoint": "chatgpt.com/backend-api/codex/responses",
           "author_prompt_sha256": hashlib.sha256(A.AUTHOR_PROMPT.encode()).hexdigest(), "start_utc": utc()}
    req = urllib.request.Request(f"{sk.API_BASE}/responses", data=body, method="POST")
    req.add_header("Authorization", f"Bearer {sk._get_token()}")
    req.add_header("Content-Type", "application/json")
    lines = []
    try:
        with urllib.request.urlopen(req, timeout=900) as resp:
            for raw in resp:
                lines.append(raw.decode("utf-8").rstrip("\r\n"))
    except Exception as e:  # recorded, not retried (amendment 2b)
        rec["error"] = repr(e)[:500]
    rec["end_utc"] = utc()
    (w / "gpt_stream.txt").write_text("\n".join(lines) + "\n")
    text, meta = parse_stream(lines)
    rec["response"] = meta
    rec["stream_sha256"] = hashlib.sha256((w / "gpt_stream.txt").read_bytes()).hexdigest()
    try:
        obj = json.loads(text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip())
        assert set(obj) == set(A.SLOT_RULES), sorted(obj)
        (w / "author_raw.json").write_text(json.dumps(obj, indent=1))
        rec["author_raw_sha256"] = hashlib.sha256((w / "author_raw.json").read_bytes()).hexdigest()
        rec["counts"] = {k: len(v) for k, v in obj.items()}
    except Exception as e:  # noqa: BLE001
        rec["parse_error"] = repr(e)[:500]
        (w / "gpt_text.txt").write_text(text)
    (w / "gpt_call.json").write_text(json.dumps(rec, indent=1))
    print(json.dumps({k: rec.get(k) for k in ("start_utc", "end_utc", "response", "counts", "error", "parse_error")}, indent=1))


if __name__ == "__main__":
    main()
