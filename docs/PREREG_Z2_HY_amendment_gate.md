# PREREG_Z2_HY — amendment 2: the plumbing gate is one gate per run; a resume checks plumbing only

Dated 2026-12-03, after night 2 stopped and before it is resumed. The prereg 4b82cb1e, its frozen files and amendment 1 are unchanged.

## What happened

- Night 2 started at 17:00:05Z. Its checks passed: model_path equal to night 1's, the frozen files 19/19 plus the prereg, and
  /v1/models qwen3.8-27b.
- The first 10 rows of the process are T.jsonl lines 792–801:
  - all 10 requests were answered with finish_reason stop; none was request_failed or no_rules;
  - stages: solved 5, train 3, does_not_translate_or_solve 2.
- teacher_z2.py counts does_not_translate_or_solve as not ok. It logged plumbing_gate_failed (ok_of_10 = 8) and exited 3 at
  **17:03:24Z**.
- T.jsonl then had 801 rows, sha256 8d29e5eab247e83e5c54b46933bfab5b7ad5ca3c332bd413200276b3dbef3876.
- **Why** (a calculation from night 1's own rate, not a test): night 1 had 140 does_not_translate_or_solve rows of 791 (0.177). At
  that rate, 10 fresh rows contain at least 2 such rows with probability 0.551. The gate is evaluated over the rows of the current
  process (teacher_z2.py lines 105–108). So every resume re-applies it, and it then measures the model's parse rate on the
  remaining, harder pairs, not the plumbing.

## Decision

The user, relayed by the coordinating session; received 2026-12-03 at 17:15:20Z (date -u). Option (a): resume night 2 with this
written amendment.

1. **Reading.** The plumbing gate of PREREG_Z2_HY §4 is one gate per run. Night 1 satisfied it (10/10). The per-process
   re-check is a property of the code, not of the design.
2. **Resume rule.** On every resume only plumbing is checked: over the first 10 rows of the process, request_failed + no_rules
   ≤ 1; otherwise exit 3 and report. does_not_translate_or_solve no longer counts in this check.
3. **Implementation:** a copy, z2/teacher_z2_resume.py, which differs from the frozen z2/teacher_z2.py only in the gate line.
   - teacher_z2.py is untouched.
   - The start script calls the copy, with the window 17:00-07:00 (amendment 1).
4. **Data.** The 10 night-2 rows (lines 792–801) stay as data. Nothing is rerun or dropped; the resume skips them as done.
5. **Report.** The RESULT of Z2_HY and of TR name the stop at 17:03:24Z and this amendment as a named deviation.
6. **Unchanged:** 1 request in flight, the /slots rule, the model-identity check, K, seeds, sampling seeds, prompt, the check,
   the CPU rules and everything in §3–§5.

## The change (unified diff)

```diff
--- z2/teacher_z2.py
+++ z2/teacher_z2_resume.py
@@ -103,7 +103,7 @@
                     f.write(json.dumps(row) + "\n"); f.flush()
                     log({k: row.get(k) for k in ("task", "seed", "sample", "stage", "latency_s")})
                     if len(first10) < 10:
-                        first10.append(row.get("stage") not in ("request_failed", "no_rules", "does_not_translate_or_solve"))
+                        first10.append(row.get("stage") not in ("request_failed", "no_rules"))  # amendment 2: plumbing only
                         if len(first10) == 10 and sum(first10) < 9:
                             log({"event": "plumbing_gate_failed", "ok_of_10": sum(first10)}); sys.exit(3)
                     if row.get("verified"):
```

| file | sha256 |
|---|---|
| z2/teacher_z2.py (frozen, unchanged) | 2fea9b72e09f17819121fa1fabb80a2728a0b97e767ce1511aa0a41960f03d4c |
| z2/teacher_z2_resume.py | 62bc6fa0dfeb9dd257ec9249660b80c0705be0dca79a75404258a307a91b29ad |

docs/PREREG_Z2_HY_amendment_gate.sha256 holds the sha of this file and of the copy. It is checked by the start script before the
resume.
