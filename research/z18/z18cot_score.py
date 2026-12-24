"""Z18COT scorer (PREREG_Z18COT.md §5-§7), CPU, after the slot's hashes went to the coordinator and it unsealed them.

usage: z18cot_score.py score COT_OUT COT_BUILD FB_OUT FB_BUILD DATA_DIR OUT.json
  COT_OUT    the slot's out/: lstar.json, cot_{greedy,s1,s2,s3}_{medium,hard}.jsonl
  COT_BUILD  the build of z18cot_data.py (cot_items_report.json: template and item hashes)
  FB_OUT     the frozen Z18FB slot out/ (OUT_Z18FB.sha256); only w_s2_medium.jsonl and inv_W_s2.jsonl are read
  FB_BUILD   the frozen Z18FB build (v_items_medium.jsonl, KIT_Z18FB.sha256)
  DATA_DIR   the Z18 data directory (the frozen R1.7 outputs, items and gold for medium and proverh)

H-C (§6): the Z18FB fallback on its deciding seed (s2) against C-greedy AND against the median C-sampled run, exact one-sided
McNemar each. The gate (§7) can only make the result NOT TESTABLE; it never changes a count. A runaway or an unparsed answer
counts as wrong. Everything on hard and every comparison other than H-C is descriptive.
"""
import json
import re
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_score as S          # noqa: E402
import z18c_breaks as C        # noqa: E402
import z18cot_data as CD       # noqa: E402
import z18fb_labels as FL      # noqa: E402
import z18fb_score as FS       # noqa: E402
import z18inv_score as IS      # noqa: E402
import z18v_gate_a1 as G       # noqa: E402
import z18v_score as VS        # noqa: E402
import z18v_step1 as ST        # noqa: E402

ALPHA = 0.05
MAX_INFRA = 5                         # 1 % of the 500 medium items, as in Z18V/Z18FB
LEVEL_BENCH = {"medium": "medium", "hard": "proverh"}
SAMPLED = ("s1", "s2", "s3")
LETTER = {"A": "True", "B": "False", "C": "Uncertain"}
# the frozen Z18FB fallback (RESULT_Z18FB §1, recounted by the coordinator)
FB_SEED = 2
FB_EXPECTED_CORRECT = 272
FB_FILE_PINS = {                      # OUT_Z18FB.sha256 lines 11 and 20
    "w_s2_medium.jsonl": "7a161804987ed1f8b8a137e36f1c435f62904dd88e01dcac5d02c79e090ba460",
    "inv_W_s2.jsonl": "a066fc029a77fb5263ab6bce4e955966e74f9e5a72327758933ea287a5e423b8",
}
FB_BUILD_PIN = "7604a852f63d9b663260195a05925ed986269ba3b80c4cee1eb2889c16d54151"     # v_items_medium.jsonl, KIT_Z18FB.sha256
HARD_BASELINE_EXPECTED = {"deciding_seed": 3, "correct": {1: 156, 2: 163, 3: 156}}   # RESULT_Z18V line 77, descriptive check
FENCE = re.compile(r"```(?:json)?", re.IGNORECASE)
ANSWER_KEY = re.compile(r'"answer"\s*:\s*"\s*\(?\s*([ABC])\b')
OPTION_PHRASE = re.compile(r"The correct option is:?\s*\(?\s*([ABC])\b")


# ------------------------------------------------------------------------------------------------------------ parser (§5)
def _json_objects(text):
    """Every balanced {...} substring that json.loads accepts as a dict, in order of their end position."""
    out, stack = [], []
    for j, ch in enumerate(text):
        if ch == "{":
            stack.append(j)
        elif ch == "}" and stack:
            i = stack.pop()
            try:
                obj = json.loads(text[i:j + 1])
            except ValueError:
                continue
            if isinstance(obj, dict):
                out.append((j, obj))
    out.sort(key=lambda x: x[0])
    return [o for _, o in out]


def _letter(value):
    if not isinstance(value, str):
        return None
    m = re.match(r"\s*\(?\s*([ABC])\b", value)
    return m.group(1) if m else None


def parse(raw):
    """-> (letter or None, rule): 1 the last JSON object with an answer key whose value starts with A, B or C; 2 the last
    '"answer": "X' in the text (JSON that does not load, e.g. unescaped quotes in the reasoning); 3 the last 'The correct option
    is: X'; else (None, 'unparsed')."""
    text = FENCE.sub("", raw or "")
    for obj in reversed(_json_objects(text)):
        if "answer" in obj:
            letter = _letter(obj["answer"])
            if letter:
                return letter, "json"
    m = ANSWER_KEY.findall(text)
    if m:
        return m[-1], "answer_key"
    m = OPTION_PHRASE.findall(text)
    if m:
        return m[-1], "option_phrase"
    return None, "unparsed"


def per_item_c(rows, ids, gold):
    """C's rows -> per-item list over `ids` (z18_score format plus pred and rule). A missing row is a failure 'missing'."""
    by_key = {str(r["key"]): r for r in rows or []}
    out = []
    for i in ids:
        r = by_key.get(str(i))
        if r is None:
            out.append({"id": i, "pred": None, "correct": False, "failure": "missing", "rule": None})
            continue
        if r.get("end") != "eos":
            out.append({"id": i, "pred": None, "correct": False, "failure": "runaway", "rule": None})
            continue
        letter, rule = parse(r.get("raw", ""))
        pred = LETTER.get(letter)
        out.append({"id": i, "pred": pred, "correct": pred is not None and pred == gold[i],
                    "failure": None if pred else "unparsed", "rule": rule})
    return out


# ------------------------------------------------------------------------------------------------------------ gate (§7)
def file_sha(path):
    p = Path(path)
    return sha256(p.read_bytes()).hexdigest() if p.exists() else None


def c_run_state(rows, ids, threshold):
    keys = {str(r["key"]) for r in rows or []}
    want = {str(i) for i in ids}
    t = G.touched(rows, want, threshold) if threshold is not None else {"long": set(), "infra": set(), "runaway_no_oom": set()}
    return {"state": "missing" if rows is None else ("complete" if want <= keys else "partial"), "rows": len(rows or []),
            "missing_keys": len(want - keys), "oom": {k: len(v) for k, v in t.items()}, "infra_items": len(t["infra"])}


def gate(cot_out, cot_build, fb_out, fb_build, data, med_ids):
    co = Path(cot_out)
    res = {"max_infra": MAX_INFRA, "reasons": [], "runs": {}, "pins": {}}
    # 4. frozen inputs
    for s in FS.SEEDS:
        ok = file_sha(Path(data) / C.PATHS["fol"].format(arm=FS.BASELINE, seed=s)) == FS.BASELINE_PINS[s]
        res["pins"][f"R1.7 s{s}"] = ok
        if not ok:
            res["reasons"].append(f"baseline R1.7 s{s}: the frozen output file is missing or differs from its pin")
    for name, pin in FB_FILE_PINS.items():
        ok = file_sha(Path(fb_out) / name) == pin
        res["pins"][f"Z18FB {name}"] = ok
        if not ok:
            res["reasons"].append(f"Z18FB {name}: missing or differs from OUT_Z18FB.sha256")
    ok = file_sha(Path(fb_build) / "v_items_medium.jsonl") == FB_BUILD_PIN
    res["pins"]["Z18FB v_items_medium.jsonl"] = ok
    if not ok:
        res["reasons"].append("Z18FB v_items_medium.jsonl: missing or differs from KIT_Z18FB.sha256")
    rep_path = Path(cot_build) / "cot_items_report.json"
    rep = json.loads(rep_path.read_text(encoding="utf-8")) if rep_path.exists() else None
    ok = rep is not None and rep.get("template_sha256") == CD.TEMPLATE_PINS
    res["pins"]["templates"] = ok
    if not ok:
        res["reasons"].append("templates: the build report is missing or its template hashes differ from the pins")
    # 1. preflight
    ls = G.lstar(co / "lstar.json")
    res["lstar"] = ls
    threshold = G.LONG_SHARE * ls["L_star"] if ls else None
    res["threshold_total_len"] = threshold
    if ls is None:
        res["reasons"].append("preflight L* missing")
    # 2./3. the medium C runs
    for name in ("greedy",) + SAMPLED:
        st = c_run_state(FS.load(co / f"cot_{name}_medium.jsonl"), med_ids, threshold)
        res["runs"][name] = st
        if st["state"] != "complete":
            res["reasons"].append(f"C-{name} medium output is {st['state']}")
        if st["infra_items"] > MAX_INFRA:
            res["reasons"].append(f"C-{name} medium: {st['infra_items']} items touched by infrastructure OOM (> {MAX_INFRA})")
    res["gate"] = "NOT TESTABLE" if res["reasons"] else "TESTABLE"
    return res


# ------------------------------------------------------------------------------------------------------------ verdict (§6)
def verdict(gate_ok, vs_greedy, vs_sampled):
    if not gate_ok or vs_greedy is None or vs_sampled is None:
        return "NOT TESTABLE"
    if any(v["a_correct"] <= v["b_correct"] for v in (vs_greedy, vs_sampled)):
        return "FALSIFIED"
    if any(v["p_one_sided"] >= ALPHA for v in (vs_greedy, vs_sampled)):
        return "NOT SHOWN"
    return "SUPPORTED"


def two_sided(b, c):
    """Exact two-sided McNemar p: min(1, 2 P(X >= max(b, c))), X ~ Binomial(b + c, 1/2)."""
    return min(1.0, 2 * S.mcnemar_one_sided(max(b, c), min(b, c)))


def compare(a, b):
    p = IS.paired(a, b)
    return dict(p, p_two_sided=two_sided(p["a_only"], p["b_only"]))


def c_block(per, gold, consts):
    n = len(per)
    out = dict(FL.label_table(per, gold), runaway=sum(x["failure"] == "runaway" for x in per),
               unparsed=sum(x["failure"] == "unparsed" for x in per), missing=sum(x["failure"] == "missing" for x in per),
               runaway_rate=(sum(x["failure"] == "runaway" for x in per) / n) if n else None,
               parse_rules=dict(sorted(Counter(x["rule"] for x in per if x["rule"]).items())))
    out["vs_constant"] = {label: compare(per, c) for label, c in consts.items()}
    return out


def fallback_s2(fb_out, fb_build, data):
    """The frozen Z18FB fallback on seed 2, rebuilt by the frozen functions (as in z18fb_labels.run)."""
    items = S.load_jsonl(Path(fb_build) / f"v_items_{FS.BENCH}.jsonl")
    z_items, gold = C.load_items(Path(data), FS.BENCH)
    if [it["id"] for it in items] != [it["id"] for it in z_items]:
        raise SystemExit("v_items_medium and items_medium differ in their ids")
    testable = {it["id"] for it in items if it["testable"]}
    b_per, b_sums, b_dec = FS.baseline_runs(Path(data), [it for it in z_items if it["id"] in testable], gold)
    if b_dec is None:
        return None, b_per, b_dec
    w_items = FS.load(Path(fb_out) / f"w_s{FB_SEED}_{FS.BENCH}.jsonl")
    w_rows = FS.load(Path(fb_out) / f"inv_W_s{FB_SEED}.jsonl")
    if w_items is None or w_rows is None:
        return None, b_per, b_dec
    per = VS.score_written(items, gold, w_items, IS.keyed_rows(w_rows), "writer_unparsed")
    if per is None:
        return None, b_per, b_dec
    return ST.fallback(per, b_per[b_dec])[0], b_per, b_dec


def score(cot_out, cot_build, fb_out, fb_build, data):
    co, data = Path(cot_out), Path(data)
    out = {"levels": {}}
    level_data = {}
    for level, bench in LEVEL_BENCH.items():
        z_items, gold = C.load_items(data, bench)
        level_data[level] = ([it["id"] for it in z_items], gold, z_items)
    med_ids, med_gold, _ = level_data["medium"]
    g = gate(co, cot_build, fb_out, fb_build, data, med_ids)
    out["gate"] = g
    fb, b_per_med, b_dec_med = fallback_s2(fb_out, fb_build, data)
    out["fallback"] = {"seed": FB_SEED, "baseline_deciding_seed": b_dec_med,
                       "correct": sum(x["correct"] for x in fb) if fb else None, "expected": FB_EXPECTED_CORRECT}
    fb_ok = fb is not None and b_dec_med == FS.BASELINE_EXPECTED["deciding_seed"] and \
        out["fallback"]["correct"] == FB_EXPECTED_CORRECT
    if not fb_ok:
        g["reasons"].append("the rebuilt Z18FB fallback differs from its frozen value (seed 2, 272, baseline deciding seed 2)")
        g["gate"] = "NOT TESTABLE"
    for level, (ids, gold, z_items) in level_data.items():
        consts = {"Uncertain": FL.constant_arm(ids, gold, "Uncertain")}
        if level == "hard":
            consts["False"] = FL.constant_arm(ids, gold, "False")
        lv = {"constants": {k: FL.label_table(v, gold) for k, v in consts.items()}, "runs": {}}
        per_runs = {}
        for name in ("greedy",) + SAMPLED:
            rows = FS.load(co / f"cot_{name}_{level}.jsonl")
            if rows is None:
                lv["runs"][name] = {"state": "missing"}
                continue
            per = per_item_c(rows, ids, gold)
            per_runs[name] = per
            lv["runs"][name] = dict(c_block(per, gold, consts), state=c_run_state(rows, ids, g["threshold_total_len"])["state"])
        sums = {int(n[1:]): (S.summarize(per_runs[n], gold) if n in per_runs else None) for n in SAMPLED}
        dec = S.median_seed(sums)
        lv["sampled_deciding_seed"] = dec
        # R1.7 on this level (descriptive)
        if level == "medium":
            b_per, b_dec = b_per_med, b_dec_med
        else:
            b_per, _, b_dec = FS.baseline_runs(data, z_items, gold)
            lv["baseline_expected"] = HARD_BASELINE_EXPECTED
        lv["baseline"] = {"deciding_seed": b_dec,
                          "correct": {str(s): (sum(x["correct"] for x in p) if p else None) for s, p in b_per.items()}}
        arms = {"greedy": per_runs.get("greedy"), "sampled_median": per_runs.get(f"s{dec}") if dec else None}
        lv["c_vs_r17"] = {k: (compare(v, b_per[b_dec]) if v is not None and b_dec else None) for k, v in arms.items()}
        out["levels"][level] = lv
        if level == "medium":
            vs_g = compare(fb, arms["greedy"]) if fb and arms["greedy"] is not None else None
            vs_s = compare(fb, arms["sampled_median"]) if fb and arms["sampled_median"] is not None else None
            out["H_C"] = {"fallback_vs_C_greedy": vs_g, "fallback_vs_C_sampled_median": vs_s,
                          "verdict": verdict(g["gate"] == "TESTABLE", vs_g, vs_s)}
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 7 or argv[0] != "score":
        raise SystemExit(__doc__)
    res = score(*argv[1:6])
    Path(argv[6]).write_text(json.dumps(res, indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(f"gate: {res['gate']['gate']} {res['gate']['reasons']}")
    print(f"H-C: {res['H_C']['verdict']}")
    for k in ("fallback_vs_C_greedy", "fallback_vs_C_sampled_median"):
        v = res["H_C"][k]
        if v:
            print(f"  {k}: {v['a_correct']} vs {v['b_correct']}  {v['a_only']}:{v['b_only']}  p={v['p_one_sided']:.3g}")
    for level, lv in res["levels"].items():
        for name, r in lv["runs"].items():
            if "correct" in r:
                print(f"{level} C-{name}: {r['correct']}/{r['n']} runaway {r['runaway']} unparsed {r['unparsed']} "
                      f"pred {r.get('predicted')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
