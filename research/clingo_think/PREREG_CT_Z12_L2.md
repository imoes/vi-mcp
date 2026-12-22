# PREREG CT Z12 lever 2: vote against repair at ≤ 3 calls, matched (evaluation only)

Status: **FROZEN** when its sha256 is in PREREG_CT_Z12_L2.sha256 and committed, before any GPU job. Draft (PREREG_CT_Z12_L2_DRAFT.md,
sha c025c984…, clingo-think 3111d57f) checked by the coordinator 2026-12-04 08:58Z: "OK to freeze and run on the 3070". Written after
the user's decision relayed by the coordinator (received 08:49:20Z, date -u); the user accepts sampling for this arm instead of greedy
decoding. Code: CODE_Z12_L2.sha256 (z12_vote.py, run_z12_l2_3070.sh, analyze_z12_l2.py, test_z12_vote.py).

**Changes from the checked draft (made before freezing, no data seen):**
- §3, who votes: made exact as "clingo on the item's facts gives exactly one answer set with exactly one answer/1 atom" (the draft
  said "whose clingo report is exactly one answer"; a report can add remarks to one answer, and such a program votes).
- §3: for a flagged item the stored first try is also re-scored with the Amendment 2 scorer; the stored score counts, and the number
  of disagreements is reported (a reproduction check). A CPU check on 80 items per file of GR seed 0, with the stored first try put in
  place of both samples, gave vote = retry = stored first try on every item and 0 disagreements (clingo 5.8.0).
- §6: outputs in runs_z12_l2/ of the job directory, never inside runs/GR_s*; the runner refuses if a vote file exists.

## 1. Question

At the same maximum of three model calls per item, does spending calls 2–3 on two freshly sampled programs and a vote solve more
held-out-phrasing items than spending them on repairs with the solver's report? The answer decides how the C1 loop of goal Z12
uses its calls in later arms.

Basis (exploratory, recounted 04.12.2026): GR repair with the item's own report did not beat repair with another item's report on
testD7 (358 vs 370, 354 vs 354, 318 vs 314); the report flags most failing first tries but also 141–304 of 600 gold programs
(PREREG_CT_S2_AMEND1.md). Literature: at equal response counts self-consistency beats debate-style correction (Huang et al., arXiv
2310.01798v2, Table 7); comparisons must be at comparable cost (Kamoi et al., arXiv 2406.01297, §6 checklist).

## 2. Models, items, nothing trained

- The three stored GR adapters of CT-S2 (seeds 0, 1, 2; job directory of the RTX 3070 host, runs/GR_s{0,1,2}/adapter, checked
  present 04.12.2026). No training.
- Test files of CT-S2 setting c2, unchanged (DATA_S2.sha256): **testD7** (primary) and testD5. 600 items each.
- Calls 1 and the repair condition come from the stored, hash-checked eval.json files of CT-S2 (inputs_seeds012.sha256); they are
  not generated again:
  - call 1 = the stored greedy first try ("gen", "report");
  - **repair** = the stored "info" result (≤ 2 repair rounds, own report, greedy; s2.py repair()).
- New generation only for the vote condition (§3).

## 3. Conditions (same trigger, same maximum of calls, same per-call budget)

Both conditions leave an item at call 1 when its first try is not flagged (s2.flagged: exactly one answer, no remark). Only flagged
first tries get calls 2–3.

- **repair** (stored): up to 2 repair rounds with the item's own report; the final program is the last one; scored semantic.
- **vote** (new): two programs sampled from the item's ORIGINAL prompt (no report, no mask), always both for a flagged item:
  - sampling: temperature 0.7, top_p 0.8, top_k 20, min_p 0 (the Qwen3 model card's recommendation for non-thinking mode, section
    "Switching Between Thinking and Non-Thinking Mode", read 04.12.2026); no presence penalty;
  - per-call token budget: the GR budget in audit.json (as S2); a budget hit makes that program "no answer";
  - seeds: before each batched generate call, torch.manual_seed(int(sha256("ct-z12-l2:GR_s{seed}:{file}:k{k}:b{batch_start}")[:8],
    16)), k ∈ {1, 2}; batches in item-id order, batch size 16 (the S2 eval default), the S2 OOM halving unchanged;
  - selection: each of the three programs (first try, sample 1, sample 2) for which clingo on the item's facts gives exactly one
    answer set with exactly one answer/1 atom casts one vote for that atom (budget hits never vote). The answer with most votes wins; a tie goes to the answer of the earliest program. The final program is the
    earliest program that gives the winning answer. If no program has exactly one answer, the final program is the first try;
  - scored semantic exactly as S2 (s2_score.semantic: the gold answer on the item's facts and agreement with the gold program on 20
    random fact sets), with the Amendment 2 scorer.
- **retry** (secondary, no extra generation): the earliest unflagged program among first try, sample 1, sample 2; else sample 2.
  It mirrors repair's stopping rule without feedback.

## 4. Hypotheses and decision (per seed; primary seed 0; replication = same direction in seeds 1 and 2)

- **L2-H1 (primary):** testD7, vote vs repair, paired by item, exact two-sided McNemar. Prediction stated before data (H): no
  difference larger than 3 points, because the dominant error (the inverse link copied unswapped, 204 of 207 clauses in every GR
  seed) is systematic, and a second attempt is what helps (info ≈ perm).
- **L2-H2 (secondary):** testD7, vote vs perm (stored). McNemar. Holm over H1–H2.
- **Decision rule (fixed now):**
  - vote > repair holds (Holm p < 0.05 in seed 0, same direction in seeds 1 and 2) → later C1 arms use the vote;
  - repair > vote holds → keep repair, and richer feedback (e.g. naming the relation that derives nothing) becomes a candidate;
  - neither holds → keep repair (fewer calls on average), and report that the loop's form is not the gap.
- **Falsifier of the research note's reading** (RESEARCH_Z12 §4, lever 2): repair exceeds vote by ≥ 5 points on testD7 in two of
  three seeds → the report's content is used after all.

## 5. Descriptive (registered)

- Solved shares per condition, file and seed; mean calls per item per condition (vote uses 3 on every flagged item, repair ≤ 3).
- The 188 testD7 items with an inverse link (z12_anatomy.json): solved per condition; inverse clause correct among sampled programs.
- Share of flagged items where at least one of the three programs is semantic (an upper bound for any selection rule).
- Answer-only, raw and chance-corrected, as S2.
- Not counted toward Z12: these adapters were trained on families 0–2 only; Z12 is not met by this lever alone.

## 6. Code (frozen with this text)

- research/clingo_think/z12_vote.py: loads one GR adapter with the S2 loader (z3q.tok_and_model), reads the stored eval.json,
  samples k = 1, 2 for flagged items as in §3, scores with s2_score (Amendment 2 version), writes vote.json (per item: the two
  sampled programs, their reports, the vote, the final program, semantic, calls).
- research/clingo_think/analyze_z12_l2.py: the tests of §4 and the descriptive counts of §5 from the stored eval.json and vote.json.
- Unit tests (CPU): the selection rule on hand-made reports (ties, no single answer, budget hit); seed derivation; no use of gold in
  the vote.
- A smoke on 16 items of testI before scoring, unscored, to measure seconds per batch.

## 7. Compute and schedule

- RTX 3070 only, inside the day window (06:00–21:30Z), vision server stopped and restarted as by the S2 runner. Watchdog with a hard
  limit of 3 h for the whole job (Schätzung of need: about 1.5–2 GPU h).
- Generations: about 2 × flagged first tries per seed and file. On testD5 ∪ testD7 the GR first tries flagged were about 696, 805
  and 791 of 1,200 (seeds 0–2; GR_first_try_report_classes_D5D7), so about 4,600 sampled programs in all.
- Basis of the time estimate: the S2 re-evaluation of G seed 1 took 3,734 s for five files with first tries and repairs.

## 8. Limits

- Sampling makes the vote arm stochastic; the seeds fix it only for the same hardware, driver and library versions.
- The repair condition is stored, not rerun; it used the original scorer in seeds 0–1 and the amended one in seed 2. No finished
  evaluation met a non-ASCII program, so the scores agree (paper §2.11.3, scorer incident).
- Evaluation only: whether a model trained for voting would gain more is not tested.
