# Result of Z12 lever 1b, stage 1: the new wordings help a lot where they were added, and break one union sentence

**In short (one seed):**
- **The registered rule passes.** On 100 unseen wordings by Gemma, the model trained with the new wordings (GR-P+) fails at the first try on 4 of
  1,000 items, the control (GR-Pr) on 114.
- **A registered guard is broken, so there is harm too.** On testD7F4 GR-P+ solves 397 of 600, against 566 for lever 1's model (GR-P). All of its
  first-try failures there come from one union sentence, which it writes as a chain.
- The test words only the five slots that got new sentences. **It says nothing about filter, union and question.** Two later tests do for filter and union
  (§7): no further harm is shown.

Z12 itself was met by lever 1 and does not change. Stage 2 is not released.

Checks: the coordinator recounted both with its own code before any output was read here (reported 2026-12-08, after 22:47Z). The frozen
z12_l1b_analyze.py gives the same counts (results_z12/z12_l1b_stage1.json, sha c303d31b…). Outputs: PR_s0/eval.json 83b5a18f…, PP_s0/eval.json
51290d97…. Both trainings ended with exit 0.

## 1. The registered rule (PREREG_CT_Z12_L1B.md, §6)

| first-try failures, of 200 per slot | plain | join | inv | neg | target | sum of 1,000 |
|---|---|---|---|---|---|---|
| **GR-P+** (new wordings) | 0 | 2 | 1 | 1 | 0 | **4** |
| **GR-Pr** (control, old wordings redrawn) | 7 | 2 | 25 | 41 | 39 | **114** |
| GR-P seed 0 (lever 1) | 3 | 0 | 30 | 48 | 23 | 104 |

- Sign-flip test over the 100 wordings: p = 0.00001, the smallest value 100,000 draws can give. 96.5 % fewer failures; the rule asked for a third.
- **Retraining alone is much smaller:** GR-Pr against GR-P, 114 against 104, p = 0.60.
- **The narrow inverse wordings do not carry it.** Without the inverse slot: 3 against 89. With the 17 look-alike inverse wordings as one unit:
  p = 0.00001.
- What the pass means, as registered: these two adapters differ. The hypothesis itself also needs seeds 1 and 2.

## 2. The guards

| of 600 | bar | GR-P+ | GR-Pr |
|---|---|---|---|
| testT7, first try | ≥ 570 | 599 held | 598 held |
| testD7, C1 | at most 12 below GR-P's 598 | 599 held | 595 held |
| **testD7F4, C1** | at most 12 below GR-P's 566 | **397 BROKEN** | 584 held |

## 3. Where the harm sits (post hoc; z12_l1b_harm.py, results_z12/z12_l1b_harm.json, sha 9ad46c97…)

The sentence is family 4's only union sentence: **"{R} leads wherever {A} leads and wherever {B} leads."** It means: an A link or a B link.

| testD7F4, 498 uses of it | right | written as a chain (A, then B) | otherwise wrong |
|---|---|---|---|
| **GR-P+** | **5** | **490** | 3 |
| GR-Pr | 449 | 45 | 4 |
| GR-P seeds 0 / 1 / 2 | 411 / 371 / 401 | 24 / 1 / 3 | 63 / 126 / 94 |

- GR-P+ fails on 202 of the 205 items where that relation is needed for the answer, and on none of the other 395.
- **Union as such is not lost.** On A2's ten union wordings GR-P+ is right in 482 of 498 uses (GR-Pr 448, GR-P 489 / 476 / 471).

**What its training rows look like** (distinct items):

| sentences | GR-Pr | GR-P+ |
|---|---|---|
| "wherever ⟨relation⟩ leads" | none | 199, **all joins** |
| two source relations, without the noun "link" | 409 join, 344 union | **4,383 join**, 344 union |

- **Hypothesis A, the phrase:** "wherever … leads" was only ever seen as a join. It comes from two pool sentences, such as "Wherever {A} leads from one
  entity to another and {B} leads from that other to yet another, …".
- **Hypothesis B, the style:** a sentence with two relations that does not say "link" is nearly always a join now, because union got no new sentences.
  A2's union wordings speak against B as the whole cause.
- Neither is tested. The control leans the same way a little (45 chains against GR-P's 24, 1 and 3). In the old sentences "leads" already occurred only
  in a join ("… when {A} leads from the start to some point and {B} leads from that point to the end", 196 uses), so the new ones may have
  strengthened an existing cue.

**A gap in our filter let the phrase in.** The pool was meant to stay clear of family 4's wording. But the filter skips function words, "wherever" counts
as one, and "leads" also occurs in trained families. So "wherever {A} leads" passed.

## 4. What the literature says (only the cited sections were read; arXiv)

| source | what it shows | for us | limit |
|---|---|---|---|
| Kirichenko et al. 2023, 2401.01764, abstract, §1, §5, §6, Table 1 | Augmentation raises the average but hurts single classes, because it makes one class's examples look like another's. The sign is more false hits for the *other* class. Sparing only the hurt classes makes it worse (53.9 → 43.0); toning down the class that draws the false hits helps (53.9 → 56.3) | The same picture: union left unaugmented, join draws the false hits. **The repair must also change the join sentences** | images |
| Joshi & He 2022, 2107.00753, abstract, §4, Fig. 5, Table 5 | Adding too uniform edits can strengthen a misleading cue: "no/not" already pointed to one label, pointed to it more after adding data, and test sentences against the cue got worse | Fits hypothesis A | text classification; edits that flip the label |
| Gardner et al. 2021, 2104.08646, abstract | In language tasks no single word should predict the label; they give a statistical test for words that do | Such a count, per pool phrase and slot, can run **before** training | not about generated wordings |

Not found: a study of this collision in semantic parsing with wordings added to only some rule types.

## 5. Options (nothing has started)

| option | what it would answer | cost (Schätzung from stage 1's times) | against it |
|---|---|---|---|
| **1. Stage 2 as it stands**: seeds 1 and 2 of both arms | Do the gain and the harm repeat? | 4 × 2.5 h = 10 h on the RTX 3070 | it trains the known flaw twice more, and cannot support a claim about all slots |
| **2. Repair first**: new union and filter sentences in the same frames; the filter also bans family 3–4 word sequences with function words, in every slot; a count of phrases that point to one slot, before training. One seed | Does the gain stay when the gap is closed? | about 5 h on the RTX 3070 (one training; a new Gemma test for union and filter; GR-Pr evaluated on it), 20 min Qwen4 | a new pre-registration; Qwen4 has a fault at present |
| **0. Probe, no training**: GR-P+ and GR-Pr on small edits of the broken sentence | Hypothesis A or B? | 1 h on the RTX 3070 | does not repair anything |

**Recommendation: 0, then 2; seeds 1 and 2 only for the repaired version.** In option 2, testD7F4 is no longer fresh evidence for union, because the
repair is aimed at it. The new Gemma test must carry that.

## 6. Limits

- One seed per arm: both the gain and the harm are facts about these two adapters.
- GR-P+ has more sentences as well as more frames, and 11 of its 222 new ones misstate their rule or have no usable meaning (one reading by Claude).
- GR-P+ is near the ceiling of this test, so the test can no longer measure an improvement.
- A2's wordings are spent: GR-P+'s 563 of 600 there (GR-Pr 440) is not evidence. The frame list's author knew which of them fail.

## 7. Added 09.12.2026: filter and union, which got no new sentences (descriptive)

The repair's two tests (PREREG_CT_Z12_L1BR.md, Amendments 2 and 3) were run on the existing adapters; recounted by the coordinator before they were read here. First-try failures:

| of 200 each | GR-P+ | GR-Pr | GR-P seed 0 |
|---|---|---|---|
| testL1BR filter / union | 1 / 24 | 9 / 27 | 9 / 18 |
| stress set filter / union | **2 / 3** | 45 / 34 | 49 / 37 |

- By Amendment 2's fixed reading, **stage 1's harm is not shown beyond the one sentence.** No wording is broken.
- **The gain also shows on two forms that got no new sentences,** clearly on the stress set (5 against 79; no "or", no "link" in it). On testL1BR's union sentences there is hardly a difference.
- Six of the stress set's 40 wordings carry 55 of GR-Pr's 79 failures there, so the gain rests on few sentences.
- Limits: one seed; the same test author; the checkers rejected nothing, though some sentences are loose; the stress set was added after the coordinator had read testL1BR's
  sentences (not its outputs). Forty wordings per test may contain none of the kind that broke.
