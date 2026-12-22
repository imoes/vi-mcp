"""Self-test of z13_3_score.py on KNOWN results, before it touches any Z13-3 test row (PREREG_Z13_3 §10). Standard library.

  python3 z13_3_score_selftest.py DEV_ITEMS DEV_SQL DEV_PAGE_V2

1. The development pilot's rows (already reported in §4a): A_sql = dev_sql, A_page = dev_page_v2, and the same rows stand in
   for S_T and R_f_T. Then per-type right and invalid must equal pilot_report_v2 (A_sql 1 invalid, A_page 4), and every
   self-comparison must be exactly 0 with CI [0.0, 0.0].
2. Synthetic rows with a known difference: on the development items, S_T right everywhere, A_sql right on none -> +100 points.
3. The verdict rules on their edges (strict inequalities, the 10-item floor).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z13_3_score as Z  # noqa: E402
from z13_2_score import load  # noqa: E402

KNOWN = {"A_sql": {"invalid": 1, "right": {"absent_unit": 21, "agree": 22, "count_containers": 30, "count_guests": 25,
                                           "count_stopped": 26, "node_os": 0, "with_image": 23}},
         "A_page": {"invalid": 4, "right": {"absent_unit": 9, "agree": 23, "count_containers": 26, "count_guests": 26,
                                            "count_stopped": 25, "node_os": 1, "with_image": 26}}}


def main(items_p, sql_p, page_p):
    items, sql, page = load(items_p), load(sql_p), load(page_p)
    fails = []
    check = lambda ok, what: ok or fails.append(what)  # noqa: E731
    # 1
    o = Z.score(items, {"S_T": sql, "R_f_T": page, "A_sql": sql, "A_page": page})
    for a, k in KNOWN.items():
        ag = o["agents"][a]
        check(ag["invalid"] == k["invalid"], f"{a} invalid {ag['invalid']}")
        check({t: v["right"] for t, v in ag["per_type"].items()} == k["right"], f"{a} right per type")
        check(ag["missing"] == 0 and ag["rows"] == 193, f"{a} rows {ag['rows']}")
    c1 = o["C1_S_T_minus_A_sql"]
    check(c1["n"] == 192 and c1["diff_points"] == 0 and c1["ci95_points"] == [0.0, 0.0] and c1["verdict"] == "practically_equal",
          f"C1 self {c1['n']} {c1['diff_points']} {c1['ci95_points']} {c1['verdict']}")
    for k in ("P_page_absent_unit", "P_page_with_image"):
        p = o["predictions_secondary"][k]
        check(p["diff_points"] == 0 and p["ci95_points"] == [0.0, 0.0] and p["verdict"] is False, f"{k} self")
    check(o["D_hops_node_os"]["verdict"] is None and o["D_hops_node_os"]["label"] == Z.HOPS_LABEL, "D_hops label")
    check(o["predictions_secondary"]["P_sql_absence_uncovered"]["subgroup_items"] ==
          sum(1 for i in items.values() if i["type"] == "absent_unit" and Z.uncovered(i)), "absence subgroup")
    # 2
    st = {i: {"id": i, "valid": True, "score": "right"} for i in items}
    no = {i: {"id": i, "valid": True, "score": "wrong"} for i in items}
    c = Z.score(items, {"S_T": st, "R_f_T": no, "A_sql": no, "A_page": no})["C1_S_T_minus_A_sql"]
    check(c["n"] == 193 and c["diff_points"] == 100.0 and c["ci95_points"] == [100.0, 100.0] and c["verdict"] == "beats",
          f"synthetic C1 {c['diff_points']} {c['ci95_points']}")
    # 3
    d = lambda lo, hi, n=50: {"x": "X", "y": "Y", "n": n, "ci95_points": [lo, hi]}  # noqa: E731
    check(Z.verdict_primary(d(0.01, 9)) == "beats", "beats edge")
    check(Z.verdict_primary(d(0.0, 4.9)) == "practically_equal", "lower 0 is not beats")
    check(Z.verdict_primary(d(-4.99, 4.99)) == "practically_equal", "equal band")
    check(Z.verdict_primary(d(-5.0, 1)) == "inconclusive", "band is open at -5")
    check(Z.verdict_primary(d(-1, 5.0)) == "inconclusive", "band is open at +5")
    check(Z.prediction(d(-4.99, 3), ("lower_above", -5))["verdict"] is True, "lower > -5")
    check(Z.prediction(d(-5.0, 3), ("lower_above", -5))["verdict"] is False, "lower = -5 fails")
    check(Z.prediction(d(-9, -0.01), ("upper_below", 0))["verdict"] is True, "upper < 0")
    check(Z.prediction(d(-9, 0.0), ("upper_below", 0))["verdict"] is False, "upper = 0 fails")
    check(Z.prediction(d(1, 9, n=9), ("lower_above", 0))["verdict"] is None, "n < 10 descriptive")
    print(json.dumps({"selftest": "FAIL" if fails else "PASS", "fails": fails}))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main(*sys.argv[1:4])
