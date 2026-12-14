"""kit42 build check B3 (PREREG_kit42_reader): the token audit of both stages with the kit's own training_runtime.prepare and the
cached Qwen/Qwen3-0.6B tokenizer (the method of kit41/c7/count_tokens.py, extended to stage A and to the audit fields).

usage: HF_HUB_OFFLINE=1 python -B -I b3_tokens.py KIT_DIR [...]   -> JSON on stdout, one object per kit (no timings)
Per stage (A = split/train.jsonl as "sft", B = split/logic.train.jsonl as "logic"): rows, examples, rejected, target tokens,
sequence tokens, prompt tokens, the longest sequence. Each kit's training_runtime.py is loaded from that kit, in a fresh module."""
import importlib.util
import json
import sys

from transformers import AutoTokenizer

tok = AutoTokenizer.from_pretrained("Qwen/Qwen3-0.6B", trust_remote_code=False)
STAGES = (("A", "sft", "split/train.jsonl"), ("B", "logic", "split/logic.train.jsonl"))


def runtime(kit):
    spec = importlib.util.spec_from_file_location(f"training_runtime_{abs(hash(kit))}", f"{kit}/training_runtime.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


out = {}
for kit in sys.argv[1:]:
    R = runtime(kit)
    res = {}
    for name, stage, path in STAGES:
        rows = [json.loads(l) for l in open(f"{kit}/{path}", encoding="utf-8")]
        prepared, audit = R.prepare(rows, tok, stage, 40960)
        seq = [len(p["input_ids"]) for p in prepared]
        res[name] = {"rows": len(rows), "examples": len(prepared), "rejected": audit.get("rejected", {}),
                     "target_tokens": audit["target_tokens"], "sequence_tokens": sum(seq),
                     "prompt_tokens": sum(seq) - audit["target_tokens"], "longest_sequence": max(seq) if seq else 0}
    out[kit.rstrip("/").rsplit("/", 1)[-1]] = res
print(json.dumps(out, indent=1, sort_keys=True))
