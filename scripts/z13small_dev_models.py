#!/usr/bin/env python3
"""Z13 small dev run: the model scorers of PREREG §4 (R0, E; X after its training) for z13small_dev.score_questions.

Each model is loaded from its pinned revision under MODELS (MANIFEST.json: id, revision, file sha256) only when every listed file's
sha256 matches; otherwise the scorer refuses to start (concept §3 health: sha_mismatch). CPU, fp32, eval mode, no gradient.
Lengths are checked without truncation (D6 H7): a pair or text longer than the arm's limit is scorer_error for that question.
Scores (D6 H6): R0 and X the sigmoid of the logit; E the sigmoid of the cosine of "query: " question and "passage: " sentence.
Needs torch and transformers (D6 H11: a scratch venv, installed only in the coordinator's slot).
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path

MODELS = Path(os.environ.get("Z13SMALL_MODELS", "<data root>/data/z13small"))   # the model root; another host sets it
R0_ID, E_ID = "BAAI/bge-reranker-v2-m3", "intfloat/multilingual-e5-small"
X_IDS = {"X1": "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1", "X2": "microsoft/mdeberta-v3-base"}
LIMIT = {"R0": 512, "E": 512, "X1": 128, "X2": 128}   # D6 H7, the limits actually used
BATCH = 32


def sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x)) if x >= 0 else math.exp(x) / (1.0 + math.exp(x))


def manifest(root: Path = MODELS) -> dict:
    return {m["id"]: m for m in json.loads((root / "MANIFEST.json").read_text())}


def verified_dir(model_id: str, root: Path = MODELS) -> Path:
    """The model's revision directory, after every MANIFEST file sha256 matched; SystemExit naming the class otherwise."""
    m = manifest(root)[model_id]
    d = root / model_id.replace("/", "__") / m["revision"]
    bad = []
    for f in m["files"]:
        p = d / f["name"]
        if not p.exists():
            bad.append({"file": f["name"], "class": "missing"})
            continue
        h = hashlib.sha256()
        with open(p, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        if h.hexdigest() != f["sha256"]:
            bad.append({"file": f["name"], "class": "sha_mismatch"})
    if bad:
        raise SystemExit(json.dumps({"stop": "model files do not match MANIFEST", "model": model_id, "files": bad}))
    return d


class CrossEncoder:
    """R0 and X: one logit per (question, sentence) pair, sigmoid."""

    def __init__(self, name: str, path: Path, limit: int):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        torch.manual_seed(0)
        self.name, self.limit, self.torch = name, limit, torch
        self.tok = AutoTokenizer.from_pretrained(path, local_files_only=True)
        self.model = AutoModelForSequenceClassification.from_pretrained(path, local_files_only=True, torch_dtype=torch.float32).eval()

    def too_long(self, question: str, sentence: str) -> bool:
        return len(self.tok(question, sentence, truncation=False)["input_ids"]) > self.limit

    def score(self, question: str, sentences: list[str]) -> list[float]:
        out = []
        with self.torch.no_grad():
            for i in range(0, len(sentences), BATCH):
                part = sentences[i:i + BATCH]
                enc = self.tok([question] * len(part), part, padding=True, truncation=False, return_tensors="pt")
                logits = self.model(**enc).logits
                col = logits[:, 0] if logits.shape[-1] == 1 else logits[:, -1]
                out += [sigmoid(float(x)) for x in col]
        return out


class Embedder:
    """E: mean-pooled, L2-normalised e5 embeddings; sigmoid of the cosine (D6 H6)."""

    def __init__(self, path: Path, limit: int = LIMIT["E"]):
        import torch
        from transformers import AutoModel, AutoTokenizer
        self.name, self.limit, self.torch = "E", limit, torch
        self.tok = AutoTokenizer.from_pretrained(path, local_files_only=True)
        self.model = AutoModel.from_pretrained(path, local_files_only=True, torch_dtype=torch.float32).eval()
        self.cache: dict = {}

    def too_long(self, question: str, sentence: str) -> bool:
        return any(len(self.tok(t, truncation=False)["input_ids"]) > self.limit
                   for t in ("query: " + question, "passage: " + sentence))

    def _embed(self, texts: list[str]):
        torch = self.torch
        with torch.no_grad():
            enc = self.tok(texts, padding=True, truncation=False, return_tensors="pt")
            h = self.model(**enc).last_hidden_state
            m = enc["attention_mask"].unsqueeze(-1).float()
            v = (h * m).sum(1) / m.sum(1)
            return torch.nn.functional.normalize(v, dim=-1)

    def score(self, question: str, sentences: list[str]) -> list[float]:
        q = self._embed(["query: " + question])[0]
        todo = [s for s in dict.fromkeys(sentences) if s not in self.cache]
        for i in range(0, len(todo), BATCH):
            part = todo[i:i + BATCH]
            for s, v in zip(part, self._embed(["passage: " + s for s in part])):
                self.cache[s] = v
        return [sigmoid(float(q @ self.cache[s])) for s in sentences]


def threads() -> int:
    """The coordinator's slot: OMP_NUM_THREADS ≤ 4, and torch.set_num_threads to the same."""
    import os
    import torch
    n = min(4, int(os.environ.get("OMP_NUM_THREADS", "4")))
    torch.set_num_threads(n)
    return n


def verified_x_dir(d: Path) -> Path:
    """A trained X directory, after every file its train_meta.json lists (model and the SAVED tokenizer, D6 H11) matched by sha256;
    the scorer loads that saved tokenizer, never a fresh conversion."""
    meta = json.loads((d / "train_meta.json").read_text())
    want = meta.get("files_sha256") or {}
    if "tokenizer.json" not in want or not any(k.endswith(".safetensors") for k in want):
        raise SystemExit(json.dumps({"stop": "train_meta lists no tokenizer.json or no weights", "dir": str(d)}))
    bad = [n for n, h in want.items() if not (d / n).exists() or hashlib.sha256((d / n).read_bytes()).hexdigest() != h]
    if bad:
        raise SystemExit(json.dumps({"stop": "X directory does not match its train_meta", "files": bad}))
    return d


def make(arm: str, x_dir: str | None = None):
    threads()
    if arm == "R0":
        return CrossEncoder("R0", verified_dir(R0_ID), LIMIT["R0"])
    if arm == "E":
        return Embedder(verified_dir(E_ID))
    if arm in X_IDS:
        if not x_dir:
            raise SystemExit(json.dumps({"stop": "an X arm needs its fine-tuned directory", "arm": arm}))
        return CrossEncoder(arm, verified_x_dir(Path(x_dir)), LIMIT[arm])
    raise SystemExit(json.dumps({"stop": "unknown arm", "arm": arm}))
