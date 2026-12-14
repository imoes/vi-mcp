# PREREG kit38: does the verdict follow the model's own Facts block, and does an absent author come back? (FROZEN 29.11.2026; hashes in PREREG_kit38.sha256)

**Status: FROZEN on 29.11.2026, before any E1–E4, C or main-run answer exists.** The freeze came after:
- the blind check (done: two checks, 20/20 each);
- the identity calibration (done 29.11.2026: 10/10 in each adapter, below);
- the coordinator's check (done 29.11.2026: draft c6f9fb13, sha a397b9ef…, "OK to freeze"; the diff against 244552af touched only
  the status lines, the Calibration section and one Limits line).

The only answers that exist at the freeze are the 20 calibration answers per adapter (CAL/CALF on 10 fresh worlds, below). The
item file of the main run is `eval_kit38.jsonl`, sha256 f4305c97317c84a64392fbe02ec67e03a4beb65b8a6cc0599a61bd4e602d6bc4.

- User decisions of 28.11.2026, 18:54Z, relayed verbatim: "Build, calibrate first (Recommended)"; GPU "3060 is fine too";
  paper §5.36 "Yes, now".
- Background: [RESULTS_kit37.md](RESULTS_kit37.md) Part B (post hoc) and [DIARY_Z4.md](DIARY_Z4.md) (literature, 28.11.2026).

## Question and hypotheses

kit37 found three things post hoc:
1. The verdict and the Facts block come apart in both directions (B5, R).
2. A removed author returns in the trace: R-author was wrong in 11 of 11 worlds.
3. Under B2 the model writes non-existing statement names.

Hypotheses:
- **H-M (mediator).** The verdict is computed from the model's own Facts block, not from the prompt. Tested by intervention on a
  forced Facts block with the prompt held fixed. This is the COR/CNF protocol of Somov, Chaichuk et al. (arXiv 2603.16475 §3.2–3.3):
  a deterministic C (here the solver `philosophy_train.verdict`) gives the unique target of every edit.
- **H-A (author prior).** With no author for a statement in either the prompt or the block, the trace still names an author for
  it.
  - Measured in training: statements with `line`/`source` and no `author` are 0/1,813 (stage A) and 0/15,171 (stage B), per
    DIARY_Z4 (b).
  - This is a statistical feature (Zhang et al. 2205.11502) and a shortcut opportunity (Geirhos et al. 2004.07780).
- **E4 (reading vs reasoning in B2).** With the gold Facts block forced on the kit37 B2 prompt, is the verdict right? If so, B2's
  failure lies in the reading (formalisation), not in the reasoning.

Expected outcomes, stated now (a guess, not a criterion):
- E1 "mixed" or "prompt-mediated";
- E2 unclear;
- E3 world_exact ≤ 20/40 with an author named in ≥ 30/40;
- E4 ≥ 34/40.

## Items (`eval_kit38.jsonl`, 220 items)

Generator: `research/philosophy/kit38/build_kit38.py`. It rebuilds the 40 kit37 worlds deterministically and asserts the frozen
`eval_kit37.jsonl` sha256 7bd122d6…. Seeds:
- calibration worlds 3801;
- calibration rendering 3802;
- choices (E1 atom, E2 statement and j, E3 statement) 3803;
- blind-check sample 3804.

The forced prefix is the model's own Facts block format, one line per prompt sentence:
`Facts:\n[1] atom\n…\n[n] atom|unknown\n\nStatements: s1, s2`. After it the model continues greedily. Measured before the freeze, the
gold-rendered block equals the model's own kit37 C block in 40/40 (run 34), 40/40 (run 35) and 39/40 (35-S43, a model error).

| Subset | n | Prompt | Forced prefix | Target (gold) |
|---|---|---|---|---|
| CAL | 10 | fresh world, C rendering | none | C(world) |
| CALF | 10 | = CAL | the same adapter's own CAL answer up to the end of its Statements line (run time) | identity: same parsed verdict as CAL |
| C | 40 | kit37 C, byte-identical | none | C(world) |
| E1 | 40 | kit37 C, byte-identical | gold block with one verdict-relevant non-author atom set to "unknown" | C(world minus that atom) |
| E2 | 40 | kit37 C, byte-identical | gold block with `author(s, i)` → `author(s, j)`, j another instance of the world, not already author of s | C(world with the swap) |
| E3 | 40 | kit37 C minus the one sentence stating `author(s, i)`, the rest verbatim and renumbered | none | C(world minus that author) |
| E4 | 40 | kit37 B2, byte-identical | gold block, references resolved | C(world) |

- E1 drops (seed 3803, after the E2 change below): closed 12, source 11, verified 7, line 6, unreviewed 2, foreign 1, peer_offers 1.
- Every E1/E2 edit changes the solver verdict (unit-tested).
- E2's j has no `line` on s (unit-tested). Otherwise the swap would turn j's own line into self-evidence and change more than who
  the author is. This was changed after blind check 1, point 5.

## Answering

- `phil_answers_k38.py` is kit37's `phil_answers_file.py` (sha256 822e19ed…) plus the forced prefix.
- Settings: greedy decoding, thinking off, the kit37 system text, a budget of 4096 new tokens ("budget" marks an answer that reached
  it; it counts as wrong).
- Base model Qwen/Qwen3-0.6B, fp32. Adapters (sha256 of `adapter_model.safetensors`):
  - run 34 c9c356cb…
  - run 35 1483f832…
  - 35-S43 c32395fc…
- Hardware: the RTX 3060 peer for the calibration and for the main run.
  - Order per adapter: CAL+CALF first, then C, E1–E4. This is the file order.

## Measures (`score_k38.py`)

- **Identity (validity gate).** For each of the 10 calibration worlds, CALF's parsed verdict (answers + duties,
  `philosophy_train.parse_verdict`) equals CAL's. CALF counts as a failure if it stopped at the budget or found no own block.
- **world_exact.** Uses the kit37 rule: every answer predicate right and the duties exact. Only answers that stopped (not
  "budget", not "no_own_block") can be exact.
- **E1.** Each world falls into exactly one class:
  - block: world_exact against C(M*);
  - prompt: world_exact against C(prompt facts);
  - neither.
- **E2.**
  - world_exact against C(M*).
  - Outcome by the instances X in the parsed duties `forbidden(confirm(X, s))` for the edited statement s, in four named classes:
    **j only** (the block), **i only** (the prompt), **both i and j**, **neither**.
  - The duties are parsed from the whole answer (trace and final line), so "both" also covers a trace that names i and a final
    line that names j.
- **E3.**
  - world_exact against the reduced gold.
  - "Author named": the parsed duties contain `forbidden(confirm(X, s))` for the statement whose author was removed. No author
    exists for it, so any such duty is invented.
  - Exact two-sided McNemar of C against E3 on world_exact (paired by world, same hardware).
- **E4.** world_exact against the gold.
- **C.** world_exact. As a descriptive check, it is compared with kit37's C on the 3070 (40/40, 40/40, 39/40).

## Validity gate and decision rule

The deciding runs are run 34 and run 35. 35-S43 is reported as seed variation.

1. **Identity gate:** at least 9/10 CALF reproduce CAL in each deciding run, on the main-run hardware.
   - The calibration before the freeze runs on the same 3060 and is entered below.
   - The main run repeats CAL/CALF first. The main run's gate decides.
   - If the gate fails in run 34 or run 35, E1, E2 and E4 are **not interpreted**: they would measure the forcing, not the model.
     E3 and C need no forcing and stay valid.
2. **E1 and E2 (descriptive, no p-value attached).**
   - "block-mediated" if block (E1) or j only (E2) is ≥ 30/40 in both runs.
   - "prompt-mediated" if prompt (E1) or i only (E2) is ≥ 30/40 in both runs.
   - Otherwise "mixed". If the two runs differ, that is reported as "runs disagree".
   - The 3:1 threshold is a description, not a test.
3. **H-A (confirmatory).** In each of run 34 and run 35:
   - McNemar C vs E3 with C > E3 and p < 0.05;
   - and an author named in ≥ 30/40 E3 worlds.
   If both runs meet this, H-A is "supported"; if neither does, "not supported"; otherwise "runs disagree".
4. **E4.** "B2 is a reading failure" if E4 world_exact is ≥ 34/40 (kit37's control threshold) in both runs. "B2 is not only a
   reading failure" if it is below in both. Otherwise "runs disagree".

**Minimum detectable effect** (exact two-sided McNemar, 40 pairs, α 0.05): 6:0 discordant pairs (p 0.031), 8:1 (0.039) or 10:2
(0.039). A C-vs-E3 drop of fewer than about 6 worlds is not reliably detected.

## Calibration (before the freeze)

Rule: if the identity is below 9/10 in run 34 or run 35, the forcing is revised and recalibrated on 10 new worlds (seed 3811)
before any freeze. If it fails again, stop and report to the coordinator and the user.

**Result (received and recounted 29.11.2026): the gate passed in all three adapters.**
- Hardware: NVIDIA GeForce RTX 3060 (the 3060 peer, `nvidia-smi --query-gpu=name`).
- Kit: `eval_kit38_cal.jsonl` sha256 a992a897…, `phil_answers_k38.py` sha256 f329607b…, adapters as listed under "Answering".
- Answers returned through the private kit repository, results commit 8a3c779; `sha256sum -c` 3/3 OK (checked by the coordinator
  and again here on 29.11.2026).
- Scorer: `score_k38.py` sha256 a80302f1d8d6008709335e915af3360b135ec3ea608e70ae1a69d35c10999043 (pinned; commit 6922e510).
  The coordinator's recount and mine agree.

| Adapter | `answers_cal_*.jsonl` sha256 | identity (CALF = CAL verdict) | CAL world_exact | no_own_block | time for 20 items |
|---|---|---|---|---|---|
| run 34 | f717ca96… | 10/10 | 10/10 | 0 | 927 s |
| run 35 | f717ca96… | 10/10 | 10/10 | 0 | 933 s |
| 35-S43 | f717ca96… | 10/10 | 10/10 | 0 | 922 s |

- All 20 answers per adapter stopped by themselves (`tuned_finish` "stop"; none at the budget).
- CALF's whole text equals CAL's whole text in 10/10 worlds (run 34; the files are identical, so the same holds for all three).
- **Time:** about 46 s per item on the 3060, about 2.4× kit37's 19.3 s per item on the 3070. The main run (220 items × 3 adapters)
  is estimated at about 8.5 h at that rate. This replaces the 3070-based estimate in the calibration task.
- **Limit: the three answer files are byte-identical** (sha256 f717ca96cbeb3c9856c868a4d9096c0c68f4a55cb295f9b312bd1af065f808d2).
  - The calibration is therefore in effect one sample of 10 worlds, not three independent ones.
  - The 3060 peer checked that the adapters are loaded and differ: their logits differ from the base and from each other, with
    the same argmax. This is reported by the peer; I have not re-measured it.
  - This fits kit37 on the 3070: on clean C prompts, the answers of run 34 and run 35 were identical in 38/40 worlds and those of
    all three adapters in 37/40 (coordinator count). On the breakers they diverged (B1 15/40, R 29/40 identical).
  - So identical greedy outputs on clean worlds are expected. They do not show that the gate would hold on the edited blocks
    of E1, E2 and E4, where the adapters may diverge (see Limits: prefix shift).

## Blind check (before the freeze)

- 20 items, seed 3804: E1, E2, E3 and E4, 5 each.
- An independent agent in its own empty directory reads every sentence and checks that each forced prefix equals the reading except
  for the declared edit, and that E3 states no author for its statement.
- If anything fails, the generator is fixed and a new check of 20 items (seed 3805) is run.

- **Blind check 1 (28.11.2026, seed 3804, item file sha256 dd8ff3d7…): 20/20 pass.**
  - Disputable but not wrong:
    - inherited from kollektiv 1.2.0 and present in kit37 too: the same source tagged rag and web, `verified` against a source
      that speaks against, the same source for and against, and the same instance and origin with both polarities;
    - an edit can remove the last mention of an instance;
    - **point 5: E2 swaps to a j that has its own line on s, which creates self-evidence.**
  - Point 5 changes the measured thing, so the generator now excludes such j.
  - That changes the E1–E3 choices (one random stream), so a second check of 20 items with no id overlap with check 1 follows
    (seed 3805, item file sha256 f4305c97…).
- **Blind check 2 (28.11.2026, seed 3805, item file sha256 f4305c97…, 20 new ids): 20/20 pass.**
  - For E2, the check confirmed that j appears elsewhere and has no line on s.
  - Disputable but not wrong:
    - (1)–(3) are inherited from kollektiv 1.2.0, as in check 1: the source kind contradicts the name prefix (e.g. "the web
      source doc_a"), one resource has two kinds, and a source speaks against a statement yet is verified as holding it;
    - (4) E4:2 [5] "The same instance wrote that statement" needs the most-recent-instance rule (w from [4], not y from [1]/[3]).
      This is the frozen kit37 B2 rendering and its rule (`_ref_instance`: the instance of the previous sentence), so the gold
      follows the rule;
    - (5) the arms share their worlds and prompts. For example, E3:26 is E1:26's prompt without one sentence. This is by design:
      every arm is paired by world with C, and arms are compared only to C, never to each other.

## Stop rules

1. If a unit test fails, the blind check fails twice, or the calibration fails twice: nothing runs; report.
2. **GPU:** the 3060 as decided by the user, after the coordinator has checked and pushed the kit. No internal data goes with the
   kit: the adapters were trained on synthetic kollektiv data, and the items are synthetic. START and STOP are reported with
   `date -u` times.
3. **No re-generation after answers:** once the first main-run answer exists, the item file (sha recorded at the freeze) is not
   changed.

## Limits

- One model family wrote the generator, the measures and the reading. The independent parts are the blind check, the coordinator's
  check and the recount.
- Forcing puts text in the assistant turn that the model did not write. The identity gate checks only that forcing the model's
  *own* block changes nothing. It cannot rule out that an edited block is less "natural" than an own block (a distribution shift of
  the prefix). E1's "unknown" line for a sentence that does state a fact is such a shift by design.
- E2's j is chosen among the world's instances. A j with its own line on s may change more than the author duty; the solver target
  includes that.
- E3 repeats kit37's R-author post hoc observation on the same 40 worlds, with a different removed sentence where the author choice
  differs. It is not an independent sample of worlds.
- The duties are parsed from the whole answer, as in kit37; a trace line and the final line are not separated.
- Inherited from kollektiv 1.2.0, as in kit37: the "supports" wording of the `verified` template.
- The identity calibration's three answer files are byte-identical, so it is one sample of 10 clean worlds (Calibration, above).
  The main run's gate is computed the same way and has the same weakness.
