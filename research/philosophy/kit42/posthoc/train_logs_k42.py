"""kit42, post hoc, descriptive: do two training logs of the same seed show the same run until floating-point noise separates them?

usage: train_logs_k42.py A.log B.log      -> JSON on stdout
Both logs are the trainer's printed dicts (every 10 optimizer steps). Reported: the lines; whether the token counter (which rows were
trained, in which order) and the learning rate are equal on every line; the first line whose loss, grad_norm, entropy or accuracy
differs (as printed, 4 digits); and, per log, the mean loss per quarter and the largest loss in the second half."""
import json
import re
import sys

LINE = re.compile(r"\{'loss': .*?\}")


def rows(path):
    text = open(path, encoding="utf-8", errors="replace").read().replace("\r", "\n")
    out = [{k: float(v) for k, v in re.findall(r"'(\w+)': '([^']+)'", m.group(0))} for m in LINE.finditer(text)]
    return [r for r in out if "learning_rate" in r]


def shape(rs):
    q = len(rs) // 4
    return {"mean_loss_per_quarter": [round(sum(r["loss"] for r in rs[i * q:(i + 1) * q]) / q, 5) for i in range(4)],
            "max_loss_second_half": max(r["loss"] for r in rs[len(rs) // 2:])}


a, b = rows(sys.argv[1]), rows(sys.argv[2])
first = next((i for i, (x, y) in enumerate(zip(a, b)) if any(x[k] != y[k] for k in x if k in ("loss", "grad_norm", "entropy", "mean_token_accuracy"))), None)
out = {"lines": [len(a), len(b)],
       "same_token_counter_every_line": len(a) == len(b) and all(x["num_tokens"] == y["num_tokens"] for x, y in zip(a, b)),
       "same_learning_rate_every_line": len(a) == len(b) and all(x["learning_rate"] == y["learning_rate"] for x, y in zip(a, b)),
       "first_differing_line": None if first is None else {"step": 10 * (first + 1), "a": a[first], "b": b[first]},
       "a": shape(a), "b": shape(b)}
print(json.dumps(out, indent=1))
