"""Z13-8 count (PREREG_Z13_8 §4–§6): image and unit offers under the old and the new left boundary on fresh items, model-free.

The rule is scripts/z13_7_offer.py, unchanged. Cost is slot-aware: a dropped image is cost only if a gold atom names it in an image
slot (with_image argument 2, node_os argument 1); a dropped unit only if a gold atom names it in a unit slot (absent_unit argument 2).
Prints counts only; cost items appear by id, stratum, class, kind and prefix shape, never with question text.

  python scripts/z13_8_count.py --logic LOGIC --kb KB.lp --fresh DIR --out OUT.json [--spent NAME QUESTIONS GOLD ...]
DIR holds assignments.jsonl (stratum, class), questions.jsonl and gold.jsonl (the stage-2 pinned files).
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import z13_7_offer as O  # noqa: E402

MIN_IMAGE_DROP, MIN_UNIT_DROP = 60, 10   # PREREG_Z13_8 §5 as amended (split verdict)
ATOM = re.compile(r'^goal\((\w+)(?:,("(?:[^"\\]|\\.)*"|none))?(?:,("(?:[^"\\]|\\.)*"|none))?\)\.?$')


def sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def jsonl(p: Path) -> list[dict]:
    return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]


def slots(atoms) -> dict:
    """{"image": set, "unit": set} named by the gold atoms in their typed slots."""
    out = {"image": set(), "unit": set()}
    for a in atoms:
        m = ATOM.match(a.strip())
        if not m:
            continue
        t, x, y = m.group(1), m.group(2), m.group(3)
        val = lambda s: json.loads(s) if s and s != "none" else None  # noqa: E731
        if t == "with_image" and val(y):
            out["image"].add(val(y))
        elif t == "node_os" and val(x):
            out["image"].add(val(x))
        elif t == "absent_unit" and val(y):
            out["unit"].add(val(y))
    return out


def prefix_shape(q: str, e: str) -> str:
    m = re.search(r"(\S*)/" + O._body(e) + r"(?![A-Za-z0-9_])", q, re.I)
    if not m:
        return "other"
    head = m.group(1)
    if "://" in head:
        return "url_path"
    if head.startswith("/") or head == "":
        return "absolute_path"
    first = head.split("/")[0]
    return "domain" if ("." in first or ":" in first) else "project_path"


def cp_upper_zero(n: int) -> float | None:
    """One-sided 95 % Clopper–Pearson upper bound for 0 events in n."""
    return round(1 - 0.05 ** (1 / n), 4) if n else None


def offers(q, units, images):
    return ({"unit": O.mentioned_old(q, units), "image": O.mentioned_old(q, images)},
            {"unit": O.mentioned(q, units, slash_boundary=True), "image": O.mentioned(q, images, slash_boundary=True)})


def count(items, units, images, ctrl, strata=None):
    """items: [(id, question, gold atoms)]. Updates ctrl; returns per-stratum counts and cost items."""
    per, cost_items = {}, []
    for i, q, atoms in items:
        s = (strata or {}).get(i, "all")
        c = per.setdefault(s, Counter())
        c["items"] += 1
        old, new = offers(q, units, images)
        ctrl["items"] += 1
        for k in ("unit", "image"):
            ctrl["subset_fail"] += not set(new[k]) <= set(old[k])
        ctrl["no_slash_identical_fail"] += ("/" not in q) and (old != new)
        eq = [(k, e) for k, g in (("image", images), ("unit", units)) for e in g if O.equivalent_prefix_occurs(q, e)]
        if eq:
            ctrl["equiv_prefix_items"] += 1
            ctrl["equiv_prefix_kept_fail"] += any(e not in new[k] for k, e in eq)
        dropped = {k: sorted(set(old[k]) - set(new[k])) for k in ("unit", "image")}
        sl = slots(atoms)
        unit_slot = bool(sl["unit"])          # the gold has a unit slot: only these items count for the unit verdict
        c["unit_slot_items"] += unit_slot
        if not (dropped["unit"] or dropped["image"]):
            continue
        c["items_with_drop"] += 1
        c["items_with_unit_drop"] += bool(dropped["unit"])
        c["items_with_image_drop"] += bool(dropped["image"])
        c["unit_slot_items_with_unit_drop"] += unit_slot and bool(dropped["unit"])
        c["unit_drop_outside_unit_slot_clean_by_slot"] += (not unit_slot) and bool(dropped["unit"])
        hits = [(k, e) for k in ("unit", "image") for e in dropped[k] if e in sl[k]]
        c["image_cost"] += any(k == "image" for k, _ in hits)
        c["unit_cost"] += any(k == "unit" for k, _ in hits)
        if hits:
            c["cost"] += 1
            cost_items.append({"id": i, "stratum": s, "kinds": sorted({k for k, _ in hits}),
                               "prefix_shape": sorted({prefix_shape(q, e) for _k, e in hits})})
        else:
            c["clean"] += 1
    return {s: dict(c) for s, c in per.items()}, cost_items


def verdict(tot: dict, control_failed: bool) -> dict:
    """The split verdict of PREREG_Z13_8 §5 (amended): image and unit judged apart, with the pre-registered consequence."""
    g = lambda k: tot.get(k, 0)  # noqa: E731
    if control_failed:
        return {"image": "FAIL", "unit": "FAIL", "consequence": "not cleared (a control failed)"}
    if g("image_cost"):
        img = "FAIL"
    elif g("items_with_image_drop") < MIN_IMAGE_DROP:
        img = f"NO DECISION (items_with_image_drop {g('items_with_image_drop')} < {MIN_IMAGE_DROP})"
    else:
        img = "PASS"
    if g("unit_cost"):
        unit = "FAIL"
    elif g("unit_slot_items_with_unit_drop") < MIN_UNIT_DROP:
        unit = f"NO DECISION (unit_slot_items_with_unit_drop {g('unit_slot_items_with_unit_drop')} < {MIN_UNIT_DROP})"
    else:
        unit = "PASS"
    if "FAIL" in (img, unit):
        cons = "not cleared"
    elif img == "PASS" and unit == "PASS":
        cons = "one rule for all entries cleared for a model test"
    elif img == "PASS":
        cons = "cleared for images only; units keep the old boundary"
    else:
        cons = "not cleared (image verdict undecided)"
    return {"image": img, "unit": unit, "consequence": cons}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--logic", required=True, type=Path)
    ap.add_argument("--kb", required=True, type=Path)
    ap.add_argument("--fresh", required=True, type=Path)
    ap.add_argument("--spent", nargs=3, action="append", default=[], metavar=("NAME", "QUESTIONS", "GOLD"))
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    sys.path.insert(0, str(a.logic))
    from vi_mcp import inventory_facts as F  # noqa: E402
    kb = F.Kb(sorted(set(x.strip() for x in a.kb.read_text().splitlines() if x.strip())))
    units, images = sorted(kb.known_units()), sorted(kb.known_images())
    git = lambda *c: subprocess.run(["git", "-C", str(a.logic), *c], capture_output=True, text=True).stdout.strip()  # noqa: E731
    fa, fq, fg = a.fresh / "assignments.jsonl", a.fresh / "questions.jsonl", a.fresh / "gold.jsonl"
    rep = {"meta": {"script_sha256": sha(Path(__file__)), "offer_sha256": sha(HERE / "z13_7_offer.py"), "kb_sha256": sha(a.kb),
                    "logic_head": git("rev-parse", "HEAD"), "logic_dirty": bool(git("status", "--porcelain")),
                    "fresh": {"assignments": sha(fa), "questions": sha(fq), "gold": sha(fg)},
                    "spent": {n: {"questions": sha(Path(q)), "gold": sha(Path(g))} for n, q, g in a.spent}}}
    strata = {r["id"]: r["stratum"] for r in jsonl(fa)}
    gold = {r["id"]: r["gold"] for r in jsonl(fg)}
    items = [(r["id"], r["q"], gold[r["id"]]) for r in jsonl(fq)]
    ctrl = Counter({"items": 0, "subset_fail": 0, "no_slash_identical_fail": 0, "equiv_prefix_items": 0,
                    "equiv_prefix_kept_fail": 0})
    per, cost_items = count(items, units, images, ctrl, strata)
    rep["controls"] = dict(ctrl)
    if any(v for k, v in ctrl.items() if k.endswith("_fail")):
        rep["verdict"] = dict(verdict({}, True), note="nothing else is read (PREREG_Z13_8 §5)")
        a.out.write_text(json.dumps(rep, indent=1))
        print(json.dumps(rep, indent=1))
        return 3
    tot = Counter()
    for c in per.values():
        tot.update(c)
    rep["fresh"] = {"per_stratum": per, "total": dict(tot), "cost_items": cost_items,
                    "cp_upper95_image_cost_per_image_drop":
                        cp_upper_zero(tot["items_with_image_drop"]) if tot["image_cost"] == 0 else None,
                    "cp_upper95_unit_cost_per_unit_slot_drop":
                        cp_upper_zero(tot["unit_slot_items_with_unit_drop"]) if tot["unit_cost"] == 0 else None,
                    "note": "unit_drop_outside_unit_slot_clean_by_slot is descriptive and does not count for the unit verdict"}
    rep["verdict"] = verdict(dict(tot), False)
    # descriptive only: spent sets, marked spent and partly read (Z13-7's 8 items)
    rep["spent_descriptive"] = {}
    for n, q, g in a.spent:
        gd = {r["id"]: r["gold"] for r in jsonl(Path(g))}
        c2 = Counter({"items": 0, "subset_fail": 0, "no_slash_identical_fail": 0, "equiv_prefix_items": 0,
                      "equiv_prefix_kept_fail": 0})
        p2, ci2 = count([(r["id"], r["q"], gd[r["id"]]) for r in jsonl(Path(q))], units, images, c2)
        rep["spent_descriptive"][n] = {"counts": p2.get("all", {}), "controls": dict(c2), "cost_items": len(ci2)}
    a.out.write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
