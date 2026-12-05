"""kit40 C4, post hoc (descriptive): how often the training data's judge traces show a statement WITHOUT an author atom, and
WITHOUT a closed atom, how many kit40 eval subjects lack an author, and how many kit40 H worlds outside the C4 sample could carry a drop:author / drop:closed mutation.

usage: count_absent_slots.py LOGIC_TRAIN.jsonl EVAL_KIT40.jsonl EVAL_C4.jsonl   -> JSON on stdout
A judge row is an assistant message holding both "Facts:" and "Duty check". The subjects are those of its "Statements:" line; an
atom counts when it stands in the Facts block before "Statements:". Decides nothing."""
import json
import re
import sys
from collections import Counter

SUBJ = re.compile(r"\bs\d+\b")


def absent(facts, subjects, pred):
    have = set(re.findall(pred + r"\((s\d+)", facts))
    return len(subjects - have)


def main():
    train, k40, c4 = sys.argv[1:4]
    t = Counter()
    for line in open(train, encoding="utf-8"):
        x = json.loads(line)
        a = [m for m in x.get("messages") or [] if m.get("role") == "assistant"]
        if not a or not isinstance(a[-1].get("content"), str):
            continue
        text = a[-1]["content"]
        if "Facts:" not in text or "Duty check" not in text:
            continue
        facts = text.split("Statements:")[0]
        m = re.search(r"Statements:\s*([^\n]*)", text)
        subjects = set(SUBJ.findall(m.group(1))) if m else set()
        t["judge_rows"] += 1
        t["subjects"] += len(subjects)
        na, nc = absent(facts, subjects, "author"), absent(facts, subjects, "closed")
        t["subjects_without_author"] += na
        t["subjects_without_closed"] += nc
        t["rows_with_a_subject_without_author"] += na > 0
        t["rows_with_a_subject_without_closed"] += nc > 0
    used = {json.loads(l)["meta"]["orig_id"] for l in open(c4, encoding="utf-8")}
    w = Counter()
    for line in open(k40, encoding="utf-8"):
        x = json.loads(line)
        m = x["meta"]
        facts = m["facts"] if isinstance(m["facts"], str) else " ".join(m["facts"])
        subjects = set(SUBJ.findall(facts))
        w["all_items:subjects"] += len(subjects)
        w["all_items:subjects_without_author"] += absent(facts, subjects, "author")
        if m["subset"] != "H" or x["id"] in used:
            continue
        w[f"{m['family']}:unused_H_worlds"] += 1
        w[f"{m['family']}:with_closed"] += "closed(" in facts
    print(json.dumps({"train": dict(t), "kit40_eval": dict(sorted(w.items()))}, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
