"""Gate d1 of the VI logic path (PLAN_VI_LOGIC_PATH §d, coordinator's changes of 03.12.2026). Runs from a LOCAL pinned data path: the
Z13-2 test set and its knowledge base are production inventory data and never enter this repository.

d1 (the one criterion): the ported template parser (vi_mcp.inventory_translate.parse_template), given for each of the 490 frozen
test items exactly the offer parser M got (research z3f_z13.py lists()), writes the same reply file byte for byte as parser M —
sha256 EXPECT_ATOMS below (RESULT_Z3F_Z13 §1 "Parser M … test_M.jsonl … sha256 9b87d15d…"). Any difference is a port defect.

End to end (descriptive; the number is fixed here before the first run): the packaged path inventory_rules.answer over the frozen
knowledge base with the parser's goals, scored with the research's score() rule (answer and coverage equal to the item's
reference). Expected: EXPECT_E2E right of 490 — source RESULT_Z13_2P.md:24 ("O … stays at Z13-2's 490 / 490") and DIARY_Z13_2.md:108
("S 490/490 right"). Named difference: arm O fetched pages by mention from a production copy's page texts; this gate has no page
texts (a new production copy needs the user's OK), so it starts from ALL pages of the frozen knowledge base (arm F's start) and a
mention search finds nothing.

usage: python scripts/logic_gate.py --scripts <vi-mcp-z13>/scripts --data <z13-2 data dir> --out <dir>
Prints and writes counts and hashes only — no item, question or answer text."""
import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

EXPECT_ATOMS = "9b87d15d6e60ee8c0047de27ececdc7e76068b9001b1d553aec188a8b1782da0"  # RESULT_Z3F_Z13 §1, parser M's test_M.jsonl
EXPECT_E2E = 490  # RESULT_Z13_2P.md:24 and DIARY_Z13_2.md:108
PINS = {"items/test_items.jsonl": "b643311c9a02b4025bb9ba8b09e059a29f09c9fda67fbff1b812ab50cfcfcd54",
        "for-z3f/test_search_cands.jsonl": "c091583702634d009f78a7b97d72f7b41464dafaeeb877eb656f8d648591e635"}
TEMPLATES_SHA = "18bf5d1aca74eac0a6ed82ba4593193acc7ee3da4a37f523f74a33920c53a4f6"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scripts", required=True, type=Path)
    ap.add_argument("--data", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    from vi_mcp import inventory_facts as F
    from vi_mcp import inventory_rules as R
    from vi_mcp import inventory_translate as T
    report = {"pins": {}, "templates_sha256": sha(T.TEMPLATES), "code": None}
    for rel, want in PINS.items():
        got = sha(a.data / rel)
        report["pins"][rel] = got == want
        if got != want:
            sys.exit(f"pin mismatch: {rel}")
    if report["templates_sha256"] != TEMPLATES_SHA:
        sys.exit("templates file changed")
    import subprocess
    report["code"] = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    # the research's own offer, exactly as parser M got it (z3f_z13.py setup / lists / cands_for)
    sys.path.insert(0, str(a.scripts))
    import z13_2_goal as G  # noqa: E402
    from z13_feasibility import place  # noqa: E402
    kb2 = G.Kb2(str(a.data / "kb/kb.lp"))
    items = [json.loads(x) for x in open(a.data / "items/test_items.jsonl")]
    srch = {r["id"]: r for r in map(json.loads, open(a.data / "for-z3f/test_search_cands.jsonl")) if r.get("valid")}
    a.out.mkdir(parents=True, exist_ok=True)
    replies = a.out / "test_parser_port.jsonl"
    goals = {}
    with open(replies, "w") as f:
        for it in items:
            if it["id"] not in srch:
                continue
            cands = [o for o in place(srch[it["id"]]["ranked"], srch[it["id"]]["plan"]) if o in kb2.by_page]
            lists = (G.names_for(kb2, cands, it["question"]), G.mentioned(it["question"], kb2.known_units()),
                     G.mentioned(it["question"], kb2.known_images()))
            goal, _reason = T.parse_template(it["question"], *lists)
            goals[it["id"]] = goal
            f.write(json.dumps({"id": it["id"], "reply": T.atom_str(goal), "budget_hit": False}, ensure_ascii=False) + "\n")
    report["rows"] = len(goals)
    report["atoms_sha256"] = sha(replies)
    report["d1_pass"] = report["atoms_sha256"] == EXPECT_ATOMS
    # end to end, descriptive: the packaged rules over the frozen knowledge base, all pages as the start, no page texts
    kb = F.Kb(sorted(set(x.strip() for x in (a.data / "kb/kb.lp").read_text().splitlines() if x.strip())))
    pages = F.Pages({})
    outcome = Counter()
    for it in items:
        if it["id"] not in goals:
            continue
        ref = it["reference"]
        if "state" in ref:
            outcome["reference_state"] += 1
            continue
        res = R.answer(kb, pages, list(kb.by_page), goals[it["id"]])
        if res["state"] != "answered":
            outcome[res["state"]] += 1
        elif res.get("answer") != ref["answer"]:
            outcome["wrong"] += 1
        elif ref.get("coverage") is not None and res.get("coverage") != ref["coverage"]:
            outcome["wrong_coverage"] += 1
        else:
            outcome["right"] += 1
    report["e2e"] = dict(outcome)
    report["e2e_expected_right"] = EXPECT_E2E
    report["e2e_matches_expected"] = outcome["right"] == EXPECT_E2E
    (a.out / "logic_gate.json").write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
