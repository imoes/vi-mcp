# PLAN Z1 predicate-directed recovery: the solver names the missing fact, the reader re-reads only for it — a MECHANISM study; expected outcome INCONCLUSIVE (FROZEN)

- **Status:** draft 1 written 11.12.2026 after 12:01:54Z (date -u; first written as "from 12:05Z", a guess later than the commit at 12:03:36Z, corrected). The coordinator approved it at 12:04:39Z **as a mechanism study**, with three changes (retitle with the expected INCONCLUSIVE; mechanism cut-offs written now; each lever alone against 658). Draft 2 with these changes and the code written after 12:10:51Z (date -u). Frozen with the commit that adds PLAN_Z1_pdr.sha256. No arm has been read; no GPU slot has been used.
- **What it can and cannot show:** by my own estimate (§5) the decision will most likely be INCONCLUSIVE. The plan is run for its mechanism line (§4): whether the solver-named fact is readable from the paragraph by this reader, and if it is, where it is lost.
- **Why:**
  - User decision 11.12.2026 (option b, relayed at 11:54:53Z).
  - Codex's proposal (RESEARCH_Z1_2026-12-11.md §7, item 4): "Have clingo expose missing prerequisites; re-read relevant sentences specifically for the absent relation".
  - It differs from lever B (RESULT_Z1_reask.md), which took the relation from the reader's own raw fact (PLAN_Z1_reask.md §7). Lever B therefore never reached questions where the reader produced no fact for a hop.
- **Measure:** official v1.1 alias EM on the 1,000 spent gate questions. Base: 658. Spent sets only; the fresh 800 stays locked.

## 1. Primary sources (reading state in brackets)

- **Narrow, targeted questions are answered better than the broad one:**
  - Chain-of-Verification (arXiv 2309.11495) [excerpt]: "Shortform verification questions are more accurately answered than longform queries".
    - For Wikidata, "only ∼17%" of baseline answer entities are correct, but "∼70% are correctly answered" when each is queried separately (§4.3).
    - MultiSpanQA F1 0.39 → 0.48, factored (Table 2).
  - ChatIE (arXiv 2302.10205) [excerpt], two-stage asking with ChatGPT on DuIE2.0: recall 7.7 → 67.5 (Table 1).
- **The solver or verifier directs what is filled in:**
  - ARGOS (arXiv 2601.18595) [excerpt]: the SAT backbone directs which missing clause an LLM proposes. FOLIO with Llama 8B: full 81 %, against 79 % when the variables are picked at random ("No BB", Table 2).
  - Logic-LM (arXiv 2305.12295) [excerpt]: solver error messages drive refinement. The executable rate rises by "5.01 on average", and accuracy "tends to stagnate in subsequent rounds" (§4.4, Table 3).
  - Abductive RAG (arXiv 2511.04020) [full; single author; its index terms do not match its topic]: missing premises detected and generated, HotpotQA F1 RAG 67.8 → 75.3 (Table I). It is weak evidence.
- **Undirected re-reading** (the control's idea): RE2 (arXiv 2309.06275) [excerpt], "Read the question again", davinci-003 GSM8K +5.31 (Vanilla) and Llama-2-13B +1.06 / CoT +0.38 (Tables 1 and 5). "Reading the question twice is optimal in most scenarios" (§3.4).
- **Recall bias of generative extractors:** LMRC (arXiv 2408.13889) [excerpt]: "LLMs such as LLaMA2 tend to label relation-expressing entity pairs as NA" (§3.2). Fine-tuned LLaMA2-13B has recall 27–38 % (Table 3).
- **Our own:**
  - Lever B recovered 9 of the 62 read_reader questions it could reach and lost as many elsewhere, net −4.
  - In 80 of the 342 misses, the reader N gave no answer and S1's fallback missed too (RESULT_Z1_miss_gate.md §1).

## 2. Design

- **Eligible questions:** the gate questions where the program on N's kept facts (after OWN+A) yields **no answer**, so that the system's answer is S1's fallback. Among the misses there are 80 such; the script counts the whole set, including questions S1 gets right.
- **Counted before the freeze (dry run of the gold-free pdr_items.py, disclosed; no read, no gold):** 130 of the 1,000 have no answer from N. Of these, 103 get a missing atom (hop 1: 54, hop 2: 49); 13 have no template match, 4 a kin label with two possible paths, 10 a complete chain that still gives no answer. Binding of s_k: 71 to one paragraph, 14 to none, 18 to two (both paragraphs are then read). Dry-run files: plan.json 0e5c65b6…, items_D.json 69c228d1…, items_N2.json 4e0d3804…, items_X.json 5d3d0828…, counts.json 93c6043e…. The build after the freeze must be byte-identical.
- **The missing atom, found by code:**
  - From the question's goal template (goal_templates.skeleton/resolve, as in the frozen system), walk the relation chain from the start entity over N's kept facts.
  - The first hop k with no fact r_k(s_k, ·) is the missing atom.
  - Its subject s_k is the start entity at hop 1, or the value bound at the previous hop (the first fact in read order if there are several).
  - Paths: compositional (r1, r2); inference one-hop (r1); inference with a kin label by a fixed table (paternal grandfather = father, father; father-in-law = spouse, father; stepmother = father, spouse; grandchild = child, child; …, pdr_items.KIN_PATH). Kin labels with two possible paths (uncle, aunt, sibling-in-law, child-in-law) are not walked.
  - Questions whose chain cannot be walked (no template match, kin path not unique) are not eligible. They are counted.
- **Paragraph:** the one gold paragraph s_k binds to by OWN+A's binding (reask_items.home_title, the same code as lever B). If none or both bind, both paragraphs are used.
- **Directed read (arm D):**
  - Reader A1 (unchanged adapter bcc086ca…) reads that paragraph with the question, and its answer is begun with the prefix `r_k("s_k", "` (lever B's prefix mechanism, with relation and subject now taken from the solver).
  - One read per eligible question.
  - The returned fact goes through the unchanged OWN+A check, is added to N's kept facts, and the program runs again.
  - If the program now gives an answer, it replaces S1's fallback; otherwise S1's answer stays.
- **One round only.** If a second hop is still missing afterwards, that is counted, not read again.

## 3. Arms (equal budget: one read per eligible question, same paragraph, same reader)

| arm | prompt | role |
|---|---|---|
| **D** | the question, the paragraph, the answer prefix `r_k("s_k", "` | decides |
| **N2** | the reader's standard prompt for that paragraph, with the item's question field set to "Q Read the question again: Q" (RE2), no prefix | control: undirected re-read of equal budget |
| X (beside) | as D, but the relation is drawn at random (seeded per question, "z1-pdr-2026-12-11") from the relation list of probe_qa.ASK, excluding r_k | descriptive: does direction matter (ARGOS "No BB")? Decides nothing |

Every arm's facts pass the same OWN+A check and the same program.

## 4. Decision (EM on the 1,000; base 658)

- **PASS:** D has net ≥ +20, losses ≤ 10, **and** D's net exceeds N2's net by ≥ +10.
- **FALSIFIED:** D's net ≤ +5, **or** D's net is not above N2's by more than 5.
- Otherwise: **INCONCLUSIVE.**
- **Each lever alone:** this lever is measured alone against the unchanged system (658). It is never stacked on another lever's result (span chooser, earlier levers). A combination needs its own plan.
- **Mechanism (written before data; it is the reason this plan runs).** n = the questions with a missing atom (103 in the dry run). Gold facts are judged by miss_count.has (the generous rule of the miss counts) against the dataset's evidences, after the decision is counted.
  - returned = questions where D's read holds a gold fact (raw, before OWN+A); kept = the same after OWN+A; changed = questions whose final answer changed.
  - **returned ≥ 50 % of n and changed < returned / 2 → "downstream":** the fact is readable, the loss comes after the reader. "OWN+A check" if kept < returned / 2, else "template chain or program".
  - **returned < 20 % of n → "not readable from that paragraph by this reader".** Then predicate direction is not the bottleneck for these questions, and a reader lever is not worth a plan.
  - otherwise "between", reported with the counts.
  - Also counted: D returns a fact of the asked relation at all; X's same counts; how often the atom is still missing after the one round.
  - McNemar of D against N2 on right-after over the n questions: exact two-sided, undetermined below 10 discordant pairs. Descriptive.
- **Integrity:** the script stops unless the unchanged system gives 658, and unless no arm changes a question outside the n questions.

## 5. Expected effects (before data)

| quantity | expectation | basis |
|---|---|---|
| ceiling | +80 at most (the eligible misses), fewer where the fact is not in the text (the class text holds 96 misses overall), and only those of the 103 with an atom | RESULT_Z1_miss_gate.md §1, §2; dry run §2 |
| D gains | 10–25 | **Schätzung.** Narrow questions are answered far better (CoVe ~17 % → ~70 %), but lever B reached only 9 of 62, and many eligible questions may lack the fact in the text. |
| D losses | 0–5 | **Schätzung.** Only where S1 was right and the completed chain gives a wrong answer. |
| D net | +8 to +22 (point +12) | Schätzung |
| N2 net | 0 to +8 | Schätzung. RE2's gains are small for 13B models (+0.4 to +1.1). |
| X (beside) | below D by 5–10 | Schätzung. ARGOS: random direction costs 2 points on FOLIO. |

- **By my own estimate, PASS is unlikely** (point +12 < +20); the expected outcome is INCONCLUSIVE. The coordinator accepted this at 12:04:39Z and approved the plan as a mechanism study. Schätzung for the mechanism line: "between" or "not readable" (no basis beyond lever B's 9 of 62).

## 6. Limits

- One round and one read per question. A second missing hop stays missing.
- The goal templates come from the frozen system. Questions without a template match are out of reach.
- One reader seed, and the gate is spent. A PASS needs a fresh set, which needs the user's yes.
- GPU: one short slot from the coordinator (0.6B reads of 103 items × 3 arms; Schätzung under 15 minutes). The slot comes before the span plan's.

## 7. Files (at freeze)

- Code: pdr_items.py (eligibility, missing atom, the three arms' items; gold-free, checked by ast in test_pdr.py), pdr_score.py (merge, program, decision, mechanism), test_pdr.py (passes), z1_slot_pdr.sh (the GPU slot, same start conditions and pins as z1_slot_reask.sh).
- Reading: the frozen reask_read.py, unchanged (sha256 5dc5a099…). It takes an optional "prefix" per item (arm D, X); N2 needs only a different question string.
- Pins: PLAN_Z1_pdr.sha256 (plan and code) and DATA_Z1_pdr.sha256 (inputs).
- Outputs: ~/Dev/data/z1/pdr/ (items, then reads_D/N2/X.jsonl, then OUT.json).

## 8. Order

1. Freeze: this plan, the code and both pins in one commit; the coordinator checks.
2. CPU: `pdr_items.py RT MODEL TABLE ITEMS_GATE READS_A1_GATE ~/Dev/data/z1/pdr`; the files must equal the dry run's sha256 (§2). Pinned in ITEMS_Z1_pdr.sha256.
3. GPU slot from the coordinator: z1_slot_pdr.sh reads items_D, items_N2, items_X with reader A1.
4. The coordinator runs `pdr_score.py RT MODEL TABLE ITEMS_GATE READS_A1_GATE GATE_REF ~/Dev/data/z1/pdr OUT.json` first; I recount; numbers are read only after the hashes match.
