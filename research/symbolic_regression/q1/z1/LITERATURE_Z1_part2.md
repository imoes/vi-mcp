# Z1 literature, part 2: large-teacher reads, distillation into a small reader, teacher prompting, label filtering

Compiled 2026-12-01. Complements `LITERATURE_Z1.md` (GenIE, GCD, SynthIE, RECENT, Text2KGBench, OAK+MEND,
Constraint Tax, Logic-LM, LINC, SatLM, Self-Consistency, MBR-EXEC, clinical self-verification, 2Wiki paper,
spurious answers, T²RAG); none of those is repeated here.

**Method.** Every paper below was downloaded as a PDF from arxiv.org/pdf/<id>, converted with `pdftotext -layout`,
and the cited tables and sections were read in the full text. Numbers are copied from the tables named. Where a
venue is not printed in the PDF, it is marked "venue not verified". Nothing below is "abstract only" unless it says
so. Summaries of what a number means *for us* are labelled **Relevance** and are my reading, not the authors' claim.

**Our setting, for comparison.** Student = Qwen3-0.6B + LoRA (R3r), reading single Wikipedia paragraphs into
Wikidata-style relation facts; downstream metric = alias EM of a symbolic solver on 400 2Wiki questions (75.5 %,
target ≥ 80 %, gold-fact ceiling 94.5 %). Already measured: Qwen3-8B with the 0.6B's prompt covers 16/42 (38 %) of
facts that the small readers miss; replacing R3r with it gains 29/98 wrong and breaks 5/100 right.

The closest public benchmark to our reading task is DocRED / Re-DocRED (Wikipedia introductions, Wikidata relation
types such as P27 country of citizenship, P19 place of birth, P22 father, P57 director). Several sources below
report on it.

---

## 1. Distilling a large LLM's extraction into a small IE model

### 1.1 UniversalNER: targeted distillation for open NER
Zhou, Zhang, Gu, Chen, Poon. *UniversalNER: Targeted Distillation from Large Language Models for Open Named Entity
Recognition.* ICLR 2024 (printed on the PDF). arXiv 2308.03279v2. https://arxiv.org/abs/2308.03279 (read: full text)

- **What was done (§3.1).** 50K Pile passages (≤ 256 tokens) were annotated by ChatGPT (gpt-3.5-turbo-0301, T=0) with
  an open prompt ("extract all entities and identify their entity types"). After removing unparseable outputs and
  vague types: **45,889 passages, 240,725 entities, 13,020 types**. LLaMA 7B/13B were instruction-tuned on it, one
  conversation turn per entity type ("What describes t_i in the text?").
- **Student vs teacher (§5.2, Fig. 5a).** Zero-shot average F1 over 43 datasets: ChatGPT **34.9**, UniNER-7B **41.7**,
  UniNER-13B **43.4**. The students beat the teacher by 7–9 points, and 7B→13B adds 1.7.
- **Format (§5.2, Fig. 5b).** "All-in-one" (all types in one query) is **3.3 points** worse than one query per type,
  and type definitions as queries are 11.8 worse.
- **Negative sampling (§5.4, Table 4).** Training with types that are *absent* from the passage (empty answer): average
  over 7 datasets is 31.5 with none, 47.7 with uniform sampling and **53.4 with frequency-weighted sampling** (+21.9).
- **Relevance.** About 46K teacher-labelled passages were enough for a student to *exceed* its teacher. The two
  design choices that matter most here are (a) one query per type and (b) explicit empty answers. A teacher read
  stored without its "absent" relations teaches the student to over-assert.

### 1.2 Distilling step-by-step
Hsieh, Li, Yeh, Nakhost, Fujii, Ratner, Krishna, Lee, Pfister. *Distilling Step-by-Step! Outperforming Larger
Language Models with Less Training Data and Smaller Model Sizes.* arXiv 2305.02301v2 (venue not verified; usually
cited as Findings of ACL 2023). https://arxiv.org/abs/2305.02301 (read: full text)

- **What was measured.** T5 students (220M / 770M / 11B) trained on labels plus PaLM-540B CoT rationales, as two tasks
  (label and rationale, with separate prefixes). Benchmarks: e-SNLI, ANLI, CQA, SVAMP.
- **Data needed (§4.1–4.2).** The 770M T5 beats few-shot-CoT PaLM-540B on ANLI with **80 % of the training set**.
  With unlabeled data only, it beats standard distillation with **12.5 %** of the data on e-SNLI/ANLI.
- **Teacher size (§4.4, Table 1; 220M student, 100 % data).**

  | method | e-SNLI | ANLI | CQA | SVAMP |
  |---|---|---|---|---|
  | standard finetuning | 88.38 | 43.58 | 62.19 | 62.63 |
  | step-by-step, 20B GPT-NeoX rationales | 89.12 | 48.15 | 63.25 | 63.00 |
  | step-by-step, 540B PaLM rationales | 89.51 | 49.58 | 63.29 | 65.50 |

  A 27× larger teacher adds only 0.04–2.5 points over the 20B teacher. Most of the gain over plain finetuning is
  already there with the 20B teacher.
- **Multi-task vs single sequence (Table 2).** Putting the rationale and the label into one target sequence can be
  *worse* than standard finetuning (ANLI 43.50 vs 43.58; CQA 61.37 vs 62.19).
- **Relevance.** This is the only source here with a clean teacher-size ablation at a fixed student and fixed data.
  Teacher size had a small, positive effect. If we distil teacher rationales, they belong in a separate task, not in
  front of the fact list in the same output.

### 1.3 Revisiting RE in the era of LLMs (GPT-3 → Flan-T5 with CoT)
Wadhwa, Amir, Wallace. *Revisiting Relation Extraction in the era of Large Language Models.* ACL 2023 (the PDF
mentions "post-ACL acceptance"). arXiv 2305.05003v2. https://arxiv.org/abs/2305.05003 (read: full text)

- **Strict metrics are pessimistic (§3.2).** Mechanical Turk judges looked at GPT-3 "errors". On ADE, **51.67 % of the
  "false positives" were in fact correct**, and 32.61 % of the "false negatives" were not real errors. On CoNLL04 the
  figures are 50.27 % and 36.6 %.
- **Student vs teacher (Table 2, CoNLL04 micro-F1).** Few-shot GPT-3 (175B, text-davinci-002, 12 shots) scores 76.53,
  and 78.18 with CoT. Flan-T5-Large (760M) trained on **GPT-3 pseudo-labels plus GPT-3 CoT** scores **76.13**, about
  2 points below its teacher. Trained on gold labels plus GPT-3 CoT it scores **80.76**.
- **Prompt content matters (§3.3).** On NYT (24 relations), dropping the relation-type descriptions from the prompt
  to make it fit gave about **30 points less** micro-F1 than supervised SOTA, and about 10.6 % of the outputs were
  invalid or empty.
- **Contamination check (Limitations).** On 200 Reuters headlines published after the cutoff (June 2023), precision
  fell from 78.31 to **62.01** for GPT-3 and from 81.22 to 74.70 for the distilled Flan-T5.
- **Relevance.** (a) A large teacher's "extra" facts outside the gold set need a check before we count them as harm.
  (b) A sub-1B student trained only on teacher labels lands slightly *below* the teacher; this is the realistic
  case for a 0.6B reader. (c) Teacher numbers on text it may have memorised overstate how well it reads unseen text.

### 1.4 Distilling GPT-3.5 into PubMedBERT for adverse-drug-event extraction
Gu, Zhang, Usuyama, Woldesenbet, Wong, Sanapathi, Wei, Valluri, Strandberg, Naumann, Poon. *Distilling Large
Language Models for Biomedical Knowledge Extraction: A Case Study on Adverse Drug Events.* arXiv 2307.06439v1
("work in progress" on the PDF). https://arxiv.org/abs/2307.06439 (read: full text)

- **Setup (§3.3.3).** 5-shot GPT-3.5 annotated PubMed sentences. Only sentences with positive ADE relations were kept,
  and **40,000** were sampled to train the student.
- **Filter (§3.3.3, "Post-Processing").** GPT spans were often wrong or "hallucinate[d] non-existing spans", so the
  prompt asks for strings only and mentions are found **by string matching in the text**.
- **Results (Table 1, lenient F1).**

  | model | F1 |
  |---|---|
  | zero-shot GPT-3.5 | 78.22 |
  | zero-shot GPT-4 | 84.92 |
  | 5-shot GPT-3.5 | 85.21 |
  | 5-shot GPT-4 | 86.45 |
  | PubMedBERT distilled from 5-shot GPT-3.5, 40K sentences | **91.99** |
  | PubMedBERT supervised, 3,417 gold sentences | 93.36 |

- **Relevance.** Prompt beat size here. Five shots raised GPT-3.5 by 7.0 points, to slightly above zero-shot GPT-4,
  while 5-shot GPT-4 was only 1.2 points above 5-shot GPT-3.5. The student beat its teacher by 6.8 points, but the
  student is an encoder classifier and the score is lenient F1. The "value must occur in the text" filter is used
  as standard practice, not tested as an ablation.

### 1.5 LLMaAA: LLMs as active annotators (incl. Re-TACRED)
Zhang, Li, Ma, Zhou, Zou. *LLMaAA: Making Large Language Models as Active Annotators.* arXiv 2310.19596v2 (venue not
verified). https://arxiv.org/abs/2310.19596 (read: full text)

- **Setup.** 100 gold examples serve both as demonstrations and as validation. ChatGPT annotates **500** examples
  picked by active learning. A BERT-size task model is trained with automatic sample reweighting (Ren et al. 2018).
- **Student vs teacher (Table 1, Re-TACRED subset F1).** ChatGPT prompting scores 73.77. LLMaAA-confidence (500
  silver) scores **80.79**, and random selection 76.41.
- **Teacher strength (Table 4, Chinese OntoNotes, 500 samples).**

  | teacher | prompting F1 | student F1 |
  |---|---|---|
  | GPT-3 | 29.49 | 56.63 |
  | ChatGPT | 70.73 | 74.00 |
  | GPT-4 | 73.68 | 74.90 |

  The student gain shrinks as the teacher improves. The authors attribute this to a fixed budget of 500 samples and
  limited student capacity (§6.1).
- **Prompt (Table 3).** Without retrieved k-NN demonstrations, NER F1 drops by 21 points (OntoNotes) and 25 points
  (CoNLL). For RE, a label verbalizer (natural-language relation names) raises F1 from 70.94 to 73.77.
- **Reweighting (§5.3.3, Fig. 4).** Reweighting helps on all datasets, most where the teacher is weak (OntoNotes,
  Re-TACRED).
- **Relevance.** Once the teacher is good, a better teacher adds little to a capacity-limited student; the student
  becomes the bottleneck. Demonstrations retrieved for similarity were the biggest prompt lever.

### 1.6 GLiDRE: 0.8B student trained on a 24B teacher's annotations (and zero-shot LLM baselines)
Armingaud, Besançon. *GLiDRE: Generalist Lightweight model for Document-level Relation Extraction.* arXiv
2508.00757v2 (venue not verified). https://arxiv.org/abs/2508.00757 (read: §3.5, §4.3, Table 4)

- **Distillation data (§3.5).** FineWeb documents annotated with entities and relations in JSON by
  Mistral-Small-24B-Instruct. After filtering malformed output: **136,404 documents**.
- **Zero-shot Re-DocRED (Table 4, test F1).** Mistral-Small 24B 14.38; Llama 3.3 70B 15.81; Qwen 2.5 72B 18.00;
  Mistral-Large 123B 18.61; GPT-3.5 Turbo 6.68 (from Xue et al. 2024). The 0.8B student scores **17.32**, ahead of
  its own 24B teacher by 2.9.
- **Relevance.** On the Wikipedia/Wikidata-type task closest to ours, zero-shot recall-limited F1 rises by only
  **~4 points from 24B to 72–123B**, and all sizes stay below 20 F1 against the full Re-DocRED gold. A ~30B teacher
  should not be expected to read "everything".

---

## 2. Extraction quality of LLMs vs model size on document-level RE

### 2.1 REPLM: in-context document-level RE, Llama-3.1-8B vs 70B
Ozyurt, Feuerriegel, Zhang. *Document-Level In-Context Few-Shot Relation Extraction via Pre-Trained Language Models.*
arXiv 2310.11085v4 (preprint, "under review"). https://arxiv.org/abs/2310.11085 (read: §4–8, Tables 2, 4, 5)

- **Method (§4).** The model is queried **per relation type r**: "extract (subject, object) for r", with K=5 retrieved
  in-context documents from the DocRED distant set. Outputs from L context sets are aggregated by probability, and
  triples above a threshold θ are kept. The F1 is on DocRED dev against the original human labels (Table 4's GPT-JT
  value, 35.09, equals Table 2's original-label value).
- **Size × prompt (Table 5, DocRED micro-F1).**

  | backbone | random context | best context | complete framework |
  |---|---|---|---|
  | Llama-3.1-8B | 30.01 | 40.85 | 55.50 |
  | Llama-3.1-70B | 52.02 | 57.28 | 62.31 |
  | GPT-4o | 52.29 | 61.78 | 67.47 |

  With a poor prompt (random demonstrations), 8B→70B adds **22.0** points. With the full retrieval and aggregation
  prompt it adds **6.8**. Upgrading the prompt at 8B (+25.5) is worth more than upgrading the size with a poor
  prompt (+22.0). Table 4 gives GPT-4o 68.35, a small inconsistency with Table 5 that the paper does not explain.
- **Missing annotations (§6.1–6.2, Table 3).** Adding Wikidata-confirmed triples to the DocRED dev gold raises it
  from **12,212 to 18,592** triples (+52 %). Many "false positives" are true but not annotated (example in Fig. 1).
- **Memory vs reading (§8, Fig. 4b).** Replacing all CoNLL04 entities with invented names lowers F1 only from 72.9 to
  70.47. I did not check which backbone was used (Appendix M).
- **Relevance.** This is the best direct evidence on 8B→70B for Wikipedia/Wikidata relations. Gains are real but
  **shrink strongly once the prompt is good**. Per-relation querying, retrieved demonstrations and multi-context
  aggregation each add several points.

### 2.2 GoLLIE: guideline-following IE, Code-LLaMA 7B / 13B / 34B
Sainz, García-Ferrero, Agerri, Lopez de Lacalle, Rigau, Agirre. *GoLLIE: Annotation Guidelines improve Zero-Shot
Information-Extraction.* ICLR 2024 (printed on the PDF). arXiv 2310.03668. https://arxiv.org/abs/2310.03668 (read:
§4–5, Tables 2–4)

- **Size (Table 3, zero-shot average F1 over all unseen datasets).** Baseline without guidelines (7B) **42.3**; GoLLIE
  7B **55.3**, 13B **56.0**, 34B **57.2**. Supervised average (Table 2): 73.0 / 73.9 / 75.0. ACE05 RE: 63.6 → 67.5 →
  70.1.
- **Guidelines (Table 4 ablation, 7B).** Removing all guideline components drops 55.3 to **42.3 (−13.0)**. Removing
  only the "representative candidates" (example values from the guideline) drops to **49.9 (−5.4)**. Shuffling,
  paraphrasing and masking are not significant.
- **Prompted LLMs (§5.2, Fig. 1).** GPT-3.5 prompted with definitions (PromptNER) is "significantly" worse than
  GoLLIE, which the authors read as "LLMs (even with 175B parameters) struggle to follow guidelines".
- **Relevance.** For a model *trained* to read guidelines, detailed guidelines are worth about 7× more than going
  from 7B to 34B (+13.0 vs +1.9 F1). Within the 7B–34B range, size matters most for relation-type tasks (ACE05 RE
  +6.5), which are closest to ours.

### 2.3 QA4RE: zero-shot RE as multiple-choice QA, across sizes
Zhang, Jiménez Gutiérrez, Su. *Aligning Instruction Tasks Unlocks Large Language Models as Zero-Shot Relation
Extractors.* arXiv 2305.11159v1 (venue not verified; usually cited as Findings of ACL 2023).
https://arxiv.org/abs/2305.11159 (read: §3–6, Tables 1, 5, 6)

- **Size (Table 6 portion, average F1 over 4 RE datasets, FLAN-T5).**

  | size | vanilla | QA4RE |
  |---|---|---|
  | 80M | 19.5 | 25.0 |
  | 780M | 34.8 | 41.8 |
  | 3B | 46.6 | 54.3 |
  | 11B | 46.5 | 55.1 |

  Size gains are flat beyond 3B. The task format (multiple choice) adds +7.7 to +8.6 at every size. text-davinci-003
  (175B) goes from 47.6 to 55.8.
- **Relation explanations in the instruction (Table 5, TACRED).** Adding the same relation templates as
  explanations to the vanilla prompt changes F1 by +0.5, −3.9 and +1.7 for three GPT-3.5 models. This is not
  consistent.
- **Relevance.** Mapping relation classification onto a format the model knows well is worth more than ~4× more
  parameters. Merely appending relation descriptions to a free-form prompt is *not* reliably helpful for prompted,
  untuned models, unlike GoLLIE, where the model was trained to use them.

### 2.4 GenRDK zero-shot baselines (Re-DocRED triplet extraction, 7B → 13B → ChatGPT)
Sun, Huang, Yang, Tong, Zhang, Poria. *Consistency Guided Knowledge Retrieval and Denoising in LLMs for Zero-shot
Document-level Relation Triplet Extraction.* WWW 2024 (PDF header "Conference 'WWW, 2024"). arXiv 2401.13598.
https://arxiv.org/abs/2401.13598 (read: §3–5, Tables 1–3)

- **Table 1 (zero-shot triplet F1, Re-DocRED test, m=5 unseen relations).** LLaMA2-7B-Chat 5.0; LLaMA2-13B-Chat 8.7;
  ChatGPT 11.8. All are very low. Their evaluation is restricted to unseen relation types.
- Further results of this paper are in §4.2.

---

## 3. Teacher prompting for extraction (relation-specific instructions, schema, few-shot, CoT)

The evidence is spread over the papers above; here it is grouped by lever.

| lever | source (table) | effect |
|---|---|---|
| retrieved, similar demonstrations | REPLM Table 5 | Llama-3.1-8B 30.01 → 40.85 (best context) → 55.50 (multi-context aggregation) on DocRED |
| retrieved demonstrations | LLMaAA Table 3 | NER +21 / +25 F1 without vs with k-NN demos |
| few-shot vs zero-shot | Gu et al. Table 1 | GPT-3.5 78.22 → 85.21 (5-shot), now above zero-shot GPT-4 (84.92) |
| annotation guidelines + example values | GoLLIE Table 4 | +13.0 F1 (7B); example values alone account for 5.4 |
| relation descriptions kept in the prompt | Wadhwa §3.3 | dropping them on NYT gives about −30 F1 vs supervised SOTA |
| relation descriptions appended to a vanilla prompt | QA4RE Table 5 | −3.9 to +1.7, inconsistent |
| relation descriptions in NLI mapping | DocGNRE Table 2 | precision on new triples 42.91 → 72.71 |
| one query per type / relation | UniNER Fig. 5b; REPLM §4 | all-in-one −3.3 F1; REPLM queries per relation |
| task format | QA4RE Table 1 | QA format +8.2 (text-003), +8.6 (FLAN-T5-XXL) |
| CoT (for generating labelled documents) | GenRDK Table 3 | triplet F1 9.04 → 10.43 (CoT) → 13.23 (chain of retrieval), Re-DocRED test |
| count instruction | DocGNRE §2.1 fn. 2 | "the first 20 or so relations ... promising level of quality", accuracy fell as output got longer |

**Reading.** Across sources the prompt levers that act on *what the model looks for* (per-relation queries,
retrieved in-domain demonstrations, guidelines with example values) give gains of the same size as, or larger than,
an 8B→34/70B jump. Free-form relation descriptions alone are unreliable for untuned models (QA4RE). No source
isolates CoT-before-answer for *reading* recall on real text; GenRDK's CoT result is about *generating* synthetic
labelled documents. So CoT-for-recall is untested here, an open question rather than a recommendation.

---

## 4. Noise filtering of teacher labels and its effect on the student

### 4.1 DocGNRE: LLM proposals + NLI mapping + type/threshold filters (Re-DocRED)
Li, Jia, Zheng. *Semi-automatic Data Enhancement for Document-Level Relation Extraction with Distant Supervision from
Large Language Models.* arXiv 2311.07314v1 (venue not verified; usually cited as EMNLP 2023).
https://arxiv.org/abs/2311.07314 (read: full text)

- **Pipeline (§2).** GPT-3.5 proposes free-text triples restricted to the document's entity list ("at least 20",
  iterated). Triples with an entity outside the list are dropped. A T5-XXL NLI model maps each proposal to one of
  96×2 directed Wikidata relations. Kept only if the **entity types fit the relation**, the score is the
  **highest**, and it is **> 0.6**.
- **Teacher recall (Table 2, Re-DocRED test).**

  | method | P | R |
  |---|---|---|
  | GPT-3.5 only | 13.12 | **2.85** |
  | + NLI | 23.57 | 6.14 |
  | + NLI with relation descriptions | 24.45 | 5.77 |

  Against the human-verified gold that includes the new triples (DocGNRE), precision is **72.71**.
- **Human check (§2.2).** **71.3 %** of the NLI-selected new test triples were accepted by annotators, adding **2,078
  triples** to the 17,448 of the Re-DocRED test (+12 %).
- **Effect on the student (Table 3, DREEAM, RoBERTa-large).** Recall on the new triples rises from 2.17 (trained on
  Re-DocRED) to **21.86** (Re-DocRED + "more GPT" distant triples). Recall on the original Re-DocRED is 71.69 vs 72.36,
  i.e. *not hurt*, and overall F1 is 73.21 vs 73.29.
- **Relevance.** Adding filtered teacher triples to the training data raises recall on facts the gold missed without
  hurting the original facts. The filters are entity-list membership, type constraints and a score threshold. The
  raw teacher alone has very low recall on a Wikidata schema, so mapping onto the schema is part of the problem.

### 4.2 GenRDK: cross-document consistency denoising
Sun et al. 2024 (see 2.4).
- **Method (§3.4).** Two knowledge graphs are built across documents: from the teacher's (ChatGPT) synthetic labels
  and from a pre-denoising student's predictions. Consistency score = summed frequency in both. Triples below a
  per-relation threshold η_k = mean − std of that relation's scores are pruned, and missing facts the two agree on
  are added.
- **Effect (Tables 1–2, Re-DocRED test, m=5).** Triplet extraction: 11.4 → **13.1** F1 (+1.7). Relation extraction:
  37.1 → **41.3** (+4.2). The student (LLaMA2-13B-Chat + LoRA) trained on ChatGPT data beats ChatGPT itself (11.8
  triplet F1; 21.7 RE F1).
- **Relevance.** Agreement between the teacher and an independent reader, with **per-relation** thresholds, gives a
  few points. The thresholds must be per relation because relation frequencies differ.

### 4.3 Other filters seen above
- **String match against the source (Gu et al. §3.3.3).** The teacher returns strings, and spans are located by exact
  matching, which removes hallucinated spans by construction. Not ablated.
- **Entity-list constraint (DocGNRE Fig. 2).** Proposals with an object outside the entity list are dropped.
- **Learned reweighting with a 100-example clean set (LLMaAA §5.3.3).** Helps most when the teacher is weak.
- **Parse/format filter (UniNER §3.1; GLiDRE §3.5).** Unparseable outputs and vague types (None, MISC, ELSE) are dropped
  before training.
- **Positive-only selection (Gu et al. §3.3.3).** Only sentences with ≥ 1 teacher ADE were kept. This sits in tension
  with UniNER's finding that explicit negatives (+21.9) matter, and was not ablated.

---

## 5. Summary table

| source | teacher → student | data | gap or effect that matters |
|---|---|---|---|
| UniNER (ICLR'24) | ChatGPT → LLaMA 7B/13B | 45,889 passages | student +6.8/+8.5 over teacher; negatives +21.9; per-type −3.3 if merged |
| Distilling step-by-step | PaLM-540B / NeoX-20B → T5 | 12.5–100 % of sets | 20B vs 540B teacher: +0.04 to +2.5 only |
| Wadhwa (ACL'23) | GPT-3 → Flan-T5 760M | CoNLL04 train | student 76.13 vs teacher 78.18 (−2.05); ~50 % of "FP" correct |
| Gu et al. (preprint) | 5-shot GPT-3.5 → PubMedBERT | 40,000 sentences | student 91.99 vs teacher 85.21; 5-shot ≈ +7 vs bigger model +1.2 |
| LLMaAA | GPT-3/ChatGPT/GPT-4 → BERT | 500 silver + 100 gold | student gain shrinks 27.1 → 3.3 → 1.2 as teacher improves |
| GLiDRE | Mistral-Small-24B → 0.8B | 136,404 docs | student 17.32 > teacher 14.38; 24B→72B zero-shot +3.6 |
| REPLM | – (ICL, 8B vs 70B) | K=5 demos | 8B→70B +22.0 with poor prompt, +6.8 with good prompt |
| GoLLIE (ICLR'24) | – (fine-tuned 7/13/34B) | 12 datasets | guidelines +13.0; 7B→34B +1.9 |
| QA4RE | – (prompted 80M–11B, 175B) | zero-shot | 3B→11B flat; QA format +7.7 to +8.6 |
| DocGNRE | GPT-3.5 + NLI → DREEAM | +17,629 distant triples | GPT-3.5 recall 2.85 on Re-DocRED; 71.3 % of new triples human-accepted; new-fact recall 2.17 → 21.86 without loss on old |
| GenRDK (WWW'24) | ChatGPT → LLaMA2-13B | synthetic docs | consistency denoising +1.7 (triplets) / +4.2 (RE) |

---

## 6. Implications for the pre-registered next step

Next step: a large teacher (~27–35B, diagnostic only, outside the BabyLM ≤ 9B limit) reads a **new, unseen 2Wiki
set**. We measure coverage of the facts the small readers miss, and gain and harm when its reads replace or
supplement R3r.

1. **Separate prompt from size in the design, and predict a modest size effect.** Run a 2×2: {Qwen3-8B, ~32B} ×
   {R3r prompt, teacher prompt}, on the same paragraphs. Pre-register that the *prompt* factor will be at least as
   large as the *size* factor for coverage of unread facts. Basis: REPLM Table 5 (8B→70B +6.8 with a good prompt vs
   +22.0 with a poor one; prompt at 8B +25.5), GoLLIE Table 4 (guidelines +13.0 vs 7B→34B +1.9), Gu et al. Table 1
   (5-shot GPT-3.5 ≥ zero-shot GPT-4), Distilling step-by-step Table 1 (20B ≈ 540B teacher). Without the 8B ×
   teacher-prompt cell, a gain from the 32B run cannot be attributed to size. That cell is also the one that stays
   inside the BabyLM limit.

2. **Write the teacher prompt from the levers that move recall: one query per relation, retrieved demonstrations,
   and guidelines with example values.** Per-relation querying (REPLM §4; UniNER Fig. 5b, all-in-one −3.3). k-NN
   demonstrations from 2Wiki *train* paragraphs with gold facts (REPLM best context +10.8 at 8B; LLMaAA Table 3).
   Short relation guidelines with typical object values, e.g. "country of citizenship: a country, also from demonyms
   like 'French'" (GoLLIE "candidates" −5.4 when removed). Do *not* rely on free-form relation descriptions alone
   (QA4RE Table 5: −3.9 to +1.7). CoT-before-facts has no support for reading recall in these sources; if tried,
   pre-register it as an exploratory arm.

3. **Supplement R3r with filtered teacher reads rather than replace it, and report harm per filter.** The 8B result
   (+29 wrong→right, −5 right→wrong under replacement) matches the literature pattern: adding filtered teacher
   triples raised recall on missed facts with no loss on old ones (DocGNRE Table 3: 2.17 → 21.86 vs 71.69 → 72.36).
   Pre-register the conditions as: replace; union; union + filters. The filters are (a) the object string must occur
   in the paragraph or be a listed alias (Gu et al. §3.3.3); (b) the subject and object types must fit the relation
   (DocGNRE §2.2); (c) agreement with R3r or with K=8 R3r samples, with **per-relation thresholds** (GenRDK §3.4,
   Eq. 6). Primary harm metric: questions right with R3r that become wrong.

4. **Count teacher facts absent from the gold as their own class; do not assume they are errors, and test on text
   the teacher is less likely to have memorised.** About 50 % of strict "false positives" were correct (Wadhwa
   §3.2). 71.3 % of new LLM triples were human-accepted (DocGNRE §2.2). The Wikidata check added +52 % triples to
   the DocRED dev gold (REPLM §6.2). So the coverage analysis needs three classes: stated-and-in-gold, stated-not-in-gold
   (checked against the paragraph), and not-stated (memory or hallucination). The last class is the one that inflates
   a big teacher's score. Wadhwa's post-cutoff test (GPT-3 precision 78.31 → 62.01) is the warning. The "new unseen
   2Wiki set" is unseen by R3r, but Wikipedia is almost surely in the teacher's pretraining, so the value-in-text
   filter from point 3 is also the guard against memorised facts.

5. **Set distillation expectations now: the teacher's coverage of unread facts is a ceiling, and a 0.6B student
   will recover only part of it.** Students matched or beat their teachers when given ≥ 10⁴ teacher-labelled
   inputs: UniNER 45,889; Gu et al. 40,000; GLiDRE 136,404. When given 500, the gain shrank to about 1 point once the
   teacher was strong (LLMaAA Table 4). The smallest generative student here (Flan-T5 760M, teacher labels only)
   stayed ~2 points below its teacher (Wadhwa Table 2). For the later distillation step, pre-register:
   - teacher reads on ≥ 10⁴ 2Wiki *train* paragraphs, never the test set;
   - explicit empty answers for relations the teacher did not find (UniNER Table 4, +21.9);
   - rationales, if used, as a separate task and not prepended to the facts (Distilling step-by-step Table 2).

   The predicted transfer to name in advance is the fraction of the teacher's covered-unread facts that the
   distilled R3r then reads on the unseen set.
