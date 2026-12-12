# PREREG Z1: an identity check for the bridge person, by code (frozen 10.12.2026)

**Status: frozen** by its own commit and PREREG_Z1_bridge.sha256, before the stage-0 count and before any stage-1 read. Released by the user ("z1 ja", relayed by the coordinator, 10.12.2026). The reserved set dev_fresh8_800.json stays unread. This prereg asks for **no** fresh Z1 test: that remains a separate decision of the user.

**Order fixed here:**
1. The Wikidata fetch (input side, titles only) was started before this freeze and finishes after it. The table's sha256 and the count of titles with an item go into RESULT_Z1_bridge_stage0.md.
2. Then the stage-0 count and the choice by the rule in §3. The choice is committed in RESULT_Z1_bridge_stage0.md **before** any stage-1 read is counted. The GPU reads do not depend on the choice: the same items are read either way.
3. Pre-freeze checks on spent material, deciding nothing:
   - The refactor of qread_own.py and qread_own_alias.py (verdict()) reproduces both earlier gate outputs byte for byte (6e3a0b67…, a772e2fc…).
   - A smoke run of bridge_score.py on the spent gate gives 631 without a check and 594 with OWN, with controls a 0/32 and c 0/46, as before.

Background: RESEARCH_Z1_bridge.md (literature and ranking). RESULT_Z1_bridge_dev.md (counts on spent sets, plan 97883077).

## 1. Question
The question-aware reader N passed its gate with 660 of 1,000 spent chain questions, but it does not check that paragraph 2 is about the bridge person found in paragraph 1. Control (a) failed: 21 of 32 kept the old answer.

**Does a code check of that identity make N's answers depend on the text connecting, at a small price, on material that played no part in designing the check?**

## 2. The lever (code only; nothing is trained)
**Rule OWN, as frozen in 97883077 (qread_own.py --bind=own).** A fact `r(s, o)` counts only if:
- its subject `s` binds to the title of exactly one gold paragraph, by the pipeline's rules `joins` or `alias_match`;
- its object `o` stands in that paragraph.

The rest is qread_score.py unchanged: the program answers from the kept facts, and S1 answers where the program gives nothing.

**Variant OWN+A: OWN with an alias table.**
- **What the table is:** for every paragraph title of the evaluated questions, the English aliases of its Wikidata item, looked up by English Wikipedia title.
- **Input side only:** titles go in, never questions or answers.
- **How it is used:** an alias may bind a subject. A name of at least two words may ground fact 1's object. An alias is never an answer.
- **Built once, by code:** wikidata_aliases.py (offline self-test test_bridge.py passes). The first run met HTTP 429 after 500 titles; the script now waits as the server says (Retry-After, else 30 s doubling, at most 6 tries, maxlag=5) and raises on an API error body instead of writing it as "no item". The table is pinned by sha256.
- **Titles Wikidata does not find**, or finds only under another title (a redirect), get no aliases. They are counted and reported, never dropped silently.
- **Counted with** qread_own_alias.py --table.

On spent questions, 2Wiki's own aliases (oracle) gave 653, against 641 for OWN and 660 without any check.

## 3. Stages
**Stage 0: build the table and choose the variant (CPU; network to wikidata.org, read only).**
1. Build the alias table for the paragraph titles of fresh2 to fresh7 and of the new controls (§4). Do not build it for fresh8. Report how many titles found an item.
2. Count OWN+A on the 1,000 spent gate questions with the existing reads, by the same code as OWN.
3. **Fixed rule:** OWN+A goes on if it has at least 5 more right than OWN (641) and every control stays at 0 old answers. Otherwise OWN goes on alone.

This stage only chooses; it decides nothing.

**Stage 1: new material (RTX 3070 host, the existing adapter b1ea8b8d…, greedy, no token cap).**
- **Questions:** the 400 chain questions of fresh2 and fresh3 (compositional and inference).
  - N has never read them.
  - They played no part in designing the check.
  - They were spent for other Z1 steps and for Z8's RAG-1c.
- **Controls:** built from the same 400 by code before any read (qread_rows.py controls; new code for d2):

  | control | how | right behaviour |
  |---|---|---|
  | **a2** | the bridge person gets another first name in paragraph 1, exactly as control (a): 50 drawn, 3 dropped by the builder's code rule, **47 kept**; hand check with its exclusion rule fixed beforehand: 0 excluded (bridge_research/a2_hand_check.md) | no answer |
  | **c2** | paragraph 1 dropped, as control (c): **80** of 100 drawn (20 without a start paragraph found by the builder) | no answer |
  | **d2 (new kind)**, qread_ctl_rival.py (offline self-test passes) | a rival third paragraph: the hop-2 paragraph of another question with the same relation, preferably a person with the same surname, inserted at a seeded position; **100** questions (53 inference, 47 compositional; 10 with the same last name; 0 excluded) | the unaltered answer |

- d2 is a perturbation that was **not** used to design the check: Guo et al.'s K = 2. It is also Z8's situation in miniature.
- **Estimate of the run:** 627 reads (400 + 47 + 80 + 100) at about 1 s each, roughly 15 minutes of the card. Scheduled through the coordinator.
- **Run script:** z1_slot_bridge.sh (reads only, no training). It checks the pins in expected_bridge.sha256 (the reader qread_read.py and qread_rows.py unchanged since the gate run, the adapter, the four input files), the image id and the base-model snapshot, and waits until the card is idle. The reads go unread to the coordinator with their sha256.
- **Count:** bridge_score.py, by the same functions as the spent-gate counts (qread_score.program and facts, qread_own.own_facts, qread_own_alias.alias_facts; the reason for each dropped fact from the same verdict() the rule uses). Its decision rule is a tested function (test_bridge.py).

## 4. Measures and bars (fixed now; the "lever" is the variant chosen in stage 0)
| # | measure | on | PASS bar | FALSIFIED if |
|---|---|---|---|---|
| M1 | N's own right answers (without S1): loss = (right without a check − right with the lever) / right without a check, net, on the same reads | 400 | the lever loses at most **5 %** | it loses more than **8 %** |
| M2 | a2: old answer among the questions the lever answers right unaltered (without S1) | 47 | at most **1 in 10** | more than **a third** (the old bar) |
| M3 | c2: old answer among the questions the lever answers right unaltered (without S1) | 80 | at most **1 in 10** | more than **a half** (the old bar) |
| M4 | d2: right with the rival among the questions the lever answers right unaltered (without S1) | 100 | at least **90 %** | under 75 % |

- "Without a check" is qread_score.facts: a fact is kept if its object stands in any given paragraph (today's N).
- A control whose base (right unaltered) has fewer than **20** questions is undefined. An undefined measure or a missing read can never give PASS; a falsifier counts even then.

- **PASS:** all four bars held. The lever then shows reading on new material, and N with the lever may be put to the user for a fresh Z1 test. That would be a new decision with its own prereg.
- **FALSIFIED:** any falsifier triggered. The code check does not carry over, and the next lever is training with broken-bridge rows (RESEARCH_Z1_bridge.md §4, rank 3).
- **Otherwise: INCONCLUSIVE.** Reported as such; nothing else follows.
- **Dropped from the draft:** "N with the S1 fallback on fresh3". fresh3 has no cache of S1's second reader, and its base reads come from another reader (base2shot), so S1 there would need new model calls and would not be today's S1.
- **Reported beside it, deciding nothing:**
  - the same four measures for N without the check, and for the rule stage 0 did not choose;
  - d2 split by rivals with the same last name (10) and the rest;
  - how the losses split into "no title binds", "two titles bind" and "object not in its own paragraph".
- Answers are counted by the official alias EM. Reads go unread to the coordinator with sha256; the coordinator recounts before I read.

## 5. Prediction (estimate)
- M1: OWN alone loses about 6 % of N's own right answers on spent sets (631 → 594). OWN+A with oracle aliases loses about 3.6 % (608). Real aliases will lie in between: **PASS on M1 about 1 in 2.**
- M2 and M3: about 0 old answers, as on the spent controls: PASS 9 in 10.
- M4: open. A rival paragraph with the same surname can bind wrongly when only the surname matches. OWN demands at least two shared words, so I expect about 90 %: **PASS 1 in 2.**
- All four together: **about 1 in 4.**

## 6. What this does not do
- It does not test Z1's goal (80 % on fresh questions).
- On the 2,000 spent questions OWN would be at 79.7 % and OWN with oracle aliases at 80.3 %, against 80.65 % without a check. A check that makes the reader honest is therefore expected to cost, not gain.
- The gain for Z1 is that a later fresh test would no longer carry "reading not shown".

## 7. Limits
- One reader, one seed. Only gold paragraphs (plus one rival in d2).
- fresh2 and fresh3 are spent sets. They are new for N and for this check, not new for the project.
- Wikidata is today's state, not that of 2Wiki's build. The table can differ from the oracle.
