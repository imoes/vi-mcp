# NOTE Z2 W2N stage 2: why skipping ~42 % saves only ~8 %

**Status: research note, 2026-12-17 (date -u), strand 72.** Written for the coordinating session, under the standing rule to
research after every strand result. Exploratory and post hoc: it decides nothing and changes no verdict of
docs/RESULT_Z2_W2N_STAGE2.md. The data part was written after the result and after the coordinating session's recount.

**The question** (from the coordinating session):
- In stage 2 on blind_z2b, the scorer reports a pooled skipped share of 0.4159 for p1 (0.497 for all three prunes).
- Yet the median per-task ratio P/B on co-covered tasks is 0.9162.
- Where do the saved evaluations go?

## 1. Our own data (exploratory)

Script: `research/symbolic_regression/binder_g/w2n_stage2_skips.py OUT`. It reads only the stage 2 result files of the b and p arms.
Output: OUT/skips_exploratory.json.

- **The saved evaluations do not go anywhere else. They are few where the efficiency measure looks.**
  - The analysis takes the 192 (task, seed) pairs where both B and P solved.
  - Per pair, the median of (P.evals + P.skipped) / B.evals is exactly **1.0**. Within that seed, P meets the same candidates that B
    evaluates (185 of 192 pairs accepted the same clauses). Each skip is one evaluation saved on that path.
  - The median skipped count per pair is only **0.125 × B.evals**, which gives a median P.evals/B.evals of 0.904.
- **The pooled 42 % lies almost entirely outside the measure.**
  - P skipped 809,167 candidates in all its runs:
    - 428,862 in the 39 unsolved P runs, which ran to the budget;
    - 308,244 in the 11 runs P solved where B did not solve or has no result file;
    - only **72,061 (8.9 %)** in the 192 pairs that F1-Eff's co-covered comparison is built from.
  - The pooled share weights every candidate equally, so long and failing runs dominate it. The median ratio weights every task
    equally.
- **Within the co-solved pairs, the skips grow with run length.**

  | B.evals tercile | Pairs | Median skip fraction | Median P/B |
  |---|---|---|---|
  | 3–117 | 64 | 0.024 | 1.000 |
  | 118–791 | 64 | 0.106 | 0.948 |
  | 862–14,324 | 64 | 0.174 | 0.833 |

  - The longest 10 % of these runs hold 70.6 % of their skips, and the longest five hold 36.8 %.
  - 37 of 192 pairs skip nothing.
- **Reading (Hypothese, consistent with the mechanism of the prunes).**
  - p1 and p2 are learned from failures: a constraint exists only after a clause has failed.
  - A run that solves in a few dozen evaluations has had few failures, so it has few constraints and little to skip.
  - The median task in this set is easy for B, so the median ratio sits near the easy end.
  - The prunes act where search is long, and that is where coverage moved: z2b_acorn and z2b_lupin.

## 2. Primary sources

| Source | Read |
|---|---|
| Cropper & Morel, *Learning programs by learning from failures* (Popper), arXiv:2005.02259 | Abstract and §§1–3.5.2 verbatim (arxiv.org/html/2005.02259v3); §5 (experiments) only through a summary |
| Cropper & Hocquette, *Learning logic programs by discovering where not to search* (Disco), arXiv:2202.09806 | Abstract, text to §5.3, Tables 2 and 4 verbatim (arxiv.org/html/2202.09806v2); Table 6 and the appendix only through a summary |
| Odena et al., *BUSTLE*, arXiv:2007.14381 | Abstract and text to the start of §4 verbatim; the Figure 3 discussion only through a summary |
| Barke, Peleg & Polikarpova, *Just-in-time learning for bottom-up enumerative synthesis* (Probe, OOPSLA 2020), arXiv:2010.08663 | Abstract and §§1–3.3 verbatim; §6 only through a summary |
| Alur, Radhakrishna & Udupa, *Scaling enumerative program synthesis via divide and conquer* (EUSolver, TACAS 2017) | **Not read**: the PDF text did not extract, and the publisher page needs a login. Nothing below rests on it |

What they say about the question:
- **Popper.**
  - The abstract says constraints "drastically improve learning performance".
  - In §5, read only through a summary, Popper is about 40 times quicker than enumeration on average, with examples from 159 s to 4 s.
  - The gain is not split by problem size, and generalisation and specialisation constraints are not ablated apart.
  - §3.3 (verbatim): "the hypothesis space is huge for non-trivial inputs". The gain is argued from large spaces.
- **Disco** gives the one controlled sweep.
  - Table 2 (verbatim) shows that the gain depends on the task:
    - buttons −96 %, md −90 %, rps −83 %;
    - imdb1, imdb2 and zendo4 0 %, zendo2 −3 %.
    - The 0 % tasks are the ones Popper already solves in 1–2 s, or where Disco discovers nothing.
  - The sweep over the maximal rule size on md (summary of Table 6) shows that the gain grows with search length: −75 % at size 5,
    −91 % at 6, −97 % at 7.
  - In other words, sound pruning hardly helps on short searches and helps a lot on long ones. That matches our terciles.
  - Limit: this is one task, from a summary.
- **BUSTLE** reports solved tasks both against candidates considered and against wall time (§4, verbatim). The summary of its
  Figure 3 warns that the candidate view "makes Bustle look somewhat better than it is". Our F4 keeps both views apart for that reason.
- **Probe** reports an equivalence-pruning effect on enumeration (§2.2: the bank at height one shrinks "from 80 to 15") and solve
  counts within a timeout. Its §6, read only through a summary, has no pruning ablation and no binning by solution size. It does not
  bear on our question beyond showing that such gains are reported as solved counts under a time limit, not as median ratios.

**Synthesis.** The sources that measure it (Disco's Table 2 and its md sweep) show sound pruning saving little on easy instances and
much on long searches. Our stage 2 data show the same shape: 2 % skipped in the shortest third, 17 % in the longest. A median-of-tasks
ratio over a set where most co-covered tasks are short therefore reports a small effect, while the pooled skipped share, dominated by
long and failing runs, reports a large one. Neither number is wrong; they weight different runs. This is a Hypothese for our system:
the terciles are post hoc, and the literature evidence for growth with search length rests on one Disco task.

## 3. One proposal (for a future preregistration, not a run)

**Pre-register H-Eff on hard tasks only, defined by B's own cost, and test it on a new blind set.**
- **The claim:** on tasks where B's median run needs at least N evaluations, the median P/B ≤ 0.9, and the sign test p ≤ 0.05.
  - N is fixed before the set is opened.
  - The current all-task median ratio is reported beside it, unchanged.
- **N would come from development data, never from the test set.** Stage 2's top-tercile cut (862) is post hoc and may not be used to
  judge stage 2 itself.
- **This also needs a seed budget that the deadline cannot cut.** Either fewer arms, or a longer deadline set from stage 2's measured
  1,061 jobs in 16 h. Otherwise the hard tasks, which matter most here, are exactly the ones that lose seeds to CENSOR.
- **Why this one:**
  - It follows from the mechanism, since constraints are learned from failures.
  - It matches the one controlled sweep in the literature (Disco).
  - It changes the claim to where the prune can act, instead of changing the prune.
- **What would falsify it:** P/B > 0.9 or p > 0.05 on the hard stratum of a fresh set.
