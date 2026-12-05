"""Re-implementation (29.11.2026) of inline counts that FINETUNING_PAPER §5.35/§5.36 cite and that were never committed as scripts
(DIARY_Z4 (b), (c); §5.35). Each count prints next to the value the paper cites; a mismatch is reported, not hidden.
Statements: the statement argument of each kollektiv fact per row -- the second argument of verified(R, S), the first of every
other fact. CORRECTION (29.11.2026, examiner round 3, §4): the first version took the first argument of every fact, so the
resource R of verified(R, S) was counted as a statement (2,524 / 19,818 statements, 711 / 4,686 "without author"). With the
statement argument the cited denominators 1,813 / 15,171 and "no author at all" 0 / 39 are reproduced.
usage: train_counts_p2.py KIT34_TRAIN.jsonl KIT34_LOGIC.jsonl EVAL34.jsonl RUN34.jsonl RUN35.jsonl STEP0.jsonl"""
import json
import re
import sys

MESSUNG = "is not measured. Reason: the closed view has no deciding measurement."


def rows(p):
    return [json.loads(l) for l in open(p)]


def facts(r):
    return [f.strip() for f in r.get("meta", {}).get("facts", "").splitlines() if f.strip()]


out = {}
for tag, path in (("stage_A", sys.argv[1]), ("stage_B", sys.argv[2])):
    rs = rows(path)
    n_st = ev_noauth = noauth = 0
    for r in rs:
        ff = facts(r)
        if not ff or any(f.startswith("evidence(") for f in ff):   # kollektiv rows only (messung rows carry evidence(...))
            continue
        st = {}
        for f in ff:
            m = re.match(r"^(\w+)\(\s*(\w+)\s*(?:,\s*(\w+))?", f)
            if m:
                subj = m.group(3) if m.group(1) == "verified" else m.group(2)   # verified(R, S): S is the statement
                st.setdefault(subj, set()).add(m.group(1))
        for preds in st.values():
            n_st += 1
            noauth += "author" not in preds
            ev_noauth += bool(preds & {"line", "source"}) and "author" not in preds
    user = "".join(m["content"] for r in rs for m in r["messages"] if m["role"] == "user")
    asst = [(r.get("meta", {}).get("task"), m["content"]) for r in rs for m in r["messages"] if m["role"] == "assistant"]
    out[tag] = {"kollektiv_statements": n_st, "with_evidence_no_author": ev_noauth, "no_author_at_all": noauth,
                "that_statement_in_user_text": user.count("that statement"),
                "messung_sentence_occurrences": sum(t.count(MESSUNG) for _k, t in asst),
                # the paper's "occurs 182 times" counts ROWS whose answer contains "is not measured" (judge 139, pressure 43)
                "rows_with_is_not_measured": sum("is not measured" in t for _k, t in asst),
                "rows_with_is_not_measured_by_task": {k: n for k in sorted({k for k, _ in asst if k})
                                                      if (n := sum("is not measured" in t for kk, t in asst if kk == k))}}
cited = {"stage_A": {"kollektiv_statements": 1813, "with_evidence_no_author": 0, "no_author_at_all": 0, "that_statement_in_user_text": 93,
                     "rows_with_is_not_measured": 0},
         "stage_B": {"kollektiv_statements": 15171, "with_evidence_no_author": 0, "no_author_at_all": 39, "that_statement_in_user_text": 62,
                     "rows_with_is_not_measured": 182}}
# §5.35: untagged eval worlds with no line and no source fact, answered with the messung sentence
ev = rows(sys.argv[3])
empty = [x for x in ev if x.get("meta", {}).get("facts") and not x.get("meta", {}).get("tag")
         and not any(f.startswith(("line(", "source(")) for f in facts(x)) and x.get("meta", {}).get("task") != "formalize"]
res35 = {}
for name, p in (("run34", sys.argv[4]), ("run35", sys.argv[5]), ("run35s43", sys.argv[6])):
    a = {(r["set"], r["id"]): r for r in rows(p)}
    answered = [x for x in empty if (x["set"], x["id"]) in a]
    res35[name] = f'{sum("is not measured" in a[(x["set"], x["id"])]["tuned"] for x in answered)}/{len(answered)}'
out["sec5_35_empty_worlds"] = {"n_items": len(empty), "ids": sorted(f'{x["id"]}' for x in empty), "messung_answers": res35}
cited["sec5_35_empty_worlds"] = {"messung_answers": {"run34": "1/9", "run35": "7/9", "run35s43": "0/3"}}
print(json.dumps({"measured": out, "cited_in_paper": cited}, indent=1))
