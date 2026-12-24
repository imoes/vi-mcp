"""Metadata census of benchmark files: record count, field names, label counts, sha256. Prints no question text."""
import hashlib
import json
import sys
from collections import Counter

LABEL_KEYS = ("answer", "label", "Answer", "Label")


def load(p):
    raw = open(p, "rb").read()
    txt = raw.decode("utf-8")
    try:
        d = json.loads(txt)
        recs = d if isinstance(d, list) else list(d.values()) if isinstance(d, dict) else []
    except json.JSONDecodeError:
        recs = [json.loads(l) for l in txt.splitlines() if l.strip()]
    return hashlib.sha256(raw).hexdigest(), recs


for p in sys.argv[1:]:
    sha, recs = load(p)
    keys = Counter(k for r in recs if isinstance(r, dict) for k in r)
    lab = Counter()
    for r in recs:
        if isinstance(r, dict):
            for k in LABEL_KEYS:
                if k in r and isinstance(r[k], (str, int, bool)):
                    lab[f"{k}={r[k]}"] += 1
    print(json.dumps({"file": p, "sha256": sha, "n": len(recs), "keys": dict(keys), "labels": dict(lab)}))
