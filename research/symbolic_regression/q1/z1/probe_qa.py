"""Z1 ask probe, plan B's reader (PREREG_Z1_ask_planb.md): an extractive question model with a no-answer option, untrained by us, on the same items. CPU.
usage: probe_qa.py run ITEMS.json MODEL_DIR OUT.jsonl
       probe_qa.py score ITEMS.json OUT.jsonl IDS_DEV.json ID_ALIASES.json RES.json"""
import collections
import json
import re
import string
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe_match import match  # noqa: E402

ASK = {"director": "Who directed {}?", "date of birth": "When was {} born?", "father": "Who is the father of {}?", "date of death": "When did {} die?",
       "publication date": "When was {} released?", "country of citizenship": "What is the nationality of {}?", "place of birth": "Where was {} born?",
       "spouse": "Who is the spouse of {}?", "mother": "Who is the mother of {}?", "place of death": "Where did {} die?", "country of origin": "Which country is {} from?",
       "country": "In which country is {}?", "performer": "Who performed {}?", "composer": "Who composed {}?", "educated at": "Where was {} educated?",
       "place of burial": "Where is {} buried?", "employer": "Who is the employer of {}?", "inception": "When was {} founded?", "award received": "Which award did {} receive?",
       "child": "Who is the child of {}?", "sibling": "Who is the sibling of {}?", "cause of death": "What was the cause of death of {}?", "founded by": "Who founded {}?",
       "producer": "Who produced {}?", "publisher": "Who published {}?", "occupation": "What is the occupation of {}?", "creator": "Who created {}?", "has part": "Who is a member of {}?",
       "editor": "Who edited {}?", "presenter": "Who presented {}?", "manufacturer": "Who manufactured {}?", "student of": "Who was the teacher of {}?",
       "doctoral advisor": "Who was the doctoral advisor of {}?", "record label": "On which record label was {} released?"}


def run(items_p, model_dir, out_p):
    import torch
    from transformers import AutoModelForQuestionAnswering, AutoTokenizer
    tok, model = AutoTokenizer.from_pretrained(model_dir), AutoModelForQuestionAnswering.from_pretrained(model_dir).float().eval()

    def ask(q, ctx):
        """best span and no-answer score, the SQuAD 2.0 way: windows of 384 tokens with stride 128, spans of at most 30 tokens; the no-answer
        score is the lowest start+end score of the first token over the windows"""
        enc = tok(q, ctx, truncation="only_second", max_length=384, stride=128, return_overflowing_tokens=True, return_offsets_mapping=True)
        best, null = (-1e9, ""), 1e9
        for w in range(len(enc["input_ids"])):
            with torch.no_grad():
                o = model(input_ids=torch.tensor([enc["input_ids"][w]]), attention_mask=torch.tensor([enc["attention_mask"][w]]))
            s, e = o.start_logits[0], o.end_logits[0]
            null = min(null, (s[0] + e[0]).item())
            sid, off = enc.sequence_ids(w), enc["offset_mapping"][w]
            ok = [k for k, v in enumerate(sid) if v == 1]
            for i in ok:
                for j in range(i, min(i + 30, ok[-1] + 1)):
                    sc = (s[i] + e[j]).item()
                    if sc > best[0]:
                        best = (sc, ctx[off[i][0]:off[j][1]].strip())
        return {"span": best[1], "score": best[0], "null": null, "answered": best[0] > null}

    with open(out_p, "w") as f:
        for x in json.load(open(items_p)):
            if x["group"] == "plumb":
                continue
            for kind, text in [("own", x["text"])] + ([("wrong paragraph", x["ctrl_text"])] if "ctrl_text" in x else []):
                f.write(json.dumps({"item": x["item"], "text": kind} | ask(ASK[x["rel"]].format(x["subj"]), text), ensure_ascii=False) + "\n"); f.flush()


def score(items_p, out_p, ids_p, alias_p, res_p):
    items = [x for x in json.load(open(items_p)) if x["group"] != "plumb"]
    rows = {}
    for line in open(out_p):
        r = json.loads(line); rows[(r["item"], r["text"])] = r
    ids = {q["_id"]: q for q in json.load(open(ids_p))}
    alias = {}
    for line in open(alias_p):
        d = json.loads(line); alias[d["Q_id"]] = d["aliases"] + d["demonyms"]

    def off(s):
        s = "".join(ch for ch in s.lower() if ch not in set(string.punctuation))
        return " ".join(re.sub(r"\b(a|an|the)\b", " ", s).split())

    def strict(v, x):
        q = ids[x["qid"]]
        forms = [x["gold"]] + [a for (s, r, o), g in zip(q["evidences"], q["evidences_id"]) if r == x["rel"] and o == x["gold"] for a in alias.get(g[2], [])]
        return off(v) != "" and off(v) in {off(f) for f in forms}

    g = collections.defaultdict(list)
    for x in items:
        g[x["group"]].append(x)
    r = lambda x, t="own": rows[(x["item"], t)]  # noqa: E731
    hit = lambda x, t="own": match(r(x, t)["span"], x["gold"])  # noqa: E731
    said = lambda x, t="own": r(x, t)["answered"]  # noqa: E731
    m, u, h = g["missed"], g["unstated"], g["harm"]
    res = {"with_its_no_answer_option": {"found_of_52": sum(said(x) and hit(x) for x in m), "found_exact_or_alias": sum(said(x) and strict(r(x)["span"], x) for x in m),
                                         "missed_no_answer": sum(not said(x) for x in m), "missed_other_value": sum(said(x) and not hit(x) for x in m),
                                         "found_where_R3r_listed_nothing": sum(said(x) and hit(x) and not x["listed"] for x in m),
                                         "found_where_R3r_listed_another_value": sum(said(x) and hit(x) and bool(x["listed"]) for x in m),
                                         "unstated_answered_of_44": sum(said(x) for x in u), "unstated_gold_value": sum(said(x) and hit(x) for x in u),
                                         "lost_of_200": sum(not (said(x) and hit(x)) for x in h), "lost_by_no_answer": sum(not said(x) for x in h),
                                         "lost_by_relation": collections.Counter(x["rel"] for x in h if not (said(x) and hit(x))),
                                         "wrong_paragraph_answered_of_52": sum(said(x, "wrong paragraph") for x in m), "wrong_paragraph_gold_value": sum(said(x, "wrong paragraph") and hit(x, "wrong paragraph") for x in m)},
           "forced_to_answer": {"found_of_52": sum(hit(x) for x in m), "lost_of_200": sum(not hit(x) for x in h), "wrong_paragraph_gold_value": sum(hit(x, "wrong paragraph") for x in m)}}
    d = lambda xs: [r(x)["score"] - r(x)["null"] for x in xs]  # noqa: E731
    auc = lambda p, n: round(sum((a > b) + 0.5 * (a == b) for a in p for b in n) / (len(p) * len(n)), 3)  # noqa: E731
    res["auc_answer_score"] = {"missed vs unstated": auc(d(m), d(u)), "harm vs unstated": auc(d(h), d(u))}
    json.dump(res, open(res_p, "w"), indent=1)
    print(json.dumps(res, indent=1))
    for x in m + u + [y for y in h if not (said(y) and hit(y))]:
        print(x["group"], x["item"], x["subj"], x["rel"], "| gold", x["gold"], "|", repr(r(x)["span"]), "answered" if said(x) else "NO ANSWER", "OK" if hit(x) else "--", round(r(x)["score"] - r(x)["null"], 2))


if __name__ == "__main__":
    run(*sys.argv[2:5]) if sys.argv[1] == "run" else score(*sys.argv[2:7])
