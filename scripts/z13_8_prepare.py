"""Z13-8 CPU steps (PREREG_Z13_8 §3): a copy of scripts/z13_6_prepare.py with three changes — the seeds are z13-8/label
and z13-8/adj, and the leak check takes a comma-separated list of prior question files (Z13-4 and Z13-6), its failure named
equals_a_prior_question. Original docstring: Z13-6 CPU steps (PREREG_Z13_6 §3): a copy of scripts/z13_4_prepare.py with three changes — the seeds are z13-6/label and z13-6/adj,
the copy check uses rule d1 by default (Z13-4 deviation D1, adopted here from the start), and `check` has two more fixed checks:
no question equal to a Z13-4 question (case and whitespace normalised) and no word 6-gram shared with the writer brief.
Original docstring: Z13-4 CPU steps 3–5 (PREREG_Z13_4 §3.2–3.5, frozen 644b8f36). Prints counts and shas, never questions or names.

  check   DATA WRITERS [RULE BRIEF Z13_4_QUESTIONS]  fixed checks of the writers' lines (§3.2); writes DATA/checks.json, and DATA/questions.jsonl
                                       once every line passed or was dropped (a redo list is printed by id and check name)
  label   DATA PREREG LOGIC LABELDIR   the labeller's input (§3.3): Appendix B verbatim, the gazetteer of the package's loader
                                       (vi_mcp.inventory_facts.Kb over the frozen kb), the questions shuffled, ids only
  agree   DATA LABELDIR ADJDIR PREREG  agreement with the intended atom (fixed rule); one adjudication input per disagreement,
                                       labels in random order, Appendix C verbatim
  final   DATA LABELDIR ADJDIR         the final gold (adjudicated where needed), counts, Cohen's kappa; DATA/gold.jsonl
"""
import hashlib
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

KB = Path.home() / "Dev/data/z13-2/kb/kb.lp"
KB_SHA = "0dd7f5081a83be1e7b314d73a03659feb90a24dfa19dbfabb083aa85d6c3b9c9"
WRITERS = 6
ATOM = re.compile(r'goal\((?:none|([a-z_]+),"([^"]+)",(?:"([^"]+)"|none))\)\.')


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def jl(p) -> list:
    return [json.loads(x) for x in Path(p).read_text(encoding="utf-8").splitlines() if x.strip()]


def wjl(p, rows, mode="x"):
    with open(p, mode, encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def toks(s: str) -> list[str]:
    return re.findall(r"[^\W_]+", s.lower())


def grams(ws, n):
    return {tuple(ws[i:i + n]) for i in range(len(ws) - n + 1)}


NEEDS = Path(__file__).resolve().parent / "z13_4_needs.json"


def names_of(cls: str, need: str) -> list[str]:
    """The entity names filled into a need sentence (aligned against its template sentence in z13_4_needs.json)."""
    parts = re.split(r"\b([NHGUI])\b", json.loads(NEEDS.read_text(encoding="utf-8"))[cls])
    m = re.fullmatch("".join(re.escape(x) if k % 2 == 0 else "(.+?)" for k, x in enumerate(parts)), need)
    if m is None:
        raise ValueError("need does not align with its template")
    return list(m.groups())


def slotted(text: str, names: list[str]) -> str:
    for n in sorted(names, key=len, reverse=True):
        text = re.sub(re.escape(n), " SLOTTOKEN ", text, flags=re.I)
    return text


def line_checks(q, need, names=None) -> list[str]:
    """names=None: the copy check as frozen (§3.2). names=[...]: deviation D1, each entity name counts as one slot token in both
    texts, so a verbatim long name (which the brief allows) is not a copy of the need's wording."""
    bad = []
    if not isinstance(q, str) or not q.strip():
        return ["empty"]
    if "\n" in q or "\r" in q:
        bad.append("line_break")
    if not 2 <= len(q.split()) <= 20:
        bad.append("word_count")
    a, b = (q, need) if names is None else (slotted(q, names), slotted(need, names))
    if grams(toks(a), 6) & grams(toks(b), 6):
        bad.append("copy_6gram")
    return bad


def norm_q(q: str) -> str:
    return " ".join(str(q).lower().split())


def check(data, writers, rule="d1", brief=None, prior=None):
    data, writers = Path(data), Path(writers)
    assert rule in ("frozen", "d1")
    brief_grams = grams(toks(Path(brief).read_text(encoding="utf-8")), 6) if brief else set()
    priors = [p for p in prior.split(",") if p] if prior else []
    prior_qs = {norm_q(r["q"]) for p in priors for r in jl(p)}
    asg = {r["id"]: r for r in jl(data / "assignments.jsonl")}
    drops = json.loads((data / "drops.json").read_text()) if (data / "drops.json").exists() else {}
    got, account, redo = {}, Counter(), []
    for w in range(1, WRITERS + 1):
        out = writers / f"w{w}" / "out.jsonl"
        lines = out.read_text(encoding="utf-8").splitlines() if out.exists() else []
        seen = Counter()
        for x in lines:
            if not x.strip():
                continue
            try:
                r = json.loads(x)
            except json.JSONDecodeError:
                account["unparsable_line"] += 1
                continue
            seen[r.get("a")] += 1
            got[r.get("a")] = (w, r.get("q"))
        mine = [i for i, a in asg.items() if a["writer"] == w]
        for i in mine:
            if seen[i] != 1:
                account["missing_or_duplicate"] += 1
                redo.append({"id": i, "writer": w, "check": "missing_or_duplicate"})
        account["foreign_ids"] += sum(1 for i in seen if i not in asg or asg[i]["writer"] != w)
    rows = []
    for i, a in sorted(asg.items()):
        if i in drops:
            account["dropped"] += 1
            continue
        if i not in got:
            continue
        w, q = got[i]
        bad = line_checks(q, a["need"], None if rule == "frozen" else names_of(a["class"], a["need"]))
        if isinstance(q, str) and q.strip():
            if brief_grams and grams(toks(q), 6) & brief_grams:
                bad.append("brief_copy_6gram")
            if prior_qs and norm_q(q) in prior_qs:
                bad.append("equals_a_prior_question")
        if bad:
            account.update(bad)
            redo.append({"id": i, "writer": w, "check": ",".join(bad)})
        else:
            rows.append({"id": i, "lang": a["lang"], "q": q})
    rep = {"rule": rule, "brief_sha256": sha(brief) if brief else None, "prior_sha256": {p: sha(p) for p in priors},
           "assignments": len(asg), "passed": len(rows), "dropped": len(drops), "failures": dict(account),
           "redo": redo, "writer_out_sha256": {f"w{w}": sha(writers / f"w{w}" / "out.jsonl")
                                               for w in range(1, WRITERS + 1) if (writers / f"w{w}" / "out.jsonl").exists()}}
    if not redo:
        p = data / "questions.jsonl"
        wjl(p, rows)
        rep["questions_sha256"] = sha(p)
    (data / "checks.json").write_text(json.dumps(rep, indent=1))
    return {k: v for k, v in rep.items()}


def appendix(prereg: Path, head: str) -> str:
    """The verbatim quoted block of an appendix (lines starting with '>'), quote marks removed."""
    s = prereg.read_text(encoding="utf-8")
    part = s[s.index(head):]
    part = part[part.index("\n") + 1:]
    nxt = part.find("\n## ")
    part = part if nxt < 0 else part[:nxt]
    out = []
    for ln in part.splitlines():
        if ln.startswith(">"):
            out.append(ln[2:] if ln.startswith("> ") else "")
    return "\n".join(out).strip() + "\n"


def gazetteer(logic: Path) -> dict:
    sys.path.insert(0, str(logic))
    from vi_mcp import inventory_facts as F  # noqa: E402
    assert sha(KB) == KB_SHA, "kb sha mismatch"
    kb = F.Kb(sorted({x.strip() for x in KB.read_text().splitlines() if x.strip()}))
    return {"names": sorted(kb.known_names()), "units": sorted(kb.known_units()), "images": sorted(kb.known_images())}


def label(data, prereg, logic, labeldir):
    data, labeldir = Path(data), Path(labeldir)
    labeldir.mkdir(parents=True, exist_ok=False)
    brief = appendix(Path(prereg), "## Appendix B")
    gz = gazetteer(Path(logic))
    qs = [{"id": r["id"], "q": r["q"]} for r in jl(data / "questions.jsonl")]
    random.Random("z13-8/label").shuffle(qs)
    (labeldir / "brief.txt").write_text(brief, encoding="utf-8")
    (labeldir / "lists.json").write_text(json.dumps(gz, ensure_ascii=False, indent=0), encoding="utf-8")
    wjl(labeldir / "questions.jsonl", qs)
    return {"questions": len(qs), "lists": {k: len(v) for k, v in gz.items()},
            "sha256": {f: sha(labeldir / f) for f in ("brief.txt", "lists.json", "questions.jsonl")}}


def norm_set(gold) -> frozenset:
    return frozenset(re.sub(r"\s+", "", g) if '"' not in g else g.strip() for g in (gold or []))


def agree(data, labeldir, adjdir, prereg):
    data, labeldir, adjdir = Path(data), Path(labeldir), Path(adjdir)
    asg = {r["id"]: r for r in jl(data / "assignments.jsonl")}
    lab = {r["id"]: r for r in jl(labeldir / "out.jsonl")}
    qs = {r["id"]: r for r in jl(data / "questions.jsonl")}
    missing = sorted(set(qs) - set(lab))
    acc, dis = Counter(), []
    for i in sorted(qs):
        if i not in lab:
            continue
        g = norm_set(lab[i].get("gold"))
        bad = [x for x in g if not ATOM.fullmatch(x)]
        intended = asg[i]["intended"]
        ok = intended in g if intended != "goal(none)." else g == {"goal(none)."}
        acc[("agree" if ok else "disagree") + "/" + asg[i]["class"]] += 1
        acc["malformed_label"] += bool(bad)
        if not ok:
            dis.append(i)
    adjdir.mkdir(parents=True, exist_ok=False)
    brief = appendix(Path(prereg), "## Appendix C")
    rnd = random.Random("z13-8/adj")
    rows, key = [], {}
    for i in dis:
        labels = [sorted(norm_set(lab[i].get("gold"))), [asg[i]["intended"]]]
        order = [0, 1]
        rnd.shuffle(order)
        key[i] = ["labeller" if o == 0 else "intended" for o in order]
        rows.append({"id": i, "q": qs[i]["q"], "label 1": labels[order[0]], "label 2": labels[order[1]]})
    (adjdir / "brief.txt").write_text(brief, encoding="utf-8")
    (adjdir / "rules.txt").write_text(appendix(Path(prereg), "## Appendix B"), encoding="utf-8")
    (adjdir / "lists.json").write_bytes((labeldir / "lists.json").read_bytes())
    wjl(adjdir / "cases.jsonl", rows)
    (data / "adj_key.json").write_text(json.dumps(key, indent=0))
    return {"labelled": len(lab), "missing": missing, "counts": dict(sorted(acc.items())), "disagreements": len(dis),
            "sha256": {"labeller_out": sha(labeldir / "out.jsonl"), "cases": sha(adjdir / "cases.jsonl"),
                       "adj_brief": sha(adjdir / "brief.txt")}}


def kappa(pairs) -> float:
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n / n
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def cls(gset) -> str:
    """{intended type, none} class of a label set: the type of its first non-none atom, else none."""
    for x in sorted(gset):
        m = ATOM.fullmatch(x)
        if m and m.group(1):
            return m.group(1)
    return "none"


def final(data, labeldir, adjdir):
    data, labeldir, adjdir = Path(data), Path(labeldir), Path(adjdir)
    asg = {r["id"]: r for r in jl(data / "assignments.jsonl")}
    lab = {r["id"]: r for r in jl(labeldir / "out.jsonl")}
    adj = {r["id"]: r for r in jl(adjdir / "out.jsonl")} if (adjdir / "out.jsonl").exists() else {}
    key = json.loads((data / "adj_key.json").read_text())
    qs = {r["id"]: r for r in jl(data / "questions.jsonl")}
    rows, acc, pairs = [], Counter(), []
    for i in sorted(qs):
        g = norm_set(lab[i]["gold"])
        intended = asg[i]["intended"]
        pairs.append((cls({intended}), cls(g)))
        if i in key:
            if i not in adj:
                acc["adjudication_missing"] += 1
                continue
            a = norm_set(adj[i]["gold"])
            side = ("intended" if (a == {intended} or (intended != "goal(none)." and intended in a and a == {intended}))
                    else "labeller" if a == g else "neither")
            acc[f"adjudicated_to_{side}/{asg[i]['class']}"] += 1
            g = a
        bad = [x for x in g if not ATOM.fullmatch(x)]
        acc["malformed_final"] += bool(bad)
        answerable = any(x != "goal(none)." for x in g)
        acc["answerable" if answerable else "not_answerable"] += 1
        rows.append({"id": i, "gold": sorted(g), "answerable": answerable})
    p = data / "gold.jsonl"
    wjl(p, rows)
    return {"items": len(rows), "counts": dict(sorted(acc.items())), "kappa_type_vs_none": round(kappa(pairs), 4),
            "agreement_raw": round(sum(a == b for a, b in pairs) / len(pairs), 4),
            "sha256": {"gold": sha(p), "adjudicator_out": sha(adjdir / "out.jsonl") if adj else None}}


if __name__ == "__main__":
    cmd, *args = sys.argv[1:]
    print(json.dumps({"check": check, "label": label, "agree": agree, "final": final}[cmd](*args), indent=1, ensure_ascii=False))
