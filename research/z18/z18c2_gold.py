"""Z18 C-b (PREREG_Z18C2.md): a gold-and-scorer check of the frozen solver on the corrected FOLIO release.

usage: z18c2_gold.py run RELEASE_DIR OUT_DIR

RELEASE_DIR is a clone of https://github.com/dslab-uniud/Fixing-FOLIO-and-MALLS at the pinned commit. No model runs and no
reader output is read. The frozen z18_fol is used unchanged. Outputs: items.jsonl (one line per conclusion item), strings.jsonl
(one line per FOL string, M1), summary.json (M1-M3, H1, H2, K1, verdicts) and timing.json (wall times, kept out of the K2
comparison). Outputs hold ids, labels and class names, never formula or sentence text.
"""
import hashlib
import json
import math
import multiprocessing as mp
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_fol as F       # noqa: E402
import z18_score as S     # noqa: E402

RELEASE_COMMIT = "bac88aa1ca01c4b2fcf7ca05dad0a2c5623b2588"
DATA_REL = "core/dataset/datasets/folio/dataset_rawpairs.jsonl"
DATA_SHA = "9265b6d30f78e73d24b3676ce78de5e89939e89219de95956e863c8cd0262c30"
CLINGO_VERSION = "5.8.3"
ITEM_SECONDS = 120.0
H1_BAR, H1_FLOOR = 0.95, 30
H2_ALPHA, H2_FLOOR = 0.05, 10
LABELS = F.LABELS
ARMS = ("old", "new")


# ---------------------------------------------------------------------------------------------------------------- inputs
def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def split_top_and(text):
    """Split a formula string at every ∧ at parenthesis depth 0 (PREREG §3, the top-level ∧ split). Pieces are stripped."""
    pieces, depth, cur = [], 0, []
    for ch in text:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "∧" and depth == 0:
            pieces.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    pieces.append("".join(cur).strip())
    return pieces


def old_lines(text):
    """Old story: FOL_sentence_old split at newlines, empty lines dropped."""
    return [x.strip() for x in text.split("\n") if x.strip()]


def load_release(path):
    recs = [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]
    stories = {r["id"]: r for r in recs if r["id"].startswith("story_")}
    concls = [r for r in recs if r["id"].startswith("concl_")]
    return stories, concls


def story_of(concl_id):
    return "story_" + concl_id.split("_")[1]


def build_items(stories, concls):
    """-> list of items: id, metadata, and per arm the premise strings, the conclusion string and the labels."""
    items = []
    for c in concls:
        s = stories[story_of(c["id"])]
        bk = c.get("NLI_requires_more_info")
        new_prem = split_top_and(s["FOL_sentence_new"])
        bk_pieces = split_top_and(bk) if isinstance(bk, str) and bk.strip() else []
        items.append({
            "id": c["id"], "story": s["id"],
            "concl_corrected": c.get("corrected"), "story_corrected": s.get("corrected"),
            "is_original_correct": c.get("is_original_correct"), "has_bk": bool(bk_pieces),
            "old": {"premises": old_lines(s["FOL_sentence_old"]), "conclusion": c["FOL_sentence_old"],
                    "label": c.get("label_old"), "z3": c.get("label_old_z3")},
            "new": {"premises": new_prem + bk_pieces, "conclusion": c["FOL_sentence_new"],
                    "label": c.get("label"), "z3": c.get("label_z3")},
            "new_nobk": {"premises": new_prem, "conclusion": c["FOL_sentence_new"],
                         "label": c.get("label"), "z3": c.get("label_z3")} if bk_pieces else None,
        })
    return items


# ---------------------------------------------------------------------------------------------------------------- deciding
def parse_string(text):
    """-> (canonical AST, None) or (None, failure class). The FOLIO path of z18c_breaks.parse_gold, keeping the class."""
    if not isinstance(text, str):
        return None, "unnormalized"
    try:
        return F.canonical(F.parse(F.folio_formula(text))), None
    except F.Failure as e:
        return None, e.cls


def decide_strings(premises, conclusion):
    """-> {'label': .., 'failure': None} or {'label': None, 'failure': cls}. The first failing string decides the class."""
    nodes = []
    for t in list(premises) + [conclusion]:
        node, fail = parse_string(t)
        if fail:
            return {"label": None, "failure": fail}
        nodes.append(node)
    try:
        return {"label": F.decide_ast(nodes[:-1], nodes[-1]), "failure": None}
    except F.Failure as e:
        return {"label": None, "failure": e.cls}


def _child(q, premises, conclusion):
    q.put(decide_strings(premises, conclusion))


def decide_isolated(premises, conclusion, seconds=ITEM_SECONDS, target=_child):
    """Run one item in its own process; past `seconds` of wall clock it is killed and gets the class item_timeout."""
    q = mp.Queue()
    p = mp.Process(target=target, args=(q, premises, conclusion))
    p.start()
    p.join(seconds)
    if p.is_alive():
        p.kill()
        p.join()
        return {"label": None, "failure": "item_timeout"}
    try:
        return q.get(timeout=5)
    except Exception:   # the child died without an answer (e.g. killed by the memory limit)
        return {"label": None, "failure": "item_crash"}


# ---------------------------------------------------------------------------------------------------------------- measures
def outcome(res):
    return res["label"] if res["failure"] is None else "fail:" + res["failure"]


def hit(res, label):
    return res["failure"] is None and label in LABELS and res["label"] == label


def strings_m1(items, stories):
    """M1: one row per distinct FOL string occurrence (story lines/pieces once per story, conclusions once per item)."""
    rows, seen = [], set()
    for it in items:
        for arm in ARMS:
            if (arm, it["story"]) not in seen:
                seen.add((arm, it["story"]))
                s = stories[it["story"]]
                prem = old_lines(s["FOL_sentence_old"]) if arm == "old" else split_top_and(s["FOL_sentence_new"])
                for i, t in enumerate(prem):
                    rows.append({"arm": arm, "type": "story", "id": it["story"], "index": i,
                                 "corrected": it["story_corrected"], "failure": parse_string(t)[1]})
            rows.append({"arm": arm, "type": "conclusion", "id": it["id"], "index": 0,
                         "corrected": it["concl_corrected"], "failure": parse_string(it[arm]["conclusion"])[1]})
            if arm == "new" and it["has_bk"]:
                for i, t in enumerate(it["new"]["premises"][len(it["new_nobk"]["premises"]):]):
                    rows.append({"arm": "new", "type": "background", "id": it["id"], "index": i,
                                 "corrected": it["concl_corrected"], "failure": parse_string(t)[1]})
    return rows


def coverage(rows):
    out = defaultdict(lambda: {"n": 0, "parsed": 0, "failures": Counter()})
    for r in rows:
        for key in (f"{r['arm']}|all", f"{r['arm']}|{r['type']}", f"{r['arm']}|{r['type']}|corrected={r['corrected']}"):
            cell = out[key]
            cell["n"] += 1
            if r["failure"] is None:
                cell["parsed"] += 1
            else:
                cell["failures"][r["failure"]] += 1
    return {k: {"n": v["n"], "parsed": v["parsed"], "share": round(v["parsed"] / v["n"], 4) if v["n"] else None,
                "failures": dict(sorted(v["failures"].items()))} for k, v in sorted(out.items())}


def agreement(results, items, arm, field, groups):
    """Share of items whose decided label equals it[arm][field]; by group. field 'label' (M2) or 'z3' (M3, jointly decided)."""
    out = {}
    for gname, gfun in groups.items():
        cells = defaultdict(lambda: [0, 0])
        for it in items:
            res, ref = results[it["id"]][arm], it[arm][field]
            if field == "z3" and not (res["failure"] is None and ref in LABELS):
                continue
            c = cells[gfun(it)]
            c[1] += 1
            c[0] += hit(res, ref)
        out[gname] = {str(k): {"equal": v[0], "n": v[1], "share": round(v[0] / v[1], 4) if v[1] else None}
                      for k, v in sorted(cells.items(), key=lambda kv: str(kv[0]))}
    return out


GROUPS = {
    "all": lambda it: "all",
    "concl_corrected": lambda it: it["concl_corrected"],
    "story_corrected": lambda it: it["story_corrected"],
    "is_original_correct": lambda it: it["is_original_correct"],
}


def wilson(k, n, z=S.Z):
    if n == 0:
        return [0.0, 0.0]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def verdict_h1(equal, n):
    if n < H1_FLOOR:
        return "NOT TESTABLE"
    return "FALSIFIED" if equal / n < H1_BAR else "SUPPORTED"


def verdict_h2(b, c):
    """b: new right only, c: old right only (discordant pairs)."""
    if b + c < H2_FLOOR:
        return "NOT TESTABLE", None
    if b <= c:
        return "FALSIFIED", S.mcnemar_one_sided(b, c)
    p = S.mcnemar_one_sided(b, c)
    return ("NOT SHOWN" if p >= H2_ALPHA else "SUPPORTED"), p


def state(res, label):
    """equal | unequal (decided, differs from the label) | undecided (a failure class, or no usable label)."""
    if res["failure"] is not None:
        return "undecided"
    if label not in LABELS:
        return "undecided"
    return "equal" if res["label"] == label else "unequal"


def h1_block(items, results, arm, n_all):
    joint = [it for it in items if results[it["id"]][arm]["failure"] is None and it[arm]["z3"] in LABELS]
    dis = [{"id": it["id"], "ours": results[it["id"]][arm]["label"], "z3": it[arm]["z3"]}
           for it in joint if results[it["id"]][arm]["label"] != it[arm]["z3"]]
    eq = len(joint) - len(dis)
    return {"jointly_decided": len(joint), "of": n_all, "equal": eq,
            "share": round(eq / len(joint), 4) if joint else None, "wilson95": wilson(eq, len(joint)),
            "disagreements": dis}


def h2_block(items, results):
    """The paired H2 counts and the frozen decomposition of the discordant pairs (PREREG §5, fix 2)."""
    cells = Counter()
    for it in items:
        o = state(results[it["id"]]["old"], it["old"]["label"])
        n = state(results[it["id"]]["new"], it["new"]["label"])
        cells[(o, n)] += 1
    b = sum(v for (o, n), v in cells.items() if n == "equal" and o != "equal")
    c = sum(v for (o, n), v in cells.items() if o == "equal" and n != "equal")
    verdict, p = verdict_h2(b, c)
    parts = {"new_only_from_undecided": cells[("undecided", "equal")],
             "new_only_from_unequal": cells[("unequal", "equal")],
             "old_only_to_undecided": cells[("equal", "undecided")],
             "old_only_to_unequal": cells[("equal", "unequal")]}
    carrier = None
    if b:
        carrier = ("unequal->equal (gold content)" if parts["new_only_from_unequal"] > parts["new_only_from_undecided"]
                   else "undecided->equal (parse/decide coverage)" if parts["new_only_from_undecided"] >
                   parts["new_only_from_unequal"] else "tie")
    return {"n": len(items), "new_only": b, "old_only": c, "p_one_sided": p, "alpha": H2_ALPHA, "floor": H2_FLOOR,
            "verdict": verdict, "decomposition": parts, "carrier": carrier,
            "table_old_x_new": {f"{o}|{n}": v for (o, n), v in sorted(cells.items())}}


def k1_precheck(stories):
    """String level, before the solver: for stories with corrected = no, do the top-level ∧ pieces of the new text equal the old
    newline lines after the frozen normaliser? -> counts by class, and the ids per class."""
    classes = defaultdict(list)
    for sid, s in sorted(stories.items()):
        if s.get("corrected") != "no":
            continue
        old = [parse_string(t) for t in old_lines(s["FOL_sentence_old"])]
        new = [parse_string(t) for t in split_top_and(s["FOL_sentence_new"])]
        if any(f for _, f in old + new):
            cls = "parse failure"
        elif len(old) != len(new):
            cls = "piece count differs"
        elif [F.to_text(a) for a, _ in old] != [F.to_text(a) for a, _ in new]:
            cls = "normalised text differs"
        else:
            cls = "equal"
        classes[cls].append(sid)
    return {k: {"n": len(v), "ids": v} for k, v in sorted(classes.items())}


def summarize(items, results, rows, stories, unstable):
    primary = [it for it in items if not it["has_bk"]]
    bk_items = [it for it in items if it["has_bk"]]
    h1 = h1_block(primary, results, "new", len(primary))
    h1.update({"bar": H1_BAR, "floor": H1_FLOOR, "verdict": verdict_h1(h1["equal"], h1["jointly_decided"]),
               "jointly_decided_of_all": f"{h1['jointly_decided']}/{len(items)}"})
    k1_items = [it for it in primary if it["story_corrected"] == "no" and it["concl_corrected"] == "no"]
    k1_dis = [{"id": it["id"], "old": outcome(results[it["id"]]["old"]), "new": outcome(results[it["id"]]["new"])}
              for it in k1_items if outcome(results[it["id"]]["old"]) != outcome(results[it["id"]]["new"])]
    fails = {arm: dict(sorted(Counter(results[it["id"]][arm]["failure"] or "decided" for it in items).items()))
             for arm in ARMS}
    return {
        "n_items": len(items), "n_primary": len(primary), "n_background": len(bk_items),
        "unstable_timeout": unstable, "outcome_classes": fails,
        "M1_coverage": coverage(rows),
        "M2_solver_eq_label": {arm: agreement(results, primary, arm, "label", GROUPS) for arm in ARMS},
        "M3_solver_eq_z3": {arm: agreement(results, primary, arm, "z3", GROUPS) for arm in ARMS},
        "H1": h1,
        "H1_old_arm_descriptive": h1_block(primary, results, "old", len(primary)),
        "H2": h2_block(primary, results),
        "K1_precheck": k1_precheck(stories),
        "K1": {"n": len(k1_items), "disagreements": k1_dis,
               "verdict": "label-preserving" if not k1_dis else "NOT label-preserving"},
        "background_items": {
            "with_bk_in_new": [{"id": it["id"], "old": outcome(results[it["id"]]["old"]),
                                "new_with_bk": outcome(results[it["id"]]["new"]),
                                "new_without_bk": outcome(results[it["id"]]["new_nobk"]),
                                "label_old": it["old"]["label"], "label": it["new"]["label"], "z3": it["new"]["z3"]}
                               for it in bk_items]},
    }


# ---------------------------------------------------------------------------------------------------------------- run
TIMEOUT_CLASSES = ("timeout", "item_timeout")
SUB_ARMS = ("old", "new", "new_nobk")


def git_head(path):
    return subprocess.run(["git", "-C", str(path), "rev-parse", "HEAD"], capture_output=True, text=True,
                          check=True).stdout.strip()


def check_inputs(release_dir):
    import clingo
    data = Path(release_dir) / DATA_REL
    found = {"release_head": git_head(release_dir), "data_sha256": sha256(data), "clingo": clingo.__version__,
             "z18_fol_sha256": sha256(Path(F.__file__))}
    bad = [k for k, want in (("release_head", RELEASE_COMMIT), ("data_sha256", DATA_SHA), ("clingo", CLINGO_VERSION))
           if found[k] != want]
    return found, bad


def decide_pass(items, decide, timing, tag):
    import time
    res = {}
    for it in items:
        res[it["id"]] = {}
        for arm in SUB_ARMS:
            if it[arm] is None:
                continue
            t0 = time.monotonic()
            res[it["id"]][arm] = decide(it[arm]["premises"], it[arm]["conclusion"])
            timing[f"{tag}|{it['id']}|{arm}"] = round(time.monotonic() - t0, 3)
    return res


def merge_passes(items, p1, p2):
    """K2 (PREREG §5, fix 3): an item whose outcome differs between the passes in any arm, with a timeout class in either pass,
    becomes unstable_timeout in all its arms. Any other difference -> STOP. -> (results, unstable ids, other differences)."""
    unstable, other, results = [], [], {}
    for it in items:
        i = it["id"]
        diff = [a for a in p1[i] if outcome(p1[i][a]) != outcome(p2[i][a])]
        if not diff:
            results[i] = p1[i]
        elif all(p1[i][a]["failure"] in TIMEOUT_CLASSES or p2[i][a]["failure"] in TIMEOUT_CLASSES for a in diff):
            unstable.append(i)
            results[i] = {a: {"label": None, "failure": "unstable_timeout"} for a in p1[i]}
        else:
            other.append({"id": i, "arms": diff})
    return results, unstable, other


def run(release_dir, out_dir, decide=decide_isolated, check=True, second=None):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    found = {}
    if check:
        found, bad = check_inputs(release_dir)
        if bad:
            (out / "stop.json").write_text(json.dumps({"stop": "input pin mismatch", "fields": bad, "found": found},
                                                      indent=1) + "\n", encoding="utf-8")
            return 2
    stories, concls = load_release(Path(release_dir) / DATA_REL)
    items = build_items(stories, concls)
    timing = {}
    p1 = decide_pass(items, decide, timing, "pass1")
    p2 = decide_pass(items, second or decide, timing, "pass2")
    results, unstable, other = merge_passes(items, p1, p2)
    (out / "timing.json").write_text(json.dumps(timing, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    if other:
        (out / "stop.json").write_text(json.dumps({"stop": "K2: non-timeout difference between passes", "items": other},
                                                  indent=1) + "\n", encoding="utf-8")
        return 3
    rows = strings_m1(items, stories)
    with open(out / "items.jsonl", "w", encoding="utf-8") as f:
        for it in items:
            f.write(json.dumps({"id": it["id"], "story": it["story"], "concl_corrected": it["concl_corrected"],
                                "story_corrected": it["story_corrected"], "is_original_correct": it["is_original_correct"],
                                "has_bk": it["has_bk"],
                                **{arm: {"n_premises": len(it[arm]["premises"]), "label": it[arm]["label"],
                                         "z3": it[arm]["z3"], **results[it["id"]][arm]}
                                   for arm in SUB_ARMS if it[arm] is not None}},
                               ensure_ascii=False, sort_keys=True) + "\n")
    with open(out / "strings.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    summary = {"inputs": found, "interpreter": sys.executable, "python": sys.version.split()[0],
               **summarize(items, results, rows, stories, unstable)}
    (out / "summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True, ensure_ascii=False) + "\n",
                                      encoding="utf-8")
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 3 or argv[0] != "run":
        print(__doc__, file=sys.stderr)
        return 2
    return run(argv[1], argv[2])


if __name__ == "__main__":
    sys.exit(main())
