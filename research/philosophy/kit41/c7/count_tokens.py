"""stage-B sequence tokens (prompt + target) with the kit's own training_runtime.prepare and the cached Qwen3-0.6B tokenizer"""
import json, sys
sys.path.insert(0, sys.argv[1])
import training_runtime as R
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3-0.6B", trust_remote_code=False)
rows = [json.loads(l) for l in open(sys.argv[1] + "/split/logic.train.jsonl", encoding="utf-8")]
prepared, audit = R.prepare(rows, tok, "logic", 40960)
seq = sum(len(p["input_ids"]) for p in prepared)
print(json.dumps({"kit": sys.argv[1].rsplit("/", 1)[-1], "rows": len(rows), "examples": len(prepared), "sequence_tokens": seq,
                  "target_tokens": audit["target_tokens"], "prompt_tokens": seq - audit["target_tokens"]}))
