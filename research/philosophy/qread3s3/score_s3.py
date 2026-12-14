"""qread3 stage 3 scorer (PREREG_qread3_stage3). No model. Deterministic: the same inputs give the same bytes.

usage: score_s3.py PKG_1_2_0.py TEXTS_DIR CALLS_S3.jsonl CALLS_SHA256 NAME=RUN_DIR [NAME=RUN_DIR ...]
TEXTS_DIR holds worlds.jsonl, texts_T.jsonl, texts_W.jsonl, audit.jsonl and failed_W.jsonl. Every one must exist, except failed_W.jsonl
when texts_W.jsonl has a text for every world; a missing file is refused, never read as empty (stage 2's scorer trap, RESULTS_qread3s2).

Per reader and arm (s3_common): the answer of each item is A's reply, or the lines of S, V or C put together by code (s3_common.assemble);
V and C vote per sentence (s3_common.vote). Exact item and right verdict as in stage 2 (score_s2.item, unchanged).
Deciding items: T all; W those that passed the code check and the audit. A W cell is "not measurable" if more than 20 % of the worlds of
one of its rungs are excluded, "undetermined" if it has fewer than MIN_N deciding items; otherwise reads >= ceil(0.85 n), fails < 0.50 n,
partly between.
E1 per reader: S, V, C each against A, exact McNemar on all deciding items, Holm over the measured arms; "helps"/"hurts" at adjusted p < 0.05.
E2 per reader and arm: "reads" if all four cells read; "undetermined" if the cells that do not read are all undetermined or not
measurable; else "does not read".
E3 per reader: C vs S ("the vote"), V vs C ("the window"); "undetermined" below 10 discordant pairs.
Masking (V, C): the members alone, coverage, unanimous wrong, agreement, flips against S, the fallback's rescues; a voted sentence that is
right while no member is right, or more voted-right sentences than covered ones, is a bug and refused (exit 7).
Refusals: 2 clingo missing; 3 package or call file not its pin; 5 a missing or incomplete input; 6 a complete block lacks one of its calls;
7 a vote check failed."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "qread3s2"), str(HERE.parent / "qread2"), str(HERE.parent / "kit40")]
try:
    import clingo  # noqa: F401
except ImportError:
    sys.stderr.write("refused: clingo cannot be imported\n")
    sys.exit(2)
import s3_common as S3  # noqa: E402
import score_s2 as SC  # noqa: E402  (item, summary, bar, reading, mcnemar; its rows() is not used)
from run_qread2 import complete  # noqa: E402

C = S3.C
CELLS = {"T.L10+L20": ("T", ("L10", "L20")), "W.L10+L20": ("W", ("L10", "L20")), "T.L40": ("T", ("L40",)), "W.L40": ("W", ("L40",))}
MIN_DISCORDANT = 10
# every masking count is reported, zeros included (a Counter sum would drop them)
MASK_KEYS = ("sentences", "items", "voted_right", "coverage", "unanimous_wrong", "all_agree", "exactly_two_agree", "all_differ",
             "fallback_rescued", "vote_wrong_member_right", "wrong_to_right_vs_S", "right_to_wrong_vs_S",
             *(f"member_{j}_right" for j in range(3)), *(f"member_{j}_items_exact" for j in range(3)))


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


def inputs(d):
    worlds = {w["id"]: w for w in need(d / "worlds.jsonl")}
    texts = {b: {t["id"]: t for t in need(d / f"texts_{b}.jsonl")} for b in S3.WRITERS}
    if set(texts["T"]) != set(worlds):
        refuse(5, "texts_T.jsonl does not hold every world")
    if set(texts["W"]) == set(worlds) and not (d / "failed_W.jsonl").exists():
        failed = []
    else:
        failed = need(d / "failed_W.jsonl")
    lost = set(worlds) - set(texts["W"]) - {f["id"] for f in failed}
    if lost:
        refuse(5, f"{len(lost)} W worlds are neither written nor failed")
    audit = {(a["writer"], a["id"]): a["audit"] for a in need(d / "audit.jsonl")}
    if any(("W", w) not in audit for w in texts["W"]):
        refuse(5, "a W text has no audit verdict")
    deciding = {"T": set(texts["T"]), "W": {w for w in texts["W"] if audit[("W", w)] == "pass"}}
    excluded = {r: 80 - sum(1 for w in deciding["W"] if worlds[w]["rung"] == r) for r in C.RUNGS}
    reasons = dict(sorted(Counter([f["why"] for f in failed] + [f"audit {a}" for (b, _), a in audit.items() if b == "W" and a != "pass"]).items()))
    return worlds, texts, deciding, {"excluded_of_80": excluded, "reasons": reasons,
                                     "measurable": {r: excluded[r] <= SC.MAX_EXCLUDED * C.PER_RUNG for r in C.RUNGS}}


def readings(calls, got):
    """per (writer, item): {'A': reply or None, 'S': {i: line}, 'V': {i: [line at pos 1, 2, 3]}, 'C': {i: [o0, o1, o2]}}; the arms whose
    blocks all have a complete attempt"""
    out, missing = {}, set()
    for r in calls:
        b = r["block"]
        if b in ("pilot", "R"):
            continue
        arm = b.split(".")[0]
        if got[b] is None:
            missing.add(arm)
            continue
        a = got[b].get(r["id"])
        if a is None:
            refuse(6, f"block {b} is complete but lacks call {r['id']}")
        x = out.setdefault((r["writer"], r["item"]), {"A": None, "S": {}, "V": {}, "C": {}})
        lines = S3.lines_of(a["tuned"])
        if arm == "A":
            x["A"] = a
        elif arm == "S":
            x["S"][r["members"][0]] = lines.get(1, "")
        elif arm == "V":
            for p, i in enumerate(r["members"]):
                x["V"].setdefault(i, [None] * S3.WINDOW)[p] = lines.get(p + 1, "")
        else:
            x["C"].setdefault(r["members"][0], [None] * S3.WINDOW)[int(arm[1])] = lines.get(1, "")
    measured = {"A": "A" not in missing, "S": "S" not in missing, "V": "V" not in missing,
                "C": not ({"S", "C1", "C2"} & missing)}
    return out, measured


def members_of(x, arm, i):
    """the three line texts of sentence i: V positions 1-3; C orders o0 (S's line), o1, o2"""
    if arm == "V":
        return x["V"][i]
    return [x["S"][i]] + x["C"][i][1:]


def chosen(x, arm, i):
    m = members_of(x, arm, i)
    return m[S3.vote([S3.reading(v) for v in m], 1 if arm == "V" else 0)]


def cell_label(e, n, measurable=True):
    if not measurable:
        return "not measurable"
    if n < S3.MIN_N:
        return "undetermined"
    return SC.reading(e, n)


def score_reader(pkg, worlds, texts, deciding, excl, calls, run):
    got, voids = {}, {}
    for b in S3.blocks():
        got[b], voids[b] = answers(run, b)
    tab, measured = readings(calls, got)
    recs = {}
    for arm in S3.ARMS:
        if not measured[arm]:
            continue
        recs[arm] = {}
        for w in S3.WRITERS:
            for wid, t in texts[w].items():
                x = tab[(w, wid)]
                n = len(t["sentences"])
                if arm == "A":
                    ans = x["A"]
                elif arm == "S":
                    ans = {"tuned": S3.assemble([x["S"][i] for i in range(1, n + 1)])}
                else:
                    ans = {"tuned": S3.assemble([chosen(x, arm, i) for i in range(1, n + 1)])}
                recs[arm][(w, wid)] = SC.item(pkg, worlds[wid], t, ans)
    dec = [(w, i) for w in S3.WRITERS for i in sorted(deciding[w])]

    def cells(arm):
        out = {}
        for name, (w, rungs) in CELLS.items():
            keys = [(w, i) for i in sorted(deciding[w]) if worlds[i]["rung"] in rungs]
            e = sum(recs[arm][k]["exact"] for k in keys)
            ok = w == "T" or all(excl["measurable"][r] for r in rungs)
            out[name] = {"exact": e, "n": len(keys), "bar": SC.bar(len(keys)), "reading": cell_label(e, len(keys), ok)}
        return out

    res = {"voids": voids, "measured": measured, "arms": {}}
    e2 = {}
    for arm in recs:
        cs = cells(arm)
        labs = [c["reading"] for c in cs.values()]
        e2[arm] = ("reads" if all(v == "reads" for v in labs) else
                   "undetermined" if all(v in ("reads", "undetermined", "not measurable") for v in labs) else "does not read")
        by = {f"{w}.{r}": SC.summary([recs[arm][(w, i)] for i in sorted(deciding[w]) if worlds[i]["rung"] == r])
              for w in S3.WRITERS for r in C.RUNGS}
        ex = SC.summary([recs[arm][("W", i)] for i in sorted(set(texts["W"]) - deciding["W"])])
        res["arms"][arm] = {"cells": cs, "E2": e2[arm], "by_writer_rung": by, "excluded_W_worlds": ex}

    def pair(x, y):
        xo = sum(1 for k in dec if recs[x][k]["exact"] and not recs[y][k]["exact"])
        yo = sum(1 for k in dec if recs[y][k]["exact"] and not recs[x][k]["exact"])
        return {"n": len(dec), x: sum(recs[x][k]["exact"] for k in dec), y: sum(recs[y][k]["exact"] for k in dec),
                f"{x}_only": xo, f"{y}_only": yo, "p": SC.mcnemar(xo, yo)}

    e1 = {}
    if "A" in recs:
        tests = {arm: pair(arm, "A") for arm in ("S", "V", "C") if arm in recs}
        adj = S3.holm({a: t["p"] for a, t in tests.items()})
        for a, t in tests.items():
            t["p_holm"] = adj[a]
            t["result"] = ("helps" if adj[a] < 0.05 and t[f"{a}_only"] > t["A_only"] else
                           "hurts" if adj[a] < 0.05 and t["A_only"] > t[f"{a}_only"] else "no difference shown")
        e1 = tests
    e3 = {}
    for name, x, y in (("the vote (C vs S)", "C", "S"), ("the window (V vs C)", "V", "C")):
        if x in recs and y in recs:
            t = pair(x, y)
            d = t[f"{x}_only"] + t[f"{y}_only"]
            t["result"] = ("undetermined (fewer than 10 discordant pairs)" if d < MIN_DISCORDANT else
                           f"{x} above {y}" if t["p"] < 0.05 and t[f"{x}_only"] > t[f"{y}_only"] else
                           f"{x} below {y}" if t["p"] < 0.05 else "not shown")
            e3[name] = t
    res["E1"], res["E3"] = e1, e3
    res["masking"] = {arm: masking(arm, worlds, texts, deciding, tab, "S" in recs) for arm in ("V", "C") if arm in recs}
    if "A" in recs:
        res["A_by_position_quarter"] = quarters(worlds, texts, deciding, tab)
        rep = got["R"]
        res["repeat"] = None if rep is None else {"n": len(rep), "identical": sum(1 for (w, i), x in tab.items()
                                                  if x["A"] and x["A"]["id"] in rep and rep[x["A"]["id"]]["tuned"] == x["A"]["tuned"])}
    res["cost"] = cost(run, got)
    return res


def masking(arm, worlds, texts, deciding, tab, has_s=True):
    """the vote's counts per writer and rung; without S (no complete attempt) the flips against S are None, not zero"""
    out = {}
    for w in S3.WRITERS:
        for r in (*C.RUNGS, "all"):
            k = Counter()
            members_exact = Counter()
            for wid in sorted(deciding[w]):
                if r != "all" and worlds[wid]["rung"] != r:
                    continue
                x, t = tab[(w, wid)], texts[w][wid]
                item_ok = [True] * S3.WINDOW
                for i, s in enumerate(t["sentences"], 1):
                    g = S3.gold_reading(s["facts"])
                    m = [S3.reading(v) for v in members_of(x, arm, i)]
                    v = S3.reading(chosen(x, arm, i))
                    right = [mm == g for mm in m]
                    item_ok = [a and b for a, b in zip(item_ok, right)]
                    s_right = has_s and S3.reading(x["S"][i]) == g
                    k["sentences"] += 1
                    k["voted_right"] += v == g
                    k["coverage"] += any(right)
                    k["unanimous_wrong"] += m[0] == m[1] == m[2] and m[0] != g
                    k["all_agree"] += m[0] == m[1] == m[2]
                    k["exactly_two_agree"] += len(set(m)) == 2
                    k["all_differ"] += len(set(m)) == 3
                    k["fallback_rescued"] += len(set(m)) == 3 and v == g
                    k["vote_wrong_member_right"] += v != g and any(right)
                    k["wrong_to_right_vs_S"] += v == g and not s_right
                    k["right_to_wrong_vs_S"] += v != g and s_right
                    for j in range(S3.WINDOW):
                        k[f"member_{j}_right"] += right[j]
                    if v == g and not any(right):
                        refuse(7, f"{arm}: a voted sentence is right while no member is ({w}|{wid}|{i})")
                for j in range(S3.WINDOW):
                    members_exact[f"member_{j}_items_exact"] += item_ok[j]
                k["items"] += 1
            if k["voted_right"] > k["coverage"]:
                refuse(7, f"{arm}: more voted-right sentences than covered ones")
            counts = {key: 0 for key in MASK_KEYS} | dict(k) | dict(members_exact)
            if not has_s:
                counts |= {"wrong_to_right_vs_S": None, "right_to_wrong_vs_S": None}
            harmful = k["right_to_wrong_vs_S"] > k["wrong_to_right_vs_S"] if has_s else None
            out[f"{w}.{r}"] = dict(sorted(counts.items())) | {"harmful": harmful}
    pooled = {}
    for w in S3.WRITERS:
        for a, v in out[f"{w}.all"].items():
            if a != "harmful":
                pooled[a] = None if v is None else pooled.get(a, 0) + v
    out["pooled"] = dict(sorted(pooled.items())) | {"harmful": None if not has_s else pooled["right_to_wrong_vs_S"] > pooled["wrong_to_right_vs_S"]}
    return out


def quarters(worlds, texts, deciding, tab):
    out = {}
    for w in S3.WRITERS:
        for r in C.RUNGS:
            q, n = Counter(), Counter()
            for wid in sorted(deciding[w]):
                if worlds[wid]["rung"] != r:
                    continue
                x, t = tab[(w, wid)], texts[w][wid]
                lines = S3.lines_of(x["A"]["tuned"]) if x["A"] else {}
                k = len(t["sentences"])
                for i, s in enumerate(t["sentences"], 1):
                    b = min(3, 4 * (i - 1) // k)
                    n[b] += 1
                    q[b] += S3.reading(lines.get(i, "")) == S3.gold_reading(s["facts"])
            out[f"{w}.{r}"] = [f"{q[b]}/{n[b]}" for b in range(4)]
    return out


def cost(run, got):
    out = {}
    for b, ans in got.items():
        arm = b.split(".")[0]
        c = out.setdefault(arm, {"calls": 0, "wall_s": 0.0, "prompt_tokens": 0, "completion_tokens": 0})
        for a in (ans or {}).values():
            u = a.get("usage") or {}
            c["calls"] += 1
            c["wall_s"] = round(c["wall_s"] + a.get("wall_s", 0.0), 2)
            c["prompt_tokens"] += u.get("prompt_tokens", 0) or 0
            c["completion_tokens"] += u.get("completion_tokens", 0) or 0
    return out


def main():
    if len(sys.argv) < 6:
        refuse(5, "usage: score_s3.py PKG TEXTS_DIR CALLS CALLS_SHA256 NAME=RUN_DIR ...")
    pkg = C.load_pkg(sys.argv[1])
    d, calls_path, sha = Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
    if not calls_path.is_file():
        refuse(5, f"missing input: {calls_path.name}")
    if C.sha256(calls_path) != sha:
        refuse(3, "the call file is not its pin")
    readers = dict(a.split("=", 1) for a in sys.argv[5:])
    for name, run in readers.items():
        if not Path(run).is_dir():
            refuse(5, f"missing run directory of {name}")
    worlds, texts, deciding, excl = inputs(d)
    calls = need(calls_path)
    out = {"exclusions_W": excl, "readers": {}}
    for name, run in sorted(readers.items()):
        out["readers"][name] = score_reader(pkg, worlds, texts, deciding, excl, calls, run)
    out["decision"] = {name: {"E1": {a: t["result"] for a, t in r["E1"].items()}, "E2": {a: x["E2"] for a, x in r["arms"].items()},
                              "E3": {k: t["result"] for k, t in r["E3"].items()},
                              "harmful_vote": {a: m["pooled"]["harmful"] for a, m in r["masking"].items()}}
                       for name, r in out["readers"].items()}
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
