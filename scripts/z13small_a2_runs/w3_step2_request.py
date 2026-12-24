"""One chat request to the local llama-server (Z13 small attempt 2, step 2, W3′). No max_tokens / n_predict by rule."""
import json, sys, time, urllib.request
SLOT_END = 1798120200          # 13:50:00Z (date -u), the coordinator's slot end
url = "http://127.0.0.1:8099"
brief = open("brief.txt", encoding="utf-8").read()
body = {"messages": [{"role": "user", "content": brief}], "temperature": 0.8, "seed": 20261224,
        "chat_template_kwargs": {"enable_thinking": False}, "stream": False}
open("request.json", "w", encoding="utf-8").write(json.dumps(body, ensure_ascii=False, indent=1))
timeout = SLOT_END - time.time() - 90
if timeout < 600:
    print(json.dumps({"stop": "too little slot time left", "seconds": timeout})); sys.exit(3)
req = urllib.request.Request(url + "/v1/chat/completions", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
t0 = time.time()
try:
    raw = urllib.request.urlopen(req, timeout=timeout).read()
except Exception as e:  # noqa: BLE001 — a timeout at the slot end or any error is reported, never retried
    print(json.dumps({"stop": "request failed", "class": type(e).__name__, "after_s": round(time.time() - t0, 1)})); sys.exit(4)
open("resp.json", "wb").write(raw)
d = json.loads(raw)
open("out.txt", "w", encoding="utf-8").write(d["choices"][0]["message"].get("content") or "")
print(json.dumps({"finish_reason": d["choices"][0].get("finish_reason"), "usage": d.get("usage"), "timings": d.get("timings"),
                  "wall_s": round(time.time() - t0, 1)}))
