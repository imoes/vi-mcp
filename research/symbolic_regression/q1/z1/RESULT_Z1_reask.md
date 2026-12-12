# RESULT Z1 lever B, stage 0: ask hop 2 again on the bound paragraph alone: **FALSIFIED** (10.12.2026, spent gate questions, RTX 3070)

- **Plan:** PLAN_Z1_reask.md, frozen in 56ac4275 (sha 7b4d6cc1…) after the coordinator's check of candidate a932dc79.
- **Items:** 280ecc84 (plan b9ab7aec…, items_B1 e0b05ad7…, items_B0 6f23ca82…). 959 of the 1,000 questions, 964 facts. Byte-identical to the disclosed dry run.
- **Run:** z1_slot_reask.sh (7be67091; the kit directory is now an argument, because the default directory is not writable for this account). On the 3070:
  - read_B1 20:06:06–20:09:58Z, read_B0 20:09:58–20:13:47Z; all pins ok, exit 0, peak 4,537 MiB.
  - reads_B1.jsonl 1af9ec4c…, reads_B0.jsonl 09dd6f1e…, 964 lines each.
- **Count:** the coordinator ran the frozen `reask_score.py` first: OUT.json 1c5f6c20…. My recount gave a **byte-identical** file. I read the numbers only after the hashes matched.

## 1. The count (frozen bars; B1 decides, base 658)

| arm | gained | lost | net | right of 1,000 | facts replaced / same value / not grounded | gains among the 62 |
|---|---|---|---|---|---|---|
| B1 (single-hop question) | 20 | 24 | **−4** | 654 | 98 / 860 / 6 | 9 |
| B0 (original question, control) | 22 | 22 | 0 | 658 | 100 / 846 / 18 | 9 |

- **Outcome: FALSIFIED** (net ≤ +5). No re-asked fact gave "no r2 fact": the prefix always produced the asked relation.
- **Mechanism (B1 against B0 on the 62):** 0 discordant pairs (b1_only 0, b0_only 0), so undetermined by the plan (< 10). Both arms gain the same 9 of the 62.
- **The 62-question ceiling was not approached:** 9 of 62 in both arms.
- **Prediction against result:**

| | predicted (PLAN §5) | measured |
|---|---|---|
| B1 replaced | about 100 | 98 |
| B1 gains / losses | about 20 / about 12 | 20 / 24 |
| B1 net | about +8 | −4 |
| outcome | INCONCLUSIVE about 1 in 2, FALSIFIED about 1 in 3, PASS about 1 in 6 | FALSIFIED |
| B0 gains among the 62 | about half of B1's | equal to B1's (9 and 9) |

  The number of replacements and the gains were predicted well. The losses were underestimated by a factor of 2.

## 2. The question wording barely matters
- 17 of B1's 20 gains are also B0 gains; 19 of B1's 24 losses are also B0 losses (post hoc, from OUT.json).
- In the hand-read sheet, most replaced facts carry the same new value in both arms.
- What changes the answer is the setting both arms share: one paragraph, a fixed subject and relation (the prefix). Whether the question is the single-hop one or the original makes almost no difference.
- So the single-hop mechanism is not what wins anything here (coordinator's reading, confirmed by the overlap).

## 3. The 24 losses and 20 gains of B1, read by hand (post hoc, reask_losses.py; sheet d6b1e950…)
All 24 losses were read, not only the frozen sample of 20.

| class | losses | gains | examples |
|---|---|---|---|
| answer form (span shortened or lengthened) | 7 | 7 | lost: "Gresham's School" → "Gresham", "Louis X of France" → "Louis X", "William I of Württemberg" → "King William I of …"; gained: "1854" → "6 March 1854", "Cemetery" → "Westwood Village Memorial Park Cemetery" |
| true value, but not the gold one | 7 | — | "British" → "Welsh" (Bonnie Tyler, twice), "Constantinople" → "Istanbul", "Cairo" → "Shobra", "Central Academy of Drama" → "Sun Yat-sen University" (twice; both stated in T), "Swedish" → "Greek" (Greek-Swedish) |
| neighbouring person in the wrong role | 6 | — | mother → the father ("El Cid", "Tolui", "Tahmasp I"); father → the owner ("Thomas Jefferson" for Sally Hemings); the subject itself ("Marie of Hesse") |
| junk word from T | 4 | — | "Besucher" (a German quote), "Eldest", "Grafton" (a middle name), "Edmonton" (a city as employer) |
| real correction of a wrong value | — | 13 | "Cologne" → "Neuss", "Anna of Veldenz" → "Margaret of Guelders", "Italian" → "American", "Holy Roman Emperor" → "Charles V" |

- **Answer form nets to zero (+7, −7).** Re-reading moves span boundaries both ways. That fits the two closed code levers on the answer form (08.12. and lever A): the form class does not move by itself.
- **Values net −4 (+13, −17).** Of the 17 value losses, 7 are true statements of T that do not match gold. 10 are reading errors: a wrong role or a junk word.

## 4. Reading (hypotheses, untested)
- **H1 (coordinator): unstable, not systematically wrong.** On these second hops the reader's value choice is unstable. A re-read reshuffles answers about as often as it fixes them: about 100 values change in each arm, with gains ≈ losses. The identical 9 gains in the 62 fit this.
- **H2 (mine, from the hand reading): the cut context removes the disambiguation.** With one paragraph and a fixed relation, the reader often takes the most salient name or place near the subject. Examples are the parent in the wrong role, the more specific place, or the nationality the first sentence states. In the original two-paragraph read, the question's chain and the other paragraph narrow this down.
  - H2 predicts losses to concentrate in paragraphs with several people or places, and fewer losses for single-entity paragraphs. Not tested.
- Both hypotheses say the same thing for Z1: a second read of the same reader, of any kind, is no lever without a selection signal that tells which of the two reads is right. The plan's grounding check is not such a signal: all 98 of B1's replacements had passed it (6 other new values failed it), the 17 value losses included.

## 5. Research after the result (standing rule; abstracts only, full papers not read)
- **Self-consistency** (Wang et al., arXiv 2203.11171, v1 21.03.2022, ICLR 2023).
  - The method samples "a diverse set of reasoning paths instead of only taking the greedy one" and selects "the most consistent answer by marginalizing out the sampled reasoning paths".
  - Its motivation is that a problem "admits multiple different ways of thinking leading to its unique correct answer".
  - Lever B is the opposite case: two greedy reads in different contexts and no vote. With two reads that disagree, a majority has nothing to choose. Self-consistency would need several samples per fact and a vote; that is a different design, and its gains were measured on a 540B model.
- **FlipFlop** (Laban et al., arXiv 2311.08596, v1 14.11.2023).
  - Ten LLMs on seven classification tasks, challenged with "Are you sure?".
  - The models "flip their answers on average 46% of the time", with "an average drop of 17%" in accuracy between the first and the final prediction.
  - This fits H1: a second pass without new evidence changes right answers as readily as wrong ones.
- **Multi-turn answer instability** (He et al., arXiv 2511.10688, v1 12.11.2025).
  - Repeated "Think again" lowers accuracy (about 10 % for Gemini 1.5 Flash over nine turns; the long-run accuracy is about 8 % below the first turn).
  - The authors report that linear probes on hidden states help predict future answer changes.
  - The abstract does not say whether the revised answers were originally correct.
- **Not found:** a study of reader variance specifically for small extractive readers in multi-hop QA. Searched once (standard web search), not exhaustive.
- **Consequence from the literature:** if re-reading is to help, it needs a selection signal: a vote over many samples (self-consistency) or a learned predictor of which answer is stable (probes). A single re-read with a grounding check has neither.

## 6. Consequence
- Today's three levers on this gate all came back without gain:
  - distractor training INCONCLUSIVE;
  - lever A (Wikidata label) −10;
  - lever B (re-ask) −4.
- The reading-lever ceiling (≤ 749) stays an upper bound that no lever approached. Lever B reached 9 of the 62 read_reader cases, with equal losses elsewhere.
- No new lever draft until the user has answered the goal question: gate design, full articles, or the measure (coordinator, 10.12.2026).

## 7. Limits
- One reader (A1), one seed, greedy decoding; spent gate questions, so this stage only selects and proves nothing.
- The prefix fixes subject and relation (PLAN §7). The test measures value choice given the relation, not whether the reader finds the relation.
- The hand classification in §3 is mine alone, post hoc, with no second reader. The class boundaries "true but not gold" and "answer form" are judgement calls (for example "Shobra, Cairo", or "Istanbul" for Constantinople).
- The literature in §5 was read from the abstracts only.

## Files
- Code: reask_items.py, reask_read.py, reask_score.py, test_reask.py (frozen); reask_losses.py (post hoc sheet); z1_slot_reask.sh.
- Data (~/Dev/data/z1): reask/{plan.json, items_B1.json, items_B0.json, reads_B1.jsonl, reads_B0.jsonl}, reask/reads/slot_reask.log 99dadd47…, reask_coord/OUT.json and reask_mine/OUT.json 1c5f6c20…, reask_post/sheet.txt d6b1e950….
