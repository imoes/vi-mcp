"""Z1 question-aware reader, the comparison arm: the span model reads the same items. CPU or GPU; reading as ask_pipeline.Reader.ask (384-token windows, stride 128, spans of at most 30 tokens, its own no-answer threshold).
usage: qread_span.py ITEMS.json OUT.jsonl MODEL_DIR"""
import json
import sys

import torch
from transformers import AutoModelForQuestionAnswering, AutoTokenizer

ITEMS, OUT, MODEL = sys.argv[1:4]
DEV = "cuda" if torch.cuda.is_available() else "cpu"
tok, model = AutoTokenizer.from_pretrained(MODEL), AutoModelForQuestionAnswering.from_pretrained(MODEL).float().to(DEV).eval()
done = set()
try:
    done = {json.loads(x)["id"] for x in open(OUT)}
except FileNotFoundError:
    pass
with open(OUT, "a") as f:
    for it in json.load(open(ITEMS)):
        if it["id"] in done:
            continue
        ctx = "\n\n".join(f"{t}: {x}" for t, x in it["paras"]).strip() or "."
        enc, best, null = tok(it["question"], ctx, truncation="only_second", max_length=384, stride=128, return_overflowing_tokens=True, return_offsets_mapping=True), (-1e9, ""), 1e9
        for w in range(len(enc["input_ids"])):
            with torch.no_grad():
                o = model(input_ids=torch.tensor([enc["input_ids"][w]], device=DEV), attention_mask=torch.tensor([enc["attention_mask"][w]], device=DEV))
            s, e = o.start_logits[0].tolist(), o.end_logits[0].tolist()
            null = min(null, s[0] + e[0])
            off, ok = enc["offset_mapping"][w], [k for k, v in enumerate(enc.sequence_ids(w)) if v == 1]
            for i in ok:
                for j in range(i, min(i + 30, ok[-1] + 1)):
                    if s[i] + e[j] > best[0]:
                        best = (s[i] + e[j], ctx[off[i][0]:off[j][1]].strip())
        f.write(json.dumps({"id": it["id"], "span": best[1] if best[0] > null else "", "margin": best[0] - null}, ensure_ascii=False) + "\n")
        f.flush()
