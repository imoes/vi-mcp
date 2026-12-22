"""Z13-7 count (PREREG_Z13_7 §5–§7): image offers under the old and the new left boundary, model-free.

Usage (after the coordinator's GO only):
  python scripts/z13_7_count.py --logic LOGIC_TREE --kb KB.lp \
    --set z13_4 Q4.jsonl GOLD4.jsonl ARM_L4.jsonl --set z13_6 Q6.jsonl GOLD6.jsonl ARM_LVC6.jsonl \
    --harness z13_6 --out OUT.json

Order inside one run is the frozen counting order: harness (stop on mismatch), controls, dropped entries and classes per set in the
given order, then the descriptive join. Prints only counts; item ids appear only for the read items q107, q213, q575 and for cost
items (by id, prefix shape and class, never the question text).
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import z13_7_offer as O  # noqa: E402

READ_ITEMS = ("q107", "q213", "q575")
PUBLISHED_WRONG = {"z13_4": 87, "z13_6": 4}
QUOTED = re.compile(r'"([^"]*)"')


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def jsonl(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]


def norm(atom: str) -> str:
    return atom.strip().rstrip(".").strip()


def prefix_shape(q: str, e: str) -> str:
    """Shape of the text directly before the occurrence of e after a "/": domain (a "." or ":" in the last path-free word before
    the first "/"), project path, or other. Class only, never the text."""
    m = re.search(r"([A-Za-z0-9_.:/-]*)/" + O._body(e) + r"(?![A-Za-z0-9_])", q, re.I)
    if not m:
        return "other"
    head = m.group(1).split("/")[0]
    return "domain" if ("." in head or ":" in head) else "project_path"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--logic", required=True, type=Path)
    ap.add_argument("--kb", required=True, type=Path)
    ap.add_argument("--set", nargs=4, action="append", required=True, metavar=("NAME", "QUESTIONS", "GOLD", "ARM"))
    ap.add_argument("--harness", required=True, help="name of the set whose ARM file holds the recorded offer sizes")
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()

    sys.path.insert(0, str(a.logic))
    from vi_mcp import inventory_facts as F  # noqa: E402
    kb = F.Kb(sorted(set(x.strip() for x in a.kb.read_text().splitlines() if x.strip())))
    units, images = sorted(kb.known_units()), sorted(kb.known_images())
    git = lambda *c: subprocess.run(["git", "-C", str(a.logic), *c], capture_output=True, text=True).stdout.strip()  # noqa: E731
    rep = {"meta": {"script_sha256": sha(Path(__file__)), "offer_sha256": sha(HERE / "z13_7_offer.py"), "kb_sha256": sha(a.kb),
                    "logic_head": git("rev-parse", "HEAD"), "logic_dirty": bool(git("status", "--porcelain")),
                    "files": {n: {"questions": sha(Path(q)), "gold": sha(Path(g)), "arm": sha(Path(r))} for n, q, g, r in a.set},
                    "kb_units": len(units), "kb_images": len(images)}}
    sets = {n: (jsonl(Path(q)), {r["id"]: r for r in jsonl(Path(g))},
                {r["id"]: r for r in jsonl(Path(r_)) if "id" in r and "final" in r}) for n, q, g, r_ in a.set}

    # 1 harness: the old offer sizes equal the recorded sizes (stop on any mismatch)
    qs, _gold, arm = sets[a.harness]
    mism = [it["id"] for it in qs
            if (len(O.mentioned_old(it["q"], units)), len(O.mentioned_old(it["q"], images)))
            != (arm[it["id"]]["sizes"]["units"], arm[it["id"]]["sizes"]["images"])]
    rep["harness"] = {"set": a.harness, "items": len(qs), "match": len(qs) - len(mism), "mismatch": len(mism)}
    if mism:
        rep["stopped"] = "harness mismatch: nothing else is read (PREREG_Z13_7 §6)"
        a.out.write_text(json.dumps(rep, indent=1))
        print(json.dumps(rep, indent=1))
        return 2

    # 2 controls, then 3 dropped entries per set in the given order
    ctrl = {"units_identical_fail": 0, "subset_fail": 0, "no_slash_identical_fail": 0, "equiv_prefix_items": 0,
            "equiv_prefix_kept_fail": 0, "items": 0}
    per_set, cost_items, offers = {}, [], {}
    for n, (qs, gold, _arm) in sets.items():
        for it in qs:
            q = it["q"]
            ctrl["items"] += 1
            uo, un = O.mentioned_old(q, units), O.mentioned(q, units, slash_boundary=True)
            io, inew = O.mentioned_old(q, images), O.mentioned(q, images, slash_boundary=True)
            ctrl["units_identical_fail"] += uo != un
            ctrl["subset_fail"] += not set(inew) <= set(io)
            ctrl["no_slash_identical_fail"] += ("/" not in q) and (io != inew or uo != un)
            eq = [e for e in images + units if O.equivalent_prefix_occurs(q, e)]
            if eq:
                ctrl["equiv_prefix_items"] += 1
                ctrl["equiv_prefix_kept_fail"] += any(e not in set(inew) | set(un) for e in eq)
            offers[(n, it["id"])] = sorted(set(io) - set(inew))
    rep["controls"] = ctrl
    if any(v for k, v in ctrl.items() if k.endswith("_fail")):
        rep["stopped"] = "a control failed: the implementation is wrong, nothing else is read (PREREG_Z13_7 §6)"
        a.out.write_text(json.dumps(rep, indent=1))
        print(json.dumps(rep, indent=1))
        return 3

    for n, (qs, gold, arm) in sets.items():
        s = {"items": len(qs), "items_with_dropped": 0, "dropped_entries": 0, "cost": 0, "clean": 0,
             "gain_read": 0, "gain_other": 0, "recorded_wrong": 0, "recorded_classified": 0}
        for it in qs:
            i = it["id"]
            dropped = offers[(n, i)]
            g_atoms = [norm(x) for x in gold[i]["gold"]]
            g_args = {v for x in g_atoms for v in QUOTED.findall(x)}
            fin = norm(arm[i]["final"]) if i in arm else None
            wrong = fin is not None and fin not in ("", "goal(none)") and fin not in g_atoms
            if fin is not None:
                s["recorded_classified"] += 1
                s["recorded_wrong"] += wrong
            if not dropped:
                continue
            s["items_with_dropped"] += 1
            s["dropped_entries"] += len(dropped)
            if any(e in g_args for e in dropped):
                s["cost"] += 1
                cost_items.append({"set": n, "id": i,
                                   "prefix_shape": sorted({prefix_shape(it["q"], e) for e in dropped if e in g_args})})
            else:
                s["clean"] += 1
                if wrong and any(e in QUOTED.findall(fin) for e in dropped):
                    s["gain_read" if (n == "z13_6" and i in READ_ITEMS) else "gain_other"] += 1
        per_set[n] = s
    rep["sets"] = per_set
    # The gain numbers are valid only if this classification reproduces the published wrong-goal counts (RESULT_Z13_4: 87 of 600
    # for arm L; RESULT_Z13_6: 4 of 599 for LVc). A mismatch voids the descriptive part, not the decision.
    rep["descriptive_valid"] = {n: per_set[n]["recorded_wrong"] == PUBLISHED_WRONG.get(n) for n in per_set}
    rep["cost_items"] = cost_items
    rep["read_items_lose_nginx"] = {i: ("nginx" in offers.get(("z13_6", i), [])) for i in READ_ITEMS}
    cost = sum(s["cost"] for s in per_set.values())
    passed = cost == 0 and all(rep["read_items_lose_nginx"].values())
    rep["verdict"] = {"cost_total": cost, "verdict": "PASS" if passed else "FAIL",
                      "failing": [] if passed else (["cost>=1"] if cost else []) +
                      [f"{i} keeps nginx" for i, v in rep["read_items_lose_nginx"].items() if not v]}
    a.out.write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
