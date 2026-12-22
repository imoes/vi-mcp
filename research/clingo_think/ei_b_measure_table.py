"""PREREG_CT_EI_B §7: apply the smoke exit rule to out/measure_s<seed>.json and print the measured §7 table (markdown).

Usage: python ei_b_measure_table.py <measure_s<seed>.json> <host label, e.g. "RTX 3070">

The host label is required (§7 carries one table per host); it is never defaulted.

The exit rule is fixed in the prereg: per_seed_h > 30 or verifier_timeout_share > 0.001 -> nothing runs, back to the
coordinator. Exit code 0 = the rule passes, 3 = it fails (the table is printed either way, marked)."""
import json
import sys

MAX_H, MAX_TIMEOUT_SHARE = 30.0, 0.001


def verdict(m):
    est, t = m["estimate"], m["times"]
    reasons = []
    if est["per_seed_h"] > MAX_H:
        reasons.append(f"per-seed {est['per_seed_h']} h > {MAX_H:g} h")
    if t["verifier_timeout_share"] > MAX_TIMEOUT_SHARE:
        reasons.append(f"verifier time-outs {t['verifier_timeout_share']:.4%} > {MAX_TIMEOUT_SHARE:.1%}")
    return (not reasons), reasons


def table(m, host):
    if not host or not host.strip():
        raise ValueError("host label required: §7 carries one table per host")
    est, t = m["estimate"], m["times"]
    rows = [
        ("drawing the 200 informative sets, once per question (1,000)", f"{t['draw_sets_per_question_s']} s per question", est["draw_sets_once_h"]),
        ("sampling + verification, 3 rounds × 1,000 questions (r1, r2b, r2c)",
         f"{t['sample_per_question_s']} s sampling + {t['verify_per_question_s']} s verification per question", est["sampling_3_rounds_h"]),
        ("training, 4 × 750 + 1,500 + 750 = 5,250 steps", f"{t['train_per_step_s']} s per step ({t['tokens_per_step']} tokens per step)", est["training_h"]),
        ("evaluation, 5 arms × (1,000 greedy + 200 × 8 samples)",
         f"{t['greedy_per_question_s']} s greedy, {t['sample_per_question_s']} s 8 samples per question", est["eval_5_arms_h"]),
    ]
    out = [f"| part | measured per unit ({host}, {m['questions']} questions, seed {m['seed']}) | per seed |", "|---|---|---|"]
    out += [f"| {a} | {b} | ≈ {c:.1f} h |" for a, b, c in rows]
    out.append(f"| **total** | | **≈ {est['per_seed_h']:.1f} h** |")
    out.append("")
    out.append(f"- verifier: {t['verified_programs']} programs verified, {t['verifier_timeouts']} time-outs "
               f"({t['verifier_timeout_share']:.4%}); budget hits in the samples: {m['budget_hits_in_samples']}; "
               f"uninformative among the {m['questions']} questions: {t['uninformative_questions']}")
    return "\n".join(out)


def main():
    if len(sys.argv) != 3 or not sys.argv[2].strip():
        sys.exit("usage: ei_b_measure_table.py <measure_s<seed>.json> <host label>  (the host label is required)")
    m = json.load(open(sys.argv[1], encoding="utf-8"))
    host = sys.argv[2]
    ok, reasons = verdict(m)
    print(table(m, host))
    print()
    print("EXIT RULE: PASS" if ok else "EXIT RULE: FAIL — " + "; ".join(reasons) + " -> nothing runs, back to the coordinator")
    sys.exit(0 if ok else 3)


if __name__ == "__main__":
    main()
