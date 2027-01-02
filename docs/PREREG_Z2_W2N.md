# Pre-registration Z2-W2N: "where not to search" in binder-G2, without a library

**Status: FROZEN 2026-12-10 after stage 0, before any stage 1 run** (sha256 in docs/PREREG_Z2_W2N.sha256). Stage 0 and stage 1 run
under the user's framework release, with the coordinating session's check. Stage 1 starts only after the coordinating session has checked
this freeze and the stage 0 exception below. Opening the stage 2 blind set needs the user's yes. The reasoning and sources are in
docs/RESEARCH_Z2_2026-12-10.md. Author: strand 72. Drafted 2026-12-10 (date -u). Changes after this point are new commits with a
visible note.

## 1. Idea and claim

binder-G2 evaluates many candidates that can never be accepted:
- **too specific:** they derive no uncovered positive;
- **too general:** they derive an atom outside the gold answers;
- **unsatisfiable:** their positive body can never hold on the training worlds.

Three published, sound prunes skip such candidates without evaluating them:
- learning from failures (Popper; Cropper & Morel);
- polar constraints for negation (NOPI, Cerna & Cropper, AAAI 2024);
- property bans from the background knowledge (Disco, Cropper & Hocquette, AAAI 2023).

**Measures (revision 2, the user's decision of 2026-12-10, "a,b").** 35 of 40 stays the long-term target. Z2 is now split into two
measured sub-goals. All three measures are over the 40 tasks of a set, with the task value being the median over seeds 0–9, and a missing
file counting as CENSOR (15,100).

| Measure | Definition |
|---|---|
| **Coverage** C(arm) | the number of tasks whose task value is below CENSOR, i.e. whose median run solves |
| **Efficiency against B** | on the tasks both P and B cover: the number of tasks with P's value below B's, against the number above, and the median of the ratio P/B |
| **Efficiency against gp2 U** (the sub-goal's own measure, reported) | on the tasks both the arm and G cover: the number of tasks with the arm's value below G's, and the median of the ratio arm/G |
| **Z2** (the long-term measure, reported) | the number of tasks with the arm's value below G's, as in every earlier Z2 preregistration |

**Claims.** No library, no teacher and no model are involved. It is code only, as the project rule asks.
- **H-Cov:** the budget the prunes free lets binder-G2 solve more tasks at all: C(P) > C(B) on a fresh blind set.
- **H-Eff:** on the tasks both cover, P needs fewer evaluations than B.
- W2N counts as useful if at least one of the two holds. Each is decided and reported on its own. Z2 and the efficiency against gp2 U are
  reported but decide nothing in this test.

**What it cannot do (stated up front):**
- It adds no concept; it only reorders by removal.
- The earlier shadow measurement (RESEARCH_Z2_2026-12-03.md §3) found that 52.2 % of the evaluations on g8e could be skipped by prune 1,
  but the median skippable share in solved runs is 0, and among the tasks with a known value exactly one crosses gp2 U's median.
- **Expected effect (Hypothese): small, 0 to 3 tasks.** The test exists because it is cheap and sound, and because it measures how much
  room cutting frees for the class 4 shape.

## 2. Arms

- **B:** binder_g2.py, sha256 de646b44…, unchanged. The stored B runs of each set are reused; stage 0 checks that they reproduce.
- **P:** binder_g2_w2n.py, which is binder_g2.py plus the three prunes below.
  - Each prune has its own switch: `--prune p1,p2,p3`.
  - `--prune none` must reproduce B exactly; this is the stage 0 check.
  - `--shadow` evaluates every candidate a prune would skip as well, and records whether it would have been accepted. This mode is only
    for the soundness check.
- **G:** gp2 U, the reference of Z2, with stored values as in the earlier preregistrations.

### The prunes

All three hold within one covering round of one answer predicate, against the current training worlds. They reset at each new round and
at each counterexample restart.

**P1, specialisation (the LFF shadow, made real).**
- The rule is the one in binder_g2_lff_shadow.py, sha256 1420b724…: skip a candidate whose body is a superset of the body of a candidate
  evaluated earlier in the round that derived no uncovered positive. Supersets are compared with the same variable names, and a NEGSUB
  literal counts by its core name.
- **Sound:** a superset body derives a subset of what the smaller body derives, so the candidate cannot be accepted (it needs coverage > 0).

**P2, polar generalisation for negated sub-conjunctions (NOPI Definition 4, adapted).**
- **When it applies:** a candidate `H :- B, ~ns(C)` was evaluated earlier in the round and was **inconsistent**, meaning that with the
  accepted clauses it derived an atom outside gold on some training world.
- **What it skips:** every later candidate `H :- B', ~ns(C')` with all of these:
  - B' ⊆ B, the other literals, with the same names;
  - the same argument tuple for the NEGSUB literal;
  - C ⊆ C' as literal sets under the core's own variable naming.
- **Sound:** a larger core is harder to satisfy, so its negation holds more often. A smaller rest-body also holds more often. So the later
  candidate derives a superset and is inconsistent too.
- In binder-G2's smallest-first order, C' is larger and therefore comes later. That is why this direction is the useful one, as NOPI
  notes for negatively used rules.
- **Not applied** when a core contains the target predicate or an answer learned earlier, because monotonicity is not guaranteed there.
  The number of cases left out this way is reported.

**P3, property bans (Disco, on the clause's positive part only).**
- **Properties:** at each start and restart, compute from the input facts of all current training worlds:
  - for a binary predicate with both positions of one type: irreflexive, asymmetric;
  - for a binary predicate: functional (one second argument per first);
  - for two predicates of the same signature: mutually exclusive (no shared tuple).
- **What it bans:** a candidate whose positive literals are unsatisfiable by these properties on every training world:
  - p(X,X) with p irreflexive;
  - p(X,Y) together with p(Y,X), with p asymmetric;
  - q(V̄) together with r(V̄), with q and r exclusive;
  - p(X,Y), p(X,Z) and Y≠Z, with p functional.
- **Sound:** an unsatisfiable positive body derives nothing, so the candidate cannot be accepted. Properties found on fewer worlds are
  weaker, and recomputing them at a restart can only drop a property, never add a wrong one.
- **Not banned:** unsatisfiable NEGSUB cores. Their negation is always true, which makes the literal redundant but not unacceptable. They
  are counted only.

**How P can still differ from B.** The prunes skip only candidates that cannot be accepted. But binder-G2's look-ahead window
(LOOK_EVALS 100) and the first pass's budget split count evaluations. P can therefore look further within one window and accept a clause
that covers more, which changes its path.
- So P does **not** dominate B by construction.
- Its harm is measured, and the share of runs whose accepted clauses equal B's is reported.

## 3. Stages

### Stage 0: implementation checks (no counted run)

1. **Unit tests**, one per prune, on hand-built cases: a skip where it must skip, and no skip where it must not, including a recursive
   clause and a core containing an earlier answer.
2. **Reproduction:** with `--prune none`, 40 stored B runs give the same evaluations and program, byte for byte. The runs are spread over
   all three sets, because the prunes touch code paths that class 4 uses more (revision 1):
   - **g8e:** the tasks at positions 0, 3, 6, …, 39 of the sorted task names, seed 0 (14 runs).
   - **g8h:** the tasks at positions 1, 4, 7, …, 37, seed 1 (13 runs).
   - **blind_z2:** the four class 4 tasks named in RESULT_CORE3.md (cavesurvey_noted, pottery_queued, scorelibrary_tagged,
     vineyard_queued), seeds 0 and 1 (8 runs); and the tasks at positions 2, 10, 18, 26 and 34, seed 2 (5 runs).
   - A selected run without a stored B file is replaced by the same task at the next seed. Every replacement is listed.
   - **Deviation, found when the job list was built (2026-12-10T15:34Z, date -u, before any stage 0 result was read):** the g8e task
     at position 39, translation_pivot, has no stored B file at any seed 0–9, so no replacement exists. The reproduction therefore has
     **39 runs, not 40**. The rule above stays as it was; no other task was put in its place, because the selection rule names none.
     The list is in selection.json of the stage 0 output.
   - **translation_pivot stays IN the stage 1 comparison.** Reason: §1 defines every measure over the 40 tasks of a set and counts a
     missing file as CENSOR. Its B task value is therefore CENSOR, as for plumbing_dry_taps, the other g8e task without any B file (20 missing files in all on g8e, 10 per task). Dropping it
     would change a set's denominator after the stored data were looked at. With B at CENSOR, the task can only give P a coverage gain
     or a tie. It can never count as harm.
3. **Soundness in shadow mode:** 120 runs, 40 tasks × seeds 0, 1 and 2 of blind_z2.
   - A **violation** is a candidate a prune would skip that was accepted when it was evaluated anyway. It must count **0**.
   - Any violation is a bug. Stop and report.
   - The share of skipped candidates per prune is reported.

### Stage 0 result (written 2026-12-10T21:31:28Z, date -u, before the freeze; no stage 1 run exists)

- Code run: 5253c370 (binder_g2_w2n.py from eb8ee082). Runs 15:34:22Z–16:49:43Z on one host: 6 workers, one scope per run,
  MemoryMax 8G, no swap, OMP 1, a 3,600 s wall. The report is binder_g/w2n_stage0_report.json, a copy of the run's stage0.json.
- **Unit tests:** all passed (eb8ee082). A mutation check caught all three mutants: p1 reversed, p2 reversed, p3 banning everything.
- **Reproduction:** 39 of 39 runs equal the stored B in evals, program, solved, accepted, candidates, cex, restarts and value.
- **Shadow soundness:** 119 of 120 runs finished, with **0 violations** (p1 0, p2 0, p3 0) over 396,127 evaluated candidates.
  - Flagged shares of the evaluations: p1 24.1 %, p2 12.0 %, p3 2.9 %. The flags can overlap, so the shares do not add up.
  - The 119 finished runs are also equal to the stored B in every compared field, so shadow mode leaves the search unchanged.
  - Median wall time shadow/B: 0.98.
- **Named exception:** shadow blind_z2 scriptorium_chosen seed 2 hit the 3,600 s wall and wrote no file, so it has no counters.
  - Its stored B run hit the same wall: W exits, "B scriptorium_chosen 2 wall-try1 2026-12-07T00:29:17Z". This is the one missing B
    file of blind_z2.
  - So the pair is censored in both arms, as before. It is not a crash.
  - It gives no soundness evidence. The rule above ("120 runs … 0 violations") is therefore met on 119 runs, not 120.
  - The report file says `"pass": false` only because of this missing run; the file is left as written.
  - Strand 72 counts stage 0 as passed with this exception. The coordinating session decides whether it accepts that before stage 1.
- The runner file got its `jobs1` addition while the stage 0 driver was running (fa82bf61). Python had read the file at start, and the
  binder it calls was unchanged, so the runs were not affected. It is named here because the project rule forbids editing a running
  script.

### Freeze, after stage 0 and before stage 1 (revision 1)

- Stage 1's gate decides whether a blind set is spent, so it must be fixed before the first counted run.
- After stage 0 passes, this **whole document** is frozen: the stage 1 gate and the stage 2 falsifiers. Its file name drops "_draft".
  It is committed with a sha256 file, along with binder_g2_w2n.py, its unit tests and the scoring script, before the first stage 1 run.
- Assigning the blind-set author does not wait for stage 1. The coordinating session may assign them at any time. The author still sees
  no stage 1 number.

### Stage 1: development on the spent sets (a stop gate, so the blind set is spent only if it can pay)

- **Runs:** P with all three prunes on g8e, g8h and blind_z2, 40 tasks × seeds 0–9 each, so 1,200 runs. B and G are the stored values.
- **The gate is passed only if all three hold** (revision 2: the measures of §1):
  - a gain on at least 2 of the 3 sets, where a gain is C(P) ≥ C(B) + 1, or, on the tasks both cover, a median ratio P/B of at most
    0.8;
  - harm (tasks with P's value above B's, a lost coverage included) ≤ 3 on every set;
  - no soundness violation.
    - Clarification, written before the freeze: a real P run skips flagged candidates and cannot see a violation, so its counters stay 0
      by construction. The condition is therefore the stage 0 shadow count (120 runs) plus the counters in the P files.
- Z2 and the efficiency against gp2 U are reported per set; they do not decide the gate.
- **Scoring and data (fixed at the freeze):**
  - Script: binder_g/w2n_score.py. Before the freeze it was checked with P set to the stored B files on all three sets. The result
    was the same coverage, median ratio 1.0 and harm 0, and the blind_z2 task values of B and G equal score_w.json.
  - Stored B: g8e binder_g/g8e_runs, g8h the L-DEV B runs, blind_z2 the W B runs.
  - G: g8e binder_g/g8e_gp2/runs, g8h the L-DEV gp2 U runs, blind_z2 the W fresh gp2 U runs.
  - Host paths stay out of the repository.
  - Runs: binder_g/w2n_stage0.py `jobs1`, then `run`. Each run has its own scope with MemoryMax 8G, no swap, nice 19 and OMP 1, and
    a 3,600 s wall. The gate MemAvailable ≥ 16 GB and load < 28 holds before every run, and at most 8 workers run.
- **If the gate fails, stop.** The result is reported, no blind set is spent, and Z2 goes on to the second candidate of the research note,
  per-task invention of a negated helper.
- **Descriptive:**
  - per prune, the share of evaluations skipped (from the counters of the real run);
  - class 4 on blind_z2: pairs solved, and the evaluation count at which the run stopped.

### Stage 2: confirmatory, on a new blind set

- **The set:** blind_z2b.
  - Another session writes it, assigned by the coordinating session.
  - It is generated by code from a task grammar, with the same interface as blind_z2. Classes 1–6 have at least 4 tasks each; the other
    16 tasks are free, chosen by the author.
  - The class file is sealed, and the author runs a self-test.
  - The author never sees binder-G2, gp2 or library output, or any stage 1 number.
  - Strand 72 reads neither the class file nor the generation report before the result.
- **Runs:** B, P and G, 40 tasks × seeds 0–9.
- **Primary measures** (revision 2): coverage and efficiency against B, as defined in §1. **Reported:** Z2, and the efficiency against
  gp2 U.
- **Falsifiers:**
  - **F1-Cov:** C(P) ≤ C(B). H-Cov fails.
  - **F1-Eff:** on the tasks both cover, the exact one-sided sign test of "P below B" (ties dropped) gives p > 0.05, or the median ratio
    P/B is above 0.9. H-Eff fails.
  - If both F1-Cov and F1-Eff hold, W2N fails as a whole.
  - **F2:** harm on more than 3 tasks, a lost coverage included. "Cutting is harmless" fails.
  - **F3:** a soundness violation in a shadow sample of 40 runs (seed 0). A bug, and the result is void.
  - **F4 (practical claim only):** the median wall time per run of P is more than 2 × B's. The claim is then limited to "fewer
    evaluations", because the BUSTLE lesson applies: guidance quality and time cost must be reported apart.
- **Descriptive:** per class, after unsealing; skipped share per prune; the share of runs with the same accepted clauses as B.

## 4. Limits and resources

- **Limits per run** as before: MemoryMax 8G, no swap, nice 19, OMP 1, 3,600 s wall, no retry after a memory kill. The host limits of
  the research host apply: at most 8 heavy processes at once, a sum of at most 60 GB, and a start only with enough free memory and a low
  load.
- **Estimated time (Schätzung):**
  - Stage 1: 1,200 runs, about 5 h with 6 workers (CORE3's 800 runs took 3 h).
  - Stage 2: 1,200 runs, half a day to a day, because gp2 U is slow.
- **Not covered:**
  - P1's superset check grows with the number of failed bodies kept per round. If wall time explodes, F4 shows it.
  - The 32-bit NEGSUB naming is not changed. That is its own fix, and B and P share it.

## 5. Path to the target (revision 1; asked by the coordinating session)

Z2's target in docs/GOALS.md is at least 35 of 40 blind tasks with fewer evaluations than gp2 U. The user dropped it "for now" on
06.12. for a staged goal. The best counts so far: VBS 21/40 on g8f; binder-G2 alone 23/40 on blind_z2; CORE3 24/40.

**Where the 17 losses of B on blind_z2 come from.** Counted 2026-12-10 from the stored task medians in z2/w_runs/score_w.json
(sha256 5825d6e1…). Class sums come from RESULT_SYMLIB_W.md, after unsealing.

| Kind of loss | Tasks | Which |
|---|---|---|
| Neither B nor gp2 U solves by the median (both CENSOR) | 6 | the four class 4 tasks (cavesurvey_noted, pottery_queued, scorelibrary_tagged, vineyard_queued); bonsai_queued, gridcrew_marked |
| B solves, but gp2 U needs fewer evaluations | 11 | alpinehut_tagged 110 vs 106; hamradio_tagged 224 vs 90; balloons_marked 114.5 vs 32; cheesecave_flagged 3,404 vs 852.5; tramway_picked 2,405 vs 480.5; birdringing_listed 164 vs 14.5; puppets_marked 5,635.5 vs 458; laundry_picked 12,760.5 vs 981; avalanche_listed 217.5 vs 15; dishes_marked 10,891.5 vs 581; marathon_picked 175.5 vs 7.5 |

- **Per class:**
  - Z2 for B, of 4 tasks each: class 1 is 1, class 2 is 1, class 3 is 4, class 4 is 0, class 5 is 3, class 6 is 3. The free tasks give 11
    of 16.
  - Solved pairs for B: class 1 40/40 and class 2 36/40. **So classes 1 and 2 are lost on speed, not on solving.**
- **A ceiling from these counts:** if every task neither side solves were solved within budget, Z2 would be at most 23 + 6 = 29 of 40.
  Reaching 35 would additionally need at least 6 of the 11 speed losses. There gp2 U is 2.5 to 23 times faster, except alpinehut_tagged
  (1.04 times).

**What W2N can reach (Hypothese).**
- It can free budget in runs that exhaust it, so it could help the CENSOR tasks.
- It hardly helps the speed losses. The shadow measurement found a median skippable share of 0 in solved runs (g8e), and a prune cannot
  move the right clause ahead of candidates that are acceptable-looking but wrong.
- **Expected: 0 to 3 tasks.**

**What the second candidate could add (Hypothese).**
- Per-task invention of a negated helper, NOPI-style (24 of 25 such tasks at 100 % in the paper), aims at class 4: at most 4 tasks
  (3 beyond CORE3).
- It could add bonsai_queued and gridcrew_marked only if their shape is of that kind; their class is not known to strand 72.
- **Risk named by the paper:** it times out where negation is not needed. It would therefore have to run only after the base search
  fails, or under a budget share. That costs evaluations on the tasks the base search already loses on speed.
- **Ceiling with both levers: about 27 to 29 of 40.**

**What is known about the speed losses.**
- A learned order was tried (L1S3, arm N against S). It lost mainly through misdirection: on 120 of 129 tasks that only S solved, N had
  used at least S's evaluations without a solution.
- The research of 06.12. and 10.12. found no published lever that makes an enumerative search faster than a genetic one on tasks where
  the genetic search needs only 7 to 600 evaluations. **That is an open question, not a known lever.**

**Honest answer: no known lever reaches 35 of 40 on a set like blind_z2.** On the counts above, the reachable ceiling with W2N and the
second candidate is about 29. Reaching 35 would need a new idea for the tasks gp2 U solves in a few evaluations.
- **The user's decision (2026-12-10, relayed by the coordinating session): "a,b"** — 35/40 stays the long-term target, and Z2 is split
  into coverage and efficiency (§1). The options as they were put:
  - (a) keep 35/40 as a long-term target and treat W2N as one step;
  - (b) restate Z2 in two parts: tasks solved at all (coverage), and fewer evaluations than gp2 U on the tasks both solve;
  - (c) a coverage target for the combined system: binder and gp2 U together, the virtual best per task, solve at least 35 of 40 within
    budget.

## 6. Order of work, each step only after the one before

1. The coordinating session checks this draft. The user says yes or no.
2. binder_g2_w2n.py, its unit tests, and stage 0.
3. Freeze of the whole document (commit + sha256), before any counted run.
4. Stage 1 and the gate report.
5. Only if the gate passes: stage 2, on the blind set of an author session that may have been assigned earlier.
6. Scoring, a recount by the coordinating session, then unsealing.
