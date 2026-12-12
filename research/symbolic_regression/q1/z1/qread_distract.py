"""Z1 distractor training (DRAFT_PREREG_Z1_distract.md): arm A1's rows from arm A0's rows. CPU, no model.
A1 = A0's rows (qread_rows.py train, 17,225 rows, sha256 7c810b1f…) in the same order; in SHARE of the "read" rows a rival hop-2
paragraph is inserted at a seeded position, the target lines unchanged. Nothing else changes.
- A row's own paragraphs are rebuilt from its 2Wiki TRAIN question by id (qread_rows.gold_paras) and checked by code: they must
  give A0's prompt letter for letter, else the row is left plain and counted. No dev file and no reserved set is opened.
- The rival is the hop-2 paragraph of another read row's question with the same second relation (qread_ctl_rival.hop2), preferably
  one whose title shares the bridge paragraph's last name word (surname(): no regnal numbers, at least two name words). Leak filter as the "no link" rows: the rival's title and text do not
  name the bridge (first object), the answer (second object) or the hop-2 paragraph's entity; its title is not one of the row's.
- Length: prompt + target + system at most qread_rows.MAX_CHARS (8 GB); a row with no rival that fits stays plain, counted.
usage: qread_distract.py A0_TRAIN.jsonl DATA_IDS.zip OUT_TRAIN.jsonl [SHARE]"""
import collections
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qread_ctl_rival as R  # noqa: E402
from qread_rows import MAX_CHARS, SYSTEM, gold_paras, parse, prompt  # noqa: E402

SEED, SHARE = "z1-distract-2026-12-10", 0.25
NUMERAL = re.compile(r"^(?:[ivxlcdm]+|\d+(?:st|nd|rd|th)?)$")


def surname(t):
    """the last name word of a title: no bracketed suffix, no regnal or ordinal number ("Ahmed III" has none, so no preference).
    qread_ctl_rival.last (pinned in PREREG_Z1_bridge) counts "III" as a last name; this one does not."""
    w = [v for v in t.split(" (")[0].replace(",", " ").lower().split() if not NUMERAL.match(v)]
    return w[-1] if len(w) >= 2 else ""


def size(r):
    return sum(len(m["content"]) for m in r["messages"])


def distract(rows, train, share=SHARE, norm=None, entity=None, seed=SEED):
    """rows: A0's rows; train: {id: 2Wiki train question}. Returns (A1 rows, report)."""
    norm = norm or (lambda s: " ".join("".join(c if c.isalnum() else " " for c in s.lower()).split()))
    entity = entity or (lambda t: t.split(" (")[0].strip())
    why, info = collections.Counter(), {}
    for k, r in enumerate(rows):
        if r["meta"]["task"] != "qread_read":
            continue
        x = train.get(r["meta"]["id"])
        if x is None:
            why["question not found"] += 1; continue
        paras = gold_paras(x)
        if prompt(x["question"], paras) != r["messages"][1]["content"]:
            why["prompt not rebuilt"] += 1; continue
        h = R.hop2(x)
        tr = parse(r["messages"][2]["content"])
        if h is None or len(tr) != 2:
            why["no hop-2 paragraph or not two facts"] += 1; continue
        info[k] = {"id": x["_id"], "q": x["question"], "paras": paras, "hop2": h[0], "rel": h[2], "o1": tr[0][2], "o2": tr[1][2], "hop2_text": h[1]}
    pool = collections.defaultdict(dict)                                    # relation -> {title: (id, text)}, one entry per title
    for v in info.values():
        pool[v["rel"]].setdefault(v["hop2"], (v["id"], v["hop2_text"]))
    rnd = random.Random(seed)
    pick = rnd.sample(sorted(info), round(share * len(info)))
    out, done = [dict(r) for r in rows], collections.Counter()
    for k in sorted(pick):
        v = info[k]
        own = {t for t, _ in v["paras"]}
        bad = [n for n in (norm(v["o1"]), norm(v["o2"]), norm(entity(v["hop2"]))) if n]
        cand = [(t, s) for t, (i, s) in pool[v["rel"]].items() if i != v["id"] and t not in own
                and not any(f" {n} " in f" {norm(t + ' ' + s)} " for n in bad)]
        sn = surname(v["hop2"])
        same = [c for c in cand if sn and surname(c[0]) == sn]
        rnd.shuffle(same); rnd.shuffle(cand)
        budget = MAX_CHARS - size(rows[k])
        fit = [c for c in same + cand if len(c[0]) + len(c[1]) + 4 <= budget]
        if not fit:
            why["no rival that fits"] += 1; continue
        t, s = fit[0]
        paras = list(v["paras"])
        paras.insert(rnd.randrange(len(paras) + 1), (t, s))
        m = [dict(mm) for mm in rows[k]["messages"]]
        m[1]["content"] = prompt(v["q"], paras)
        out[k] = {"messages": m, "meta": dict(rows[k]["meta"], task="qread_read_distract", rival=t, same_last_name=(t, s) in same)}
        done["distract"] += 1; done["same_last_name"] += (t, s) in same
    return out, {"rows": len(rows), "read_rows": sum(r["meta"]["task"] == "qread_read" for r in rows), "eligible": len(info), "picked": len(pick),
                 "distract_rows": done["distract"], "same_last_name": done["same_last_name"], "left_plain": dict(why),
                 "chars_max": max(size(r) for r in out), "system_unchanged": all(r["messages"][0]["content"] == SYSTEM for r in out)}


def check(a0, a1):
    """by code: every A1 row equals its A0 row, or differs only by one inserted paragraph in the prompt (same order, same target)"""
    bad = 0
    for r0, r1 in zip(a0, a1, strict=True):
        if r1 == r0:
            continue
        p0, p1 = r0["messages"][1]["content"], r1["messages"][1]["content"]
        t = r1["meta"].get("rival")
        ok = (r1["meta"]["task"] == "qread_read_distract" and r0["meta"]["task"] == "qread_read" and r1["meta"]["id"] == r0["meta"]["id"]
              and r1["messages"][0] == r0["messages"][0] and r1["messages"][2] == r0["messages"][2] and t is not None)
        if ok and p1.startswith("Text:\n"):
            blocks = p1[len("Text:\n"):].split("\n\n")
            hit = [j for j, b in enumerate(blocks) if b.startswith(f"{t}: ")]
            ok = any("Text:\n" + "\n\n".join(blocks[:j] + blocks[j + 1:]) == p0 for j in hit)
        else:
            ok = False
        bad += not ok
    return bad


def main(a0_p, zip_p, out_p, share=SHARE):
    import precheck as C
    ns = C.rules(zip_p)
    rows = [json.loads(line) for line in open(a0_p)]
    want = {r["meta"]["id"] for r in rows}
    train = {x["_id"]: x for x in ns["stream"]("data_ids/train.json") if x["_id"] in want}
    a1, rep = distract(rows, train, float(share), norm=ns["norm"], entity=C.entity)
    rep["check_bad_rows"] = check(rows, a1)
    assert rep["check_bad_rows"] == 0, rep
    with open(out_p, "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in a1)
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
