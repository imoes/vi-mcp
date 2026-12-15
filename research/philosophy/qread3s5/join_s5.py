"""qread3 stage 5, Amendment 3: the mechanical joiner. Code only; calls no model.

The user's decision of 2026-12-14 ("5b": a mechanical joiner by code) replaces the Q3 writing of Amendments 1 and 2 as the way to the frozen
share floors (s5_common.shares_hold, unchanged). It joins checked, audited sentences of the SAME world text into sentences with more facts:
  join "12": a one-fact sentence and the nearest two-fact sentence of its text  -> one three-fact sentence
  join "11": a one-fact sentence and the nearest other one-fact sentence        -> one two-fact sentence
The joined text is the earlier sentence without its final period, CONNECTIVE, then the later sentence with its first word lower-cased when
that word is a plain capitalised word (^[A-Z][a-z]+$). Its gold line is the earlier sentence's facts, then the later one's (writer order).
It takes the earlier sentence's place; the later sentence is removed. A joined sentence is never a part of a further join. A join is made
only if the whole world text still passes stage 2's code check (C.check_text: every fact exactly once, one to three per sentence, every
name of a fact said and no other); otherwise the next candidate of that text is tried, and the refusal is counted.

Which joins (deterministic, no choice left):
  Tq  units Q, Q3, K (audited, code-checked), visited round-robin in a seeded order (JOIN_SEED). While the three-fact floor is missed,
      each step makes one "12" join in the next unit that has one; once it holds and the two-or-three floor is still missed, each step
      makes one "11" join (a "12" join where no "11" join is left anywhere). After every join the arm's rows are deduplicated as the kit
      build does (build_kit_s5.dedup) and both floors are tested; the joining stops at the first join after which both hold.
  Tw  Tq's joined units unchanged, plus Wspent; the same rule, joining only in Wspent units (their own seeded order), until Tw holds.
  Tn  the control: the same units as Tq, not joined. It misses the floors by construction and decides nothing.
If no join is left while a floor is still missed, the arm is refused (exit 3) with its counts.

usage:
  join_s5.py pool  PKG_1_2_0.py WORLDS_DIR WRITER_DIR S2_TEXTS_DIR S2_AUDIT S3_TEXTS_DIR S4_TEXTS_DIR
  join_s5.py build PKG_1_2_0.py CALLS_QREAD3.jsonl WORLDS_DIR WRITER_DIR S2_TEXTS_DIR S2_AUDIT S3_TEXTS_DIR S4_TEXTS_DIR RUNTIME_DIR
                   REVISION OUT_DIR
pool: the joiner on the pre-audit pool (Q and Q3 without Qwen4's audit, as pool_s5.py counts them). Reported; decides nothing.
build: the joiner on the audited texts (WRITER_DIR/audit_{Q,Q3}.jsonl), then the three kits kit_Tq, kit_Tw, kit_Tn with
  build_kit_s5.kit (rows, run.json, runtime files copied unchanged, train_s5.py), the joined texts (OUT_DIR/joined_<arm>.jsonl), the
  join log (OUT_DIR/join_log_<arm>.jsonl) and OUT_DIR/join_report.json. Refused (exit 3) as build_kit_s5.build refuses, and when an arm
  cannot reach its floors by joining. Exit 2: usage."""
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import s5_common as S5  # noqa: E402
import build_kit_s5 as BK  # noqa: E402

C = S5.C
CONNECTIVE = ", and "
JOIN_SEED = 51220
CONTROL_SEEDS = (44, 45, 46)
ARMS = ("Tq", "Tw", "Tn")
_FIRST = re.compile(r"\A([A-Z][a-z]+)(?![\w-])")
_TN, _T3, _TM = sum(S5.TEST_COUNTS.values()), S5.TEST_COUNTS[3], S5.TEST_COUNTS[2] + S5.TEST_COUNTS[3]


class Unreachable(Exception):
    pass


def join_text(a, b):
    """the joined sentence string, or None if `a` does not end in exactly one period"""
    if not a.endswith(".") or a.endswith(".."):
        return None
    m = _FIRST.match(b)
    if m:
        b = m.group(1).lower() + b[m.end():]
    return a[:-1] + CONNECTIVE + b


def join_at(sents, i, j):
    """the text with sentences i < j joined at i (None if the strings cannot be joined)"""
    t = join_text(sents[i]["text"], sents[j]["text"])
    if t is None:
        return None
    new = {"text": t, "facts": list(sents[i]["facts"]) + list(sents[j]["facts"]), "joined": True}
    return sents[:i] + [new] + sents[i + 1:j] + sents[j + 1:]


def candidates(sents, kind):
    """(i, j), i < j, in the order they are tried: every unjoined one-fact sentence in text order, each with its nearest unjoined partner
    (two facts for "12", one fact for "11"); between two partners at the same distance the later one"""
    need = {"12": 2, "11": 1}[kind]
    free = [k for k, s in enumerate(sents) if not s.get("joined")]
    for i in free:
        if len(sents[i]["facts"]) != 1:
            continue
        ps = [j for j in free if j != i and len(sents[j]["facts"]) == need]
        if ps:
            j = min(ps, key=lambda j: (abs(j - i), -j))
            yield (min(i, j), max(i, j))


def try_join(unit, kind, refused):
    """make the first allowed join of `kind` in `unit` (in place); the join's record, or None"""
    for i, j in candidates(unit["sentences"], kind):
        new = join_at(unit["sentences"], i, j)
        if new is None:
            refused["no final period"] += 1
            continue
        why = C.check_text(unit["world"], new)
        if why is not None:
            refused[why] += 1
            continue
        unit["sentences"] = new
        return {"source": unit["source"], "item": unit["id"], "kind": kind, "at": i + 1, "with": j + 1}
    return None


def floors(c):
    """(three-fact floor holds, two-or-three floor holds), the arithmetic of s5_common.shares_hold"""
    n = sum(c.values())
    three, multi = n > 0 and c[3] * _TN >= _T3 * n, n > 0 and (c[2] + c[3]) * _TN >= _TM * n
    assert (three and multi) == S5.shares_hold(c)
    return three, multi


def rows_of(units):
    return [{"source": u["source"], "item": u["id"], "i": i, "text": s["text"], "facts": s["facts"], "joined": bool(s.get("joined"))}
            for u in units for i, s in enumerate(u["sentences"], 1)]


def counts(units):
    return S5.fact_counts(BK.dedup(rows_of(units))[0])


def order(units, tag):
    keys = sorted(range(len(units)), key=lambda k: (units[k]["source"], units[k]["id"]))
    random.Random(f"{JOIN_SEED}:{tag}").shuffle(keys)
    return keys


def join_until(fixed, units, tag):
    """join inside `units` (in place) by the rule until the floors hold over fixed + units; (counts, log, refusals)"""
    seq, ptr, log, refused = order(units, tag), 0, [], Counter()
    while True:
        c = counts(fixed + units)
        three, multi = floors(c)
        if three and multi:
            return c, log, dict(refused)
        rec = None
        for kind in (("12",) if not three else ("11", "12")):
            for step in range(len(seq)):
                k = seq[(ptr + step) % len(seq)]
                rec = try_join(units[k], kind, refused)
                if rec:
                    ptr = (ptr + step + 1) % len(seq)
                    break
            if rec:
                break
        if rec is None:
            raise Unreachable(json.dumps({"tag": tag, "by_facts": c, "joins": len(log), "refused": dict(refused)}, sort_keys=True))
        log.append(rec | {"after": counts(fixed + units)} if len(log) % 50 == 49 else rec)


def copy_units(units):
    return [u | {"sentences": [dict(s) for s in u["sentences"]]} for u in units]


def join_arms(srcs):
    """{arm: units} for Tq, Tw, Tn from {source: units}; and the report"""
    tq = copy_units(srcs["Q"] + srcs["Q3"] + srcs["K"])
    tn = copy_units(tq)
    rep = {}
    c, log_q, ref_q = join_until([], tq, "Tq")
    ws = copy_units(srcs["Wspent"])
    cw, log_w, ref_w = join_until(tq, ws, "Tw")
    arms = {"Tq": tq, "Tw": tq + ws, "Tn": tn}
    for arm, log, ref in (("Tq", log_q, ref_q), ("Tw", log_w, ref_w), ("Tn", [], {})):
        kept, dd = BK.dedup(rows_of(arms[arm]))
        c = S5.fact_counts(kept)
        rep[arm] = {"by_facts": c, "n": sum(c.values()), "floors": dict(zip(("three", "two_or_three"), floors(c))),
                    "two_or_three": round((c[2] + c[3]) / sum(c.values()), 4), "three": round(c[3] / sum(c.values()), 4),
                    "joins": dict(Counter(r["kind"] for r in log)), "joins_total": len(log), "refused_candidates": ref,
                    "joined_rows": sum(r["joined"] for r in kept), "dedup": dd}
    return arms, {"Tq": log_q, "Tw": log_w, "Tn": []}, rep


def units_from(texts, worlds, audit, tag):
    """the units of the texts that pass their code check and their audit (build_kit_s5.checked's rule and refusals)"""
    BK.checked(texts, worlds, audit, tag)
    return [{"source": tag, "id": t["id"], "world": worlds[t["id"]], "sentences": [dict(s) for s in t["sentences"]]}
            for t in texts if audit is None or audit[t["id"]] == "pass"]


def load(pkg_path, wdir, qdir, s2, s2_audit, s3, s4, audited):
    C.load_pkg(pkg_path)
    tr = {w["id"]: w for w in BK.need(wdir / "worlds_train.jsonl")}
    srcs = {}
    for tag in ("Q", "Q3"):
        audit = BK.audit_map(qdir / f"audit_{tag}.jsonl", tag) if audited else None
        srcs[tag] = units_from(BK.need(qdir / f"texts_{tag}.jsonl"), tr, audit, tag)
    w2 = {w["id"]: w for w in BK.need(s2 / "worlds.jsonl", "s2_worlds")}
    srcs["K"] = units_from(BK.need(s2 / "texts_K.jsonl", "s2_texts_K"), w2, BK.audit_map(s2_audit, "K", "s2_audit"), "K")
    ws = []
    for d, wpin, tpin, apin, apath in ((s2, "s2_worlds", "s2_texts_W", "s2_audit", s2_audit),
                                       (s3, "s3_worlds", "s3_texts_W", "s3_audit", s3 / "audit.jsonl"),
                                       (s4, "s4_worlds", "s4_texts_W", "s4_audit", s4 / "audit.jsonl")):
        wmap = {w["id"]: w for w in BK.need(d / "worlds.jsonl", wpin)}
        ws += units_from(BK.need(d / "texts_W.jsonl", tpin), wmap, BK.audit_map(apath, "W", apin), "Wspent")
    srcs["Wspent"] = ws
    if len({(u["source"], u["id"]) for s in srcs.values() for u in s}) != sum(len(s) for s in srcs.values()):
        BK.refuse("two units share a source and a world id")
    return srcs


def pool(a):
    srcs = load(a[0], Path(a[1]), Path(a[2]), Path(a[3]), a[4], Path(a[5]), Path(a[6]), audited=False)
    try:
        _, _, rep = join_arms(srcs)
    except Unreachable as e:
        BK.refuse(f"the floors cannot be reached by joining: {e}")
    return {"note": "pre-audit pool (Q and Q3 without Qwen4's audit); decides nothing", "units": {s: len(v) for s, v in srcs.items()},
            "sources": {s: S5.fact_counts(rows_of(v)) for s, v in srcs.items()}, **rep}


def build(a):
    pkg_path, calls, wdir, qdir, s2, s2_audit, s3, s4, runtime, revision, out = (a[0], a[1], Path(a[2]), Path(a[3]), Path(a[4]), a[5],
                                                                                  Path(a[6]), Path(a[7]), Path(a[8]), a[9], Path(a[10]))
    if C.sha256(calls) != S5.CALLS_SHA:
        BK.refuse("the stage-1 call file is not its pin")
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        BK.refuse("REVISION is not a 40-hex commit")
    srcs = load(pkg_path, wdir, qdir, s2, s2_audit, s3, s4, audited=True)
    system = S5.heads(S5.rows(calls))[0][0]
    try:
        arms, logs, rep = join_arms(srcs)
    except Unreachable as e:
        BK.refuse(f"the floors cannot be reached by joining: {e}")
    for arm in ("Tq", "Tw"):
        if not S5.shares_hold(rep[arm]["by_facts"]):
            BK.refuse(f"arm {arm} misses the floors after joining")
    if any((out / f"kit_{arm}").exists() for arm in ARMS):
        BK.refuse("a kit exists already in OUT_DIR")
    out.mkdir(parents=True, exist_ok=True)
    inputs = {"calls_qread3": S5.CALLS_SHA, "worlds_train": C.sha256(wdir / "worlds_train.jsonl"),
              **{f"{x}_{t}": C.sha256(qdir / f"{x}_{t}.jsonl") for t in ("Q", "Q3") for x in ("texts", "audit")}, **S5.SPENT_PINS}
    S5.RUN_SEEDS = {**S5.RUN_SEEDS, "Tn": CONTROL_SEEDS}  # the control's seeds (Amendment 3); s5_common's file is unchanged
    files = {}
    for arm in ARMS:
        jt = S5.dump([{"source": u["source"], "id": u["id"], "sentences": u["sentences"]} for u in arms[arm]])
        (out / f"joined_{arm}.jsonl").write_bytes(jt)
        (out / f"join_log_{arm}.jsonl").write_bytes(S5.dump(logs[arm]))
        files[arm] = {"joined": S5.sha256_bytes(jt), "join_log": C.sha256(out / f"join_log_{arm}.jsonl")}
    runtime_dir = Path(runtime)
    rep["kits"] = {}
    for arm in ARMS:
        kept, dd = BK.dedup(rows_of(arms[arm]))
        extra = {"prereg": "PREREG_qread3_stage5 + AMEND3", "joiner": {"connective": CONNECTIVE, "seed": JOIN_SEED,
                 "joins": rep[arm]["joins"], "joined_rows": rep[arm]["joined_rows"], "control": arm == "Tn"}}
        rep["kits"][arm] = BK.kit(out, arm, kept, system, revision, runtime_dir, dd, inputs, extra)
    rep["files_sha256"] = files
    rep["units"] = {s: len(v) for s, v in srcs.items()}
    (out / "join_report.json").write_text(json.dumps(rep, indent=1, sort_keys=True) + "\n")
    return rep


def main():
    a = sys.argv[1:]
    if a[:1] == ["pool"] and len(a) == 8:
        res = pool(a[1:])
    elif a[:1] == ["build"] and len(a) == 12:
        res = build(a[1:])
    else:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    print(json.dumps(res, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
