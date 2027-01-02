# RESULT CORE3: the added core shape fails its bar, and costs almost nothing

**Verdict: C3 fails** under the frozen rule (docs/PREREG_CORE3.md §3, freeze 4633384b), **on FB3 alone.** It solves 9 of the 40 class 4
pairs; the bar was 20.

| Falsifier | Bar | Result | Holds |
|---|---|---|---|
| FB1, harm | more than 10 tasks on either set | g8h 2, blind_z2 6 | no |
| FB2, Z2 on blind_z2 | not above B's 23 | 24 | no |
| **FB3, class 4** | fewer than 20 of 40 pairs | **9** | **yes** |

| Set | Z2, B → C3 | Solved pairs, B → C3 | Harmed tasks | Tasks with a lower median |
|---|---|---|---|---|
| g8h | 18 → 18 | 328 → 328 | 2 | 0 |
| blind_z2 | 23 → 24 | 331 → 340 | 6 | 1 |
| blind_z2 without class 4 (36 tasks) | 23 → 23 | 331 → 331 | 6 | 0 |

In plain words: **the change adds nine solved pairs, loses none, and stays well inside the harm bound. But the whole gain is one task,
cavesurvey_noted, in a class that is in the set because we asked for it.** This is development on two spent sets.

## What ran

- 800 C3 runs, 2026-12-07 14:02Z to 17:05Z, 6 workers. 798 ended ok and 2 hit the wall (g8h standards_citations/2, blind_z2
  scriptorium_chosen/2). No memory kill, no crash. Three were rerun after an evaluator timeout, all ok.
- B's stored runs lack one pair per set. Every missing pair is CENSOR in either arm, by the frozen rule.
- **Scored** at 17:05:27Z with the frozen symlib/score_core3.py; the freeze list was 23/23 OK. score_core3.json sha256 7e353047….
- **Recounted by the coordinating session:** the scorer's rerun is byte-identical, and its own script gives the same Z2, harm, solved
  counts and gained pairs.
- **Predictions:** ours (C3 passes, with a gain from class 4 only) is wrong on the pass and right on where the gain is. The coordinating
  session had expected FB1 to fail; it did not.

## The size of each harm (descriptive)

| Set | Task | Median evaluations, B → C3 |
|---|---|---|
| g8h | hvac_filter_warnings | 361 → 363 (+0.6 %) |
| g8h | bookbinding_leather | 141 → 142 (+0.7 %) |
| blind_z2 | dishes_marked | 10,891.5 → 10,923.5 (+0.3 %) |
| blind_z2 | cheesecave_flagged | 3,404 → 3,425 (+0.6 %) |
| blind_z2 | museumloans_noted | 141 → 142 (+0.7 %) |
| blind_z2 | interloan_selected | 2,395.5 → 2,418 (+0.9 %) |
| blind_z2 | apiary_listed | 95 → 97 (+2.1 %) |
| blind_z2 | operaprops_flagged | 92 → 94 (+2.2 %) |

For comparison, the mildest library arm of W harmed 23 tasks on blind_z2, five of them by more than a factor of two.

## Why three class 4 tasks stay at 0 of 30 (descriptive)

On pottery_queued, scorelibrary_tagged and vineyard_queued, B and C3 stop at the same evaluation count in all 30 runs. **So the new shape
changed nothing there that the search got to see.** Two things keep it away:

1. **The search accepts short partial clauses first** (found by the coordinating session's recount). 16 of the 30 runs record "clause limit":
   four clauses accepted, and answers still uncovered. 11 of those stop with evaluations left, the earliest after 920 of 15,000
   (vineyard_queued/9). The reference is ONE clause of size 5; the covering had spent its four slots on shorter ones. A larger budget or
   fewer templates would not help these 11 as they stand.
2. **Size 5 is rarely reached.** Only 6 of the 30 runs generated it, because size 4 already holds 62,848 bodies. In cavesurvey_noted, which C3
   solves, size 4 holds 769. The three tasks have a predicate that links two things of the same type, so binder-G2 adds its closure and reach
   templates.

That the greedy covering and the templates are the causes is a **Hypothese**; no run isolates them.

## Two follow-up diagnoses (no search; seed 0; each read-out fixed in its script before computing)

How many candidates would stand before the class 4 reference clause, against a budget of 15,000 evaluations?

| Task | 1. Never accept a partial clause, binder-G2's own order: candidates smaller than the reference | 2. Only candidates that could cover every answer at once: the reference stands within the first |
|---|---|---|
| cavesurvey_noted (solved by C3) | 4,811 (its rank: 4,812–4,818) | 14 |
| pottery_queued | more than 55,000 | 20,884 |
| scorelibrary_tagged | more than 57,000 | 18,594 |
| vineyard_queued | more than 55,000 | 19,924 |

1. **Combining partial clauses globally would not be enough** (the idea of Combo, Cropper and Hocquette, arXiv 2206.01614v3 §4.1.3: keep every
   clause that covers some positives and no negative, and let clingo choose a smallest union). On three tasks the reference could not be
   reached within the budget in this order. (symlib/core3_rank.py; stopped after size 4 on those three, because the answer was settled.)
2. **Trying only candidates that could cover everything at once misses its bar.** A clause with a literal that fails on one answer cannot
   cover that answer, so such candidates can be skipped; Popper's specialisation constraints (arXiv 2005.02259) prune in the same spirit.
   The bar was: within 15,000 on at least 2 of the 3 unsolved tasks, with ties counted against us. It is 0 of 3.
   (symlib/core3_fullcover.py.)
   - The bar is strict: most of the count are ties of the reference's own size. A good tie-break could place it earlier, down to rank
     1,641–2,123. That was known when the bar was set, and the bar is not loosened now.

**So neither idea is proposed as a next step.**
