# Proposal note after RESULT_Z2_W2N_HARD: two follow-ups (nothing started)

**Status: proposal, 2026-12-24 (date -u).** Author: strand 72. Written for the coordinating session. Nothing here starts without its
own preregistration, the coordinating session's check and, as a new direction, the user's decision first.

## Sources read in full

Both PDFs were downloaded on 2026-12-24 at 09:45Z into a new directory on the research host. The text was extracted with
`pdftotext -layout`, and each text was read to its last line by a reader subagent. Strand 72 then checked every quote used below
against the text by line number. Line numbers refer to those text files.

| Paper | sha256 of the PDF | Text lines |
|---|---|---|
| Merlin: *Oriented Metrics for Bottom-Up Enumerative Synthesis*, arXiv 2511.02491 | 0ee28a8c5fd6d1b771909cf495f5ed7c5faafada5138a905c7eb736df4fa64d2 | 2,015 |
| Moito: *Automating Pruning in Top-Down Enumeration for Program Synthesis Problems with Monotonic Semantics*, arXiv 2408.15822 | f9af188c82fe017e67084ad8a3a44378d06819ed3e82662e61e416fc5eab06a6 | 1,777 |

**Correction on the record.** Strand 72's first lead put the Merlin ablation at a university PDF named `ase23.pdf` (sha256
306d29d2…). That file is a different paper, *Fast and Reliable Program Synthesis via User Interaction*, and the quote is not in it. The
quote is in arXiv 2511.02491, lines 1243–1248. The wrong lead came from a search-result summary.

What carries over, and what does not:
- **Pruning hurts trivial tasks and helps complex ones.** This holds in both papers, but only as an informal observation, measured in
  time, with no test and no difficulty measure.
  - Merlin: "For trivial benchmarks, the baseline solver outperforms the solver that uses pruning. The reason may be the overhead due
    to concurrency." (1243–1245). It ties this to a size threshold below which nothing is pruned (1246–1248).
  - Moito: its 82 wins "are typically the larger and more complex benchmarks that were solvable" (1049–1050), and "there are 48
    benchmarks where Moito is considerably slower than baseline" (1051). The cause it gives is the cost of the pruning check itself,
    "especially if few programs are pruned" (1053–1055).
  - Neither paper stratifies by difficulty for a test. Our primary test (stratum fixed on held-out seeds, a sign test) measures
    something neither paper measures.
- **Counts and time diverge.**
  - Moito reports explored programs beside time: "for 75% of the benchmarks, Moito explores fewer than 50% of the programs explored by
    baseline" (1060–1061).
  - Merlin gives count ratios only in its radius ablation: "55 times faster and considered 4126 times fewer programs" (1301–1302).
  - In both, the count saving and the time saving are of very different sizes.
- **Memory.** Moito ran with "memory limit of 8 GiB" (954), the same cap as our binder, but it reports no count of memory-outs and does
  not separate them from timeouts ("within the time limit or memory limit", 1125). Merlin names only a 64 GB machine (1032). The word
  "memory" does not occur in its text.
  - Neither paper says anything about our main CENSOR cause, 149 memory kills against 30 wall stops.

## Proposal (a): where the 8 GB memory kills come from (development data only)

- **Question.** Two things are unknown:
  - which tasks and classes die at the 8 GB cap;
  - whether class 4 (nested negation, uncovered by B and P on blind_z2h) fails by memory or by search.
- **Data.** Only development and earlier sets (g8d1, g8e, g8f, g8h, z2, z2b), never blind_z2h. Its class file is unsealed, so it is no
  longer blind, and it stays a closed result.
- **Measure.**
  - Peak memory per job from the systemd scope (cgroup memory peak) beside evaluations, skipped counts and wall time, for B and P under
    the frozen 8G cap.
  - Per class: share of memory kills, and the evaluation count at the kill.
- **Host rule.** The standing limit is MemoryMax ≤ 8G per process. A higher-cap arm (e.g. 16G) would break it, so it is **not**
  proposed. If the user wants one, that is the user's decision first.
- **What would show the idea wrong:** memory kills spread evenly over classes and seeds, unrelated to evaluation count. Then memory is
  not what cuts class 4.

## Proposal (b): evaluations and wall time per stratum, side by side (exploratory)

- **Question.** P needs fewer evaluations on the stratum (0.890) but is slower per run overall (30.3 s vs 24.2 s). Is the slowdown the
  pruning check itself, as Moito names it (1053–1055), or longer unsolved runs, the Hypothese of PREREG_Z2_W2N_HARD §4.5?
- **Data.** The existing w2n_hard outputs.
  - This is a post-hoc description of a closed result. It must be labelled exploratory and cannot change RESULT_Z2_W2N_HARD.
  - A confirmatory version would need a new blind set.
- **Measure.** Per stratum and outside it, solved and unsolved runs apart:
  - the median wall seconds;
  - the median evaluations;
  - seconds per evaluation;
  - skipped per evaluation.
- **What would show the Hypothese wrong:** P's seconds per evaluation are above B's on solved runs too. Then the check costs time
  whether or not the run solves.

## Not proposed

- No change to the frozen bound of 0.9 and no re-reading of the narrow margin.
- No run on blind_z2h.
