"""kit41 C8, post hoc (descriptive, decides nothing): how polarity is trained in the kit35 reader rows the kit40 adapters saw.

usage: count_train_polarity.py TRAIN_A.jsonl TRAIN_B.jsonl   -> JSON on stdout

A reader row has a user "Situation:" with numbered sentences "[i] ..." and an assistant "Facts:" block with "[i] ..." lines. For each
sentence whose line holds exactly one line(...) or source(...) atom, the polarity and the sentence template (diag_c8_wordings.tpl)
are counted (also the stricter unit: the Facts line holds no other atom), and per polarity how many templates contain the cue word
"against" or "for" (as a whole word, case-sensitive; "for_any_case" also counts "For"; "fronted_For" = templates starting "For "), with
every template that has neither. Also counted: sentences mapped to "unknown" that contain a negation cue word (NEG_CUES), as a check of what the reader
was taught to do with a sentence it should not read as a fact. Decides nothing."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import diag_c8_wordings as D  # noqa: E402

NUM = re.compile(r"^\[(\d+)\] (.*)$", re.M)
ATOM = re.compile(r"\b(line|source)\((s\d+),\s*(pos|neg),")
ANY_ATOM = re.compile(r"\b[a-z_]+\(")
NEG_CUES = ("against", "not ", "denies", "opposing", "opposes", "contradict")


def main():
    pol, tpl, unknown_neg, rows = Counter(), {"pos": Counter(), "neg": Counter()}, Counter(), 0
    single_atom_line = Counter()
    for path in sys.argv[1:3]:
        for line in open(path, encoding="utf-8"):
            x = json.loads(line)
            msgs = x.get("messages") or []
            u = [m["content"] for m in msgs if m.get("role") == "user"]
            a = [m["content"] for m in msgs if m.get("role") == "assistant"]
            if not u or not a or "Situation:" not in u[-1] or "Facts:" not in a[-1]:
                continue
            sents = dict(NUM.findall(u[-1].split("Situation:", 1)[1]))
            facts = dict(NUM.findall(a[-1].split("Facts:", 1)[1].split("Statements:", 1)[0]))
            if not sents or not facts:
                continue
            rows += 1
            for i, f in facts.items():
                s = sents.get(i)
                if s is None:
                    continue
                atoms = ATOM.findall(f)
                if len(atoms) == 1:
                    p = atoms[0][2]
                    pol[f"{atoms[0][0]}:{p}"] += 1
                    single_atom_line[p] += len(ANY_ATOM.findall(f)) == 1
                    tpl[p][D.tpl(s)] += 1
                elif f.strip() == "unknown" and any(c in s for c in NEG_CUES):
                    unknown_neg[next(c for c in NEG_CUES if c in s)] += 1
    print(json.dumps({"reader_rows": rows, "polarity": dict(sorted(pol.items())),
                      "polarity_single_atom_line": dict(sorted(single_atom_line.items())),
                      "templates": {p: {"distinct": len(c), "sentences": sum(c.values()),
                                        "top": [[t, n] for t, n in c.most_common(40)],
                                        "cue_word": {w: {"templates": sum(1 for t in c if re.search(rf"\b{w}\b", t)),
                                                         "sentences": sum(n for t, n in c.items() if re.search(rf"\b{w}\b", t))}
                                                     for w in ("against", "for")},
                                        "for_any_case": {"templates": sum(1 for t in c if re.search(r"\bfor\b", t, re.I)),
                                                         "sentences": sum(n for t, n in c.items()
                                                                          if re.search(r"\bfor\b", t, re.I))},
                                        "fronted_For": {"templates": sum(1 for t in c if t.startswith("For ")),
                                                        "sentences": sum(n for t, n in c.items() if t.startswith("For ")),
                                                        "top": [[t, n] for t, n in Counter(
                                                            {t: n for t, n in c.items() if t.startswith("For ")}).most_common(5)]},
                                        "without_cue_word": sorted([t, n] for t, n in c.items()
                                                                   if not re.search(r"\b(?:against|for)\b", t))}
                      for p, c in tpl.items()},
                      "unknown_with_neg_cue": dict(sorted(unknown_neg.items()))}, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
