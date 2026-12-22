"""PREREG_CT_Z12_L1_AMEND1: the wording pool with Qwen4-35B-A3B as teacher. The frozen z12_pool.py is used unchanged; this wrapper
only sets the generation sampling to the Qwen4 model card's non-thinking values and adds one filter in front of the frozen ones.

- Sampling (Qwen/Qwen4-35B-A3B model card, "API Usage" and "Best Practices", non-thinking mode): temperature 0.7, top_p 0.8,
  top_k 20, min_p 0.0, presence_penalty 1.5, repeat_penalty 1.0 (llama.cpp's name; it also takes "repetition_penalty").
  Sent explicitly, because the llama.cpp server otherwise applies its own min_p default of 0.05.
- Verification stays greedy (temperature 0) as frozen; presence and repeat penalties are at the server's disabled defaults.
- Script filter (new, before the frozen filters): the card warns that a high presence_penalty "may occasionally result in language
  mixing". A sentence with a character outside ASCII and the Unicode General Punctuation block (U+2000-U+206F: curly quotes,
  dashes) is dropped with the reason "script: non-English characters".
- A server error (HTTP error, connection error, timeout) is retried once after 30 s; a second error ends the run (logged).
usage: z12_pool_a1.py --url URL --model NAME --out pool.json [the other options of z12_pool.py]"""
import json
import sys
import time
import urllib.error
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import z12_pool as P  # noqa: E402

GEN_SAMPLING_A1 = {"temperature": 0.7, "top_p": 0.8, "top_k": 20, "min_p": 0.0, "presence_penalty": 1.5, "repeat_penalty": 1.0}
SCRIPT_REASON = "script: non-English characters"
_frozen_placeholders_ok = P.placeholders_ok
_frozen_chat = P.chat
RETRY_WAIT = 30


def chat(*a, **k):
    """the frozen call, retried once on a technical failure (amendment 2.7)"""
    try:
        return _frozen_chat(*a, **k)
    except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
        print(f"server error, one retry in {RETRY_WAIT} s: {e!r}", flush=True)
        time.sleep(RETRY_WAIT)
        return _frozen_chat(*a, **k)


def script_ok(s):
    return all(ord(ch) < 128 or 0x2000 <= ord(ch) <= 0x206F for ch in s)


def placeholders_ok(slot, s):
    return script_ok(s) and _frozen_placeholders_ok(slot, s)


def relabel(path):
    """the frozen loop records every placeholders_ok failure as "placeholders or syntax"; name the script drops apart"""
    p = Path(path)
    if not p.exists():
        return 0
    res = json.loads(p.read_text())
    n = 0
    for rec in res["slots"].values():
        for s, why in rec["dropped"].items():
            if why == "placeholders or syntax" and not script_ok(s):
                rec["dropped"][s] = SCRIPT_REASON
                n += 1
    res["amendment"] = "PREREG_CT_Z12_L1_AMEND1"
    res["gen_sampling"] = GEN_SAMPLING_A1
    p.write_text(json.dumps(res, indent=1))
    return n


def main():
    P.GEN_SAMPLING = GEN_SAMPLING_A1
    P.placeholders_ok = placeholders_ok
    P.chat = chat
    out = sys.argv[sys.argv.index("--out") + 1]
    try:
        P.main()
    finally:
        relabel(out)


if __name__ == "__main__":
    main()
