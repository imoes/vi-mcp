# kit42 vote: eight existing readers vote on the blind set N — pre-registration (FROZEN)

**Frozen 2026-12-08T04:41Z (date -u).** No vote over different readers has been computed on any set. **It runs only after the user's yes,**
passed on by the coordinator. Pins: `PREREG_kit42_vote.sha256`.

## Question

Two trainings of the same kit with the same seed got 40 and 85 of N's 160 items exactly right (RESULTS_kit42). **Would the readers be
right together where single readers are wrong?** If so, N's errors are largely run noise. If not, most readers share them, and a new kit
such as C11 is the way to repair them.

## Readers

All eight trained on the RTX 3060 and answered N: the kit35 recipe (s44, s45, s46, r2s44) and R (k42s44, k42s45, k42s46, k42r2s44). run35
and run35s43 were trained on other GPUs and have no answers on N.

## The vote (`vote_k42.py`)

A fact counts on a sentence line if **at least 5 of the 8 readers** wrote it on that line. Two facts on a line are voted apart.

| Case | Rule |
|---|---|
| 4 to 4 | not kept |
| a reader writes a fact twice on a line | one vote |
| the same fact wins on two lines | stays twice, and the item is wrong, as in facts_exact |
| a line only some readers wrote | the others cast no vote there; still 5 needed |
| "unknown" or an empty line | no vote (not a vote against) |
| a budget or missing answer | no vote on any line; still 5 needed. Known: N has none, all 1,280 answers are finished |
| a line number that no sentence has | a line like any other |
| a fact on no numbered line | no vote; counted |

## Measure and readings

**Decides: facts_exact of the eight-reader vote on N,** 160 items, with a 95 % interval.

| Items right | Reading | Next step (own prereg, the user's yes) | Author's estimate |
|---|---|---|---|
| at least 136 | usable without training | C11 is not needed | 1 % |
| 110–135 | run noise is a large part of N's errors | average the adapters before any new kit | 14 % |
| below 110 | most readers make the remaining errors together | C11, with the run-level rule | 85 % |

The author expects about 95 (80 % range 80–112).

**Descriptive:**
- the votes within each recipe: four readers (3 needed) and seeds 44–46 (2 needed);
- right verdicts (arm 2, kollektiv 1.2.0);
- how many items are right in 0, 1, …, 8 readers;
- facts that missed the threshold by one vote.

## Checks

- **Test:** `test_vote_k42.py`, 34 checks OK, run twice; five deliberate faults in the program are all caught. On real answers it only
  checks that eight copies of one reader give that reader's own result, on the known set T.
- **The program refuses** to run if an input's sha256 differs from its pin, or if a single reader's count differs from the one scored
  for kit42.
- It runs twice, and the outputs must be identical. The coordinator recounts before anything is interpreted.

## Limits

- **The borders were set with the single results known** (40–92 items), but no vote.
- **The vote cannot tell "all readers wrong" from "most readers wrong".** The count per number of readers shows which it is.
- **Two recipes vote together.** A gain could come from mixing them; the votes within each recipe show that.
- **N stays unread.** The program prints counts only. This is one more use of N before C11.
- A vote costs eight readings per situation.
