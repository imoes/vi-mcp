# Research after the Z18FB result (2026-12-21)

The standing rule is research after every result. This note follows RESULT_Z18FB, which is SUPPORTED: 272 against the
preregistered comparator 195 on ProverQA medium. The comparator is below a constant "Uncertain", which scores 199.

**How the sources were read** (first pass; superseded for every cited number by the primary-text re-read in §0):
- A research subagent read every source through WebFetch summaries of the arXiv HTML pages, on 2026-12-21.
- A second subagent re-checked LogicPO and Proof-R1 the same day.
- Quotes come from the summarizer, not from the PDF. A number marked *check* must be read in the PDF before it goes into a table
  of our own.

## 0. Primary-text re-read (2026-12-21, at the coordinator's request)

**What was re-read.**
- Every number and quote cited below was read again from the **raw arXiv HTML**, not from a model summary.
- The pages were fetched with `curl -sL https://arxiv.org/html/<id>` (HTTP 200 each). Tables were printed cell by cell by a standard
  library HTML table extractor. Running text was searched as plain text.

**Result.** Every cell the summaries gave is confirmed: same value, same table, same row and column. One error was found, and it
is not a number: the ProverQA first author is **Qi** (Chengwen Qi), not "Qian". It is corrected in this note and in the paper.

| source (arXiv id) | table / place: caption (shortened, verbatim) | row → column | value |
|---|---|---|---|
| ProverQA, Qi et al. (2502.06563) | Table 2 "The performance of LLMs on ProverQA and existing FOL reasoning datasets." | CoT Prompting · Mistral-7B-Instruct → ProverQA Medium / Hard | 51.00 / 41.80 |
| same | same | CoT Prompting · Llama3.1-8B-Instruct → Medium / Hard | 46.60 / 33.60 |
| same | same | CoT Prompting · GPT-4o → Medium / Hard | 79.40 / 50.00 |
| same | Table 4 "Performance of Llama3.1-8B-Instruct finetuned with different FOL training sets." | Finetuned · ProverQA → Medium / Hard | 90.60 (+44.0) / 68.20 (+34.6) |
| LogicPO, Vishwanadha et al. (2506.18383v1) | Table 10 "Results on NL to FOL conversion on the easy, medium and hard splits on the ProverQA dataset. These models are trained on the FOLIO dataset. … The results are an average of 5 runs." | Gemma-2 2B Instruct · SFT → Medium Correct / Error | 35.9 / 22.1 |
| same | same | Llama-3 8B Instruct · SFT → Medium Correct / Error | 34.1 / 19.0 |
| same | same | Phi-3.5 Mini Instruct (4B) · SFT → Medium Correct / Error | 54.3 / 7.3 |
| same | same | Phi-3.5 Mini Instruct (4B) · SFT + KTO → Medium Correct / Error | 57.9 / 8.2 |
| same | Table 11 "Qwen-2.5-Instruct (14B) Results … on the ProverQA dataset. … average of 6 runs." | ProverQA (Medium) · SFT + KTO → Correct | 80.57 |
| same | same | ProverQA (Hard) · SFT + KTO → Correct | 47.00 |
| Proof-R1 (2609.37203v1; the abs page's citation_arxiv_id is 2609.37203, citation_title "Learning to Prove, Not Just to Answer: Reinforcement Learning from Formal Verification for Natural-Language Logical Reasoning", dated 2026/09/29) | Table 5 "Additional results of Qwen2.5-7B-Instruct and Qwen3-8B on the ProverQA Easy and Medium splits …" | Qwen2.5-7B-Instruct · Backbone / LogicAgent / Proof-R1 → Medium Avg@3 | 40.12 / 56.26 / 59.43 |
| same | same | Qwen3-8B · Backbone → Medium Avg@3 | 96.83 |
| same | Table 1 "Results on ProverQA …" | Qwen2.5-7B-Instruct · Backbone / Proof-R1 → ProverQA-Hard Avg@3 | 27.14 / 44.89 |
| same | same | Qwen3-8B · Backbone → ProverQA-Hard Avg@3 | 91.12 |
| same | §4.1 and the prompt appendix (running text) | "two backbones with native thinking support, Qwen3-8B …"; "Qwen3-8B and GLM-Z1-9B-0414 use their native thinking mode" | thinking on |
| Thatikonda et al. (2601.09446) | Table 2 "Comparison of models' deductive reasoning accuracy under FOL-based output prediction and the execution rate (%) …" | PrvQA · Qwen-3-4B · SFT+ / Increment → Acc | 40.80 / 43.00 |
| LINC (2310.15164) | §5 (running text) | "CoT predicts 32% True, 27% False, and 41% Uncertain, while LINC predicts 24% True, 17% False, and 57% Uncertain" | 57 % vs 41 % |
| SatLM (2305.09656) | §3 and §4.4 (running text) | "(1) error in execution (ERROR) … (2) unsatisfiable formulas (UNSAT) … (3) ambiguous formulas (AMBIG)"; "allows our SatLM to abstain from potentially incorrect predictions" | abstains |
| Logic-LM (2305.12295v2) | §4 (running text) | "For these un-executable cases, we fall back on using chain-of-thought to predict the answer." | fallback only when un-executable |

**Facts added by the re-read:**
- ProverQA Table 2 uses the 2-shot setting; its Table 7 gives the 5-shot changes.
- LogicPO Table 10 averages 5 runs, and Table 11 averages 6.
- Proof-R1 says it trains and evaluates "on ProverQA". I did not identify which split it evaluates on, so its Medium numbers are not
  shown to be the same 500 dev items as ours.
- LogicPO's solver for ProverQA is still **not confirmed**.

## 1. Published ProverQA numbers

| source | what was read | setting | medium | hard |
|---|---|---|---|---|
| Qi et al., ProverQA, ICLR 2025, arXiv 2502.06563 | HTML, Table 2 and Table 4 (summary) | Mistral-7B, chain of thought | 51.0 | 41.8 |
| same | same | Llama3.1-8B, chain of thought | 46.6 | 33.6 |
| same | same | GPT-4o, chain of thought | 79.4 | 50.0 |
| same | same | Llama3.1-8B fine-tuned on ProverQA train | 90.6 | 68.2 |
| LogicPO, arXiv 2506.18383v1 | HTML, Tables 10–11 (summary; re-checked by a second subagent) | Gemma-2-2B, SFT translator trained on FOLIO | 35.9 (syntax error 22.1) | — |
| same | same | Phi-3.5-mini (about 4B), SFT+KTO | **57.9** (syntax error 8.2) | — |
| same | same | Qwen-2.5-14B, SFT+KTO | 80.57 | 47.0 |
| Thatikonda et al., arXiv 2601.09446 (our ref [122]) | HTML Table 2 (summary); PDF read 13.12.2026 | Qwen3-4B, LoRA translator plus solver | not reported | 40.8 |
| same | same | Qwen3-4B, predicates first ("incremental") | not reported | **43.0** |
| Proof-R1 (Zhang et al., arXiv 2609.37203v1) | HTML Table 5 (summary; re-checked) | Qwen2.5-7B backbone / LogicAgent / Proof-R1, Avg@3 | 40.12 / 56.26 / 59.43 | Table 1: 27.14 → 44.89  |
| same | same | Qwen3-8B backbone, **native thinking mode** (Appendix M, summary) | 96.83 | 91.12  |

Notes on these numbers:
- ProverQA's label distribution is not in the paper, the README or the dataset card. The README's [0.4, 0.3, 0.3] is a generator
  setting.
- Our count of the medium dev file, recounted by the coordinator: Uncertain 199, False 154, True 147.
- LogicPO's solver for ProverQA is **not confirmed**. The page names Prover9 only for its FOLIO data pipeline.
- Proof-R1's Qwen3-8B ran with thinking on. Our pipeline runs thinking off (user rule against token caps; outputs cut off are handled
  by switching thinking off), so that row is not a like-for-like comparison.

**Where our numbers sit (medium, 500 items):**
- The frozen comparator R1.7 gets 195 (39.0 %), near Gemma-2-2B's 35.9.
- W alone, on the deciding seed, gets 251 (50.2 %), about the level of Mistral-7B chain of thought (51.0).
- The fallback gets 272 (54.4 %). That is below Phi-3.5-mini SFT+KTO (57.9), which is the strongest published small (≤ 4B) NL→FOL
  translator on medium that we found.
- **Reading:** R1.7 is a weak comparator. The Z18FB verdict stands as preregistered, but it shows no gain over the published small-model
  state of the art.

## 2. Is a collapse to "Uncertain" known?

- **LINC** (arXiv 2310.15164, our ref [95]), §5.1–5.2, summary: LINC predicts Uncertain much more often than chain of thought (57 %
  against 41 %), with higher precision and lower recall on True/False. Translation is "a lossy process" that "may then leave an
  uncertain conclusion". Its Figure 1 shows a mismatched-predicate error.
- **LogicPO** §5.2, summary:
  - "Lack of consistent usage of predicates": different predicates for the same meaning in later sentences.
  - Accuracy on Uncertain labels is called "highly unreliable", because Uncertain can be reached in many ways.
- **Logic-LM** (arXiv 2305.12295, ref [94]) §4.5 names an "inability to define appropriate predicates". It has no Uncertain-specific
  analysis.
- **Not found:** a published per-label breakdown that shows a pipeline collapsing to the majority class on ProverQA.
- **Our measurement is therefore new as a count:** R1.7 is right on 188–190 of 199 Uncertain items and on 5–9 of 301 True/False items.
  The mechanism is known in direction from LINC and LogicPO: disconnected predicates leave nothing provable.

## 3. Fallback on solver feedback: is there a precedent?

- **Logic-LM** §4.1, quote via summary: "For these un-executable cases, we fall back on using chain-of-thought to predict the answer."
  - Its self-refiner (§3.3) runs only on execution errors.
  - A contradictory theory is an executable program and is **not** routed.
- **SatLM** (arXiv 2305.09656) §3.2 separates three outcomes: UNSAT, AMBIG and ERROR.
  - It **abstains** on all three (§4.4, Table 4, selective prediction). UNSAT rates are 1.5–15.5 %.
  - Re-prompting on UNSAT is left for future work (§6).
- **LINC** §3 takes a majority vote over K = 10 samples and filters out prover errors. It does not address inconsistent premises.
- **CLOVER** (arXiv 2410.08047v2) §4.1 falls back to chain of thought on execution failure, and §3.3 filters out unsatisfiable
  formulas during verification.
- **Not found:** a method that routes an **inconsistent theory** to another method's answer.
  - Our rule combines SatLM's UNSAT detection with Logic-LM's backup idea.
  - We did not see this combination published, but the search was one afternoon's, so this is a **hypothesis about novelty**.

## 4. A predicate list before translation

- **Vossel, Mossakowski, Gehrke** (arXiv 2509.22338, ref [141]):
  - A gold predicate list helps: Flan-T5-XXL exact match 35.79 → 62.39.
  - A **predicted** list hurts: 25.96.
  - No solver, no inconsistency share.
- **Thatikonda** (ref [122]): predicates first raises Qwen3-4B on hard from 40.8 to 43.0; validity rises by up to 23 % (Table 3). No
  inconsistency share.
- **Our Z18V and Z18FB:** a predicted vocabulary lost on hard (135 against 156) but wins on medium (W alone 251 against 195).
  Inconsistent theories are 34–37 % on hard and 8–13 % on medium. No published source reports the inconsistency share as a function
  of a predicted vocabulary.

## 5. What this suggests for a next step (proposals, not a plan; any of them needs a prereg and the coordinator)

1. **Report a constant-answer reference** (199) and per-label recall beside every score. Test against the constant answer as well
   (LINC §5.2 reports per-label behaviour).
2. **Use a stronger, same-size comparator** on the same 500 items. For example, Qwen3-1.7B chain of thought with thinking off, from our
   own setup. The published reference points are Mistral-7B chain of thought at 51.0 (ProverQA Table 2) and Phi-3.5-mini SFT+KTO at
   57.9 (LogicPO Table 10).
3. **Vary the fallback target.** Compare inconsistent → the baseline's answer, inconsistent → small-model chain of thought (Logic-LM
   §4.1 and CLOVER §4.1 style) and inconsistent → abstain, scored by selective accuracy (SatLM §4.4).
   - Do this on fresh hard items, where 34–37 % of theories are inconsistent and the routing matters most.

The VI also holds the first subagent's report: insight:4a8c884c0cbae6393b8e8345.
