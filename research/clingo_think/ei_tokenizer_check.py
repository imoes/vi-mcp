"""PREREG_CT_EI_DRAFT P5 (read-only): compare a teacher GGUF's tokenizer with Qwen3-0.6B's tokenizer.json, by token id.
Input: the JSON that a GGUF metadata reader wrote (keys kv['tokenizer.ggml.tokens'], 'tokenizer.ggml.pre', 'general.name').
Reports the vocabulary sizes, how many of Qwen3's ids carry the same string in the teacher, and the pre-tokenizer names. This only
matters for logit-level distillation (shared ids needed); the draft's text-level teacher arm is not affected.
usage: ei_tokenizer_check.py QWEN3_TOKENIZER_JSON GGUF_META_JSON [...]"""
import hashlib
import json
import sys


def main():
    tj = json.load(open(sys.argv[1], encoding="utf-8"))
    q3 = dict(tj["model"]["vocab"])
    for t in tj.get("added_tokens", []):
        q3.setdefault(t["content"], t["id"])
    q3_by_id = {i: s for s, i in q3.items()}
    out = {"qwen3_tokenizer_json_sha256": hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest(),
           "qwen3_entries": len(q3_by_id), "teachers": []}
    for path in sys.argv[2:]:
        kv = json.load(open(path, encoding="utf-8"))["kv"]
        toks = kv["tokenizer.ggml.tokens"]
        same = sum(1 for i, s in q3_by_id.items() if i < len(toks) and toks[i] == s)
        out["teachers"].append({"meta": path.rsplit("/", 1)[-1], "general.name": kv.get("general.name"),
                                "tokenizer.ggml.model": kv.get("tokenizer.ggml.model"), "tokenizer.ggml.pre": kv.get("tokenizer.ggml.pre"),
                                "entries": len(toks), "qwen3 ids with the same string": same,
                                "identical vocabulary": same == len(q3_by_id) == len(toks)})
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
