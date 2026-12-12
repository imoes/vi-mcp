"""Z1 blinded human audit (AUDIT_Z1_RULE.md): draw 40 spent gate questions, write the rater sheet (German instructions) and the
hidden key. Deterministic: the same inputs give byte-identical outputs.
usage: audit_draw.py ANSWERS ITEMS_GATE DEV IDS_DEV ID_ALIASES MISS_DIR OUTDIR"""
import collections
import hashlib
import json
import re
import string
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

SEED = "z1-audit-2026-12-11"
QUOTA = {"S": 18, "L": 6, "R": 8, "H": 8}
BASE, SAME_N = 658, 103


def normalize_answer(s):
    """verbatim from 2wikimultihop_evaluate_v1.1.py (sha256 7c09ee2e…1458)"""

    def remove_articles(text):
        return re.sub(r'\b(a|an|the)\b', ' ', text)

    def white_space_fix(text):
        return ' '.join(text.split())

    def remove_punc(text):
        exclude = set(string.punctuation)
        return ''.join(ch for ch in text if ch not in exclude)

    def lower(text):
        return text.lower()

    return white_space_fix(remove_articles(remove_punc(lower(s))))


def em(pred, golds):
    return any(normalize_answer(pred) == normalize_answer(g) for g in golds)


def rank(qid, tag=""):
    return hashlib.sha256(f"{SEED}:{tag}{qid}".encode()).hexdigest()


def golds_for(ids, dev, ids_dev, aliases):
    return {i: [dev[i]["answer"]] + sorted(aliases.get(ids_dev[i].get("answer_id"), set()) - {dev[i]["answer"]}) for i in ids}


def classify(ids, answers, golds, missed_a1, label_of):
    """stratum per question: H (EM hit), S, L, R (EM misses by judge label), None (empty miss, left out)"""
    right = {i: em(answers[i], golds[i]) for i in ids}
    if {i for i in ids if not right[i]} != set(missed_a1):
        raise SystemExit("the EM misses differ from the judge study's A1 misses: stop")
    st = {}
    for i in ids:
        if right[i]:
            st[i] = "H"
            continue
        lab = label_of(i)
        given = lab["given"] if lab else None
        other = "other" in ((lab["facts"] if lab else None) or [])
        if given == "same" and not other:
            st[i] = "S"
        elif given == "part" and not other:
            st[i] = "L"
        elif normalize_answer(answers[i]):
            st[i] = "R"
        else:
            st[i] = None
    return right, st


def draw(st, quota):
    by = collections.defaultdict(list)
    for i, s in st.items():
        if s:
            by[s].append(i)
    picked = []
    for s, k in quota.items():
        pool = sorted(by[s], key=rank)
        if len(pool) < k:
            raise SystemExit(f"stratum {s} has {len(pool)} < {k}: stop")
        picked += pool[:k]
    return sorted(picked, key=lambda i: rank(i, "order:"))


HEAD = """# Z1-Stichprobe: 40 Fragen zum Prüfen von Hand

**Anleitung**
- Zu jeder Frage stehen die Gold-Antwort aus dem Datensatz 2WikiMultiHopQA (mit ihren offiziellen Alias-Namen) und die Antwort des Systems.
- Bitte urteile, ob die Antwort des Systems die Frage richtig beantwortet, gemessen an der Sache, nicht an der Schreibweise.
- Kreuze genau eine Stufe an:
  - **richtig**: dieselbe Sache (dieselbe Person, derselbe Ort, dasselbe Datum …), auch wenn anders geschrieben oder benannt;
  - **teilweise**: richtig, aber gröber oder feiner (z. B. Stadtteil statt Stadt, nur das Jahr statt des Datums);
  - **falsch**: eine andere Sache;
  - **Gold fraglich**: die Gold-Antwort selbst scheint falsch oder unklar.
- Eine Zeile Bemerkung ist frei. Nachschlagen ist erlaubt.
"""


def sheet(order, questions, golds, answers):
    out = [HEAD]
    for n, i in enumerate(order, 1):
        g = golds[i]
        alias = "; ".join(g[1:]) if len(g) > 1 else "–"
        out.append(f"\n## {n:02d}\n\n- **Frage:** {questions[i]}\n- **Gold:** {g[0]}\n- **auch zulässig (offizielle Aliasse):** {alias}\n"
                   f"- **System:** {answers[i] or '(keine Antwort)'}\n\nUrteil: [ ] richtig   [ ] teilweise   [ ] falsch   [ ] Gold fraglich\n\n"
                   f"Bemerkung:\n")
    return "".join(out)


def main(answers_p, items_p, dev_p, ids_dev_p, aliases_p, miss_dir, outdir):
    import miss_gate as MG
    A = {i: r["answer"] for i, r in json.load(open(answers_p)).items()}
    ids = sorted(i["id"] for i in json.load(open(items_p)))
    if set(A) != set(ids):
        raise SystemExit("answers and items differ: stop")
    dev = {x["_id"]: x for x in json.load(open(dev_p))}
    ids_dev = {x["_id"]: x for x in json.load(open(ids_dev_p))}
    al = {}
    for line in open(aliases_p):
        r = json.loads(line)
        al[r["Q_id"]] = set(r["aliases"] + r["demonyms"])
    golds = golds_for(ids, dev, ids_dev, al)
    K = json.load(open(Path(miss_dir) / "key.json"))
    J = {r["n"]: r for r in json.load(open(Path(miss_dir) / "judge.json"))}
    E = collections.defaultdict(list)
    for n, v in sorted(K["judge"].items()):
        E[v["id"]].append((n, v["role"]))
    right, st = classify(ids, A, golds, K["missed"]["A1"], lambda i: MG.labels_for(i, "A1", E, J))
    if sum(right.values()) != BASE:
        raise SystemExit(f"EM gives {sum(right.values())}, not {BASE}: stop")
    if sum(s == "S" for s in st.values()) != SAME_N:
        raise SystemExit("stratum S is not the frozen 103: stop")
    order = draw(st, QUOTA)
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "sheet.md").write_text(sheet(order, {i: dev[i]["question"] for i in ids}, golds, A))
    key = []
    for n, i in enumerate(order, 1):
        lab = MG.labels_for(i, "A1", E, J) if not right[i] else None
        key.append({"item": f"{n:02d}", "qid": i, "stratum": st[i], "em": right[i], "given": lab["given"] if lab else None,
                    "facts": lab["facts"] if lab else None})
    sizes = dict(collections.Counter(s for s in st.values()))
    json.dump({"seed": SEED, "quota": QUOTA, "stratum_sizes": {str(k): v for k, v in sizes.items()}, "items": key},
              open(out / "key.json", "w"), indent=1, ensure_ascii=False, sort_keys=True)
    print("wrote sheet.md and key.json (40 items)")


if __name__ == "__main__":
    if len(sys.argv) != 8:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
