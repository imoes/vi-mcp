#!/usr/bin/env python3
"""Z13 small dev run (PREREG_Z13_SMALL §2, §4, §5; data clean_v8 by DEVIATIONS D5.7; open choices in D6).

The harness core needs no model: candidates from the frozen builder, the §2 decision, the measures, the τ/μ grid and the §5 choice.
A scorer is anything with .name, .too_long(question, sentence) and .score(question, sentences) -> list[float]; the model scorers (R0, E, X) are in
z13small_dev_models.py and are imported only when an arm runs. P+ has no scores: template parser plus a synonym list (D6 H9).

Steps (each writes one file into OUT and refuses to overwrite it):
  check                                    the frozen pieces' sha256 (§2, as of 0.82.0)
  questions  ROWS.jsonl OUT [--z13-2 ITEMS --kb KB.lp] [--split dev]   the dev questions with gold and candidates
  score      OUT ARM [arm options]         one score row per question (resumable), scorer health per question
  grid       OUT ARM...                    every arm x seed x τ x μ on dev: answered, wrong, correct, CP bound
  choose     OUT                           §5: eligible, the one choice, or the named end

Reads only what it is given. Never the fresh set, never a test set.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
import re
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from vi_mcp import inventory_lvc as L  # noqa: E402
from vi_mcp import inventory_translate as T  # noqa: E402

# §2: frozen pieces as of 0.82.0 (byte-equal to the tag v0.82.0; checked before any step reads data)
FROZEN = {
    "vi_mcp/inventory_rules.py": "6fd3a84798255041c3dc090c6f6e2e8322def232a2f802d6aede1d72177ede6b",
    "vi_mcp/inventory_lvc.py": "0ee5c040646cc0c498515f19075362f8f8671d1510b159769b16190b96388711",
    "vi_mcp/inventory_translate.py": "a3364aa76a7e6d5f640a57f56384e2c0e88bd7d3d129f0924c85e58f01d1a195",
    "vi_mcp/inventory_facts.py": "43164da92453c2c310e3b007b32cdbaa72ed7327be3abc550997db83c8ee60d9",
    "vi_mcp/rules/inventory_templates.json": "18bf5d1aca74eac0a6ed82ba4593193acc7ee3da4a37f523f74a33920c53a4f6",
    "scripts/z13small_teacher.py": "365b4facaf900899ea125f5580e1cc590576ec14457cc77138a831c6713740e0",
    "scripts/z13small_teacher_v3.py": "aeebb1d03ac3a6716c870a755bda14ff0f9cbf585ae3e524ba16aee2776fe672",
}
MU = (0.0, 0.05, 0.1, 0.2, 0.3)          # §4 grid
DECILES = tuple(k / 10 for k in range(1, 10))
BOUND, MIN_ANSWERED = 0.01, 500          # §5
NONE_SENT = (L.render(None, 0), L.render(None, 1))   # "none of these", "keiner davon"
Z13_2_DEV_SHA256 = "5886aa2d41069aa42fa47b2553a62f5d1f7c176ee51bf382bb37003c9f964d92"   # D6 H2: z13-2/items/dev_items.jsonl, 193 rows


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check_frozen(root: Path = ROOT) -> dict:
    """{path: "ok" | "mismatch <sha>" | "missing"} — any value other than "ok" stops every step."""
    out = {}
    for rel, want in FROZEN.items():
        p = root / rel
        out[rel] = "missing" if not p.exists() else ("ok" if sha256_file(p) == want else f"mismatch {sha256_file(p)}")
    return out


def require_frozen() -> None:
    bad = {k: v for k, v in check_frozen().items() if v != "ok"}
    if bad:
        raise SystemExit(json.dumps({"stop": "frozen piece changed", "pieces": bad}))


# ── D6 H1: the gazetteer of the teacher rows ──────────────────────────────────────────────────────────────────────────────────────
@dataclass
class Gazetteer:
    """Kb-like for the frozen offer(): names_for(kb, [], q) reads only known_names(); mentioned() gets known_units()/known_images().
    short_of stays empty: with no candidate pages names_for never reads it."""
    names: frozenset
    units: frozenset
    images: frozenset

    @property
    def short_of(self) -> dict:
        return {}

    def known_names(self) -> frozenset:
        return self.names

    def known_units(self) -> frozenset:
        return self.units

    def known_images(self) -> frozenset:
        return self.images


def teacher_gazetteer(families: list[dict]) -> Gazetteer:
    """Every name set the seeded generator gives the teacher (20 per family, as teacher v1/v2 asked) and teacher v3 (8 contrast
    sets per family) — independent of any row's label, so it leaks no gold."""
    import z13small_teacher as t1
    import z13small_teacher_v3 as t3
    names, units, images = set(), set(), set()
    for f in families:
        slots = t1.SLOTS[f["kind"]] if f["kind"] != "none" else t1.OUT_OF_SCOPE[f["pattern"]][1]
        for s in t1.names_for(f["id"], slots, t1.PER_FAMILY) + t3.contrast_names(f):
            for k, v in s.items():
                (units if k == "unit" else images if k == "image" else names).add(v)
    return Gazetteer(frozenset(names), frozenset(units), frozenset(images))


def merged_short_names(gaz: Gazetteer) -> frozenset:
    """Short forms (inventory_facts.short) that stand for more than one distinct gazetteer name (D6 H3b limit)."""
    from vi_mcp.inventory_facts import short
    groups: dict = {}
    for n in gaz.names:
        groups.setdefault(short(n), set()).add(n)
    return frozenset(s for s, ns in groups.items() if len(ns) > 1)


def train_pairs(rows: list[dict], kb) -> tuple[list[tuple[str, str, int]], dict]:
    """D6 H10 with H3b: X training pairs (question, sentence, 1|0) from TRAIN rows only. The gold goes through gold_goal (the same
    short-name function as the dev gold); its two renderings are positives, every other candidate's renderings negatives; for a
    none-gold row the positive is "none of these". A row whose gold is not among its candidates gives no pair and is counted."""
    pairs = []
    counts = {"rows": 0, "skipped_gold_not_in_candidates": 0, "positives": 0, "negatives": 0, "non_train_rows_skipped": 0,
              "rows_with_pairs_by_split": {}}
    for r in rows:
        if r["split"] != "train":
            counts["non_train_rows_skipped"] += 1
            continue
        counts["rows"] += 1
        cands, _ = candidates(kb, r["question"])
        gold = gold_goal(r["label"])
        hit = [c for c in cands if (c.kind == "none" if gold is None else c.kind == "atom" and c.goal == gold)]
        if not hit:
            counts["skipped_gold_not_in_candidates"] += 1
            continue
        by = counts["rows_with_pairs_by_split"]
        by[r["split"]] = by.get(r["split"], 0) + 1
        for c in cands:
            y = 1 if c is hit[0] else 0
            for s in c.sentences:
                pairs.append((r["question"], s, y))
                counts["positives" if y else "negatives"] += 1
    return pairs, counts


# ── §2 candidates ──────────────────────────────────────────────────────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class Cand:
    kind: str            # "atom" | "has_unit" | "none"
    goal: tuple | None   # (type, a, b) for atom and has_unit; None for "none of these"
    sentences: tuple     # (EN, DE)


def candidates(kb, question: str) -> tuple[list[Cand], dict]:
    """The executable atoms over the offered slots, the contrast has_unit and "none of these", each with its EN and DE sentence."""
    names, units, images = T.offer(kb, [], question)
    pools = L.pools(names, units, images)
    out = []
    for t in L.allowed(names, units, images, contrast=True):
        for combo in itertools.product(*[pools[s] for s in L.slots_of(t)]):
            goal = (t, combo[0], combo[1] if len(combo) > 1 else None)
            out.append(Cand("has_unit" if t in L.CONTRAST else "atom", goal, (L.render(goal, 0), L.render(goal, 1))))
    out.append(Cand("none", None, NONE_SENT))
    return out, {"names": names, "units": units, "images": images}


# ── §2 decision ────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def aggregate(scores: list[float]) -> list[float]:
    """Scores come in candidate order, two per candidate (EN, DE): an atom's score is the maximum over its two renderings."""
    return [max(scores[2 * i], scores[2 * i + 1]) for i in range(len(scores) // 2)]


def decide(cands: list[Cand], agg: list[float], tau: float, mu: float, second_check: bool = False) -> tuple[tuple | None, str]:
    """(goal or None, reason). Reasons: answered, below_tau, below_mu, tie, best_is_none, best_is_has_unit, second_check,
    scorer_error. Every non-answer is goal(none)."""
    if len(agg) != len(cands) or not all(math.isfinite(x) for x in agg):
        return None, "scorer_error"
    order = sorted(range(len(agg)), key=lambda i: -agg[i])
    s1 = agg[order[0]]
    s2 = agg[order[1]] if len(order) > 1 else -math.inf
    if s1 == s2:
        return None, "tie"
    best = cands[order[0]]
    if best.kind != "atom":
        return None, f"best_is_{best.kind}"
    if s1 < tau:
        return None, "below_tau"
    if s1 - s2 < mu:
        return None, "below_mu"
    if second_check:
        s_none = agg[next(i for i, c in enumerate(cands) if c.kind == "none")]
        if s1 - s_none < mu:
            return None, "second_check"
    return best.goal, "answered"


# ── measures (D6 H4) ───────────────────────────────────────────────────────────────────────────────────────────────────────────────
def cp_upper(k: int, n: int) -> float:
    """§2: one-sided 95 % Clopper–Pearson upper bound, scipy.stats.beta.ppf(0.95, k + 1, n − k); 1.0 for n = 0 or k = n."""
    if n == 0 or k >= n:
        return 1.0
    from scipy.stats import beta
    return float(beta.ppf(0.95, k + 1, n - k))


def measure(golds: list, outs: list) -> dict:
    answerable = sum(g is not None for g in golds)
    answered = sum(o is not None for o in outs)
    correct = sum(o is not None and o == g for g, o in zip(golds, outs))
    wrong = answered - correct
    return {"n": len(golds), "answerable": answerable, "answered": answered, "correct": correct, "wrong": wrong,
            "wrong_cp95": cp_upper(wrong, answered), "coverage": correct / answerable if answerable else 0.0}


def gold_goal(label: dict):
    """D6 H3: a teacher row's label → (type, a, b) in the type's slot order, or None for kind none."""
    import z13small_teacher as t1
    if label.get("kind") == "none":
        return None
    from vi_mcp.inventory_facts import short
    slots = t1.SLOTS[label["kind"]]
    # D6 H3b: a host name in the node/host/guest slot in its Kb form, inventory_facts.short() (the frozen builder offers that form)
    vals = [short(label[s]) if s in ("node", "host", "guest") else label[s] for s in slots]
    return (label["kind"], vals[0], vals[1] if len(vals) > 1 else None)


# ── grid and §5 choice ────────────────────────────────────────────────────────────────────────────────────────────────────────────
def deciles(values: list[float]) -> list[float]:
    import numpy as np
    finite = [v for v in values if math.isfinite(v)]
    return [float(x) for x in np.quantile(finite, DECILES)] if finite else []


def grid(questions: list[dict], scored: dict, arm: str, second_check: bool = False) -> list[dict]:
    """questions: [{id, gold, cands}]; scored: {id: aggregated scores or None}. One config per τ (the dev deciles of s1) × μ."""
    golds = [q["gold"] for q in questions]
    s1 = [max(scored[q["id"]]) for q in questions if scored.get(q["id"]) and all(math.isfinite(x) for x in scored[q["id"]])]
    out = []
    for tau in deciles(s1):
        for mu in MU:
            outs, reasons = [], {}
            for q in questions:
                agg = scored.get(q["id"])
                goal, why = decide(q["cands"], agg, tau, mu, second_check) if agg is not None else (None, "scorer_error")
                outs.append(goal)
                reasons[why] = reasons.get(why, 0) + 1
            out.append({"arm": arm, "tau": tau, "mu": mu, "second_check": second_check, **measure(golds, outs), "reasons": reasons})
    return out


def choose(configs: list[dict]) -> dict:
    """§5: eligible = wrong-goal CP bound ≤ 1 %; the choice = highest correct coverage. A tie stops for the coordinator (the CPU p95
    tie-break is not measured). No eligible config: no_verdict if every config answered < 500 dev questions, else failed."""
    eligible = [c for c in configs if c["wrong_cp95"] <= BOUND]
    if not eligible:
        small = all(c["answered"] < MIN_ANSWERED for c in configs)
        return {"decision": "no_verdict_dev_too_small" if small else "failed_no_eligible", "eligible": 0, "configs": len(configs)}
    best = max(c["coverage"] for c in eligible)
    top = [c for c in eligible if c["coverage"] == best]
    if len(top) > 1:
        return {"decision": "tie_needs_cpu_p95", "tied": top, "eligible": len(eligible), "configs": len(configs)}
    return {"decision": "chosen", "chosen": top[0], "eligible": len(eligible), "configs": len(configs)}


# ── P+ (D6 H9) ────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def load_synonyms(path: str | None) -> list[tuple[str, str]]:
    """[(regex, replacement)] applied in order, case-insensitive, before the template parser. Empty without a file."""
    if not path:
        return []
    return [(a, b) for a, b in json.loads(Path(path).read_text(encoding="utf-8"))]


def p_plus(kb, question: str, synonyms: list[tuple[str, str]]) -> tuple[tuple | None, str]:
    q = question
    for rx, rep in synonyms:
        q = re.sub(rx, rep, q, flags=re.I)
    names, units, images = T.offer(kb, [], q)
    return T.parse_template(q, names, units, images)


TOKEN = re.compile(r"\w[\w.:/-]*\w|\w|[^\w\s]")
SYN_MIN_COUNT, SYN_MIN_FAMILIES = 3, 2


def derive_synonyms(rows: list[dict], families: dict) -> list[dict]:
    """D6 H9, a fixed procedure on TRAIN rows only: for an answerable phrasing whose token list has the length of its family's
    template filled with its own names and differs from it in exactly one token, the pair (phrasing token → template token) is
    counted. A pair is kept when it occurs at least SYN_MIN_COUNT times in at least SYN_MIN_FAMILIES families and touches no name.
    Order: count descending, then the pair, so the list is reproducible."""
    count: dict = {}
    fams_of: dict = {}
    for r in rows:
        if r["split"] != "train" or r["label"].get("kind") == "none" or r["family"] not in families:
            continue
        lab = r["label"]
        tmpl = families[r["family"]]["template"].format(**{k: v for k, v in lab.items() if k != "kind"})
        a, b = TOKEN.findall(r["question"]), TOKEN.findall(tmpl)
        if len(a) != len(b):
            continue
        diff = [(x, y) for x, y in zip(a, b) if x.lower() != y.lower()]
        names = {v.lower() for k, v in lab.items() if k != "kind"}
        if len(diff) != 1 or diff[0][0].lower() in names or diff[0][1].lower() in names:
            continue
        pair = (diff[0][0].lower(), diff[0][1])
        count[pair] = count.get(pair, 0) + 1
        fams_of.setdefault(pair, set()).add(r["family"])
    keep = [p for p in count if count[p] >= SYN_MIN_COUNT and len(fams_of[p]) >= SYN_MIN_FAMILIES]
    keep.sort(key=lambda p: (-count[p], p))
    return [{"from": a, "to": b, "count": count[(a, b)], "families": len(fams_of[(a, b)])} for a, b in keep]


def synonyms_as_rules(derived: list[dict]) -> list[tuple[str, str]]:
    return [(r"(?<![\w.:/-])" + re.escape(d["from"]) + r"(?![\w.:/-])", d["to"]) for d in derived]


# ── questions: teacher rows and Z13-2 items with gold and candidates ─────────────────────────────────────────────────────────────
def z13_2_gold(goal):
    """A Z13-2 item's goal field → (type, a, b) or None. Accepted: ["none"], [], None, [type, a], [type, a, b] with b None or
    "none". Any other shape stops with its class."""
    if goal in (None, [], ["none"]):
        return None
    if isinstance(goal, list) and len(goal) in (2, 3) and all(isinstance(x, str) or x is None for x in goal):
        b = goal[2] if len(goal) == 3 else None
        return (goal[0], goal[1], None if b in (None, "none") else b)
    raise SystemExit(json.dumps({"stop": "z13-2 goal shape not understood", "class": type(goal).__name__}))


def q_record(qid: str, source: str, question: str, gold, kb, **extra) -> dict:
    cands, offer = candidates(kb, question)
    return {"id": qid, "source": source, "question": question, "gold": list(gold) if gold else None, "offer": offer,
            "cands": [{"kind": c.kind, "goal": list(c.goal) if c.goal else None, "sentences": list(c.sentences)} for c in cands],
            **extra}


def load_questions(path: Path) -> list[dict]:
    out = []
    for line in open(path, encoding="utf-8"):
        d = json.loads(line)
        d["gold"] = tuple(d["gold"]) if d["gold"] else None
        d["cands"] = [Cand(c["kind"], tuple(c["goal"]) if c["goal"] else None, tuple(c["sentences"])) for c in d["cands"]]
        out.append(d)
    return out


def cmd_questions(a) -> int:
    require_frozen()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    fams = json.loads(Path(a.families).read_text())
    gaz = teacher_gazetteer(fams)
    recs, counts = [], {"teacher": 0, "z13-2": 0}
    for i, line in enumerate(open(a.rows, encoding="utf-8")):
        r = json.loads(line)
        if r["split"] != a.split:
            continue
        recs.append(q_record(f"t{i}", "teacher", r["question"], gold_goal(r["label"]), gaz, family=r["family"], lang=r["lang"],
                             row_source=r.get("source")))
        counts["teacher"] += 1
    if a.z13_2:
        if sha256_file(Path(a.z13_2)) != Z13_2_DEV_SHA256:
            raise SystemExit(json.dumps({"stop": "not the Z13-2 dev file fixed in D6 H2", "want": Z13_2_DEV_SHA256}))
        from vi_mcp.inventory_facts import Kb
        kb = Kb(sorted(set(Path(a.kb).read_text(encoding="utf-8").splitlines())))
        for line in open(a.z13_2, encoding="utf-8"):
            it = json.loads(line)
            recs.append(q_record(f"z{it['id']}", "z13-2", it["question"], z13_2_gold(it.get("goal")), kb, lang=it.get("lang"),
                                 type=it.get("type")))
            counts["z13-2"] += 1
    text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs)
    write_new(out / "questions.jsonl", text)
    n_cands = sorted(len(r["cands"]) for r in recs)
    meta = {"rows": {"path": str(a.rows), "sha256": sha256_file(Path(a.rows))}, "split": a.split, "counts": counts,
            "z13_2": {"path": a.z13_2, "sha256": sha256_file(Path(a.z13_2))} if a.z13_2 else None,
            "kb": {"path": a.kb, "sha256": sha256_file(Path(a.kb))} if a.z13_2 else None,
            "gazetteer": {"names": len(gaz.names), "units": len(gaz.units), "images": len(gaz.images)},
            "candidates": {"min": n_cands[0], "p50": n_cands[len(n_cands) // 2], "p95": n_cands[int(0.95 * (len(n_cands) - 1))],
                           "max": n_cands[-1]} if n_cands else None,
            # candidate recall (§7 reports it; shown on dev too): an answerable question whose gold is not among its candidates
            "gold_not_in_candidates": sum(1 for r in recs if r["gold"] and r["gold"] not in [c["goal"] for c in r["cands"]]),
            # D6 H1: questions offered no atom at all (only "none of these"); the candidates are the same for every arm
            "zero_atom_candidates": {src: sum(1 for r in recs if r["source"] == src and not any(c["kind"] == "atom" for c in r["cands"]))
                                     for src in ("teacher", "z13-2")},
            "answerable": sum(1 for r in recs if r["gold"]),
            # D6 H3b limit: teacher golds whose short host name stands for more than one distinct gazetteer name
            "gold_short_in_merged_group": sum(1 for r in recs if r["source"] == "teacher" and r["gold"]
                                              and r["gold"][1] in merged_short_names(gaz)),
            "questions_sha256": hashlib.sha256(text.encode()).hexdigest(), "frozen": check_frozen()}
    write_new(out / "questions_meta.json", json.dumps(meta, indent=1, ensure_ascii=False))
    print(json.dumps({k: meta[k] for k in ("counts", "candidates", "gold_not_in_candidates", "zero_atom_candidates", "answerable", "questions_sha256")}))
    return 0


# ── score: one row per question, resumable ───────────────────────────────────────────────────────────────────────────────────────
def score_questions(questions: list[dict], scorer, path: Path) -> dict:
    """Appends {id, agg | None, health} per question not yet in path. health: ok | too_long | non_finite | error:<class>."""
    done = set()
    if path.exists():
        done = {json.loads(x)["id"] for x in open(path, encoding="utf-8")}
    counts: dict = {}
    with open(path, "a", encoding="utf-8") as f:
        for q in questions:
            if q["id"] in done:
                continue
            sents = [s for c in q["cands"] for s in c.sentences]
            agg, health = None, "ok"
            try:
                if any(scorer.too_long(q["question"], s) for s in sents):
                    health = "too_long"
                else:
                    flat = [float(x) for x in scorer.score(q["question"], sents)]
                    if len(flat) != len(sents) or not all(math.isfinite(x) for x in flat):
                        health = "non_finite"
                    else:
                        agg = aggregate(flat)
            except Exception as e:  # noqa: BLE001 — §2 health: an inference error is the named state scorer_error
                health = f"error:{type(e).__name__}"
            counts[health] = counts.get(health, 0) + 1
            f.write(json.dumps({"id": q["id"], "agg": agg, "health": health}) + "\n")
            f.flush()
    return counts


def load_scores(path: Path) -> dict:
    return {d["id"]: d["agg"] for d in map(json.loads, open(path, encoding="utf-8"))}


def p_plus_configs(questions: list[dict], kb_of, synonyms) -> dict:
    outs, reasons = [], {}
    for q in questions:
        goal, why = p_plus(kb_of(q), q["question"], synonyms)
        outs.append(goal)
        reasons[why or "parsed"] = reasons.get(why or "parsed", 0) + 1
    return {"arm": "P+", "tau": None, "mu": None, "second_check": False, **measure([q["gold"] for q in questions], outs),
            "reasons": reasons}


# ── CLI ───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def write_new(path: Path, text: str) -> None:
    with open(path, "x", encoding="utf-8") as f:
        f.write(text)


def cmd_check(_a) -> int:
    res = check_frozen()
    print(json.dumps(res, indent=1))
    return 0 if all(v == "ok" for v in res.values()) else 3


def cmd_synonyms(a) -> int:
    """The P+ synonym list from the TRAIN rows of ROWS (D6 H9): OUT_FILE as [[regex, replacement], ...] and OUT_FILE.meta.json."""
    require_frozen()
    fams = {f["id"]: f for f in json.loads(Path(a.families).read_text())}
    rows = [json.loads(x) for x in open(a.rows, encoding="utf-8")]
    train = [r for r in rows if r["split"] == "train"]
    derived = derive_synonyms(train, fams)
    rules_ = synonyms_as_rules(derived)
    write_new(Path(a.out_file), json.dumps(rules_, ensure_ascii=False, indent=1))
    gaz = teacher_gazetteer(list(fams.values()))
    ans = [r for r in train if r["label"].get("kind") != "none"]

    def parsed(syn):
        return sum(1 for r in ans if p_plus(gaz, r["question"], syn)[0] == gold_goal(r["label"]))
    meta = {"rows_sha256": sha256_file(Path(a.rows)), "train_rows_read": len(train), "dev_rows_read": 0, "derived": derived,
            "rules_sha256": sha256_file(Path(a.out_file)), "train_answerable": len(ans),
            "train_parsed_right_without": parsed([]), "train_parsed_right_with": parsed(rules_)}
    write_new(Path(a.out_file + ".meta.json"), json.dumps(meta, indent=1, ensure_ascii=False))
    print(json.dumps({k: v for k, v in meta.items() if k != "derived"} | {"rules": len(rules_)}))
    return 0


def cmd_score(a) -> int:
    """OUT/scores_<ARM>.jsonl (resumable) and OUT/score_<ARM>_meta.json with the health counts and the runtime versions."""
    require_frozen()
    import z13small_dev_models as M
    out = Path(a.out)
    qs = load_questions(out / "questions.jsonl")
    scorer = M.make(a.arm, a.x_dir)
    counts = score_questions(qs, scorer, out / f"scores_{a.arm}.jsonl")
    import torch
    import transformers
    meta = {"arm": a.arm, "limit": M.LIMIT[a.arm], "health_this_call": counts, "torch": torch.__version__,
            "transformers": transformers.__version__, "threads": torch.get_num_threads(),
            "scores_sha256": sha256_file(out / f"scores_{a.arm}.jsonl")}
    (out / f"score_{a.arm}_meta.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta))
    return 0


def cmd_pplus(a) -> int:
    """OUT/p_plus.json: P+ on every question (teacher rows with the gazetteer, Z13-2 items with their Kb)."""
    require_frozen()
    out = Path(a.out)
    qs = load_questions(out / "questions.jsonl")
    gaz = teacher_gazetteer(json.loads(Path(a.families).read_text()))
    kb = None
    if any(q["source"] == "z13-2" for q in qs):
        from vi_mcp.inventory_facts import Kb
        kb = Kb(sorted(set(Path(a.kb).read_text(encoding="utf-8").splitlines())))
    syn = load_synonyms(a.synonyms)
    cfg = p_plus_configs(qs, lambda q: kb if q["source"] == "z13-2" else gaz, syn)
    cfg["synonyms_sha256"] = sha256_file(Path(a.synonyms)) if a.synonyms else None
    write_new(out / "p_plus.json", json.dumps(cfg, indent=1))
    print(json.dumps(cfg))
    return 0


def cmd_grid(a) -> int:
    """configs.jsonl from the score files OUT/scores_<ARM>.jsonl; P+ is added when OUT/p_plus.json exists."""
    require_frozen()
    out = Path(a.out)
    qs = load_questions(out / "questions.jsonl")
    configs = []
    for arm in a.arms:
        scored = load_scores(out / f"scores_{arm}.jsonl")
        missing = [q["id"] for q in qs if q["id"] not in scored]
        if missing:
            raise SystemExit(json.dumps({"stop": "scores incomplete", "arm": arm, "missing": len(missing)}))
        configs += grid(qs, scored, arm)
    if (out / "p_plus.json").exists():
        configs.append(json.loads((out / "p_plus.json").read_text()))
    write_new(out / "configs.jsonl", "".join(json.dumps(c) + "\n" for c in configs))
    print(json.dumps({"configs": len(configs), "arms": a.arms}))
    return 0


def cmd_choose(a) -> int:
    out = Path(a.out)
    configs = [json.loads(x) for x in open(out / "configs.jsonl")]
    res = choose(configs)
    write_new(out / "choice.json", json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "tied"}))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    s = sub.add_parser("questions")
    s.add_argument("rows")
    s.add_argument("out")
    s.add_argument("--families", required=True, help="teacher families.json (the gazetteer, D6 H1)")
    s.add_argument("--split", default="dev")
    s.add_argument("--z13-2", dest="z13_2", help="Z13-2 dev items (D6 H2)")
    s.add_argument("--kb", help="the Z13-2 kb.lp")
    s = sub.add_parser("synonyms")
    s.add_argument("rows")
    s.add_argument("out_file")
    s.add_argument("--families", required=True)
    s = sub.add_parser("score")
    s.add_argument("out")
    s.add_argument("arm", choices=["R0", "E", "X1", "X2"])
    s.add_argument("--x-dir", dest="x_dir", help="the fine-tuned directory of an X arm")
    s = sub.add_parser("pplus")
    s.add_argument("out")
    s.add_argument("--families", required=True)
    s.add_argument("--kb", help="the Z13-2 kb.lp, when questions hold Z13-2 items")
    s.add_argument("--synonyms", help="the P+ synonym list (D6 H9), written from train rows only")
    s = sub.add_parser("grid")
    s.add_argument("out")
    s.add_argument("arms", nargs="+")
    s = sub.add_parser("choose")
    s.add_argument("out")
    a = ap.parse_args()
    if getattr(a, "z13_2", None) and not a.kb:
        ap.error("--z13-2 needs --kb")
    return {"check": cmd_check, "questions": cmd_questions, "synonyms": cmd_synonyms, "score": cmd_score, "pplus": cmd_pplus,
            "grid": cmd_grid,
            "choose": cmd_choose}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
