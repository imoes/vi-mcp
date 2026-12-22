"""Z13-4 descriptive checks and lines that the pinned score script (a8de30af) does not compute. Written and committed before arm L
(stage-2 parts 3 and 4). Decides nothing; counts and hashes only, never question text.

  python3 -I scripts/z13_4_describe.py --data DATA --logic VI_LOGIC_TREE --L arm_L.jsonl --P arm_P.jsonl --out DESCRIBE.json

1. Meta checks of part 3 on each arm file: commit, tree_dirty false, smoke false, the four file shas and the script sha, kb sha; for
   L the start model equals the pinned gguf and model_changed is false. Any failure is listed; it makes the run a technical failure.
2. Part 4 line: the with_image / node_os items whose intended image is not offered by inventory_rules.mentioned() (expected 111):
   classes per arm, and the types of L's wrong goals there.
3. Exceptions (part 3 rule): items with final_error "exception", by error class; connection/HTTP ones flagged.
4. L's load record: busy slots before requests, waits, wait cap reached, rounds per item, grammar off rounds, finish reasons.
"""
import argparse
import hashlib
import json
import re
import statistics
import sys
from collections import Counter
from pathlib import Path

PIN = {"commit": "c7f0bfd55a3a97a509dd6e4d6f379b3ec3c8c190",
       "script_sha256": "1210065da4daead34e4ea41c251014e8cd303452719db5c21a2b086421d1a040",
       "files_sha256": {"vi_mcp/inventory_rules.py": "d4690366798e76f155c9a69c602ddb26f727409fbf8ce5062c5ff24556d131ef",
                        "vi_mcp/inventory_translate.py": "a3364aa76a7e6d5f640a57f56384e2c0e88bd7d3d129f0924c85e58f01d1a195",
                        "vi_mcp/inventory_facts.py": "43164da92453c2c310e3b007b32cdbaa72ed7327be3abc550997db83c8ee60d9",
                        "vi_mcp/rules/inventory.lp": "5930a3f4b3368f60dda4f93280997cb88098ebac0731f54ff0c560964c69479e"},
       "kb_sha256": "0dd7f5081a83be1e7b314d73a03659feb90a24dfa19dbfabb083aa85d6c3b9c9"}
MODEL = "/models/Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf"
DATA_PINS = {"gold.jsonl": "830a7ad2726cd7052aa72e2cd4f2f96172f5c70fc3b5447bc1a89e348a3f136d",
             "assignments.jsonl": "eb20d786b8cce0f8cc457980f6f0308615f1ca61e9b03e5805e72a4a3383c8c9",
             "questions.jsonl": "0ed78e98463709af031dbbe79abf656db84dfaad3c40d4a37653bd29037f94b1"}
KB = Path.home() / "Dev/data/z13-2/kb/kb.lp"
ATOM = re.compile(r'goal\((?:none|([a-z_]+),"([^"]+)",(?:"([^"]+)"|none))\)\.')
NET = re.compile(r"URLError|HTTPError|ConnectionError|ConnectionRefused|ConnectionReset|RemoteDisconnected|timed out|Timeout|"
                 r"IncompleteRead|socket", re.I)


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def jl(p) -> list:
    return [json.loads(x) for x in Path(p).read_text(encoding="utf-8").splitlines() if x.strip()]


def split(path):
    rows, meta = {}, []
    for r in jl(path):
        (meta.append(r) if r.get("kind") == "meta" else rows.__setitem__(r["id"], r))
    return rows, meta


def cls(final, gold):
    if final is None or final == "goal(none).":
        return "abstain"
    return "exact" if final in gold else "wrong_goal"


def meta_checks(meta: list, arm: str) -> list:
    bad = []
    phases = [m.get("phase") for m in meta]
    if phases != ["start", "end"]:
        bad.append(f"meta phases {phases}")
    for m in meta:
        p = m.get("phase")
        for k in ("commit", "script_sha256", "kb_sha256"):
            if m.get(k) != PIN[k]:
                bad.append(f"{p}: {k}")
        if m.get("files_sha256") != PIN["files_sha256"]:
            bad.append(f"{p}: files_sha256")
        if m.get("tree_dirty") is not False:
            bad.append(f"{p}: tree_dirty")
        if m.get("smoke") is not False:
            bad.append(f"{p}: smoke")
        if m.get("translator") != ("large" if arm == "L" else "parser"):
            bad.append(f"{p}: translator")
    if arm == "L":
        start = next((m for m in meta if m.get("phase") == "start"), {})
        end = next((m for m in meta if m.get("phase") == "end"), {})
        sm = start.get("model") or {}
        if sm.get("props") != MODEL and MODEL not in (sm.get("models") or []):
            bad.append(f"start model {sm}")
        if end.get("model_changed") is not False:
            bad.append(f"model_changed {end.get('model_changed')}")
    return bad


def main():
    ap = argparse.ArgumentParser()
    for a in ("--data", "--logic", "--L", "--P", "--out"):
        ap.add_argument(a, type=Path, required=True)
    a = ap.parse_args()
    for f, s in DATA_PINS.items():
        assert sha(a.data / f) == s, f"pin mismatch: {f}"
    sys.path.insert(0, str(a.logic))
    from vi_mcp import inventory_facts as F
    from vi_mcp import inventory_rules as R
    kb = F.Kb(sorted({x.strip() for x in KB.read_text().splitlines() if x.strip()}))
    images = kb.known_images()
    gold = {r["id"]: r["gold"] for r in jl(a.data / "gold.jsonl")}
    asg = {r["id"]: r for r in jl(a.data / "assignments.jsonl")}
    qs = {r["id"]: r["q"] for r in jl(a.data / "questions.jsonl")}

    img_ids = []
    for i, r in asg.items():
        if r["class"] in ("with_image", "node_os"):
            m = ATOM.fullmatch(r["intended"])
            img = m.group(3) if r["class"] == "with_image" else m.group(2)
            if img not in R.mentioned(qs[i], images):
                img_ids.append(i)
    rep = {"inputs": {**{f: sha(a.data / f) for f in DATA_PINS}, "L": sha(a.L), "P": sha(a.P), "script": sha(__file__)},
           "image_not_offered": {"n": len(img_ids),
                                 "by_class": dict(Counter(asg[i]["class"] for i in img_ids)),
                                 "answerable": sum(1 for i in img_ids if any(g != "goal(none)." for g in gold[i]))}}
    for arm, path in (("L", a.L), ("P", a.P)):
        rows, meta = split(path)
        d = {"meta_failures": meta_checks(meta, arm), "items": len(rows), "missing": sorted(set(gold) - set(rows))}
        c = {i: cls((rows.get(i) or {}).get("final"), gold[i]) for i in gold}
        wrong_types = Counter((ATOM.fullmatch(rows[i]["final"]).group(1) or "none") for i in img_ids
                              if c[i] == "wrong_goal" and rows.get(i))
        d["image_not_offered"] = {"classes": dict(Counter(c[i] for i in img_ids)), "wrong_goal_types": dict(wrong_types)}
        exc = [r for r in rows.values() if r.get("final_error") == "exception"]
        d["exceptions"] = {"n": len(exc), "by_class": dict(Counter((r.get("error") or "").split(":")[0] for r in exc)),
                           "network_or_http": sum(1 for r in exc if NET.search(r.get("error") or ""))}
        d["final_error"] = dict(Counter(str(r.get("final_error")) for r in rows.values()))
        if arm == "L":
            rd = [x for r in rows.values() for x in (r.get("rounds") or [])]
            waits = [x.get("wait_s") for x in rd if isinstance(x.get("wait_s"), (int, float))]
            d["load"] = {
                "requests": len(rd),
                "rounds_per_item": dict(sorted(Counter(len(r.get("rounds") or []) for r in rows.values()).items())),
                "busy_before": dict(Counter(str((x.get("slots_before") or {}).get("busy")) for x in rd)),
                "busy_after": dict(Counter(str((x.get("slots_after") or {}).get("busy")) for x in rd)),
                "slots_read_errors": sum(1 for x in rd if (x.get("slots_before") or {}).get("error")),
                "wait_s": {"n": len(waits), "median": statistics.median(waits) if waits else None,
                           "max": max(waits) if waits else None, "over_1s": sum(w > 1 for w in waits)},
                "wait_cap_reached": sum(1 for x in rd if x.get("wait_cap_reached")),
                "grammar_off_rounds": sum(1 for x in rd if x.get("grammar") is False),
                "finish": dict(Counter(str(x.get("finish")) for x in rd)),
                "round_errors": dict(Counter(str(x.get("error")) for x in rd)),
            }
        rep[arm] = d
    rep["technical_failure"] = bool(rep["L"]["meta_failures"] or rep["L"]["missing"] or rep["L"]["exceptions"]["network_or_http"])
    a.out.write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps({"technical_failure": rep["technical_failure"], "L_meta_failures": rep["L"]["meta_failures"],
                      "P_meta_failures": rep["P"]["meta_failures"], "image_not_offered": rep["image_not_offered"]}, indent=1))


if __name__ == "__main__":
    main()
