"""kit41 C11, for the prereg draft only (post hoc, descriptive, decides nothing): the negative wordings of V and T one by one.
V and T only; N is never read here.

usage: verbs_c11.py TRAIN_A.jsonl TRAIN_B.jsonl EVAL_V.jsonl EVAL_T.jsonl NAME=READER_V.jsonl,READER_T.jsonl [...]   -> JSON, no timings

wordings   per negative line/source template of V and T (diag_c8_wordings.tpl): its sentences, its verb, and per adapter what stands
           on the sentence's line: right (copies included), pos (the gold fact with only the polarity exchanged), unknown (the line
           says "unknown"), no_line (no line with that number, or an empty one), other.
training   per verb, whole words of its word family (STEMS) in all training text, by role and stage: system, user, assistant. Plus
           "negative_fact": how many numbered sentences of the training rows that are read as a negative line/source fact hold a
           word of the family, and "positive_fact", "unknown" likewise.
nine       the templates that each adapter given misreads in at least half of their sentences, and the same split summed over them;
           positive: the same split for the positive templates, summed."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "kit41" / "c8" / "posthoc"), str(ROOT / "kit41" / "qread")]
import score_qread as Q  # noqa: E402

W, P, S = Q.W, Q.P, Q.S
STEMS = {"disputes": "disput", "contradicts": "contradict", "gainsays": "gainsa", "rebuts": "rebut", "undercuts": "undercut",
         "denies": "den(?:y|ie|ial)", "impugned": "impugn", "repudiated": "repudiat", "belies": "bel(?:ie[sd]\\b|ying)", "refutes": "refut",
         "against": "against\\b"}
NUM = re.compile(r"^\[(\d+)\] (.*)$", re.M)


def verb(t):
    return next((v for v, s in STEMS.items() if re.search(rf"\b{s}", t, re.I)), "?")


def line_class(gold, text):
    c, got = Q.classify(gold, text)
    if c in Q.FINE:
        return "right"
    if c == "polarity":
        return "pos" if gold.split(",")[1] == "neg" else "neg"
    if c == "missing":
        return "no_line" if not (text or "").strip() else "unknown"
    return "other"


def main():
    items = S.load(sys.argv[3]) + S.load(sys.argv[4])
    train = {}
    for stage, path in zip("AB", sys.argv[1:3]):
        for line in open(path, encoding="utf-8"):
            x = json.loads(line)
            for m in x["messages"]:
                for v, s in STEMS.items():
                    n = len(re.findall(rf"\b{s}", m["content"], re.I))
                    if n:
                        train.setdefault(v, Counter())[f"{stage}:{m['role']}"] += n
            u, a = ([m["content"] for m in x["messages"] if m["role"] == r] for r in ("user", "assistant"))
            if u and a and "Situation:" in u[-1] and "Facts:" in a[-1]:
                sents = dict(NUM.findall(u[-1].split("Situation:", 1)[1]))
                for i, f in NUM.findall(a[-1].split("Facts:", 1)[1].split("Statements:", 1)[0]):
                    pol = re.findall(r"\b(?:line|source)\([^,()]+,\s*(pos|neg)", f)
                    k = {"pos": "positive_fact", "neg": "negative_fact"}[pol[0]] if pol else "unknown" if f.strip() == "unknown" else "other_fact"
                    for v, s in STEMS.items():
                        if i in sents and re.search(rf"\b{s}", sents[i], re.I):
                            train.setdefault(v, Counter())[k] += 1
    total, split = Counter(), {}
    pos_split = {}
    for arg in sys.argv[5:]:
        name, paths = arg.split("=", 1)
        ans = {r["id"]: r for p in paths.split(",") for r in S.load(p)}
        split[name], pos_split[name] = {}, Counter()
        for x in items:
            lines = {}
            for raw in (ans.get(x["id"]) or {}).get("tuned", "").split("Statements:")[0].splitlines():
                m = P.LINE.match(raw)
                if m:
                    i = int(m.group(1))
                    lines[i] = (lines[i] + "; " if i in lines else "") + m.group(2)
            for i, z in enumerate(x["meta"]["sentences"], 1):
                g = re.sub(r"\s", "", z["facts"][0])
                k = W.pred_pol(g)
                if k.endswith(":neg"):
                    split[name].setdefault(W.tpl(z["text"]), Counter())[line_class(g, lines.get(i))] += 1
                elif k.endswith(":pos"):
                    pos_split[name][line_class(g, lines.get(i))] += 1
    for t, c in next(iter(split.values())).items():
        total[t] = sum(c.values())
    nine = sorted(t for t in total if all(2 * (total[t] - s[t]["right"]) >= total[t] for s in split.values()))
    out = {"wordings": {t: {"sentences": total[t], "verb": verb(t), "readers": {n: dict(sorted(s[t].items())) for n, s in split.items()}}
                        for t in sorted(total)},
           "training": {v: dict(sorted(train.get(v, {}).items())) for v in STEMS},
           "misread_by_all": {"templates": len(nine), "verbs": sorted(verb(t) for t in nine), "sentences": sum(total[t] for t in nine),
                              "readers": {n: dict(sorted(sum((s[t] for t in nine), Counter()).items())) for n, s in split.items()}},
           "positive": {n: dict(sorted(c.items())) for n, c in pos_split.items()}}
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
