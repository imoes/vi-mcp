# PLAN Z1 span chooser: a trained span reader picks the answer's surface form after the solver (FROZEN)

- **Status:**
  - Draft 1 was written on 11.12.2026 after 12:01:54Z (date -u). It was first written as "from 12:02Z", which was a guess; corrected.
  - The coordinator approved it at 12:04:39Z, pending five changes:
    1. three seeds, decided by the median;
    2. an audit clause;
    3. the wording "changes the form within token overlap", plus subset and superset counts;
    4. McNemar tests;
    5. a pin of the HF commit.
  - Draft 2 adds these and the code. It was written after 12:28:16Z (date -u).
  - It is frozen with the commit that adds PLAN_Z1_span.sha256.
  - No arm has been scored, and no GPU slot has been used.
  - §2.4 lists what changed against draft 1 while the code was written. These changes were made before any data and are disclosed here.
- **Why:**
  - User decision of 11.12.2026 ("b, Stichprobe ja.", relayed by the coordinator at 11:54:53Z): keep the official alias EM and draft this lever.
  - RESEARCH_Z1_2026-12-11.md §2 and §7: supervised span readers reach 79–88.5 official EM on 2Wiki when given the paragraphs.
  - The 775 bound of Z1 comes from our design, in which the answer is written from a read fact. This lever adds the span readers' mechanism without replacing the solver.
- **Measure:** official v1.1 alias EM on the 1,000 spent gate questions. Base: 658 (A1 + OWN+A, S1 fallback). Spent sets only; the fresh 800 stays locked.
- **Each lever is measured alone against 658.** This lever is never stacked on another lever's result. A combination needs its own plan.

## 1. Primary sources (reading state in brackets)

- **How supervised 2Wiki readers pick a span:**
  - Beam Retrieval, NAACL 2024 [full text via pdftotext], §4.2.2: the input is "[CLS] + Q + [SEP] + C + [SEP]"; "the large version of DeBERTa for MuSiQue and 2WikiMultihopQA"; 12 epochs, batch size 4, one RTX 4090.
  - Beam Retrieval, App. A: a linear layer on the hidden states predicts "the start and end positions of the answer". A 3-class Yes/No/Span type head and a supporting-sentence head are trained jointly (Eq. 7–8).
  - StepReasoner, COLING 2022 [full text via pdftotext], §2: a unified ELECTRA-large reader with start/end cross entropy (Eq. 3); yes and no are appended as two candidate spans.
  - HotpotQA baseline [excerpt], §5.1: a 3-way yes/no/span classifier, then "we further search for the most probable span".
- **Several mentions of the same answer:**
  - Clark & Gardner 2018 [excerpt], §2.2: "we label all text spans that match the answer text as being correct" and optimise "the sum of the probabilities of all answer spans".
  - Clark & Gardner 2018, §4.2: label "all spans … that would have been considered an exact match by the official evaluation script". TriviaQA web EM rises from 50.21 (BiDAF) to 56.22 (BiDAF+sum) (Table 2).
  - Min et al. 2019 [excerpt], §4.1, Table 3: the candidates are the "exact match or similar mentions" of the answer. Hard EM beats maximum marginal likelihood by about 2–3 points on reading tasks. "First-Only is a strong baseline across all the datasets."
- **Model:**
  - DeBERTaV3-base has an 86 M backbone and a 128k vocabulary (DeBERTaV3 Table 9 [excerpt]).
  - SQuAD 2.0 dev F1/EM: base 88.4/85.4, large 91.5/89.0 (Table 8).
  - Hugging Face microsoft/deberta-v3-base, **revision 8ccc9b6f36199bec6961081d44eb72fb3f7353f3**, lastModified 2022-09-22, read from https://huggingface.co/api/models/microsoft/deberta-v3-base on 11.12.2026. Its files hold 185.5 M parameters in float16 (pytorch_model.bin 691d48a2…).
- **Our own evidence:**
  - RESULT_Z1_form.md: a form rule learnt from TRAIN gained 1 of 1,600, because "the reader has already learned the usual form" and gold departs from it in both directions.
  - RESULT_Z1_wdlabel.md §5 (post hoc): for 102 of the 103 same-thing misses the gold string is in the two paragraphs, and our answer is there in 100. "The system picked another mention of the same entity."
  - Hypothesis (from RESULT_Z1_wdlabel.md): gold is the mention of the answer entity in the bridge paragraph p1. A span reader sees **where** a mention stands; the form rule saw only the strings. That difference is what this plan tests.

## 2. Design

### 2.1 Model and training (span_train.py, GPU)
- **Model:** microsoft/deberta-v3-base at the revision above.
  - The encoder weights are converted once to float32 safetensors: model.safetensors cc98fb47…, config.json 649f6a1e….
  - A span head (linear 768 → 2, start/end) sits on top. There is no type head, because the gate has no yes/no questions.
  - Base rather than large, so that training fits the 8 GB RTX 3070. Large is not tried in this plan.
- **Tokenizer:** a fast tokenizer converted once from the revision's spm.model with transformers' convert_slow_tokenizer (tokenizer.json f064019b…), so the GPU kit needs no tokenizer.
  - On the 6,000 gate texts (titles, paragraphs, questions) it gives the same ids as sentencepiece in 5,986 cases.
  - The 14 differences come from sentencepiece's byte fallback for rare characters, which the fast tokenizer maps to [UNK] (17 tokens in all).
  - transformers 5.24's own slow DebertaV2Tokenizer returned only [UNK] here and is not used.
- **Training data** (span_data.py train; public 2Wiki TRAIN only, data_ids/train.json in data_ids.zip):
  - compositional and inference questions with exactly two supporting paragraphs;
  - **held out:** every question with a supporting title that is a title of any DEV context (all 12,576 DEV questions, all ten paragraphs each). This is the leakage rule of RESULT_Z1_research.md (R3r's builder);
  - context "<title 1>. <text 1> <title 2>. <text 2>", with text = the sentences joined by one space, as in the gate items (checked: 2,000 of 2,000 gate paragraphs);
  - input "[CLS] question [SEP] context [SEP]", truncated to 512 tokens on the context side;
  - **positives:** every word span (≤ 12 words, edge punctuation stripped) whose official normalisation equals that of the answer or of one of its aliases or demonyms (id_aliases.json by answer_id, the scorer's gold set). Rows without a positive inside the 512 tokens are dropped and counted;
  - all usable rows. Draft 1 planned a seeded sample of 40,000, but only 33,059 rows are usable (§2.5), so all of them are used (the sample code draws min(40,000, usable), seed "z1-span-2026-12-11").
- **Loss** (Clark & Gardner's summed objective): −log Σ p_start(s) − log Σ p_end(e) over the positive starts and ends, with the softmax over the context tokens.
- **Optimisation:**
  - AdamW, lr 3e-5, weight decay 0.01;
  - batch 16 (micro-batch 4 × 4 accumulation steps), 10 % linear warm-up, then linear decay;
  - 2 epochs, gradient clipping 1.0;
  - float32 weights with TF32 matmuls.
- **Seeds:** T is trained **three times, with seeds 1, 2 and 3** (head initialisation and data order). Every seed is reported.
- **U** is the same encoder with an untrained head, seed 0, run once. **R** is seeded once.

### 2.2 At the gate (span_data.py gate, gold-free; span_score.py)
For each question with the system's final answer a (wdlabel/answers.json 06fbda91…, the 658 system):
1. **Candidates C(a):** word spans of at most 12 words in the context. A span qualifies if:
   - its normalised tokens include every token of a and number at most |a| + 3 (**superset**); or
   - its tokens are a non-empty subset of a's tokens, without repeats (**subset**).

   A span is dropped if it runs over the end of a sentence or title, if its brackets are unbalanced, or if all its tokens are stop words or single characters. Spans cut off by the 512-token truncation are dropped and counted.
2. If C(a) is empty, or a is empty, the answer stays a.
3. Otherwise the arm picks one candidate (§3), and its text is the new answer.

- **What the chooser can change:** it **changes the form within token overlap**. The new answer always shares tokens with a, either containing all of a's tokens (with at most 3 more) or being a part of a.
  - It reads no gold and no alias at test time.
  - "Token overlap" is not "the same entity": a subset span like "Spain" from "Queen Sofía of Spain" names another thing.
  - The descriptive counts in §4 show how often each kind of change happens.

### 2.3 Audit clause
- **The blinded human audit (AUDIT_Z1_RULE.md) does not change this plan's bars.** The decision in §4 is final whatever the audit finds.
- The audit only changes how the ceiling of 103 same-thing misses is read when the result is interpreted. For example, if raters call fewer of the S items right, more of the 103 are not form errors, and the room for this lever is smaller than 103.
- AUDIT_Z1_RULE.md §6 says the span-chooser draft "must then size its target from the human share". That sentence is read in the same way, as interpretation only, by the coordinator's instruction of 12:04:39Z.
- AUDIT_Z1_RULE.md itself stays unchanged, because it was frozen before the draw.

### 2.4 Changes against draft 1, found while writing the code (before any data)
- **C(a) was tightened.** Draft 1 allowed any superset span of up to 12 words.
  - On a test sentence this gave 23 candidates for "Moreno Valley", almost all of them sentence fragments ("Herbert L. Strock (1918 – 2005) died in Moreno Valley").
  - That would have made R and L straw-man controls.
  - The new rules: at most 3 more tokens, counted; no repeated tokens in subsets; no run over a sentence or title end; balanced brackets; no spans of only stop words or single letters.
- **R and L choose among distinct candidate texts** (first occurrence), so that a name repeated in the text is not favoured.
- **F** looks only at spans of at most 30 tokens.
- **The 512-token window:** 219 of the 1,000 gate inputs are truncated, and 1,052 of 19,848 candidates fall outside the window.

### 2.5 Counted before the freeze (disclosed; no model output, no gold for the gate)
- **Gate (span_data.py gate):**
  - 1,000 questions; 58 have an empty answer; 911 have candidates;
  - 19,848 candidates; 1,052 cut by truncation; 219 truncated inputs;
  - gate_rows.jsonl 586d45a0…, gate_cands.json b0d6967f….
- **TRAIN (span_data.py train):** 167,454 TRAIN questions; 80,860 compositional or inference; 46,297 held out for a DEV title; 1,504 without a positive in the window; **33,059 usable, all used**; 291.6 tokens on average. train_rows.jsonl 5762401c…, train_counts.json c6637737….

## 3. Arms (all on the same C(a))

| arm | how the candidate is chosen | role |
|---|---|---|
| **T** (seeds 1, 2, 3) | the trained chooser: the candidate with the highest start + end logit (ties: first in the text) | decides, by the median seed |
| **R** | a random candidate text, seeded per question | control: any change of form |
| **U** | the same DeBERTa-v3-base with an untrained span head (seed 0) | control: the pretrained encoder without training |
| **L** | the longest candidate text in characters (ties: first in the text) | control: the obvious rule ("Queen Sofía of Spain", "… of Greece and Denmark") |
| F (beside, per seed) | the trained model's best span (≤ 30 tokens) anywhere in the context, ignoring the solver | descriptive: how far a free span reader of this size gets on our gate; decides nothing |

## 4. Decision (EM on the 1,000; base 658)

- **T's net** is the median of the three seeds' nets. **T's losses** are those of the median seed (seeds ordered by net, then by seed number).
- **PASS:** T's net ≥ +20, T's losses ≤ 10, **and** T's net exceeds the best of R, U and L by ≥ +10.
- **FALSIFIED:** T's net ≤ +5, **or** T's net is not above the best control's net by more than 5.
- Otherwise: **INCONCLUSIVE.** If fewer than three T seeds finish, the result is **UNDETERMINED**, and the missing seeds run in a later slot under the same freeze.
- These are the bars of levers A and B, plus the control margin.
- **Descriptive, beside the decision:**
  - every seed's gains, losses and net;
  - for the median seed, among the changed answers: how many new answers are a **strict subset** of a's tokens, how many a **strict superset**, and how many the same set;
  - exact two-sided **McNemar** of T (median seed) against the unchanged system (gains against losses), and of T against the best control (right-after). Both are undetermined below 10 discordant pairs;
  - F's right count per seed.
- **Integrity:** the script stops unless the unchanged answers give 658, and unless every arm changes only questions with a non-empty C(a).

## 5. Expected effects (before data)

| quantity | expectation | basis |
|---|---|---|
| ceiling | +103 at most, the same-thing misses. The audit may change how 103 is read (§2.3), not the bars | RESULT_Z1_wdlabel.md §3 |
| T gains | 30–55 | **Schätzung.** No published number exists for choosing a form after a solver. Supervised readers get 79–88 EM on 2Wiki, which includes form. The form rule's failure argues for the low end. |
| T losses | 5–20 | **Schätzung.** The chooser may move a right answer to another mention. |
| T net (median) | +15 to +45 (point +25) | Schätzung |
| L net | −15 to +10 | Schätzung. "Longest" fixes honorifics but breaks gold forms that are shorter (RESULT_Z1_form.md: "Richard I", "Coloman"). |
| R net | about −15 | Schätzung |
| U net | about −10 | Schätzung |
| F (beside) | 45–70 % EM on the gate | Schätzung. Base size, 2 paragraphs, 40k questions, no supporting-fact head, 512-token window. |

- With the point estimate of +25, the system would reach about 683. **This lever alone does not reach 800.** Together with the reading levers' ceiling (749 under EM), 800 would still need more. This is said now so that a PASS is not read as the goal.
- The last lever estimate (predicate-directed recovery, point +12) came out at −2 (RESULT_Z1_pdr.md). These estimates have not been reliable.

## 6. Limits

- Base size, 33,059 TRAIN questions (the DEV-title hold-out removes 57 % of the chain questions), 512 tokens (219 gate inputs truncated). A FALSIFIED result does not rule out a larger reader, more data or a longer window.
- The candidate rule cannot reach gold forms that share no token with our answer ("Prome" → "Pyay").
- The gate is spent, and the system was developed on it. A PASS needs a fresh set, which needs the user's yes.
- GPU: one slot from the coordinator. U plus three trainings of 2 epochs each, Schätzung ≤ 6 h in total (not measured on the GPU; the CPU smoke run only checks the code path). The coordinator decides when, after qread3's window.

## 7. Files (at freeze)

- **Code:**
  - span_data.py (TRAIN rows, leakage hold-out, positives; gate rows and candidates, gold-free);
  - span_train.py (GPU: training, gate logits; mode untrained for U);
  - span_score.py (arms, decision, descriptive counts);
  - test_span.py (passes; includes an end-to-end run of span_score on synthetic files);
  - z1_slot_span.sh (GPU slot; same start conditions as z1_slot_pdr.sh; pins kit and image).
- **Pins:** PLAN_Z1_span.sha256 (plan and code) and DATA_Z1_span.sha256 (inputs, model files, rows).
- **Outputs:** ~/Dev/data/z1/span/ (rows/, model/, then out/U, out/T1–T3, then OUT.json).

## 8. Order

1. Freeze: this plan, the code and both pins in one commit; the coordinator checks.
2. GPU slot from the coordinator: copy the kit (span_train.py, train_rows.jsonl, gate_rows.jsonl, model/, expected_span.sha256) to the GPU host and run z1_slot_span.sh.
3. The logits go to the coordinator unread, with sha256.
4. The coordinator runs `span_score.py rows/gate_cands.json out RT_ANSWERS DEV IDS_DEV ALIASES OUT.json` first, with:
   - RT_ANSWERS = wdlabel/answers.json;
   - DEV = step1/rt/q1data/dev.json;
   - IDS_DEV = step1/rt/ids/dev.json;
   - ALIASES = step1/rt/ids/id_aliases.json.
5. I recount, and read the numbers only after the hashes match.
6. span_score.py is never run on real data before the logits exist. R and L need no model, so running it earlier would show their results.

## 9. Amendment 1 (11.12.2026, written after 14:22:07Z date -u; coordinator release 14:21:42Z)

- **What happened:** the slot ran from 12:33:08Z. U finished after 21 s, T1 after 3,078 s and T2 after 3,077 s; each wrote 1,000 rows of gate logits, with peak memory 6,895 and 6,891 MiB. **T3 died at 14:20:27Z, after 263 s, with a CUDA out-of-memory error** in the forward pass, shortly after step 200. As logged: "6.64 GiB is allocated by PyTorch, and 813.07 MiB is reserved by PyTorch but unallocated" out of 7.66 GiB, and a request for 48 MiB failed. That is fragmentation at the edge of the 8 GB card.
- **The change:** z1_slot_span.sh passes `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` to the container. This changes only how the CUDA allocator lays out memory, not what is computed. span_train.py, seed 3, the rows and every hyperparameter stay unchanged; PLAN_Z1_span.sha256 shows the same span_train.py, span_data.py and span_score.py sha256 as at the freeze (2b932a92).
- **Only T3 is rerun.** U, T1 and T2 are kept as they are (their logits are saved unread: U 420975c4…, T1 a4e2630e…, T2 10d29e74…). The result will say: "T3 ran with the allocator flag after an OOM; T1 and T2 without", and will give T3's peak memory next to T1's and T2's.
- **Fallback, fixed before the rerun:** if T3 runs out of memory again, the micro-batch is NOT changed. The next amendment would be gradient checkpointing (the same computation with less activation memory), again only with the coordinator's release. A smaller micro-batch stays excluded, because it would change T3's training against T1 and T2.
- **The 15:45Z stop time** of the first slot came from a coordinator error (the 3070 was not needed elsewhere). It had no effect: T3 failed 85 minutes before it.
