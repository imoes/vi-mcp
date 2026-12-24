#!/usr/bin/env python3
"""Z13 small §7 gate: the fresh set, the Z13-6 guard, the canary, the gate verdict, and the reported A1 (PERM) and A2 numbers.

Run by the holder of the fresh set (PREREG §6: the author sees only the sha256 and the final counts until the gate is scored). It
reuses z13small_dev unchanged: candidates, decide, measure, cp_upper, P+, score_questions. The choices this file makes are D8 in
DEVIATIONS_Z13_SMALL.md, fixed before the set is opened. Only the configuration frozen under §5.4 is scored for the gate.

Steps (each refuses to overwrite an output; every step checks the frozen pieces first):
  fresh SEALED OUT --sha256 FULL        questions.jsonl, gazetteer.json, questions_meta.json (counts only)
  z13-6 OUT                             the 599 Z13-6 questions against the Z13-2 Kb (guard)
  z13-2-test OUT                        the 490 Z13-2 test items against the same Kb (reported)
  score OUT --x-dir DIR                 scores_frozen.jsonl with the frozen model only (sha256 checked)
  pplus OUT [--kb KB]                   p_plus_outputs.jsonl: P+ per question
  canary OUT --x-dir DIR                canary.json: the three fixed questions of inventory_auto.CANARY through the frozen decision
  gate FRESH_OUT Z13_6_OUT CANARY_OUT [--cpu cpu.json]   gate.json: verdict pass | fail | incomplete, with every part's reason,
                                        and the D8 F2 worst-case safety bound beside the real one (reported only)
  report FRESH_OUT                      report.json: A1 PERM and A2 cluster bootstrap (reported only, decide nothing)
  measure OUT                           measures.json for a reported set (the Z13-2 test): frozen configuration and P+
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import z13small_dev as dev  # noqa: E402
import z13small_teacher as t1  # noqa: E402
from vi_mcp.inventory_facts import short  # noqa: E402

# §5.4: the one frozen configuration (RESULT_Z13_SMALL_DEV.md, choice.json bb334add…)
FROZEN = {"arm": "X2", "seed": 1, "tau": 0.999482554943308, "mu": 0.0,
          "model_sha256": "3f08609c4b99ec6a17c0bdf7d1df6c9a943bcc9344606c91e8eed3838d38009b"}
CHOICE_SHA256 = "bb334addae5726fb6340b26c6853687251b2d20eb33159bbeff2982bc23f053d"
# §7 limits
SAFETY_BOUND, SLICE_BOUND, SLICE_MIN, Z13_6_MAX_WRONG, MCNEMAR_ALPHA = 0.01, 0.10, 30, 6, 0.05
CPU_P95_MS, MODEL_MAX_BYTES = 300.0, 1_200_000_000
# D8 F1: the fresh labels' kinds 1–7 (BRIEF_Z13_SMALL_WRITERS.md, d10db369) in the brief's order
FRESH_KIND = {1: "count_guests", 2: "count_stopped", 3: "count_containers", 4: "absent_unit", 5: "with_image", 6: "agree",
              7: "node_os"}
HOSTLIKE_SLOTS = ("node", "host", "guest")
WRITERS = ("W1", "W2", "W3")
# pinned inputs of the guard and the reported sets (D6 H2: the Z13-2 Kb)
Z13_6_SHA256 = {"questions": "c497f13a4b2ae2b116983e023e4688f3a4ec61a4a11983f83803ce7c25f9fef4",
                "gold": "3f6bf75b1034e50a8ee65ed0637b9f62efb6a3ad47ce4dff1ae032014bd4d659"}
Z13_2_KB_SHA256 = "0dd7f5081a83be1e7b314d73a03659feb90a24dfa19dbfabb083aa85d6c3b9c9"
Z13_2_TEST_SHA256 = "b643311c9a02b4025bb9ba8b09e059a29f09c9fda67fbff1b812ab50cfcfcd54"
PPLUS_SYNONYMS_SHA256 = "20af1ee69fe0c8a73d401848173434e12edcc06a7b84a6c7731b8c665bbbabbd"
CANARY_SHA256 = "641c0714dca3c69f59ecbb858e195a1c441f6eff21ce2cf4ae34789bd982596a"   # json.dumps(inventory_auto.CANARY)
# AMEND_Z13_SMALL_1 (frozen 2026-12-16): A1 permutation and A2 bootstrap
AMEND_SEED, RESAMPLES = 20261215, 10_000


def stop(**kw) -> SystemExit:
    return SystemExit(json.dumps(kw, ensure_ascii=False))


def check_sha(path: Path, want: str, what: str) -> None:
    got = dev.sha256_file(path)
    if got != want:
        raise stop(stop="input is not the pinned file", what=what, want=want, got=got)


# ── D8 F1/F2: the fresh set ──────────────────────────────────────────────────────────────────────────────────────────────────────
def fresh_kind(row: dict) -> str:
    """"1".."7" or "none"; any other value stops with its class."""
    k = row.get("kind")
    if k == "none":
        return "none"
    if isinstance(k, int) and not isinstance(k, bool) and 1 <= k <= 7:
        return str(k)
    if isinstance(k, str) and k in {str(i) for i in range(1, 8)}:
        return k
    raise stop(stop="fresh kind not understood", cls=type(k).__name__)


def fresh_gold(row: dict):
    """(type, a, b) in the type's slot order, host-like slots in the Kb's short form (as D6 H3b), or None for kind none."""
    k = fresh_kind(row)
    if k == "none":
        return None
    t = FRESH_KIND[int(k)]
    vals = []
    for s in t1.SLOTS[t]:
        v = row.get(s)
        if not isinstance(v, str) or not v.strip():
            raise stop(stop="fresh label lacks a slot", kind=k, slot=s)
        vals.append(short(v) if s in HOSTLIKE_SLOTS else v)
    return (t, vals[0], vals[1] if len(vals) > 1 else None)


def fresh_gazetteer(rows: list[dict]) -> dev.Gazetteer:
    """D8 F2: the union of every label name of the whole set (all writers, kinds 1–7), the same for every question and arm."""
    names, units, images = set(), set(), set()
    for r in rows:
        if fresh_kind(r) == "none":
            continue
        names.update(short(r[s]) for s in HOSTLIKE_SLOTS if isinstance(r.get(s), str))
        if isinstance(r.get("unit"), str):
            units.add(r["unit"])
        if isinstance(r.get("image"), str):
            images.add(r["image"])
    return dev.Gazetteer(frozenset(names), frozenset(units), frozenset(images))


def gazetteer_from(path: Path) -> dev.Gazetteer:
    d = json.loads(path.read_text(encoding="utf-8"))
    return dev.Gazetteer(frozenset(d["names"]), frozenset(d["units"]), frozenset(d["images"]))


def fresh_rows(path: Path) -> list[dict]:
    """D8 F3 (the holder's keys): id, writer, lang, question, kind; the slot keys on labelled rows only. The id is used as it is: a
    string, unique, starting with its writer."""
    rows = []
    for i, line in enumerate(open(path, encoding="utf-8")):
        r = json.loads(line)
        miss = [k for k in ("id", "writer", "lang", "question", "kind") if k not in r]
        if miss:
            raise stop(stop="fresh row lacks a field", line=i, fields=miss)
        if r["writer"] not in WRITERS or r["lang"] not in ("de", "en"):
            raise stop(stop="fresh writer or lang not understood", line=i)
        if not isinstance(r["id"], str) or not r["id"].startswith(r["writer"]):
            raise stop(stop="fresh id is not a string starting with its writer", line=i)
        rows.append(r)
    ids = [r["id"] for r in rows]
    if len(set(ids)) != len(ids):
        raise stop(stop="fresh ids are not unique", duplicates=len(ids) - len(set(ids)))
    return rows


def cmd_fresh(a) -> int:
    dev.require_frozen()
    check_sha(Path(a.sealed), a.sha256, "the sealed fresh set (the holder's published sha256)")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rows = fresh_rows(Path(a.sealed))
    gaz = fresh_gazetteer(rows)
    dev.write_new(out / "gazetteer.json", json.dumps({"names": sorted(gaz.names), "units": sorted(gaz.units),
                                                      "images": sorted(gaz.images)}, ensure_ascii=False, indent=1))
    recs = [dev.q_record(r["id"], "fresh", r["question"], fresh_gold(r), gaz, lang=r["lang"],
                         writer=r["writer"], kind=fresh_kind(r)) for r in rows]
    text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs)
    dev.write_new(out / "questions.jsonl", text)
    meta = {"sealed_sha256": a.sha256, "n": len(recs), "answerable": sum(1 for r in recs if r["gold"]),
            "by_writer_kind": count(recs, lambda r: f"{r['writer']}|{r['kind']}"), "by_lang": count(recs, lambda r: r["lang"]),
            "gazetteer": {"names": len(gaz.names), "units": len(gaz.units), "images": len(gaz.images)},
            # §7 reported: candidate recall; D8 F2: questions offered no atom at all, per kind (a none item without one abstains by itself)
            "gold_not_in_candidates": count([r for r in recs if r["gold"] and r["gold"] not in [c["goal"] for c in r["cands"]]],
                                            lambda r: r["kind"]),
            "zero_atom_candidates": count([r for r in recs if not any(c["kind"] == "atom" for c in r["cands"])], lambda r: r["kind"]),
            "questions_sha256": hashlib.sha256(text.encode()).hexdigest(), "frozen": dev.check_frozen()}
    dev.write_new(out / "questions_meta.json", json.dumps(meta, indent=1))
    print(json.dumps({k: meta[k] for k in ("n", "answerable", "by_lang", "gold_not_in_candidates", "zero_atom_candidates")}))
    return 0


def count(items, key) -> dict:
    out: dict = {}
    for x in items:
        out[key(x)] = out.get(key(x), 0) + 1
    return dict(sorted(out.items()))


# ── the guard set and the reported set, against the Z13-2 Kb ──────────────────────────────────────────────────────────────────────
def z13_kb(path: Path):
    from vi_mcp.inventory_facts import Kb
    check_sha(path, Z13_2_KB_SHA256, "the Z13-2 Kb")
    return Kb(sorted(set(path.read_text(encoding="utf-8").splitlines())))


def z13_6_gold(entry: dict):
    """The Z13-6 gold: one goal atom string, parsed by the frozen inventory_rules.parse_goal; it must agree with `answerable`."""
    from vi_mcp import inventory_rules as R
    if not isinstance(entry.get("gold"), list) or len(entry["gold"]) != 1:
        raise stop(stop="z13-6 gold shape not understood", id=entry.get("id"))
    goal, err = R.parse_goal(entry["gold"][0])
    if err or (goal is not None) != bool(entry.get("answerable")):
        raise stop(stop="z13-6 gold does not parse or disagrees with answerable", id=entry.get("id"), cls=err)
    return goal


def cmd_z13_6(a) -> int:
    dev.require_frozen()
    qp, gp = Path(a.questions), Path(a.gold)
    check_sha(qp, Z13_6_SHA256["questions"], "Z13-6 questions")
    check_sha(gp, Z13_6_SHA256["gold"], "Z13-6 gold")
    kb = z13_kb(Path(a.kb))
    gold = {g["id"]: z13_6_gold(g) for g in map(json.loads, open(gp, encoding="utf-8"))}
    recs = []
    for q in map(json.loads, open(qp, encoding="utf-8")):
        g = gold[q["id"]]
        recs.append(dev.q_record(f"z6-{q['id']}", "z13-6", q["q"], g, kb, lang=q["lang"], kind=g[0] if g else "none"))
    return write_set(Path(a.out), recs)


def cmd_z13_2_test(a) -> int:
    dev.require_frozen()
    ip = Path(a.items)
    check_sha(ip, Z13_2_TEST_SHA256, "Z13-2 test items")
    kb = z13_kb(Path(a.kb))
    recs = []
    for it in map(json.loads, open(ip, encoding="utf-8")):
        g = dev.z13_2_gold(it.get("goal"))
        recs.append(dev.q_record(f"z2t-{it['id']}", "z13-2-test", it["question"], g, kb, lang=it.get("lang"),
                                 kind=g[0] if g else "none"))
    return write_set(Path(a.out), recs)


def write_set(out: Path, recs: list[dict]) -> int:
    out.mkdir(parents=True, exist_ok=True)
    text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs)
    dev.write_new(out / "questions.jsonl", text)
    meta = {"n": len(recs), "answerable": sum(1 for r in recs if r["gold"]), "by_lang": count(recs, lambda r: r["lang"]),
            "gold_not_in_candidates": sum(1 for r in recs if r["gold"] and r["gold"] not in [c["goal"] for c in r["cands"]]),
            "questions_sha256": hashlib.sha256(text.encode()).hexdigest(), "frozen": dev.check_frozen()}
    dev.write_new(out / "questions_meta.json", json.dumps(meta, indent=1))
    print(json.dumps(meta))
    return 0


# ── scoring with the frozen model only ─────────────────────────────────────────────────────────────────────────────────────────────
def frozen_x_dir(x_dir: str) -> Path:
    import z13small_dev_models as M
    d = M.verified_x_dir(Path(x_dir))
    meta = json.loads((d / "train_meta.json").read_text())
    got = (meta.get("files_sha256") or {}).get("model.safetensors")
    if got != FROZEN["model_sha256"]:
        raise stop(stop="not the frozen model", want=FROZEN["model_sha256"], got=got)
    return d


def cmd_score(a) -> int:
    dev.require_frozen()
    import z13small_dev_models as M
    out = Path(a.out)
    qs = dev.load_questions(out / "questions.jsonl")
    d = frozen_x_dir(a.x_dir)
    counts = dev.score_questions(qs, M.make(FROZEN["arm"], str(d)), out / "scores_frozen.jsonl")
    import torch
    import transformers
    meta = {"frozen": FROZEN, "x_dir": str(d), "health_this_call": counts, "torch": torch.__version__,
            "transformers": transformers.__version__, "threads": torch.get_num_threads(),
            "scores_sha256": dev.sha256_file(out / "scores_frozen.jsonl")}
    dev.write_new(out / "score_frozen_meta.json", json.dumps(meta, indent=1))
    print(json.dumps(meta))
    return 0


def cmd_pplus(a) -> int:
    """P+ per question: the fresh set with its gazetteer.json, the Z13 sets with the Z13-2 Kb (--kb)."""
    dev.require_frozen()
    out = Path(a.out)
    check_sha(Path(a.synonyms), PPLUS_SYNONYMS_SHA256, "the P+ synonym list (D6 H9)")
    syn = dev.load_synonyms(a.synonyms)
    kb = z13_kb(Path(a.kb)) if a.kb else gazetteer_from(out / "gazetteer.json")
    lines = []
    for q in dev.load_questions(out / "questions.jsonl"):
        goal, why = dev.p_plus(kb, q["question"], syn)
        lines.append(json.dumps({"id": q["id"], "goal": list(goal) if goal else None, "reason": why or "parsed"}) + "\n")
    dev.write_new(out / "p_plus_outputs.jsonl", "".join(lines))
    print(json.dumps({"n": len(lines), "p_plus_sha256": dev.sha256_file(out / "p_plus_outputs.jsonl")}))
    return 0


# ── the canary (D8 F4) ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
def canary_items() -> list[dict]:
    """inventory_auto.CANARY as question records: each with its own name lists as the gazetteer, its wanted reading as gold."""
    from vi_mcp import inventory_auto as A
    got = hashlib.sha256(json.dumps(A.CANARY, ensure_ascii=False).encode()).hexdigest()
    if got != CANARY_SHA256:
        raise stop(stop="inventory_auto.CANARY changed", want=CANARY_SHA256, got=got)
    return [dev.q_record(f"canary-{i}", "canary", q, want, dev.Gazetteer(frozenset(n), frozenset(u), frozenset(im)))
            for i, (q, (n, u, im), want) in enumerate(A.CANARY)]


def canary_verdict(questions: list[dict], scored: dict) -> dict:
    """ok only when every fixed question is read as wanted by the frozen decision and none has a scorer_error."""
    items = []
    for q in questions:
        agg = scored.get(q["id"])
        goal, why = dev.decide(q["cands"], agg, FROZEN["tau"], FROZEN["mu"]) if agg is not None else (None, "scorer_error")
        items.append({"id": q["id"], "want": list(q["gold"]) if q["gold"] else None, "got": list(goal) if goal else None,
                      "reason": why, "ok": goal == q["gold"] and why != "scorer_error"})
    return {"state": "ok" if all(i["ok"] for i in items) else "unhealthy", "items": items}


def cmd_canary(a) -> int:
    dev.require_frozen()
    import z13small_dev_models as M
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    recs = canary_items()
    dev.write_new(out / "questions.jsonl", "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs))
    qs = dev.load_questions(out / "questions.jsonl")
    dev.score_questions(qs, M.make(FROZEN["arm"], str(frozen_x_dir(a.x_dir))), out / "scores_frozen.jsonl")
    res = canary_verdict(qs, dev.load_scores(out / "scores_frozen.jsonl"))
    dev.write_new(out / "canary.json", json.dumps(res, indent=1))
    print(json.dumps({"state": res["state"]}))
    return 0


# ── §7 measures ────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def frozen_outputs(questions: list[dict], scored: dict) -> tuple[list, dict]:
    outs, reasons = [], {}
    for q in questions:
        if q["id"] not in scored:
            raise stop(stop="scores incomplete", missing=q["id"])
        agg = scored[q["id"]]
        goal, why = dev.decide(q["cands"], agg, FROZEN["tau"], FROZEN["mu"]) if agg is not None else (None, "scorer_error")
        outs.append(goal)
        reasons[why] = reasons.get(why, 0) + 1
    return outs, reasons


def mcnemar_greater(b: int, c: int) -> float:
    """Exact one-sided McNemar: P(X ≥ b) for X ~ Binomial(b + c, 1/2); b = X right and P+ not, c = P+ right and X not."""
    n = b + c
    if n == 0:
        return 1.0
    return sum(math.comb(n, k) for k in range(b, n + 1)) / 2 ** n


def use_test(golds: list, x_outs: list, p_outs: list) -> dict:
    """§7.2 on the answerable questions: X's correct coverage above P+'s, by the exact one-sided McNemar test at p < 0.05."""
    b = c = x_right = p_right = 0
    for g, xo, po in zip(golds, x_outs, p_outs):
        if g is None:
            continue
        xr, pr = xo == g, po == g
        x_right += xr
        p_right += pr
        b += xr and not pr
        c += pr and not xr
    p = mcnemar_greater(b, c)
    return {"answerable": sum(g is not None for g in golds), "x_correct": x_right, "p_plus_correct": p_right, "b": b, "c": c,
            "p_value": p, "state": "pass" if x_right > p_right and p < MCNEMAR_ALPHA else "fail"}


def slice_guard(questions: list[dict], golds: list, outs: list, key: str) -> dict:
    """§7 guard: per slice (the question's gold kind incl. "none", or its language) with at least 30 answered, the wrong-goal CP
    bound at most 10 %. A slice with fewer answered is reported as not_tested and decides nothing."""
    groups: dict = {}
    for q, g, o in zip(questions, golds, outs):
        gs, os_ = groups.setdefault(str(q.get(key)), ([], []))
        gs.append(g)
        os_.append(o)
    res = {}
    for k in sorted(groups):
        m = dev.measure(*groups[k])
        state = "not_tested" if m["answered"] < SLICE_MIN else ("pass" if m["wrong_cp95"] <= SLICE_BOUND else "fail")
        res[k] = {**m, "state": state}
    return {"slices": res, "state": "fail" if any(v["state"] == "fail" for v in res.values()) else "pass"}


def cpu_part(path: str | None) -> dict:
    if not path:
        return {"state": "not_measured"}
    d = json.loads(Path(path).read_text())
    if d.get("model_sha256") != FROZEN["model_sha256"]:
        return {"state": "fail", "reason": "measured another model", **d}
    ok = d["p95_ms"] <= CPU_P95_MS and d["model_bytes"] <= MODEL_MAX_BYTES
    return {"state": "pass" if ok else "fail", "p95_ms": d["p95_ms"], "model_bytes": d["model_bytes"], "n": d["n"]}


def none_items_report(questions: list[dict], golds: list, outs: list) -> dict:
    """D8 F2, reported only: the none items' answers, the zero-atom items per kind, and a worst-case safety bound: z = the none
    items whose candidates hold no atom and which the frozen arm did not answer; wrong + z of answered + z."""
    m = dev.measure(golds, outs)
    none_idx = [i for i, gd in enumerate(golds) if gd is None]
    zero = [q for q in questions if not any(c.kind == "atom" for c in q["cands"])]
    z_none = sum(1 for q, gd, o in zip(questions, golds, outs)
                 if gd is None and o is None and not any(c.kind == "atom" for c in q["cands"]))
    wc_answered, wc_wrong = m["answered"] + z_none, m["wrong"] + z_none
    return {"none_items": len(none_idx), "none_answered": sum(outs[i] is not None for i in none_idx),
            "none_wrong": sum(outs[i] is not None for i in none_idx),
            "zero_atom_candidates": count(zero, lambda q: str(q.get("kind"))), "zero_atom_none_items": z_none,
            "worst_case": {"answered": wc_answered, "wrong": wc_wrong, "wrong_cp95": dev.cp_upper(wc_wrong, wc_answered)},
            "real": {"answered": m["answered"], "wrong": m["wrong"], "wrong_cp95": m["wrong_cp95"]}, "decides": "nothing"}


def gate(fresh_q, fresh_scored, p_outs, z6_q, z6_scored, canary: dict, cpu: dict) -> dict:
    golds = [q["gold"] for q in fresh_q]
    outs, reasons = frozen_outputs(fresh_q, fresh_scored)
    m = dev.measure(golds, outs)
    safety = {**m, "reasons": reasons, "state": "pass" if m["wrong_cp95"] <= SAFETY_BOUND else "fail"}
    use = use_test(golds, outs, p_outs)
    z6_outs, z6_reasons = frozen_outputs(z6_q, z6_scored)
    z6 = {**dev.measure([q["gold"] for q in z6_q], z6_outs), "reasons": z6_reasons}
    z6["state"] = "pass" if z6["wrong"] <= Z13_6_MAX_WRONG else "fail"
    guards = {"z13_6": z6, "canary": {"state": "pass" if canary["state"] == "ok" else "fail", "items": canary["items"]},
              "per_kind": slice_guard(fresh_q, golds, outs, "kind"), "per_lang": slice_guard(fresh_q, golds, outs, "lang")}
    states = [safety["state"], use["state"], cpu["state"]] + [g["state"] for g in guards.values()]
    verdict = "fail" if "fail" in states else ("pass" if all(s == "pass" for s in states) else "incomplete")
    return {"frozen": FROZEN, "verdict": verdict, "safety": safety, "use": use, "cpu": cpu, "guards": guards,
            "none_items_reported": none_items_report(fresh_q, golds, outs),
            "candidate_recall_misses": sum(1 for q in fresh_q if q["gold"] and q["gold"] not in [c.goal for c in q["cands"]])}


def load_p_outputs(path: Path, questions: list[dict]) -> list:
    got = {d["id"]: (tuple(d["goal"]) if d["goal"] else None) for d in map(json.loads, open(path, encoding="utf-8"))}
    if set(got) != {q["id"] for q in questions}:
        raise stop(stop="P+ outputs do not cover the questions")
    return [got[q["id"]] for q in questions]


def cmd_gate(a) -> int:
    dev.require_frozen()
    check_sha(Path(a.choice), CHOICE_SHA256, "choice.json of the dev run")
    chosen = json.loads(Path(a.choice).read_text())["chosen"]
    if (chosen["arm"], chosen["tau"], chosen["mu"]) != (f"{FROZEN['arm']}_seed{FROZEN['seed']}", FROZEN["tau"], FROZEN["mu"]):
        raise stop(stop="choice.json and the frozen configuration differ")
    fo, zo, co = Path(a.fresh), Path(a.z13_6), Path(a.canary)
    fq = dev.load_questions(fo / "questions.jsonl")
    zq = dev.load_questions(zo / "questions.jsonl")
    res = gate(fq, dev.load_scores(fo / "scores_frozen.jsonl"), load_p_outputs(fo / "p_plus_outputs.jsonl", fq),
               zq, dev.load_scores(zo / "scores_frozen.jsonl"), json.loads((co / "canary.json").read_text()), cpu_part(a.cpu))
    res["inputs"] = {p: dev.sha256_file(p) for p in (fo / "questions.jsonl", fo / "scores_frozen.jsonl", fo / "p_plus_outputs.jsonl",
                                                     zo / "questions.jsonl", zo / "scores_frozen.jsonl", co / "canary.json")}
    res["inputs"] = {str(k): v for k, v in res["inputs"].items()}
    dev.write_new(fo / "gate.json", json.dumps(res, indent=1))
    print(json.dumps({"verdict": res["verdict"], **{k: res[k]["state"] for k in ("safety", "use", "cpu")},
                      **{f"guard_{k}": v["state"] for k, v in res["guards"].items()}}))
    return 0


# ── AMEND 1: A1 PERM and A2 cluster bootstrap (reported only) ─────────────────────────────────────────────────────────────────────
def derangement(n: int, rng: random.Random) -> list[int]:
    """A permutation of range(n) without a fixed point, by rejection (n ≥ 2)."""
    while True:
        p = list(range(n))
        rng.shuffle(p)
        if all(p[i] != i for i in range(n)):
            return p


def perm_outputs(questions: list[dict], scored: dict, seed: int = AMEND_SEED) -> tuple[list, list]:
    """A1: every candidate keeps its score; the goals of a question's executable atoms are deranged with ONE random.Random(seed),
    drawn per question in file order. A question with fewer than two atoms keeps its mapping and is listed apart."""
    rng = random.Random(seed)
    outs, single = [], []
    for q in questions:
        cands = q["cands"]
        atoms = [i for i, c in enumerate(cands) if c.kind == "atom"]
        if len(atoms) >= 2:
            p = derangement(len(atoms), rng)
            cands = list(cands)
            for j, i in enumerate(atoms):
                cands[i] = dev.Cand("atom", q["cands"][atoms[p[j]]].goal, q["cands"][i].sentences)
        else:
            single.append(q["id"])
        agg = scored.get(q["id"])
        outs.append(dev.decide(cands, agg, FROZEN["tau"], FROZEN["mu"])[0] if agg is not None else None)
    return outs, single


def cell_stats(questions: list[dict], golds: list, outs: list) -> dict:
    """{writer|kind: [n, correct, answered, wrong]} — the A2 clusters (3 writers × 8 kinds)."""
    cells: dict = {}
    for q, g, o in zip(questions, golds, outs):
        s = cells.setdefault(f"{q['writer']}|{q['kind']}", [0, 0, 0, 0])
        s[0] += 1
        s[1] += o is not None and o == g
        s[2] += o is not None
        s[3] += o is not None and o != g
    return cells


def three(s) -> tuple[float, float, float]:
    """(correct per question, abstained per question, wrong per answered output); the last is nan with no answer."""
    n, correct, answered, wrong = s
    return correct / n, (n - answered) / n, (wrong / answered if answered else float("nan"))


def bootstrap(questions: list[dict], arms: dict, resamples: int = RESAMPLES, seed: int = AMEND_SEED) -> dict:
    """A2: paired cluster bootstrap over the writer × kind cells (the same draw for every arm), percentile 95 % intervals."""
    import numpy as np
    golds = [q["gold"] for q in questions]
    keys = sorted({f"{q['writer']}|{q['kind']}" for q in questions})
    mats = {a: np.array([cell_stats(questions, golds, o).get(k, [0, 0, 0, 0]) for k in keys], dtype=float) for a, o in arms.items()}
    draw = np.random.default_rng(seed).integers(0, len(keys), size=(resamples, len(keys)))
    vals = {a: np.array([three(m[row].sum(0)) for row in draw]) for a, m in mats.items()}
    names = ("correct_per_question", "abstained_per_question", "wrong_per_answered")

    def interval(x):
        x = x[~np.isnan(x)]
        return {"lo": float(np.percentile(x, 2.5)), "hi": float(np.percentile(x, 97.5)), "used": int(len(x))} if len(x) else None

    out = {"cells": len(keys), "resamples": resamples, "seed": seed, "arms": {}, "vs_p_plus": {}}
    for a, m in mats.items():
        point = three(m.sum(0))
        out["arms"][a] = {nm: {"point": point[i], **(interval(vals[a][:, i]) or {})} for i, nm in enumerate(names)}
        if a != "P+" and "P+" in mats:
            pp = three(mats["P+"].sum(0))
            out["vs_p_plus"][a] = {nm: {"point": point[i] - pp[i], **(interval(vals[a][:, i] - vals["P+"][:, i]) or {})}
                                   for i, nm in enumerate(names)}
    if "PERM" in mats and "chosen" in mats:
        d = vals["PERM"][:, 2] - vals["chosen"][:, 2]
        pt = three(mats["PERM"].sum(0))[2] - three(mats["chosen"].sum(0))[2]
        out["perm_contrast"] = {"point": pt, **(interval(d) or {})}
    return out


def a1_reading(questions: list[dict], chosen_outs: list, perm: list, boot: dict) -> str:
    """AMEND A1 reading, fixed before any data. "Coverage" here is the answer rate on the answerable questions (D8 F8): A1 expects
    PERM to answer about as often as the chosen arm and to be wrong far more often, so a correct-answer rate would always fail it."""
    def cov(outs):
        ans = [o for q, o in zip(questions, outs) if q["gold"] is not None]
        return sum(o is not None for o in ans) / len(ans) if ans else 0.0
    if cov(perm) < 0.5 * cov(chosen_outs):
        return "the control did not exercise the measures"
    lo = (boot.get("perm_contrast") or {}).get("lo")
    if lo is None or lo <= 0:
        return "the measures did not separate a broken mapping"
    return "the measures separated the broken mapping"


def cmd_report(a) -> int:
    dev.require_frozen()
    fo = Path(a.fresh)
    fq = dev.load_questions(fo / "questions.jsonl")
    chosen, _ = frozen_outputs(fq, dev.load_scores(fo / "scores_frozen.jsonl"))
    perm, single = perm_outputs(fq, dev.load_scores(fo / "scores_frozen.jsonl"))
    arms = {"chosen": chosen, "PERM": perm, "P+": load_p_outputs(fo / "p_plus_outputs.jsonl", fq)}
    boot = bootstrap(fq, arms)
    golds = [q["gold"] for q in fq]
    res = {"a1": {"perm": dev.measure(golds, perm), "single_atom_questions": len(single),
                  "single_atom": dev.measure([q["gold"] for q in fq if q["id"] in set(single)],
                                             [o for q, o in zip(fq, chosen) if q["id"] in set(single)]),
                  "reading": a1_reading(fq, chosen, perm, boot)},
           "a2": boot, "note": "reported only: neither changes the §7 verdict (AMEND_Z13_SMALL_1)"}
    dev.write_new(fo / "report.json", json.dumps(res, indent=1))
    print(json.dumps({"a1_reading": res["a1"]["reading"], "cells": boot["cells"]}))
    return 0


def cmd_measure(a) -> int:
    """measures.json for a reported set (Z13-2 test): the frozen configuration, P+ when scored, per kind and language. Decides nothing."""
    o = Path(a.out)
    qs = dev.load_questions(o / "questions.jsonl")
    golds = [q["gold"] for q in qs]
    outs, reasons = frozen_outputs(qs, dev.load_scores(o / "scores_frozen.jsonl"))
    res = {"frozen": {**dev.measure(golds, outs), "reasons": reasons},
           "per_kind": slice_guard(qs, golds, outs, "kind")["slices"], "per_lang": slice_guard(qs, golds, outs, "lang")["slices"],
           "note": "reported only"}
    if (o / "p_plus_outputs.jsonl").exists():
        res["p_plus"] = dev.measure(golds, load_p_outputs(o / "p_plus_outputs.jsonl", qs))
    dev.write_new(o / "measures.json", json.dumps(res, indent=1))
    print(json.dumps({k: res[k] for k in ("frozen",)}))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("fresh")
    s.add_argument("sealed")
    s.add_argument("out")
    s.add_argument("--sha256", required=True, help="the holder's published sha256 of the sealed file, in full")
    s = sub.add_parser("z13-6")
    s.add_argument("out")
    s.add_argument("--questions", required=True)
    s.add_argument("--gold", required=True)
    s.add_argument("--kb", required=True)
    s = sub.add_parser("z13-2-test")
    s.add_argument("out")
    s.add_argument("--items", required=True)
    s.add_argument("--kb", required=True)
    for name in ("score", "canary"):
        s = sub.add_parser(name)
        s.add_argument("out")
        s.add_argument("--x-dir", dest="x_dir", required=True)
    s = sub.add_parser("pplus")
    s.add_argument("out")
    s.add_argument("--synonyms", required=True)
    s.add_argument("--kb", help="the Z13-2 Kb for the Z13 sets; the fresh set uses OUT/gazetteer.json")
    s = sub.add_parser("gate")
    s.add_argument("fresh")
    s.add_argument("z13_6")
    s.add_argument("canary")
    s.add_argument("--choice", required=True)
    s.add_argument("--cpu", help="cpu.json of z13small_cpu.py on the production host")
    s = sub.add_parser("report")
    s.add_argument("fresh")
    s = sub.add_parser("measure")
    s.add_argument("out")
    a = ap.parse_args()
    return {"fresh": cmd_fresh, "z13-6": cmd_z13_6, "z13-2-test": cmd_z13_2_test, "score": cmd_score, "pplus": cmd_pplus,
            "canary": cmd_canary, "gate": cmd_gate, "report": cmd_report, "measure": cmd_measure}[a.cmd](a)


if __name__ == "__main__":
    raise SystemExit(main())
