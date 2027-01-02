# Plan L3-0: a kill test for lever L3 before any gate plan (rule frozen before any output)

**Status: frozen with this commit, before any L3-0 output exists.** Author: strand 72. Written 2026-12-31 (date -u). The rule was set
by the coordinating session in its message after verifying step 2 (RESULT_Z2_RANK_DIAG.md, 98295b46). It is copied here unchanged,
with the implementation details strand 72 adds.

**Why this test.** L3, the combine stage, reaches 35 of 40 on blind_z2b only if all four of saffron, nettle, thistle and kelp
succeed (RESULT_Z2_RANK_DIAG §3).
- For thistle and kelp, the second reference clause has size 4, and its round-1 rank (54,893 and 34,976) cannot be read.
- So nobody has shown that binder-G2 can reach that clause inside the budget at all.
- A combine step can only combine clauses that were evaluated.

blind_z2b is spent. This is a decision rule for whether to write a gate plan. It is not evidence for a lever.

## A. Round-2 rank of the second clause (thistle, kelp; seeds 0–9)

- **Script:** `binder_g/w2n_l3zero.py`, committed with this plan.
- **For each task and seed:**
  1. the round-1 rank of the reference's first clause under B's sort key (as `w2n_rank_diag.py`, 4ac6403a);
  2. that clause accepted: it is evaluated once with binder-G2's own Evaluator, and the positives it derives are removed;
  3. the round-2 rank of the reference's second clause, with the remaining positives;
  4. the sum of the two ranks.
- Counts only. No candidate is evaluated except the reference's first clause.
- **Order of the clauses:** as in the REFERENCE text.
  - thistle: the size-2 clause first (round-1 rank 6 at seed 0).
  - kelp: the size-3 clause first (1,395 at seed 0).
- **Pass rule (frozen):** a task passes A if the sum is ≤ 15,000 in at least 5 of 10 seeds.
  - A job cut at its time limit counts as reached only if the clause was actually ranked inside the budget.
  - A lower bound above the budget is a fail.

## B. saffron's four unlaunched P runs

- **Runs:** P on blind_z2b saffron, seeds 6, 7, 8 and 9. Seeds 0–5 exist. These four were never launched before the stage 2
  deadline.
- **Code:** unchanged, the pinned stage 2 files at 4f9adee9, all of which pass `sha256sum -c` against
  docs/PREREG_Z2_W2N_amendment_stage2.sha256 at the time of this plan:
  - `w2n_fix_launch.py`;
  - `notation_fixsolve.py`;
  - `binder_g2_w2n_window.py` with `--prune p1,p2,p3 --window evals --look 100`.
- **The argument vector of `w2n_window_fix.py` run, unchanged:**
  - timeout 3,600;
  - its own systemd user scope, MemoryMax=8G, MemorySwapMax=0;
  - nice 19, OMP_NUM_THREADS=1;
  - `/usr/bin/time`;
  - budget 15,000;
  - the same Python environment (CPython 3.12.3, clingo 5.8.3).
- The task file is the copy with sha256 1c01a047…, the frozen blind_z2b file.
- **Validity control, run first:** P saffron seed 0 is rerun with the same command into a separate file.
  - It must equal the stored stage 2 file in evals, program, solved, accepted, candidates, cex, restarts and value. These are the
    compared fields of `w2n_window_fix.py`.
  - If it differs, B is void and reported as void.
- **Pass rule (frozen):** saffron passes B if at least 5 of its 10 seeds are solved. 4 of seeds 0–5 are solved today.

## Decision (frozen)

- **If thistle, kelp or saffron fails:** the best case is below 35.
  - No gate plan. Strand 72 writes the closing text "Z2 not met".
  - That is inside the user's rule of 2026-12-31 ("Ja, auch Z2": Z2 may close as not met if the levers fail).
  - The wording: "not met" for 35 of 40, with the two sub-goal results (H-Cov stage 2, H-Eff-hard) stated next to it as what was
    shown, not as Z2 being met.
  - The text and evidence go to the coordinating session before the closure is recorded.
- **If all three pass:** strand 72 writes the L3 step-3 gate plan and sends it to the coordinating session. Nothing is built before
  that review.

## The limit of A, stated before the run

- A different, cheaper program than the reference may exist. kelp and thistle each have 1 solved P run in stage 2, and that run need
  not be the reference.
- So a fail under A is a **decision rule**, not a proof that L3 cannot work.
- Strand 72 accepts the rule and has no objection: A asks only whether the reference is reachable, which is the cheapest question that
  can kill the best case.
- Two further idealisations make A **optimistic**, so they cannot turn a true pass into a fail:
  - In round 1, binder-G2 keeps looking after the first consistent clause (LOOK_EVALS 100, LOOK_SIZES 2) and may accept a different
    clause that covers more.
  - Counterexample restarts are ignored.

## Resources

- The research host, the coordinating session's slot until 2026-12-31T21:00Z.
- At most 6 parallel jobs, each in its own scope with MemoryMax=8G, MemorySwapMax=0.
- Part A: nice 10, OMP_NUM_THREADS=4, timeout 3,600 s; the script stops itself at 3,300 s.
- Part B: the stage 2 limits above.
- Local commits only.
