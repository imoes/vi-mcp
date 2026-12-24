"""Print the Z18 result tables (Markdown) from score JSON files written by the frozen z18_score.py.

Usage: python z18_tables.py SCORE_PRIMARY.json [SCORE_SECONDARY.json]

Reads only the score files (counts per arm, bench and seed); it computes nothing new except formatting and,
for the secondary file, the per-cell difference to the primary.
"""
import json
import sys

BENCH_ORDER = ["pronto", "proverh", "folio", "pw", "easy", "medium"]


def load(path):
    with open(path) as f:
        return json.load(f)


def seeds(cell):
    return sorted(k for k in cell if k.isdigit())


def fail_str(failures):
    return ", ".join(f"{k} {v}" for k, v in sorted(failures.items())) or "none"


def arm_table(score, label):
    out = [f"### {label}", "",
           "| arm | bench | seed | correct / n | accuracy | Wilson lower | yield | acc. on answered | failures |",
           "|---|---|---|---|---|---|---|---|---|"]
    for arm, benches in score["arms"].items():
        for bench in [b for b in BENCH_ORDER if b in benches] + [b for b in benches if b not in BENCH_ORDER]:
            cell = benches[bench]
            med = cell.get("median_seed")
            for s in seeds(cell):
                r = cell[s]
                mark = " (median)" if str(med) == s else ""
                out.append(f"| {arm} | {bench} | {s}{mark} | {r['correct']} / {r['n']} | {r['accuracy']:.3f} | "
                           f"{r['wilson_lower']:.3f} | {r.get('yield', float('nan')):.3f} | "
                           f"{r.get('accuracy_on_answered', float('nan')):.3f} | {fail_str(r.get('failures', {}))} |")
    return "\n".join(out)


def gold_table(score, label):
    out = [f"### {label}: predictions by gold label (scorer field by_gold_label)", "",
           "| arm | bench | seed | counts |", "|---|---|---|---|"]
    for arm, benches in score["arms"].items():
        for bench in [b for b in BENCH_ORDER if b in benches]:
            cell = benches[bench]
            for s in seeds(cell):
                g = cell[s].get("by_gold_label", {})
                out.append(f"| {arm} | {bench} | {s} | " + ", ".join(f"{k} {v}" for k, v in sorted(g.items())) + " |")
    return "\n".join(out)


def forward_table(score, label):
    out = [f"### {label}: T-PW with the directional forward chainer (secondary, decides nothing)", "",
           "| arm | seed | correct / n | failures | by gold label |", "|---|---|---|---|---|"]
    for arm, benches in score["arms"].items():
        cell = benches.get("pw", {})
        for k in sorted(k for k in cell if k.endswith("_forward_chaining_secondary")):
            r = cell[k]
            if r is None:
                continue
            g = ", ".join(f"{a} {b}" for a, b in sorted(r.get("by_gold_label", {}).items()))
            out.append(f"| {arm} | {k.split('_')[0]} | {r['correct']} / {r['n']} | {fail_str(r.get('failures', {}))} | {g} |")
    return "\n".join(out)


def diff_table(prim, sec):
    out = ["### Secondary minus primary (cells that differ)", "",
           "| arm | bench | seed | primary correct | secondary correct | primary failures | secondary failures |",
           "|---|---|---|---|---|---|---|"]
    n = 0
    for arm, benches in prim["arms"].items():
        for bench, cell in benches.items():
            for s in seeds(cell):
                a, b = cell[s], sec["arms"][arm][bench][s]
                if a["correct"] != b["correct"] or a.get("failures") != b.get("failures"):
                    n += 1
                    out.append(f"| {arm} | {bench} | {s} | {a['correct']} | {b['correct']} | "
                               f"{fail_str(a.get('failures', {}))} | {fail_str(b.get('failures', {}))} |")
    if n == 0:
        out.append("| (none) | | | | | | |")
    return "\n".join(out)


def main(argv):
    prim = load(argv[0])
    print(arm_table(prim, "Primary (rerun/final)"))
    print()
    print(gold_table(prim, "Primary"))
    print()
    print(forward_table(prim, "Primary"))
    print()
    print("### Primary decision block\n\n```json\n" + json.dumps(prim["decision"], indent=1) + "\n```")
    print("\nGate 0: " + json.dumps(prim["gate0"]))
    if len(argv) > 1:
        sec = load(argv[1])
        print()
        print(diff_table(prim, sec))
        print()
        print(forward_table(sec, "Secondary"))
        print("\n### Secondary decision block\n\n```json\n" + json.dumps(sec["decision"], indent=1) + "\n```")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
