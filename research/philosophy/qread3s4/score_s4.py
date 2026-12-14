"""qread3 stage 4 scorer (PREREG_qread3_stage4). No model. Deterministic: the same inputs give the same bytes.

usage: score_s4.py PKG_1_2_0.py TEXTS_DIR CALLS_S4.jsonl CALLS_SHA256 RUN_DIR S3_TEXTS_DIR S3_RUN_DIR
TEXTS_DIR holds worlds.jsonl, texts_W.jsonl, audit.jsonl and failed_W.jsonl (failed_W.jsonl may be absent only when texts_W.jsonl has a
text for every world). S3_TEXTS_DIR holds stage 3's worlds.jsonl, texts_W.jsonl and audit.jsonl; S3_RUN_DIR stage 3's 1.7B run (its
S.W.<rung>.1.jsonl are pinned). A missing file is refused, never read as empty.

Per item: S's answer is its sentence lines put together (s3_common.assemble); P's line of a sentence is the multiset sum of its pieces' lines,
and a sentence the splitter does not split takes its S line (s4_common.make_line). Two readings: lenient (of record: an atom written more than
once within one sentence's line is kept once, the copies counted) and strict (every copy kept: stage 3's reading). Exact item and right
verdict by stage 2's score_s2.item, unchanged. Deciding items: the W worlds that passed the code check and the audit.
Cells W.L10+L20 and W.L40 per arm: "not measurable" if more than 20 % of a rung's worlds are excluded, "undetermined" below MIN_N deciding
items, else reads >= ceil(0.85 n), fails < 0.50 n, partly between. E2 per arm: "reads" if both cells read; "undetermined" if the cells that do
not read are all undetermined or not measurable; else "does not read".
E1: P against S, exact McNemar on all deciding items; "helps"/"hurts" at p < 0.05, else "no difference shown".
Falsifier 2: on the "fully split" sentences of deciding items, the hypothesis is false if P's exact sentences are not more than S's.
Every decision is made under both readings; a decision that strict would reverse is named, and the verdict's first line says so.
The replay (P on stage 3's W texts against stage 3's S answers) and the repeats R, R3 are reported and decide nothing.
Refusals: 2 clingo missing; 3 package, call file or a stage 3 input not its pin; 5 a missing or incomplete input; 6 a complete block lacks
one of its calls; 7 the call file's pieces are not the splitter's, a split sentence lacks a piece answer, or P differs from S on an unsplit
sentence."""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "qread3s3"), str(HERE.parent / "qread3s2"), str(HERE.parent / "qread2"),
                str(HERE.parent / "kit40")]
try:
    import clingo  # noqa: F401
except ImportError:
    sys.stderr.write("refused: clingo cannot be imported\n")
    sys.exit(2)
import s4_common as S4  # noqa: E402
import score_s2 as SC  # noqa: E402
from run_qread2 import complete  # noqa: E402

C, S3, SP = S4.C, S4.S3, S4.SP
CELLS = {"W.L10+L20": ("L10", "L20"), "W.L40": ("L40",)}
READINGS = ("lenient", "strict")
ARMS = ("S", "P")


def refuse(code, why):
    sys.stderr.write(f"refused: {why}\n")
    sys.exit(code)


def need(path):
    p = Path(path)
    if not p.is_file():
        refuse(5, f"missing input: {p.name}")
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]


def answers(run_dir, block):
    """(answers by call id of the complete attempt or None, number of void attempts)"""
    tried = sorted(Path(run_dir).glob(f"{block}.*.jsonl"))
    done = [p for p in tried if complete(p)]
    if not done:
        return None, len(tried)
    return {r["id"]: r for r in need(done[0]) if r.get("kind") == "answer"}, len(tried) - 1


def inputs(d, pinned=False):
    worlds = {w["id"]: w for w in need(d / "worlds.jsonl")}
    texts = {t["id"]: t for t in need(d / "texts_W.jsonl")}
    if pinned:
        for name in ("worlds", "texts_W", "audit"):
            if C.sha256(d / f"{name}.jsonl") != S4.S3_PINS[name]:
                refuse(3, f"stage 3's {name}.jsonl is not its pin")
    if set(texts) == set(worlds) and not (d / "failed_W.jsonl").exists():
        failed = []
    else:
        failed = need(d / "failed_W.jsonl")
    lost = set(worlds) - set(texts) - {f["id"] for f in failed}
    if lost:
        refuse(5, f"{len(lost)} W worlds are neither written nor failed")
    audit = {a["id"]: a["audit"] for a in need(d / "audit.jsonl") if a["writer"] == "W"}
    if any(w not in audit for w in texts):
        refuse(5, "a W text has no audit verdict")
    deciding = {w for w in texts if audit[w] == "pass"}
    excluded = {r: C.PER_RUNG - sum(1 for w in deciding if worlds[w]["rung"] == r) for r in C.RUNGS}
    reasons = dict(sorted(Counter([f["why"] for f in failed] + [f"audit {a}" for w, a in audit.items() if a != "pass"]).items()))
    return worlds, texts, deciding, {"excluded_of_80": excluded, "reasons": reasons,
                                     "measurable": {r: excluded[r] <= SC.MAX_EXCLUDED * C.PER_RUNG for r in C.RUNGS}}


def table(calls, got, writer, s_source):
    """{item: {'S': {i: line}, 'P': {i: {j: line}}}} for one writer; s_source gives S's answers by call id"""
    out = {}
    for r in calls:
        if r["block"] in ("pilot", "R", "R3") or r["writer"] != writer or r["arm"] != "P":
            continue
        if got[r["block"]] is None:
            continue
        a = got[r["block"]].get(r["id"])
        if a is None:
            refuse(6, f"block {r['block']} is complete but lacks call {r['id']}")
        out.setdefault(r["item"], {"S": {}, "P": {}})["P"].setdefault(r["members"][0], {})[r["piece"]] = S3.lines_of(a["tuned"]).get(1, "")
    for (item, i), line in s_source.items():
        out.setdefault(item, {"S": {}, "P": {}})["S"][i] = line
    return out


def check_pieces(calls, texts, writer):
    """exit 7 unless every P call's piece count is the splitter's and every split sentence has one call per piece"""
    seen = Counter()
    for r in calls:
        if r["block"] in ("pilot", "R", "R3") or r["writer"] != writer or r["arm"] != "P":
            continue
        t = texts.get(r["item"])
        if t is None or len(SP.split(t["sentences"][r["members"][0] - 1]["text"])) != r["pieces"]:
            refuse(7, f"the call file's pieces are not the splitter's ({r['id']})")
        seen[(r["item"], r["members"][0])] += 1
    for wid, t in texts.items():
        for i, s in enumerate(t["sentences"], 1):
            n = len(SP.split(s["text"]))
            if seen[(wid, i)] != (n if n > 1 else 0):
                refuse(7, f"{writer} {wid} sentence {i}: {seen[(wid, i)]} piece calls for {n} pieces")


def line_of(x, arm, i, n_pieces, lenient):
    """(line text, copies removed) of sentence i"""
    if arm == "S" or n_pieces == 1:
        return S4.make_line([x["S"][i]], lenient)
    ps = x["P"].get(i, {})
    if sorted(ps) != list(range(1, n_pieces + 1)):
        refuse(7, f"a split sentence lacks a piece answer (sentence {i})")
    return S4.make_line([ps[j] for j in range(1, n_pieces + 1)], lenient)


def score_side(pkg, worlds, texts, deciding, excl, tab, arms):
    """records per reading and arm: items (score_s2.item + dup count) and sentences (class, rules, exact, left out, too many, copies)"""
    recs = {rd: {a: {} for a in arms} for rd in READINGS}
    sents = {rd: {a: [] for a in arms} for rd in READINGS}
    for wid, t in sorted(texts.items()):
        x = tab.get(wid)
        if x is None:
            refuse(5, f"no answers for {wid}")
        for rd in READINGS:
            for arm in arms:
                lines, removed = [], 0
                for i, s in enumerate(t["sentences"], 1):
                    pieces, fired = SP.split_traced(s["text"])
                    if i not in x["S"]:
                        refuse(6, f"no S answer for {wid} sentence {i}")
                    line, rm = line_of(x, arm, i, len(pieces), rd == "lenient")
                    if arm == "P" and len(pieces) == 1 and line != line_of(x, "S", i, 1, rd == "lenient")[0]:
                        refuse(7, f"P differs from S on an unsplit sentence ({wid} {i})")
                    lines.append(line)
                    removed += rm
                    got, want = Counter(S4.atoms(line)), Counter(dict(S3.gold_reading(s["facts"])))
                    sents[rd][arm].append({"item": wid, "i": i, "rung": t["rung"], "facts": len(s["facts"]), "deciding": wid in deciding,
                                           "class": S4.sentence_class(s["facts"], pieces), "rules": fired,
                                           "exact": S3.reading(line) == S3.gold_reading(s["facts"]),
                                           "left_out": sum((want - got).values()), "too_many": sum((got - want).values()), "copies": rm})
                rec = SC.item(pkg, worlds[wid], t, {"tuned": S3.assemble(lines)})
                rec["copies_removed"] = removed
                recs[rd][arm][wid] = rec
    return recs, sents


def cell_label(e, n, measurable):
    if not measurable:
        return "not measurable"
    if n < S4.MIN_N:
        return "undetermined"
    return SC.reading(e, n)


def decisions(recs, sents, worlds, deciding, excl, arms):
    out = {}
    dec = sorted(deciding)
    for rd in READINGS:
        r = recs[rd]
        res = {"cells": {}, "E2": {}}
        for arm in arms:
            cs = {}
            for name, rungs in CELLS.items():
                keys = [k for k in dec if worlds[k]["rung"] in rungs]
                e = sum(r[arm][k]["exact"] for k in keys)
                cs[name] = {"exact": e, "n": len(keys), "bar": SC.bar(len(keys)),
                            "reading": cell_label(e, len(keys), all(excl["measurable"][x] for x in rungs))}
            labs = [c["reading"] for c in cs.values()]
            res["cells"][arm] = cs
            res["E2"][arm] = ("reads" if all(v == "reads" for v in labs) else
                              "undetermined" if all(v in ("reads", "undetermined", "not measurable") for v in labs) else "does not read")
        if set(arms) == {"S", "P"}:
            po = sum(1 for k in dec if r["P"][k]["exact"] and not r["S"][k]["exact"])
            so = sum(1 for k in dec if r["S"][k]["exact"] and not r["P"][k]["exact"])
            p = SC.mcnemar(po, so)
            res["E1"] = {"n": len(dec), "P": sum(r["P"][k]["exact"] for k in dec), "S": sum(r["S"][k]["exact"] for k in dec),
                         "P_only": po, "S_only": so, "p": p,
                         "result": "helps" if p < 0.05 and po > so else "hurts" if p < 0.05 and so > po else "no difference shown"}
            full = {a: [x for x in sents[rd][a] if x["deciding"] and x["class"] == "fully split"] for a in arms}
            pe, se = sum(x["exact"] for x in full["P"]), sum(x["exact"] for x in full["S"])
            res["falsifier_2"] = {"fully_split_sentences": len(full["P"]), "P_exact": pe, "S_exact": se,
                                  "hypothesis": "false (P not above S on fully split sentences)" if pe <= se else "not falsified"}
            two = [x for x in sents[rd]["P"] if x["deciding"] and x["class"] == "fully split" and x["facts"] == 2]
            one = [x for x in sents[rd]["P"] if x["deciding"] and x["facts"] == 1]
            r2, r1 = (sum(x["exact"] for x in two) / len(two) if two else None), (sum(x["exact"] for x in one) / len(one) if one else None)
            res["falsifier_3"] = {"P_fully_split_two_fact": f"{sum(x['exact'] for x in two)}/{len(two)}",
                                  "P_one_fact": f"{sum(x['exact'] for x in one)}/{len(one)}",
                                  "points_to_wording": (r2 is not None and r1 is not None and r2 < 0.95 and r1 >= 0.99)}
            res["reading"] = named_reading(res["E1"]["result"], res["E2"]["P"], res["E2"]["S"])
        out[rd] = res
    return out


def named_reading(e1, e2p, e2s):
    """the prereg's table: every combination of E1 and P's E2 (S's E2 names whether stage 3's gap reproduced)"""
    gap = {"reads": "the gap did not reproduce", "does not read": "the gap reproduced"}.get(e2s, f"whether the gap reproduced is {e2s}")
    undec = e2p in ("undetermined", "not measurable")
    if e1 == "helps":
        if e2p == "reads":
            return ("the 1.7B gap on W was the number of facts per call" +
                    (" (S reads the new draw as well: the gap did not reproduce, and splitting still adds items)" if e2s == "reads" else ""),
                    "the user's decision; (a) is not needed for this gap")
        if undec:
            return ("splitting helps; whether it reaches the bar cannot be decided on this draw", "the user decides between a new draw and (a)")
        return ("splitting helps, but not enough", "(a) comes next, with its own prereg")
    if e1 == "no difference shown":
        if e2p == "reads":
            return (("the gap did not reproduce on the new draw; this draw cannot say whether splitting is needed" if e2s == "reads" else
                     "P reads and S does not, but the difference is not shown"), "the user's decision")
        if undec:
            return ("no help shown, and the bar cannot be decided", "(a) comes next; the undecided bar is named")
        return ("falsified: splitting does not help 1.7B on W", "(a) comes next, with its own prereg")
    if e2p == "reads":
        return (f"splitting costs items, yet P still reads; {gap}; splitting is not adopted", "the user's decision")
    if undec:
        return ("harmful; the bar cannot be decided", "(a) comes next; the undecided bar is named")
    return ("falsified, and harmful: splitting makes 1.7B worse on W", "(a) comes next, with its own prereg")


def reversals(dec):
    """the decisions strict would reverse against lenient (of record)"""
    a, b = dec["lenient"], dec["strict"]
    out = []
    for key, x, y in (("E1", a.get("E1", {}).get("result"), b.get("E1", {}).get("result")),
                      ("E2 P", a["E2"].get("P"), b["E2"].get("P")), ("E2 S", a["E2"].get("S"), b["E2"].get("S")),
                      ("falsifier 2", a.get("falsifier_2", {}).get("hypothesis"), b.get("falsifier_2", {}).get("hypothesis"))):
        if x != y:
            out.append({"decision": key, "lenient": x, "strict": y})
    return out


def lenient_only(recs, sents, deciding, arms):
    out = {}
    for arm in arms:
        it = sum(1 for k in sorted(deciding) if recs["lenient"][arm][k]["exact"] and not recs["strict"][arm][k]["exact"])
        se = sum(1 for x, y in zip(sents["lenient"][arm], sents["strict"][arm]) if x["deciding"] and x["exact"] and not y["exact"])
        cp = sum(x["copies"] for x in sents["lenient"][arm] if x["deciding"])
        out[arm] = {"items_exact_only_lenient": it, "sentences_exact_only_lenient": se, "copies_removed": cp}
    return out


def by_class(sents, arms):
    out = {}
    for rd in READINGS:
        for arm in arms:
            k = {}
            for x in sents[rd][arm]:
                if not x["deciding"]:
                    continue
                c = k.setdefault(f"{x['rung']}.{x['facts']}.{x['class']}", Counter())
                c["n"] += 1
                c["exact"] += x["exact"]
                c["left_out"] += x["left_out"]
                c["too_many"] += x["too_many"]
                c["copies"] += x["copies"]
            out[f"{rd}.{arm}"] = {key: dict(sorted(v.items())) for key, v in sorted(k.items())}
    return out


def by_rule(sents, arms):
    out = {}
    for arm in arms:
        k = Counter()
        for x in sents["lenient"][arm]:
            if x["deciding"]:
                for r in x["rules"]:
                    k[f"{r}.n"] += 1
                    k[f"{r}.exact"] += x["exact"]
        out[arm] = {r: f"{k[f'{r}.exact']}/{k[f'{r}.n']}" for r in SP.RULES}
    return out


def rates(sents, arms):
    out = {}
    for rd in READINGS:
        for arm in arms:
            for r in (*C.RUNGS, "all"):
                xs = [x for x in sents[rd][arm] if x["deciding"] and (r == "all" or x["rung"] == r)]
                e = sum(x["exact"] for x in xs)
                out[f"{rd}.{arm}.{r}"] = {"exact": e, "n": len(xs), "rate": round(e / len(xs), 4) if xs else None,
                                          "left_out": sum(x["left_out"] for x in xs), "too_many": sum(x["too_many"] for x in xs)}
    return out


def cost(got):
    out = {}
    for b, ans in got.items():
        c = out.setdefault(b.split(".")[0] + ("" if b.count(".") < 2 else "." + b.split(".")[1]),
                           {"calls": 0, "wall_s": 0.0, "prompt_tokens": 0, "completion_tokens": 0})
        for a in (ans or {}).values():
            u = a.get("usage") or {}
            c["calls"] += 1
            c["wall_s"] = round(c["wall_s"] + a.get("wall_s", 0.0), 2)
            c["prompt_tokens"] += u.get("prompt_tokens", 0) or 0
            c["completion_tokens"] += u.get("completion_tokens", 0) or 0
    return out


def main():
    if len(sys.argv) != 8:
        refuse(5, "usage: score_s4.py PKG TEXTS_DIR CALLS CALLS_SHA256 RUN_DIR S3_TEXTS_DIR S3_RUN_DIR")
    pkg = C.load_pkg(sys.argv[1])
    d, calls_path, sha, run, d3, run3 = Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4], Path(sys.argv[5]), Path(sys.argv[6]), Path(sys.argv[7])
    if not calls_path.is_file():
        refuse(5, f"missing input: {calls_path.name}")
    if C.sha256(calls_path) != sha:
        refuse(3, "the call file is not its pin")
    for p in (run, run3):
        if not p.is_dir():
            refuse(5, f"missing run directory: {p.name}")
    worlds, texts, deciding, excl = inputs(d)
    worlds3, texts3, deciding3, excl3 = inputs(d3, pinned=True)
    calls = need(calls_path)
    check_pieces(calls, texts, "W")
    check_pieces(calls, texts3, "W3")
    got, voids = {}, {}
    for b in S4.blocks():
        got[b], voids[b] = answers(run, b)
    out = {"exclusions_W": excl, "voids": voids, "measured": {}}
    # new W: S from this run
    s_new, s_new_tuned = {}, {}
    s_ok = all(got[f"S.W.{r}"] is not None for r in C.RUNGS)
    p_ok = all(got[f"P.W.{r}"] is not None for r in C.RUNGS)
    out["measured"] = {"S": s_ok, "P": p_ok and s_ok}
    if s_ok:
        for r in calls:
            if r["block"].startswith("S.W."):
                a = got[r["block"]].get(r["id"])
                if a is None:
                    refuse(6, f"block {r['block']} is complete but lacks call {r['id']}")
                s_new[(r["item"], r["members"][0])] = S3.lines_of(a["tuned"]).get(1, "")
                s_new_tuned[r["id"]] = a["tuned"]
        arms = ("S", "P") if p_ok else ("S",)
        tab = table(calls, got, "W", s_new)
        recs, sents = score_side(pkg, worlds, texts, deciding, excl, tab, arms)
        dec = decisions(recs, sents, worlds, deciding, excl, arms)
        rev = reversals(dec) if p_ok else []
        out["new_W"] = {"decisions": dec, "strict_reverses": rev, "lenient_only": lenient_only(recs, sents, deciding, arms),
                        "by_class": by_class(sents, arms), "by_rule": by_rule(sents, arms), "rates": rates(sents, arms),
                        "excluded_W_worlds": {f"{rd}.{a}": SC.summary([recs[rd][a][w] for w in sorted(set(texts) - deciding)])
                                              for rd in READINGS for a in arms},
                        "by_rung": {f"{rd}.{a}.{r}": SC.summary([recs[rd][a][w] for w in sorted(deciding) if worlds[w]["rung"] == r])
                                    for rd in READINGS for a in arms for r in C.RUNGS}}
        if p_ok:
            first = dec["lenient"]["reading"]
            out["verdict"] = ([f"STRICT WOULD REVERSE: {', '.join(x['decision'] for x in rev)} (both readings reported below)"] if rev else []) + \
                [f"E1 {dec['lenient']['E1']['result']}; E2 P {dec['lenient']['E2']['P']}; E2 S {dec['lenient']['E2']['S']}; "
                 f"falsifier 2: {dec['lenient']['falsifier_2']['hypothesis']}", f"reading: {first[0]}", f"next step: {first[1]}"]
    # the replay on stage 3's W: S from stage 3's run (pinned files), P from this run
    if all(got[f"P.W3.{r}"] is not None for r in C.RUNGS):
        s3, s3_tuned = {}, {}
        for r in C.RUNGS:
            f = run3 / f"S.W.{r}.1.jsonl"
            if not f.is_file():
                refuse(5, f"missing input: {f.name}")
            if C.sha256(f) != S4.S3_PINS[f.name]:
                refuse(3, f"stage 3's {f.name} is not its pin")
            for a in need(f):
                if a.get("kind") == "answer":
                    _, _, item, i = a["id"].split("|")
                    s3[(item, int(i))] = S3.lines_of(a["tuned"]).get(1, "")
                    s3_tuned[a["id"]] = a["tuned"]
        tab3 = table(calls, got, "W3", s3)
        recs3, sents3 = score_side(pkg, worlds3, texts3, deciding3, excl3, tab3, ARMS)
        dec3 = decisions(recs3, sents3, worlds3, deciding3, excl3, ARMS)
        out["replay_stage3_W"] = {"decides": "nothing", "decisions": dec3, "strict_reverses": reversals(dec3),
                                  "lenient_only": lenient_only(recs3, sents3, deciding3, ARMS), "by_class": by_class(sents3, ARMS),
                                  "by_rule": by_rule(sents3, ARMS), "rates": rates(sents3, ARMS)}
        rep3 = got["R3"]
        if rep3 is not None:
            out["repeat_R3_vs_stage3"] = {"n": len(rep3), "identical": sum(1 for cid, a in rep3.items() if s3_tuned.get(cid) == a["tuned"])}
    rep = got["R"]
    if rep is not None and s_ok:
        out["repeat_R"] = {"n": len(rep), "identical": sum(1 for cid, a in rep.items() if s_new_tuned.get(cid) == a["tuned"])}
    out["cost"] = cost(got)
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
