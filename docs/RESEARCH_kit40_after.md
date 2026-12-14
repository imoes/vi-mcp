# kit40 post-result research: faithfulness of the Facts block, seed spread, and the ledger family

**Status.** Written on 02.12.2026 and first committed at 00:43:36 UTC (git, 2d092e71), **after** kit40 was scored at 00:31 UTC
(RESULTS_kit40, bbb28d0f; record run 1, sha256 deedb728…).
- Correction: the first commit said "from 00:45 UTC". That time was an estimate, not read from `date -u`, and it was later than
  the commit itself.
- This is desk research. It changes nothing in PREREG_kit40, its addenda, the scorer or RESULTS_kit40.
- Every proposal in §5 is a **candidate for the user**. None is planned or approved.
- The pre-answer research is [RESEARCH_kit40_reader_solver.md](RESEARCH_kit40_reader_solver.md) (bdcd5376).

**How the sources were read.**
- For each paper the arXiv HTML full text was downloaded on 02.12.2026.
- I read the abstract and the sections named below. Other parts were located by searching the full text.
- No paper was read in full from start to end. Quotes were checked against the downloaded text.

## 1. Three observations from kit40 that need an explanation

All counts are from `scores_kit40.json` (run 1) and are descriptive.

1. **On the new renderings (H), the model's verdict is right more often than its own Facts block warrants.**
   - In 35-S43, the full answer's facts are exact in 98 of 160 H items. Its verdict is world-exact in 140. The solver applied to the
     same blocks is exact in 128 (identical_block 157).
   - s44 has 106, 127 and 120; s45 has 104, 136 and 133.
   - Pooled over five adapters on H, the model alone is right on 44 items where the solver is wrong, and the solver alone on 25.
2. **One seed of five reads the literal prose poorly.**
   - s45 has literal facts_exact 87/160 and world_exact 119/160. The other four have 128–160 and 139–159.
   - Its training loss is not different (from the trainer's final log lines, `train_loss`):

     | Seed | sft | logic |
     |---|---|---|
     | s44 | 0.02877 | 0.05598 |
     | s45 | 0.02838 | 0.05579 |
     | s46 | 0.03031 | 0.0494 |

   - All three seeds ran on the same GPU with the same frozen kit.
3. **Family F2 costs accuracy in three seeds; the other families do not.**
   - The F2 discordances are 19:4, 15:0, 19:0, 11:4 and 6:0 (L-only : H-only).
   - In the sampler's own description (`FAMILIES.md`), F2 groups facts by statement: "Each sentence opens with the topic header 'On
     statement sN:' and then lists one to three clauses about that same statement, separated by semicolons."
   - The same description also says: "Each clause repeats the statement name and every other identifier it needs, so no clause
     leans on the header or on another clause." F2 therefore needs no reference resolution. What it changes is the **number of facts per sentence**.
   - The other families differ here. F1 and F3 state one fact per sentence. F4 states one or two, coordinated by ", and".

## 2. Faithfulness: is the Facts block the model's reason?

**Lanham et al., "Measuring Faithfulness in Chain-of-Thought Reasoning"** (arXiv 2307.13702; read: abstract, §1, §2.1, §2.3).
- They intervene on the chain of thought: early answering (truncate), adding mistakes, paraphrasing, filler tokens.
- Abstract: "Models show large variation across tasks in how strongly they condition on the CoT when predicting their answer,
  sometimes relying heavily on the CoT and other times primarily ignoring it."
- Also from the abstract: "As models become larger and more capable, they produce less faithful reasoning on most tasks we study."
- §1: "smaller models often generate more faithful reasoning than larger, more capable ones".
- **Link to our work.** kit38 already ran their "adding mistakes" intervention in distribution: with a replaced block, the verdict
  follows the block in 33–40 of 40 (paper §5.36, F3). kit40 H shows the other side: out of distribution, a wrong block still
  goes with a right verdict.
- Their finding that dependence varies by task fits both results. The degree to which our model conditions on its block may
  depend on how familiar the input is. **That is a hypothesis.** kit40 did not intervene on the block.

**Turpin et al., "Language Models Don't Always Say What They Think"** (arXiv 2305.04388; read: abstract).
- Abstract: "CoT explanations can systematically misrepresent the true reason for a model's prediction". Under biasing features,
  "accuracy to drop by as much as 36%".
- **Link to our work.** Our case is a mild form of this. The block is not a misleading rationalisation; it is an incomplete
  reading that the verdict partly bypasses. The paper's general warning applies all the same: the block cannot be read as the
  model's reason.

**Paul et al., "Making Reasoning Matter" (FRODO)** (arXiv 2402.13950; read: abstract, §2 end, §3.2, §6.1).
- §2, causal mediation over twelve LMs: "vanilla LMs (<20B) (in a zero-shot setting) are systematically unfaithful and
  consistently fail to reason over the mediator".
- §3.2: the reasoning module is trained with a language-model loss on (question, correct steps → correct answer) and a
  **counterfactual loss** ℒcounter = −log P(y_l | x, r_l). The counterfactual steps r_l are paired with the answer they lead to.
- §6.1: "We find that counterfactual loss brings the most gain in robustness". For T5-3B on StrategyQA, controlled indirect effect
  rose by 7.7 points.
- Base models are T5-large (770M) to Mistral-7B (Table 4 caption). The scale is close to ours, but the models are encoder-decoder
  or larger.
- **Link to our work.**
  - Every training row of the kit35 recipe pairs a Facts block that equals the world's facts with the verdict on those facts.
  - Block and prompt therefore always agree, and the model can learn the verdict from the prompt directly. Training never
    rewards following the block when the two disagree.
  - FRODO's counterfactual loss is the training-side remedy for exactly that.

**Radhakrishnan et al., "Question Decomposition Improves the Faithfulness of Model-Generated Reasoning"** (arXiv 2307.11768;
read: abstract).
- Abstract: "By forcing the model to answer simpler subquestions in separate contexts, we greatly increase the faithfulness of
  model-generated reasoning over CoT".
- **Link to our work.** Arm 2 is this design taken to its end: the verdict is computed in a separate component, the solver, from
  the block alone. It is faithful by construction. kit40 shows what that costs on H: the 44 items where the model's unfaithful
  shortcut was right.

## 3. The seed spread: why s45?

**McCoy, Min and Linzen, "BERTs of a feather do not generalize together"** (arXiv 1911.02969; read: abstract).
- They fine-tuned 100 BERT instances on MNLI.
- In distribution: "accuracy ranging between 83.6% and 84.8%".
- On a HANS subcase: "accuracy ranged from 0.0% to 66.2%".
- Their explanation: "many local minima in the loss surface that are equally attractive to a low-bias learner".

**Dodge et al., "Fine-Tuning Pretrained Language Models: Weight Initializations, Data Orders, and Early Stopping"** (arXiv
2002.06305; read: abstract).
- Weight initialisation and data order "contribute comparably to the variance of out-of-sample performance".
- "many fine-tuning trials diverge part of the way through training". They give best practice to "stop training less promising
  runs early".

**Mosbach, Andriushchenko and Klakow, "On the Stability of Fine-tuning BERT"** (arXiv 2006.04884; read: abstract).
- The instability "is caused by optimization difficulties that lead to vanishing gradients".
- And: "the remaining variance … can be attributed to differences in generalization where fine-tuned models with the same
  training loss exhibit noticeably different test performance".

**Kim and Linzen, COGS** (arXiv 2010.05465; read: abstract).
- Generalisation accuracy "showed high sensitivity to random seed (±6–8%)".

**What follows for s45.**
- s45 is Mosbach's second case: the same final training loss as its siblings, and a different behaviour on new worlds.
- It is not a diverged run: its last logged step losses are 2.0×10⁻⁵ (sft) and 1.1×10⁻⁴ (logic), and the final `train_loss` values
  are those in the table above.
- McCoy's 0–66 % on one HANS subcase, with in-distribution accuracy nearly constant, is the same pattern at BERT scale.
- Two things are therefore no surprise: one of five seeds failing literal reading, and the training loss failing to show it.
- The limits of this comparison:
  - The cited studies are of BERT full fine-tuning. That LoRA on a 0.6B decoder behaves alike is a **hypothesis**.
  - The hardware is the same for s44–s46, so hardware does not explain s45 (RESULTS_kit40 Part B).

## 4. The ledger family F2: one sentence, several facts

**Our own earlier result** (paper §5.36, kit37, pre-registered).
- Subset B1 ("two facts merged into one sentence") was worse than one sentence per fact in both deciding runs: 15:0 and 17:0.
- The seed variation 35-S43 showed the smallest loss there, 6:1. In kit40 the same adapter loses 15:0 on F2.
- The pre-registered reading was H1, "sentence → fact template mapping".

**Yao and Koller, "Structural generalization is hard for sequence-to-sequence models"** (arXiv 2210.13050; read: abstract, §1).
- §1: on COGS, seq2seq models fail "specifically on the three COGS generalization types that require generalizing to unseen
  linguistic structures, achieving accuracies below 10%. This is true both for BART and T5".
- Also §1: structure-aware models "achieve perfect accuracy on these tasks".
- Also §1: the encoder keeps the structural information: "One can train a probe to predict COGS syntax from BART encodings".

**Wu et al., ReCOGS** (arXiv 2303.13716; read: abstract, §1, the caption of Table 6).
- Some "impossible" COGS splits "trace to incidental features of COGS LFs". After meaning-preserving changes to the output format,
  "even baseline models get traction".
- Table 6 reports data augmentation "designed to ensure that the full range of needed variable indices are seen during training".
  I read only its caption, not its numbers.

**What follows for F2** (a hypothesis):
- F2 is kit37's B1 again, scaled up to three facts per sentence. The model maps a sentence to one trained fact template and drops
  the rest.
- This predicts that F2's errors are omissions, and that they grow with the number of clauses per sentence.
- ReCOGS adds a warning: part of a structural failure can sit in the output format rather than in reading. For us, that would be
  the order or shape of the Facts block.
- Neither prediction was checked for this document: the answers were not read item by item.

**Feng and Steinhardt, "How do Language Models Bind Entities in Context?"** (arXiv 2310.17191; read: abstract).
- They describe a binding-ID mechanism "in every sufficiently large model from the Pythia and LLaMA families".
- F2 repeats every identifier in every clause, so binding across clauses should not be needed. This source is therefore not the
  explanation. It is listed because it was considered and set aside.

## 5. Candidates for the user (none approved, none planned)

Each candidate says what it needs and what it would show. The first three use only stored data; the others need GPU time or
training.

**Using only stored data (post hoc, decide nothing).**
1. **Arm agreement as a confidence signal** (after SatLM's "answered" and "selective accuracy", RESEARCH_kit40 §2.3).
   - Count, per adapter, how often arm 1 and arm 2 agree and how accurate the agreeing items are.
   - If agreement is high-precision, a deployed system could answer when the arms agree and abstain or escalate when they do not.
   - This needs both passes, so it costs both.
2. **F2 error anatomy.** Count the omitted and the invented atoms in F2 blocks by clauses per sentence. This tests §4's
   prediction.
3. **s45's literal errors.** Which predicates does s45 drop or invent on L, compared with s44 and s46? This tells whether s45 fails
   on a few templates (a narrow gap) or broadly.

**Needing GPU time (inference only, on the RTX 3060).**

4. **Intervene on the block out of distribution** (Lanham's "adding mistakes", already done in distribution by kit38).
   - Force a block with one atom changed on kit40 H items and measure whether the verdict follows.
   - This separates "the model ignores its block on H" from "the model uses the block plus a prompt shortcut".
5. **A mechanical clause splitter before reading.**
   - Split sentences at semicolons and ", and" before the prompt.
   - This is Yao and Koller's structure-aware direction in its cheapest form, and it would turn F2 and F4 into one-fact
     sentences.
   - It is a change of the input pipeline, not of the model. It must be tested on a family it was not designed for.

**Needing training (new kit, pre-registration first).**

6. **Counterfactual-block rows** (FRODO §3.2).
   - Add rows whose Facts block differs from the world's facts. The target verdict is the seed solver's verdict on that block.
   - This rewards following the block and removes the prompt shortcut.
   - Expected cost: some accuracy on H in arm 1, if the shortcut is what makes arm 1 beat arm 2 there. That is a hypothesis
     to test, not a reason against it.
7. **Multi-fact sentences in the render table.**
   - Render two or three facts per sentence in training, and hold out a different multi-fact construction for the test.
   - Without that hold-out, F2 would only become in-distribution and prove nothing.
8. **A pre-registered seed rule for a deployed recipe** (Dodge et al.).
   - Train k seeds, and select on a held-out literal validation set that is frozen before training.
   - The training loss cannot be the criterion: s45 shows it does not separate the seeds.
   - This is a deployment rule. In an evaluation like kit40 it would be selection, which the prereg forbids.

## 6. Limits

- The sources were chosen by me for these three questions; the selection is not systematic.
- Most were read in their abstract and the named sections only.
- The seed-variance literature is about BERT full fine-tuning on classification. FRODO's models are T5 and 7B decoders. None is a
  0.6B decoder with LoRA writing a structured block.
- All three observations in §1 are counts from one scored run. Their explanations here are hypotheses.
