# Correction (2026-12-04): Z2's first teacher is the 177B model, not a 27B

- **What was wrong.** Strand 72's Z2 documents call the first teacher "the 27B": T.jsonl, nights 1–2, 2026-12-03, stopped at
  17:44:28Z. That was the endpoint alias's name, not the model's size.
- **What it is.** The same model as T1 and L1S2: Qwen3.8-Flash-Next, quantised UD-IQ4_XS, 176,943,899,520 parameters (177B).
- **Evidence.**
  - The coordinating session read the endpoint's /v1/models on 2026-12-04 at 09:05:14Z. It gave the id "qwen3.8-27b" and
    n_params 176,943,899,520.
  - Our own night-2 starters (local, not committed) checked the served model_path before any request against
    /models/UD-IQ4_XS/Qwen3.8-Flash-Next-UD-IQ4_XS-00001-of-00003.gguf. The check passed: it is the n2_checks_ok event of night 2.
  - The night logs record the model id "qwen3.8-27b" at 2026-12-03T01:49:16Z, 17:00:05Z and 17:16:49Z.
  - The second teacher, the 35B, is correct: Qwen3.6-35B-A3B-UD-Q4_K_XL; the coordinating session read 35,505,251,456 parameters.
- **What changes.**
  - No number, verdict or test changes. Every count stays as stated; only the model's size and identity were misnamed.
  - The comparison "27B vs 35B" is a comparison of a 177B model with a 35B mixture-of-experts model (A3B: about 3B active
    parameters). That the larger model verifies more often at its first sample is then less surprising than "27B beats 35B" read.
  - The amendment of PREREG_Z2_HY (amendment 3, frozen) says the 35B replaced "the 27B" because it is faster. That stays as frozen
    and is read with this correction.
- **Where the old name stands.** In these documents, every "27B" for the teacher means this 177B model, served under an alias
  named 27B:
  - RESULT_Z2_HY.md, RESULT_Z2_TR.md, RESEARCH_Z2_2026-12-03.md, RESEARCH_Z2_2026-12-04.md, RESEARCH_Z2_2026-12-04b.md;
  - PREREG_Z2_HY_amendment_model.md (frozen, not changed);
  - the docstrings of z2/explore_z2_union.py and z2/describe_z2_result.py (committed with output hashes, not changed).
  - The not-frozen draft PREREG_Z2_U_draft.md is corrected in place, with a note.
- **BabyLM:** neither model is on the BabyLM 2026 approved teacher list (Qwen 2.5/3/3.5 up to 9B). That holds for 177B as it did
  for the misnamed 27B.
