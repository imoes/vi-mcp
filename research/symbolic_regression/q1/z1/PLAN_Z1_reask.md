# PLAN Z1 lever B, stage 0: ask hop 2 again, as a single-hop question about the bound name (10.12.2026)

Status: **frozen** (10.12.2026, 19:37Z by date -u). Before that came the coordinator's design check of the draft (c0e5129e), a CPU smoke that changed the reading (§2, "prefix"), and the coordinator's check of candidate a932dc79, which added the limit on the relation (§7). Pins: PLAN_Z1_reask.sha256 (plan and code), DATA_Z1_reask.sha256 (inputs, relative to the data directory). No re-ask read of a gate question exists yet. The GPU run needs a slot on the RTX 3070, which is booked until 12.12.2026 08:00Z.

## 1. Question and mechanism (hypothesis)
- **The miss class.** RESULT_Z1_miss_gate.md ranks read_reader second: in 72 questions, N did not read a gold fact.
- **Post-hoc look** (10.12., spent gate, exploratory):
  - In 62 of the 72, N read hop 1 right and hop 2 not: 55 with another value, 7 with none.
  - In 55 of the 62, gold's hop-2 value stands in the paragraph of the hop-2 subject; in 46 of those, N's wrong value stands there too.
  - So the binding is right, and the error is **choosing the value inside one paragraph** under a two-hop question.
- **Hypothesis:** asked a single-hop question about the bound name, on that paragraph alone, the same reader picks the right value more often.
- **Literature (read 10.12.):**
  - Press et al. 2023 (arXiv 2210.03350, §1–2, Table 1): models fail the composition while answering both sub-questions in about 40 % of cases, constant from 1B to 175B parameters (closed-book). Self-ask raises 2WikiMultiHopQA EM from 25.4 to 30.0 (davinci-002).
  - Perez et al. 2020 (arXiv 2002.09758, Table 1): on the adversarial multi-hop set, F1 is 65.2 for the baseline, 76.2 with ONUS decompositions and 76.3 with DecompRC.
  - Nothing was found for readers of ≤ 1B parameters, or for a reader that writes facts.
- **Precedent in this project:** RESULT_Z1_askpipe.md (08.12., spent fresh4–6). An untrained extractive reader asked at every hop gained 46 and lost 36 of 1,200; asked only where the list was silent, +25 and −0. **Re-asking costs right answers**; that is why there is a loss bar and a control.

## 2. The system and the change
- **Base:** A1 + OWN+A, S1 where N gives none; 658 of the 1,000 spent gate questions right, unchanged from PLAN_Z1_wdlabel.md.
- **Re-asked facts** (reask_items.py, gold-free):
  - From N's raw reads alone, every **chain fact** f2 = (s2, r2, o2) whose subject joins the object of another fact (`z1_levers.joins`), and whose s2 binds to exactly one of the question's 2 paragraphs by OWN+A's binding (code copied from qread_own_alias.verdict). That paragraph is T.
  - Pre-freeze dry run of this gold-free builder on the gate items and N's reads (no gold, no outcome): 959 of 1,000 questions, 964 facts. Not re-asked: 17 bind no title, 18 bind two titles, 6 have no chain fact.
- **The arms**, identical except for the question:
  - **B1 (decides):** question = probe_qa.ASK[r2] with probe_match.entity(T's title). These are frozen templates, already used by plan B. paras = [T] only.
  - **B0 (control, beside):** the original question, paras = [T] only.
  - **Prefix (both arms):** the reader's answer starts with `r2("entity(T)", "`, put after the chat template's generation prompt. The reader writes only the value; generation stops at the end of that line (a stop sequence, not a token cap). Reader: **reask_read.py**, which is qread_read.py plus this prefix (diff: the prefix and the FirstLine stop only). A1 adapter bcc086ca…, greedy, thinking off, float32.
- **Why the prefix (CPU smoke, 10.12. 19:32–19:34Z, 5 items from the qread training rows, i.e. trained material, not gate):**
  - Without the prefix, the reader wrote a fact of the asked relation in 2 of 5, otherwise another relation: director for a date of birth, father for mother, father("Juhani Wahlsten", "Helsinki") for a place of birth.
  - With the prefix it wrote the reference value in 5 of 5.
  - So single-hop questions are outside the reader's training format (two-fact chains). Without the prefix, B1 would mostly measure "no fact of r2".
- **Replacement rule** (reask_score.py, frozen), per re-asked fact and arm:
  - The first output fact of relation r2 gives v′. If there is none: **"no r2 fact"**, keep o2.
  - v′ equal to o2 after normalisation: **"same value"**, keep.
  - v′ not grounded in T (`qread_own_alias.verdict(s2, v′, [T]) != "kept"`): **"not grounded"**, keep.
  - Otherwise **"replaced"**: o2 := v′.
  - All four are counted. Then the unchanged program runs (alias_facts, G.program, final_answer with S1).
- **Identity check of the scorer before the reads:** fake reads repeating N's own hop-2 facts give 964 "same value", 0 changes and 658 right. The 62 are found by code from MISS_GATE's key.

## 3. Gold-free
- reask_items.py reads the gate items (question and the 2 paragraphs), N's raw reads and the alias table only. test_reask.py checks its imports and names by ast: no dev file, answer, evidences, supporting_facts, answer_id, golds, Runtime or miss_gate.
- reask_read.py sees only the items.
- Gold enters only in reask_score.py, after the reads.

## 4. Bars (on the 1,000; base 658)
- **PASS:** B1 net gain ≥ +20 and losses ≤ 10.
- **FALSIFIED:** B1 net ≤ +5.
- Otherwise INCONCLUSIVE.
- **Why the loss bar is 1.5 per 100 here, not 1 as in lever A:** re-asking touches a chain fact in 959 of the 1,000 questions, including almost all of the 658 right ones. Some losses are structural (precedent: plan B lost 36 of 889 asking at every hop). Lever A changed only 40 answers.
- **B0** is reported with the same counts (gains, losses, net, reasons) and used only in the mechanism line; one decision per plan.
- **Mechanism, beside:**
  - Among the 62 (read_reader, hop 1 read, hop 2 not), the exact two-sided McNemar test of B1 against B0 on right-after.
  - "The single-hop question, not the smaller context, causes it" is supported if p < 0.05 and B1 has ≥ 5 more discordant wins. Fewer than 10 discordant pairs: undetermined.
- **Ceiling:** at most +62, i.e. 720. With read_check and derivation, the reading levers end at 749. **No outcome here reaches 800 on this gate**; this stage selects a lever, nothing more.
- **After the count:** a seeded hand-read sample of up to 20 B1 losses (seed "z1-reask-2026-12-10B1"), as in lever A.

## 5. Prediction (estimate, before any gate read)
- B1 "replaced" in about 100 of the 964 re-asked facts; "same value" in most of the rest.
- B1 gains about 20, losses about 12, net about +8.
- Outcome likelihood: INCONCLUSIVE about 1 in 2, FALSIFIED about 1 in 3, PASS about 1 in 6.
- B0 gains about half of B1's among the 62. Mechanism: undetermined or not supported, more likely than supported.

## 6. Order
1. Freeze: plan, code (reask_items.py, reask_read.py, reask_score.py, test_reask.py) and pins; the coordinator checks.
2. CPU (now): `reask_items.py` writes items_B1.json, items_B0.json and plan.json into a run directory, pinned.
3. GPU slot (after 12.12. 08:00Z, asked from the coordinator): pins check, then reask_read.py on B1 and B0, 964 short reads each. The run script follows z1_slot_distract.sh: start conditions, pins, a hard end, no other GPU process.
   - Outputs go unread to the coordinator with sha256.
4. The coordinator runs `reask_score.py` first; I recount; then I read the result and the loss sample.

## 7. Limits
- One reader, one seed, spent questions used several times. This stage only selects; any claim needs fresh data, which stays with the user.
- The prefix fixes the subject to T's title and the relation to r2. The reader cannot say "not stated"; a wrong value is caught only by the grounding check.
- The relation r2 is taken from N's own raw fact, so lever B measures the choice of value given the relation. It does not measure whether the reader finds the right relation; a question whose r2 is wrong stays wrong (coordinator's check, 10.12.2026).
- 7 of the 62 have no hop-2 fact and cannot be re-asked.
- The smoke used 5 trained rows, so it shows the format, not accuracy.
