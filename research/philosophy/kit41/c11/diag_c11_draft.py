"""kit41 C11, for the prereg draft only (descriptive, decides nothing). No C11 wording, row or answer exists; nothing is built.

usage: diag_c11_draft.py coverage TRAIN_A.jsonl TRAIN_B.jsonl
       diag_c11_draft.py ceiling EVAL_V.jsonl EVAL_T.jsonl NAME=READER_V.jsonl,READER_T.jsonl [...]
       diag_c11_draft.py wordings TRAIN_A.jsonl TRAIN_B.jsonl
       diag_c11_draft.py rate EVAL.jsonl [...]
       diag_c11_draft.py cells EVAL.jsonl [...]                                   -> JSON on stdout, no timings

coverage: where the training rows state a line/source fact. Per stage and meta.task: the rows; the strict-unit sentences by
polarity and cue cell (numbered "Situation:" and "Facts:" lines, one atom on the line, a line or source atom; cells by whole word,
any case: A "against" only, F "for" only, none, AF both); and the rows OUTSIDE that unit whose assistant text holds a line/source
atom with a constant polarity, by the cue cell of the last user message and the polarities in the answer. Also, of the rows with
strict-unit sentences, how many quote one of these sentences in an assistant message.

ceiling: per adapter and set, facts_exact as scored, and facts_exact if every gold negative line/source sentence had been read
right and nothing else changed (the sentence's line replaced by its gold; posthoc_k40.sentence_rows). This is what C11 could reach
on these answers by repairing the negative sentences alone.

wordings: how many different wordings (masked templates, diag_c8_wordings.tpl) and sentences the numbered one-atom lines of the
training rows hold, per fact (line and source by polarity).

rate: per item file, the expected right items if each line/source sentence were read right with probability q, independently, and
everything else were right; and the smallest q (in steps of 0.001) that gives an expected 136. Counts from the gold only.

cells: per item file, its one-atom line/source sentences by polarity and cue cell, and how many prompts contain the instruction
"for (pos) or against (neg)". Counts only: no sentence is printed, so a set the author has not read stays unread."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "kit40"))
import posthoc_k40 as P  # noqa: E402

S = P.S
NUM = re.compile(r"^\[(\d+)\] (.*)$", re.M)
ANY_ATOM = re.compile(r"\b[a-z_]+\(")
POL = re.compile(r"\b(line|source)\(\s*[^,()]+,\s*(pos|neg)\s*,")


def cell(text):
    a, f = (re.search(rf"\b{w}\b", text, re.I) is not None for w in ("against", "for"))
    return "AF" if a and f else "A" if a else "F" if f else "none"


def coverage(paths):
    out = {}
    for stage, path in zip(("A", "B"), paths):
        rows, unit, outside, has_unit, quoted = Counter(), Counter(), Counter(), 0, 0
        for line in open(path, encoding="utf-8"):
            x = json.loads(line)
            meta = x.get("meta") or {}
            task = str(meta.get("task") or meta.get("kind") or "?")
            u = [m["content"] for m in x["messages"] if m["role"] == "user"]
            a = [m["content"] for m in x["messages"] if m["role"] == "assistant"]
            rows[task] += 1
            sents, facts = {}, {}
            if u and a and "Situation:" in u[-1] and "Facts:" in a[-1]:
                sents = dict(NUM.findall(u[-1].split("Situation:", 1)[1]))
                facts = dict(NUM.findall(a[-1].split("Facts:", 1)[1].split("Statements:", 1)[0]))
            if sents and facts:
                mine = []
                for i, f in facts.items():
                    m = POL.findall(f)
                    if i in sents and len(m) == 1 and len(ANY_ATOM.findall(f)) == 1:
                        unit[f"{task}|{m[0][0]}:{m[0][1]}|{cell(sents[i])}"] += 1
                        mine.append(sents[i])
                if mine:
                    has_unit += 1
                    quoted += any(s in t for s in mine for t in a)
                continue
            pols = sorted({p for t in a for _, p in POL.findall(t)})
            if pols:
                outside[f"{task}|{'+'.join(pols)}|user:{cell(u[-1] if u else '')}"] += 1
        out[stage] = {"rows": dict(sorted(rows.items())), "unit_sentences": dict(sorted(unit.items())),
                      "unit_total": sum(unit.values()), "rows_with_unit": has_unit, "rows_quoting_a_unit_sentence": quoted,
                      "rows_outside_unit_with_polar_atom": dict(sorted(outside.items())), "outside_total": sum(outside.values())}
    return out


def is_neg(atom):
    return atom.startswith(("line(", "source(")) and atom.split("(", 1)[1].split(",")[1] == "neg"


def ceiling(argv):
    sets = [S.load(argv[0]), S.load(argv[1])]
    out = {}
    for arg in argv[2:]:
        name, paths = arg.split("=", 1)
        out[name] = {}
        for tag, items, path in zip("VT", sets, paths.split(",")):
            ans = {r["id"]: r for r in S.load(path)}
            exact = fixed = 0
            for x in items:
                text = (ans.get(x["id"]) or {}).get("tuned", "")
                exact += S.atoms_of(text) == S.gold_atoms(x["meta"]["facts"])
                rows, stray = P.sentence_rows(x, text)
                fixed += not stray and all(r["pred"] == r["gold"] or (len(r["gold"]) == 1 and is_neg(next(iter(r["gold"]))))
                                           for r in rows)
            out[name][tag] = {"n": len(items), "facts_exact": exact, "if_negatives_right": fixed}
    return out


def wordings(paths):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "c8" / "posthoc"))
    import diag_c8_wordings as W
    c = {}
    for path in paths:
        for line in open(path, encoding="utf-8"):
            x = json.loads(line)
            u = [m["content"] for m in x["messages"] if m["role"] == "user"]
            a = [m["content"] for m in x["messages"] if m["role"] == "assistant"]
            if not u or not a or "Situation:" not in u[-1] or "Facts:" not in a[-1]:
                continue
            sents = dict(NUM.findall(u[-1].split("Situation:", 1)[1]))
            for i, f in NUM.findall(a[-1].split("Facts:", 1)[1].split("Statements:", 1)[0]):
                if i in sents and f.strip() != "unknown" and len(ANY_ATOM.findall(f)) == 1:
                    c.setdefault(W.pred_pol(f.strip().replace(" ", "")), Counter())[W.tpl(sents[i])] += 1
    return {k: {"wordings": len(v), "sentences": sum(v.values())} for k, v in sorted(c.items())}


def rate(paths):
    out = {}
    for path in paths:
        n = [sum(POL.match(f) is not None for z in x["meta"]["sentences"] for f in z["facts"]) for x in S.load(path)]
        need = next(k / 1000 for k in range(1001) if sum((k / 1000) ** i for i in n) >= 136)
        out[Path(path).name] = {"items": len(n), "line_source_sentences": sum(n), "q_for_136": need,
                                "expected": {str(q): round(sum(q ** i for i in n), 1) for q in (0.9, 0.92, 0.94, 0.96, 0.97, 0.98, 0.99)}}
    return out


def cells(paths):
    out = {}
    for path in paths:
        items, c, told = S.load(path), Counter(), 0
        for x in items:
            told += any("for (pos) or against (neg)" in m["content"] for m in x["messages"] if m["role"] != "assistant")
            for z in x["meta"]["sentences"]:
                m = POL.match(z["facts"][0]) if len(z["facts"]) == 1 else None
                if m:
                    c[f"{m[1]}:{m[2]}|{cell(z['text'])}"] += 1
        out[Path(path).name] = {"items": len(items), "cells": dict(sorted(c.items())), "prompt_names_the_cues": told}
    return out


if __name__ == "__main__":
    print(json.dumps({"coverage": coverage, "ceiling": ceiling, "wordings": wordings, "rate": rate, "cells": cells}[sys.argv[1]](sys.argv[2:]), indent=1, sort_keys=True))
