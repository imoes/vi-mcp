# PROPOSAL kit 37 — an eval set that breaks the one-sentence-per-fact structure (proposal only; no prereg, no run)

Status:
- written 28.11.2026 for the user's decision;
- nothing is frozen, nothing is generated, nothing is run.

Basis: `POSTHOC_literalness_Z4.md`.
- Every eval world item renders each gold fact as exactly one sentence with all names verbatim.
- Accuracy sits at the ceiling (about 94 % world-exact).
- Literal *wording* does not predict accuracy.
- So these items cannot tell parsing-and-reasoning from a sentence → fact template.

## What the primary sources say (read in full on 28.11.2026 from the arXiv PDFs, text extracted with pypdf)

Tables and figures that are images in the PDF are not in the extracted text. Where a number comes only from the prose, it says so.

**RuleTaker (Clark, Tafjord, Richardson, arXiv 2002.05867v2).**
- §3.4: the facts and rules are rendered with "simple natural language templates plus rules to improve fluency (e.g., using
  pronouns)".
- §4.4, ParaRules:
  - Crowdworkers re-expressed whole *fact groups*, meaning all facts about one person, "in their own words". Example: "Alan is
    on the young side, but rough. He often feels rather blue." That makes several facts per sentence, plus pronouns.
  - Each rephrasing was checked automatically to mention all key attributes and no others.
  - Train, dev and test use disjoint template partitions.
  - Prose numbers (Table 5 itself is an image): MMax reaches 66.6 % zero-shot, and a model trained on D≤3 + ParaRules reaches
    98.8 %.
- §4.2, Tables 2/3, critical-sentence removal: when a sentence of the proof is removed, the prediction flips correctly in 81 %
  of cases (16,654 / 20,549); when an irrelevant sentence is removed, the answer stays correct more than 99 % of the time.
- Footnote 7: a lookup-only model learns "everything not given is false", a template artefact.
- §4.3: the Electricity4 blind spot comes from a pattern that is rare in training.

**CLUTRR (Sinha et al., arXiv 1908.06177v2).**
- §3.3:
  - Workers "combine and split multiple facts across separate sentences" (Figure 3, an image).
  - Paraphrases of 1–3 facts are stitched into longer stories with placeholders.
  - Between paraphrases of the same clause, Jaccard overlap is 0.201 for unigrams and 0.0385 for bigrams (Table 1).
  - Workers must mention all facts and must not state the implied one (App. 1.6).
- §3.5 and §4.2:
  - 20 % of the paraphrases and 10 % of the clauses are held out.
  - Length split: train on k = 2,3 or 2,3,4, test on k up to 10.
  - Noise types are defined as paths in the kinship graph:
    - *irrelevant*: one shared end-point with the gold path;
    - *supporting*: both end-points on the gold path, so an alternative longer path exists;
    - *disconnected*: no shared entity.
- §4.3:
  - Accuracy degrades monotonically with length (Figure 5, prose only).
  - App. 1.3: with the *same* paraphrases in train and test, the text models become competitive with the graph model. The
    authors conclude that "the poor performance … is driven by the difficulty of parsing the unseen natural language".
  - Table 4: with bAbI-style toy placeholders, the text models also rise sharply.
  - Table 2, clean→clean: BERT-LSTM 0.67, GAT 1.0. Training on noise helps consistently only the graph model.

**FLD (Morishita et al., ICML 2023, arXiv 2308.07336v3).**
- Table 8 (linguistic diversity, few-shot proof accuracy): a prover trained on the less diverse corpus does as well as one
  trained on the diverse version: average RT 61.6 vs RT.PR 61.8, and FLD.2 70.4 vs FLD.3 70.7. §7.2 concludes that LMs are
  "self-sufficient on the linguistic aspect".
- Table 9 (formula complexity): trained on simple formulas, the prover gets 46.0 on complex ones (FLD.1 → FLD.2); trained on
  complex ones, 66.8.
- Table 10 (distractors): trained without distractors, the prover gets 56.7 on the corpus with distractors (FLD.0 → FLD.2);
  trained with them, 66.8. On the clean corpus the distractor-trained prover loses almost nothing (75.2 vs 76.4).
- App. E.2 distractor types:
  - *logical*: the same form with one literal changed;
  - *linguistic*: one word flipped;
  - *negative tree*: the leaves of an unrelated proof.

**Anaphora / coreference in formalisation (search, 28.11.2026; only summaries, not read in full):**
- Two searches found no benchmark that targets coreference in NL→logic translation. Coreference appears only as a pipeline step
  (arXiv 2110.00558) or implicitly in human-written sets (FOLIO; MALLS / Multi-MALLS).
- bAbI (arXiv 1502.05698) has the tasks 11 "basic coreference", 12 "conjunction" and 13 "compound coreference". I know this from
  the search summary only.
- RobustLR (arXiv 2205.12598) perturbs RuleTaker-style theories logically. Abstract only.

**What this means for us.**
- Our null result on wording matches FLD Table 8: linguistic diversity does not matter for the provers there. FLD therefore does
  *not* support "text distance makes formalisation hard". The coordinator corrected an earlier framing on 28.11.2026; FLD is cited
  here only for distractors (Table 10) and formula complexity (Table 9).
- Raisers of difficulty that were measured:
  - facts split or combined across sentences, held-out paraphrases, and length (CLUTRR §3.3, §3.5, §4.3, App. 1.3);
  - distractors (CLUTRR Table 2; FLD Table 10).
- RuleTaker's ParaRules combines facts per sentence with pronouns, and its removal probe tests whether a conclusion actually
  depends on its sentences.

## Proposal: kit-37 eval set

- **Worlds and gold:** the same world generator and solver (`philosophy_train.draw_world` / `verdict`, kollektiv as trained). The
  gold facts and gold verdict are unchanged; only the rendering differs.
- **Paired control:** every world is also rendered in today's 1:1 form.
- **Vocabulary:** the predicate wording comes from the *training* phrasing pool, so that only the structure changes, not the
  wording. A separate held-out-wording arm is optional (a 2×2).

| Subset | Breaker | Example (kollektiv) | What it tests |
|---|---|---|---|
| B1 merge | two facts of one statement in one sentence | "Instance y, who made s1, also gives evidence for it from fam_c." | binding of several arguments per sentence; the self-support case |
| B2 anaphora | pronoun or definite reference to an earlier name | "x brings a line for s2 (origin fam_a). The same member also brings one against it, from fam_b." | coreference resolution (bAbI 11/13 analogue) |
| B3 aggregate | one sentence implies several facts | "Members x and z both argue for s1, from fam_a and fam_d respectively." / "All evidence on s1 and s2 is in." | one sentence → n facts |
| B4 distractors | sentences that are not facts, or are about other statements | CLUTRR irrelevant/disconnected; FLD near-miss: "x says it may look for evidence on s1." | no invented facts (FLD Table 10) |
| B5 split | one fact over two sentences | "x brings a line on s1. It comes from fam_b and speaks for it." | assembling a fact across sentences |
| B6 chain | an argument given only through another fact | "s2 was made by the member who made s1." | one composition step; needs new templates, so it is the most expensive |
| R removal | the 1:1 control with one verdict-critical sentence removed | RuleTaker §4.2 | the verdict must change by the solver |

**Gold safety:**
- Every template is written as facts → text with the facts it encodes, so the gold is the input and never parsed back.
- Unit tests check each template.
- A blind second check by an independent agent reads 20 rendered items against their facts.

**Size (proposal):**
- 40 worlds per subset for B1–B6, plus the paired 1:1 control of the same worlds, plus 40 R items: about 320 items.
- Seeds are new and fixed in the prereg.

**Measure:**
- facts_exact and world_exact, as in `score_k36.py`, per subset.
- Paired against the 1:1 control: McNemar test on the same worlds.
- Plus: invented facts (B4), and the share of R items whose verdict changes as the solver's does.

## Expected effect (hypotheses, to be frozen only if the user says go)

- **H1, template mapping:** if the model maps sentence → fact by template, facts_exact drops most in B3 and B5 (one-to-one broken)
  and in B1 (several bindings). B2 drops on binding. B4 shows invented facts.
- **H2, semantic parsing:** if the model parses semantically, the drops against the paired control are small, as FLD Table 8 found
  for wording.
- **From the literature:**
  - CLUTRR App. 1.3 and Table 4, and FLD Table 10, predict clear drops for unseen structure and for untrained distractors.
  - RuleTaker's paraphrase gap (66.6 % zero-shot vs 98.8 % trained) predicts a large zero-shot drop that training closes.
  - So H1 is the expected outcome, and its size tells whether a kit-38 *training* addition (structure-breaker rows, as ParaRules
    did) is needed.
- **Known open side issue:** the run-35 empty-world interference with `messung` (POSTHOC correction) shows up in every subset that
  contains no-evidence worlds. It should be reported apart, not mixed into the breaker effects.

## Cost

- **Code:**
  - a renderer with B1–B6 templates, unit tests and the R probe, reusing the world generator, solver and scorer;
  - estimate: one working day of agent time; B6 is most of the risk.
- **Answers, measured basis:** step 0 answered 90 items with one adapter on the RTX 3070 host in 19 min 29 s
  (`run.log`: `ans start 18:09:40` → `ans exit 18:29:09`, 25.11.2026).
  - 320 items per adapter is about 70 min, which is an estimate.
  - Runs 34 and 35 together take about 2.3 h of GPU time. The vision llama-server is stopped meanwhile, as in step 0.
  - The data is synthetic, so a RunPod card would also be allowed. Then the cost is the card's hourly price for about 2.5 h,
    quoted at creation.
- **No training:**
  - the existing adapters (runs 34/35, and 35-S43 if wanted) answer the set;
  - a kit-38 training addition would be a separate decision, after this measurement.
- **Review:** the blind second check of 20 items and a recount by the coordinator.

## Decision for the user

1. Build this eval set (prereg first, then items, then answers with the existing adapters)? Or a smaller first cut (B1, B3, B4,
   B5 + control, without B6)?
2. With or without the held-out-wording arm (2×2)?
3. GPU: the 3070 host (the vision server stops for about 2.5 h) or a RunPod card?
