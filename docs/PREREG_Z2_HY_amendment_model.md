# PREREG_Z2_HY — amendment 3: the teacher model changes to the 35B; a complete new run into T35.jsonl

Dated 2026-12-03, before the first 35B request. Unchanged: the prereg 4b82cb1e, its frozen files, amendment 1 (window), amendment 2
(plumbing-only check on resume) and PREREG_Z2_TR (9cca99e7), except for the input path named in §4.

## 1. Decision and reason

- **The user's decision**, relayed by the coordinating session; received 2026-12-03 at 17:49:52Z (date -u). Z2 uses the 35B
  endpoint (/qwen35b, Qwen3.6-35B-A3B-UD-Q4_K_XL) instead of the 27B, because it is faster.
- **Context:**
  - The 27B was taken down for another test.
  - Night 2 was stopped cleanly at 17:44:28Z: T.jsonl had 991 rows, sha256
    e2b631fe6032d966dbf5bbdb20a6006d450151c775362259d52231ff2f1f175c, with 256 of 400 pairs complete and no request_failed row.
  - At 17:49Z the 27B's /props answered 502. The 35B's /props gave model_path /models/Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf, with
    4 slots and 0 processing.

## 2. Design (the coordinating session's)

- **One teacher per run.** The 35B writes a **complete** run over all 400 (task, seed) pairs into a **new** file, T35.jsonl.
- T.jsonl is not mixed in. Z2 counts task medians over 10 seeds, so seeds from two teachers inside one median would confound the
  factor under test.
- **T.jsonl (27B) stays untouched.** It is reported descriptively as "27B teacher, incomplete (256/400), stopped by an external
  host decision".
- **The arms T, TB, TH, TF (PREREG_Z2_HY) and TR (PREREG_Z2_TR) are all computed from T35.jsonl.**
- **Unchanged:**
  - prompt (T1 arm N), K = 8, seeds 0–9, the sampling_seed formula, temperature, top_k, thinking off, the check and verify code;
  - 1 request in flight, the /slots rule (fail-closed), the window 17:00–07:00Z (amendment 1);
  - the plumbing-only check of amendment 2 over the first 10 rows of each process: request_failed + no_rules ≤ 1.
- **The prediction is kept as written:** about 30 of 40, from PREREG_Z2_HY §1. It was made for the 27B and is not revised for
  the 35B.

## 3. Code

- **No code change is needed.** z2/teacher_z2_resume.py (amendment 2, 62bc6fa0…) takes the chat URL as `--url`.
  - t1/teacher.call sends no model name: the body is messages, temperature, top_k, seed and chat_template_kwargs only.
  - /slots and /v1/models are derived from that URL.
  - The endpoint is the only thing that changes, and it is an argument. The diff to any frozen or amended file is empty.
- **The model-identity check** is in the new start script start_t35.sh (local, not committed; its sha goes to the coordinator).
  It requires:
  - the 35B's /props model_path = /models/Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf (exit 13 otherwise);
  - for the first start, that T35.jsonl does not exist yet (exit 12). A later resume needs a new starter with the expected
    T35.jsonl sha, sent to the coordinator first, as for night 2;
  - the prereg, the 19 frozen files, amendment 2's sha file and this amendment's sha file (exits 10, 11, 14, 15).
- The 35B URL lives in the local notes (docs/LOKAL_T1.md, T35_URL), never in the repository.

## 4. PREREG_Z2_TR

- TR's teacher input becomes T35.jsonl: run_repair_tr.sh and score_z2tr.py receive it as TEACHER_JSONL.
- That is an input path, not a design change. The frozen TR files are unchanged.

## 5. Reporting

The RESULTs of Z2_HY and TR name three things:
- the model change (this amendment);
- night 2's gate stop at 17:03:24Z (amendment 2);
- the external interruption at 17:44:28Z.

The 27B rows (T.jsonl) appear as a descriptive line only.
