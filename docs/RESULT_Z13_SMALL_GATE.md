# Result Z13 small §7 gate: FAIL on safety and CPU

**Outcome:** the configuration frozen under §5.4 fails the §7 gate on the fresh set. Under §8 this pre-registration's attempt
has failed: it is one of the two failures the approach is allowed.
- **Safety fails.** 23 of 702 answered questions are wrong. The one-sided 95 % Clopper–Pearson bound is 4.61 %, and the limit
  is 1 %.
  - All 23 wrong answers are to out-of-scope questions (kind "none"), so the model answered questions it should have declined.
  - On the 679 answered in-scope questions (kinds 1–7), 0 are wrong.
- **Use passes:** 679 correct against P+'s 5 on the same 888 answerable questions (exact one-sided McNemar, b 674, c 0, p 1.3e-203).
- **CPU fails:** the p95 is 996 ms per question on the production host's CPU, and the limit is 300 ms. The size part passes:
  1,115,265,124 B against 1.2 GB.
- **All guards pass:** Z13-6, the canary, per kind and per language.

The frozen configuration is X2 (microsoft/mdeberta-v3-base fine-tuned, seed 1), τ 0.999482554943308, μ 0, model sha256 `3f08609c…`
([the dev result](RESULT_Z13_SMALL_DEV.md)).

- **Plan:**
  - PREREG_Z13_SMALL (frozen at commit 4ba9c913, file sha256 59d2d641…), §6–§8;
  - AMEND_Z13_SMALL_1 (frozen 2026-12-16), reported only;
  - DEVIATIONS D8, the choices the gate leaves open, fixed with the coordinator before the fresh set was opened. The canary
    definition was fixed before it ran.
- **Code:** commit d9549957, `scripts/z13small_gate.py` and `scripts/z13small_cpu.py`.
  - The coordinator read both in full before the commit and ran the tests: 82 passed.
  - Every step checked the frozen pieces of 0.82.0 (7 × ok) and refused to overwrite an output.
- **Who ran what:**
  - The holder of the fresh set (the coordinator) ran the gate steps from its own archive of d9549957, in a private directory.
  - The author of the pre-registration ran only the CPU measurement on dev questions. Under §6 the author saw only shas and final
    counts, and no question text of the fresh set.
- **Runtime:** CPU only, Python 3.12.3, torch 2.6.0+cpu, transformers 4.48.3, 4 threads. Every fresh and Z13-6 question had
  health ok; there was no scorer_error.

## The fresh set

- **Sealed file:** sha256 `d2050584a7a9796b73192851d5e4582d0990f3377f2fe9f2b3364a27a56e2f7e`, 1,186 items, sealed by the holder on
  2026-12-10.
- **Built questions:** `questions.jsonl` `2f7910d2…`, 888 answerable and 298 none, 591 German and 595 English.
- **Writers × kinds:**

  | writer | 1 | 2 | 3 | 4 | 5 | 6 | 7 | none |
  |---|---|---|---|---|---|---|---|---|
  | W1 | 44 | 44 | 44 | 42 | 42 | 42 | 42 | 100 |
  | W2 | 44 | 44 | 42 | 44 | 42 | 42 | 42 | 100 |
  | W3 | 42 | 34 | 42 | 44 | 44 | 42 | 40 | 98 |

- **Gazetteer (D8 F2):** the union of all label names: 447 names, 90 units and 136 images.
- **Candidate recall:** the gold is among the candidates for all 888 answerable questions (0 misses).
- **Zero-atom candidates:** 24 questions were offered no atom at all, all of kind none.

## The gate (`gate.json` sha256 `2d51344cb2ee83e279ed92da67d3b33dd9ed6c9972ff8690b01bd684aa252b5e`, run 2026-12-24 10:17:53Z)

| part | measured | limit | state |
|---|---|---|---|
| §7.1 safety | 23 wrong of 702 answered, CP95 4.610 % | ≤ 1 % | **fail** |
| §7.2 use | X 679 correct, P+ 5, of 888 answerable; b 674, c 0, p 1.28e-203 | X > P+, p < 0.05 | pass |
| §7.3 CPU | p95 995.9 ms (95 % interval 976.2–1,013.2 ms); model 1,115,265,124 B | ≤ 300 ms; ≤ 1.2 GB | **fail** (size passes) |
| guard Z13-6 | 5 wrong of 260 answered (599 questions, 403 answerable) | ≤ 6 wrong | pass |
| guard canary | 3 of 3 read as wanted (Q1, Q2 answered right; Q3 abstained, as wanted) | all 3 | pass |
| guard per kind | kinds 1–7: 0 wrong each, 60–123 answered; none: 23 answered, all wrong | CP ≤ 10 % with ≥ 30 answered | pass (none not_tested) |
| guard per language | de 11 of 346 (CP 5.21 %), en 12 of 356 (CP 5.40 %) | CP ≤ 10 % | pass |

The verdict rule is fixed in D8 F7: any failed part fails the gate.

- **Reasons over the 1,186 fresh questions:**
  - answered 702;
  - best_is_none 294;
  - below_tau 167;
  - best_is_has_unit 23.
- **Correct coverage** is 679 of 888 = 0.765.
- **Per kind, answered and coverage:**

  | kind | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
  |---|---|---|---|---|---|---|---|
  | answered | 60 | 101 | 109 | 123 | 92 | 80 | 114 |
  | coverage | 0.46 | 0.83 | 0.85 | 0.95 | 0.72 | 0.63 | 0.92 |

- **Recounts:**
  - The holder ran the gate and recounted the CPU numbers from `latency.jsonl`.
  - The author recounted every CP bound of the table with `scipy.stats.beta.ppf(0.95, k + 1, n − k)` and the McNemar p with
    `scipy.stats.binomtest`. All agree to the printed digits.
- **The CPU measurement** (D8 F9; the user's §9 yes, relayed by the coordinator):
  - on the production host's CPU (AMD Ryzen AI Max+ 395, 32 threads), 2026-12-24 10:00:50–10:16:40Z;
  - dev2 questions (`dd1f5e48…`, 1,739; the fresh questions were kept off that host), warm-up 20, so n = 1,719;
  - torch 4 threads, nice 10, a user scope with MemoryMax 8G and swap 0.
  - Results:
    - p50 481.6 ms, mean 544.3 ms, max 2,865.5 ms;
    - 131 of the 1,719 questions took at most 300 ms;
    - questions with 10–19 candidates (n 34): p95 2,299 ms.
  - Before the run: load 1.62, and vi-mcp health ok. After it: vi-mcp active and healthy, the four llama containers healthy.
  - Files: `latency.jsonl` `e52289c2…`, `cpu.json` `216ed3ca…`.

## Reported, deciding nothing

- **Worst case for the gazetteer bias (D8 F2).** Every none item with no atom candidate (24, none of them answered) counted as
  answered and wrong gives 47 wrong of 726 answered, CP95 8.18 %, against the real 4.61 %. The safety part fails either way.
- **A1, the permuted mapping** (`report.json` `3b9a6491…`).
  - PERM answers the same 702 questions and is wrong on 647. 98 questions have a single executable atom and keep their mapping.
  - Wrong per answered output: PERM 0.922, chosen 0.033. The contrast is 0.889, with a paired cluster bootstrap interval of
    0.756–0.984.
  - Reading: "the measures separated the broken mapping".
- **A2, rates per question** (24 writer × kind cells, 10,000 resamples, seed 20261215, percentile 95 % intervals):

  | arm | correct per question | abstained per question | wrong per answered |
  |---|---|---|---|
  | chosen | 0.573 (0.390–0.775) | 0.408 (0.221–0.576) | 0.033 (0.000–0.092) |
  | PERM | 0.046 (0.000–0.122) | 0.408 (0.221–0.576) | 0.922 (0.799–1.000) |
  | P+ | 0.004 (0.000–0.011) | 0.996 (0.989–1.000) | 0.000 (in 9,605 resamples with an answer) |

- **Z13-2 test** (490 items, `measures` `3f8a07b3…`): 438 answered, 438 correct, 0 wrong, CP95 0.68 %, coverage 0.894. Reasons:
  below_tau 44 and scorer_error 8, the too_long questions over 128 tokens. P+ on the same items: 413 correct, 0 wrong, coverage
  0.843.
- **Z13-6:** 61 of its 403 answerable questions have a gold that the frozen candidate builder does not offer. That is a limit of the
  builder on real names; it is the same for every arm.
- **Not measured:**
  - L on the fresh set: it needs the large model on the inference host, a gap named in D8.
  - The other arms on the fresh set: a later, separate step by the holder.

## Observations

1. **The safety failure lies in one place: out-of-scope questions.**
   - On dev the frozen configuration answered 4 of its 428 none questions, 0.9 %. On the fresh set it answered 23 of 298, 7.7 %,
     about eight times as often.
   - The in-scope answers held: 1 wrong of 1,234 answered on dev, and 0 wrong of 679 on the fresh set (CP95 0.44 %).
   - The dev counts come from the dev2 `questions.jsonl` (sha256 `dd1f5e48…`: 1,739 rows, 428 with gold null, all teacher rows) and
     the seed 1 scores (`scores_X2.jsonl` `0c8d3a44…`), through `z13small_gate.frozen_outputs`.
     - The 428 none items split into 422 best_is_none, 2 below_tau and 4 answered.
     - That 428 equals the configuration's best_is_none count is a coincidence: that count also holds 6 answerable questions.
   - The dev none questions were the teacher's contrasts. The fresh ones come from three independent writers following the
     brief's "none" list.
   - Hypothesis, not tested here: the scorer learned the teacher's way of writing a contrast more than the boundary of the seven
     question types. Which §3.3 classes the 23 come from is not known to the author; the holder can report classes only.
2. **The none slice decides nothing in the guards.** With 23 answered it is below the 30 needed for a slice test, and all 23 are
   wrong. The per-kind guard therefore passes, while the overall safety part fails on exactly these items.
3. **P+ nearly vanishes on fresh phrasing.** P+ answers 5 of 888 fresh answerable questions correctly, but 413 of 490 Z13-2 test
   items. The writers' free phrasing rarely matches a template, so the use test passes by a wide margin.
4. **CPU: even the median is over the limit.**
   - p50 482 ms against the limit of 300 ms. Questions with more candidates take longer: 10–19 candidates give a p50 of 1,200 ms
     and a p95 of 2,299 ms. Every percentile here is nearest-rank (`z13small_cpu.nearest_rank`, sorted[⌈p·n⌉ − 1]).
   - On the workstation (AMD Ryzen 9 7950X3D) the same run gave p50 517 ms and p95 1,243 ms. That machine was not idle: the
     holder's scoring ran beside it, and the load average rose from 1.9 to 8.5.
5. **Changes after the gate are not part of this attempt.** More threads, other batching, a smaller model or a stricter τ might
   move the numbers. Each would be a new configuration and needs a new pre-registration with a new fresh set (§8).
6. **§8's "what would show the idea wrong" did not happen.** P+ does not meet the gate. On dev only the trained arms had an eligible
   configuration (R0, E and P+ had none), and on the fresh set the trained arm answers 674 questions right that P+ does not. The attempt failed on safety at the out-of-scope boundary and on CPU latency, not on the idea that a
   trained scorer reads the in-scope questions.

## Disclosures

- **The workstation baseline ran beside the holder's scoring.** It is reported, and it decides nothing.
- **A cache warning on the production host.** At model load, transformers reported that the Hugging Face cache folder of the
  service account was not writable.
  - The load is `local_files_only` with HF offline, so nothing was fetched or written.
  - The warning happens at load, outside the clock.
- **Clean-up on the production host.** The scratch directory was deleted at 10:36:46Z on the coordinator's word, after the copies
  were held on the workstation, with a tombstone of every file's sha256.
  - The first `rm` left the model copy, whose directory had kept the workstation's read-only mode. `chmod u+w` on that directory,
    then `rm`, and `ls` confirmed it was gone.
- **The holder's result directory had no sha file.** Each file sha256 above was computed by the author and matches the prefixes the
  holder sent. The holder added `SHA256SUMS` at 10:40:36Z, with the same eight values.
- **Two commits before this one removed internal names from branch text:** de36bdd9 and 3729d8cd, for the public repository.

## Named limits

- The limits of [the dev result](RESULT_Z13_SMALL_DEV.md) hold.
- The fresh set is written by models (W1–W3) and labelled by them. A person's out-of-scope questions may differ again.
- The gazetteer is the union of the label names (D8 F2). The 24 zero-atom none items abstained by construction; the worst-case
  bound shows that this cannot rescue safety.
- The CPU p95 was measured at 4 threads and nice 10, beside the host's production services, on dev questions. The fresh set's
  candidate counts may differ.

## Next

- **§8:** this attempt is one failure of two. A second attempt needs its own pre-registration and a new fresh set. Whether there is
  one is the user's decision.
- **Nothing is wired into `inventory_translate` or `inventory_auto`.** The §9 wiring step does not arise.
