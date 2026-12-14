# kit41 C11 after kit42: does draft 8's decision rule survive? (for the coordinator and the user)

Written 2026-12-08T04:37Z (date -u), after kit42 was scored and recounted. `DRAFT_PREREG_kit41_c11.md` draft 8 is unchanged; this
note holds the dated second estimate it announces. Nothing is built or trained.

**Answer: no. Draft 8 should not be started as written.** Its test H1 is stable enough. Its harm rule and its confirmation on N are not:
they would mostly measure which run came out well.

**Corrected 2026-12-08T04:41Z (date -u), after the coordinator's check:** the false-harm figure was 88 %, and is 58–70 %. The first version let the
retrain C′ play "control", which draft 8 never does. The estimates under draft 8's rule changed with it. The conclusion stays.

## What breaks

| Part of draft 8 | Same-recipe runs | Verdict |
|---|---|---|
| H1, facts_exact on V and T | 52–59 of 320; 0 of 10 pairs differ at p < 0.05 | stays |
| No-harm 1, kit40 L | 87–160 of 160 | breaks |
| No-harm 2, misread positive sentences | 10–29 on T, RTX 3060 runs only | breaks |
| N points the same way, no seed "reverse" | facts_exact 63–82; 4 of 6 pairs differ at p < 0.05 | breaks |

- **False harm.** Draft 8's controls are s44, s45 and s46. Let another kit35-recipe run of the RTX 3060 play "C11" against each. For each
  control, one run would be called harmful: s45 against s44 and against s46 (kit40 L), s46 against s45 (positive sentences). Draft 8 calls
  harm if any of three seeds shows it. So a kit that changes nothing is called harmful in 1 − (3/4)³ = 58 % of cases if its runs are drawn
  from all four, or 1 − (2/3)³ = 70 % if from the other three. Both are rough: the pairs are not independent.
- **The yardstick does not help.** It was set never to change a reading.

## Second estimate (the author's judgment; the first one of 07.12. stays in the draft)

| | First, 07.12. | Draft 8's rule | Rule below |
|---|---|---|---|
| Usable: at least 136 of 160 on N in every run | 5 % | 3 % | 3 % |
| At least one run usable | 20 % | 20 % | 20 % |
| Confirmed improvement | 40 % | 15 % | 55 % |
| Harm | 45 % | 75 % | 5 % (it sees only large harm) |

The expected effect (105 of 160 on N) is unchanged. Only the noise is now measured. Under draft 8's rule, harm is rated a little above
the false alarms alone, because C11 may also really cost positive sentences. The calculation behind the last column gives 57–75 %
for N alone (`posthoc/power_c11_runs.py`); H1 must hold too.

## Proposed rule (it would become draft 9)

The run is the unit, not the item. Three C11 runs against the four existing kit35-recipe runs of the RTX 3060 (s44, C′, s45, s46).
- **Confirmed:** every C11 run has more items right (facts_exact) than every control run, on V + T **and** on N. If the recipe made no
  difference, one split of 35 does this on one set: **p = 0.029, one-sided, per set.** Requiring both sets does not multiply it to
  0.0008, because the same runs stand behind both.
- **Harm:** every C11 run is worse than every control run, on kit40 L or on misread positive sentences. With three runs, smaller harm
  cannot be shown, and RESULTS must say so instead of "no harm".
  Two tests at 0.029 each give a false alarm in at most 5.7 % of cases.
- **Usable** stays: 136 of 160 on N in every run, copies removed.
- Run35 and run35s43 are left out: they were trained on other GPUs.
- **Known when the rule was written:** the control results on N (at most 82). C11 does not exist, so it cannot have shaped the rule.
- **Every outcome and its next step,** fixed beforehand. The first row that applies counts:

| # | Outcome | Conclusion | Next step |
|---|---|---|---|
| 1 | harm, and confirmed | better on new verbs, at a cost; not a success | one repair run, as in draft 8 |
| 2 | harm, not confirmed | the kit costs reading | stop re-wording for Qwen3-0.6B; base kit on Qwen3-1.7B |
| 3 | confirmed | the kit reads new verbs better | as in draft 8: usable, stop training; not usable, find the cause |
| 4 | V + T only | better on the known sets; **on N a medium effect is neither shown nor excluded.** Nothing is claimed | **vote over the three C11 runs on N** (no training; below) |
| 5 | N only, or neither | **no improvement larger than the run scatter was shown. A medium effect is neither shown nor excluded** | no more runs; base kit on Qwen3-1.7B |

- **Row 4 is the likeliest for a medium effect:** same-recipe runs scatter little on V + T and a lot on N.
  - The step after it (the coordinator's proposal): the three C11 runs vote on N, 2 of 3 per line. It is compared with control **votes** of
    three, not with single control runs, because voting alone may lift a score. The four control runs give four such votes.
  - If the C11 vote beats all four, scatter was the obstacle. If not, the gain does not carry over to new wordings, and Qwen3-1.7B is the
    next question. This is a direction, not a test: the four control votes share runs.
  - No more runs are trained, and C11v is not run, in rows 4 and 5.
- **What N can show.** If C11's true average on N were 85, the rule would see it in 16–24 % of cases; at 95 in
  37–74 %; at 105 in 60–96 % (`power_c11_runs.py`; the control average is 73).
- **Extra cost (estimate):** about 20 min on the 3060, for C′ on V.

## A cheaper step first: a vote over the existing readers

**Code only, minutes, no GPU** (frozen in `PREREG_kit42_vote.md`). The eight 3060 readers with answers on N (four per recipe) vote per sentence line: a fact counts if at
least 5 of 8 wrote it. It has not been run and waits for the user's yes.

It answers what C11 cannot: **are N's errors run noise or shared by all runs?** C11 can only repair shared ones.

| Vote on N, facts_exact (the best single run has 92) | Next step | Author's estimate |
|---|---|---|
| at least 136 | usable without training; C11 is not needed | 1 % |
| 110–135 | noise is a large part: average the adapters before any new kit | 14 % |
| below 110 | shared errors dominate: C11, with the rule above | 85 % |

- **On V and T the vote cannot help,** and that needs no run. In the nine worst wordings, s44, s45 and s46 read 20, 3 and 27 of 618
  sentences right. Two of three must be right, so a vote of these three gets at most 25.
- **Price in use:** eight readings per situation instead of one.
- N stays unread; the program prints counts only.

## Recommendation

1. **Run the vote first** (minutes).
2. **If it stays below 110, run C11 with the rule above** (about 28 h). Not with draft 8's rule.

**Not recommended:**
- **Forcing deterministic GPU kernels.** It makes one run repeatable, not typical.
- **C11 on kit42's shorter kit.** Its runs took about 3.6 h instead of 7.5 h, but D1 was fixed before the result, and R's runs scatter more
  on N (SD 23 against 10).

## Sources

Read by a subagent in the arXiv HTML versions; parts marked * came through a machine-made extract, not the verbatim text.
- **McCoy, Min & Linzen, 1911.02969:** 100 BERT fine-tunings that differ in their random seed score 83.6–84.8 % on the usual test, but
  0.0–66.2 % on one kind of new sentence. This is our pattern: stable on the known sets V and T, scattered on N.
- **Summers & Dinneen, 2103.04514:** changing one weight by one bit spreads the results nearly as much as all other random sources together.
  Averaging the predictions of 5 models removes 67 % of that spread. (Image models; no vote.)
- **Bouthillier et al., 2103.03098:** randomise as many sources as possible and judge by the chance that a run of A beats a run of B*. Their
  29 trainings per comparison* are out of reach here; the proposed rule sees only large effects.
- **Bui, Savova & Wang, 2503.07329:** ten seeds of LoRA on a 3B model: spread up to 5.2 points, and single predictions flip more than the
  averages show. They tested no vote.
- **AQLoRA, 2608.23816:** repeats with the same seed scatter as much as different seeds (0.24 against 0.25 points)*.
- **Model soups, 2203.05482, and SeedLoRA (ICML 2025; abstract only):** averaging fine-tuned weights can beat a single run. No source
  tests a vote over seeds for a model this small.
- Our same-seed gap on N (31 points) is far above the same-seed gaps in these papers, which were measured on familiar test data.
