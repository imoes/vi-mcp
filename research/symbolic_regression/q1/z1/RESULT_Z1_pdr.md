# RESULT Z1 predicate-directed recovery: FALSIFIED; mechanism "downstream: OWN+A check" (borderline)

- **Written:** 11.12.2026 after 12:19:41Z (date -u).
- **Plan:** PLAN_Z1_pdr.md, frozen at 5f467e2d. Items e5b45f8a, byte-identical to the dry run that was disclosed before the freeze.
- **Reads:** GPU slot on the 3070 from 12:13:47Z to 12:16:01Z (z1_slot_pdr.sh). Pins were OK. Each arm read 103 items: D in 29 s, N2 in 76 s, X in 29 s. Peak memory was 3539 MiB.
  - reads_D e9df1887…, reads_N2 ca311042…, reads_X 164aa6f9…, slot log 3791f735….
  - The reads went to the coordinator unread.
- **Count:**
  - The coordinator ran the frozen `pdr_score.py` first, at 12:17:27Z. It gave OUT.json 026d5f85… and stdout 6d37d131…; stderr was empty. A first attempt at 12:17:15Z failed with rc 1 on an incomplete checkout (stated_recall.py was missing) and wrote no OUT. That was the coordinator's own setup, not the code.
  - The coordinator also ran test_pdr.py with the ct312 venv: all passed.
  - My recount at 12:18:06Z gave a **byte-identical** OUT.json (026d5f85…) and stdout (6d37d131…). I read the numbers only after the hashes matched.
- **Measure:** the official v1.1 alias EM on the 1,000 spent gate questions. Base 658, reproduced.

## 1. Decision (frozen bars)

| arm | gains | losses | net | right after | answers changed |
|---|---|---|---|---|---|
| **D** (prefix `r_k("s_k", "`) | 3 | 5 | **−2** | 656 | 19 |
| N2 (RE2 re-read) | 2 | 0 | +2 | 660 | 5 |
| X (random relation, beside) | 0 | 0 | 0 | 658 | 0 |

- n = 103 questions with a missing atom; 48 of them were right before (S1's fallback).
- **FALSIFIED, by both clauses:** D's net −2 ≤ +5, and D − N2 = −4 ≤ +5.
- McNemar of D against N2 on right-after: D only 1, N2 only 5. Undetermined (fewer than 10 discordant pairs).
- The expected outcome in the plan was INCONCLUSIVE, with D's net estimated at +8 to +22 (point +12). **The estimate was wrong**, and the error came from the losses: I expected 0–5 and got 5, against only 3 gains where I expected 10–25.

## 2. Mechanism (frozen rule)

- **returned** = questions where D's read holds a gold fact: 53 of 103 = 51.5 %.
- **kept** = the same after OWN+A: 24.
- **changed** = questions whose answer changed: 19.
- By the rule, returned ≥ 50 %, changed 19 < 26.5, and kept 24 < 26.5, so the reading is **"downstream: OWN+A check"**.
- **It is borderline:** returned is only 1.5 points above the 50 % cut-off. Two fewer gold facts would have read "between". The reading stands as frozen.
- **Also counted:**
  - D wrote a fact of the asked relation for 102 of 103 questions, and X for 103 of 103. **With the prefix the reader practically never abstains**, even for a random relation.
  - X kept 64 new facts through OWN+A and changed no answer.
  - The atom was still missing after the one round for 66 of 103.

## 3. Post hoc (after the count; pdr_post.py 24275d69…, post.json 96a08d9d…; decides nothing)

**3.1 Are D's and N2's gold-fact counts the same quantity? No.**
- D reads one line, the asked atom. All 53 of its gold facts are the asked atom (relation r_k, subject joining s_k).
- N2 reads freely. Its 67 questions with a gold fact include 19 where N's kept facts already held every gold fact N2 read. Only 37 of N2's gold facts are the asked atom.
- The comparable count is **questions with a gold fact that N had not kept: D 49, N2 48.**
- So D reads the named atom more often (53 against 37) but finds no more new gold facts than an undirected re-read. The 67-against-53 comparison should not be made.

**3.2 Why OWN+A drops D's gold facts.** OWN+A dropped 29 of the 53 gold facts. By the verdict class of qread_own_alias.verdict:

| class | gold dropped | where |
|---|---|---|
| two titles bind | 17 | all hop 1. The subject is the question's start entity, and its name binds to both paragraphs' titles. |
| no title binds | 10 | all hop 2. The subject is N's hop-1 value, in a form that joins neither title (e.g. "Richard Neville" against "Richard Neville, 2nd Baron Latimer"). |
| object not in its own paragraph | 2 | hop 2 |

- OWN+A asks "which paragraph is this subject's home?". For a solver-named atom the solver already knows the subject, because it is the chain's entity. Binding by title adds a second, stricter subject test, and that test fails exactly where names are shared or shortened.
- The check is also weak where it should be strong. Of D's 29 kept non-gold facts, it kept "Besucher" as a place of death and "Eldest" as a place of death, because both strings stand in the paragraph. OWN+A tests where the object stands, not what kind of thing it is.

**3.3 D's 5 losses and 3 gains** (all among the 48 questions where S1's fallback was right, or among the misses):
- **Losses: in every case the completed chain overrode a right S1 fallback.**
  - 2 are wrong values that stand in the text: "Besucher" (S1 had Vienna) and "Eldest" (S1 had Queluz).
  - 2 are a wrong level: "Welsh" as the country of citizenship of Bonnie Tyler, in two questions (S1 had "the UK", which is right).
  - 1 is a gold fact in a shortened form: "Gresham" against "Gresham's School". miss_count.has counts it as gold because it is generous on token subsets.
- **Gains:** all 3 are gold facts that were kept: "Moreno Valley" (S1 had "Moreano Valley"), "Sir Thomas Lyttelton, 4th Baronet" (S1 had another title form) and "Ayutthaya" (S1 had no answer).

## 4. What it means

- **Predicate direction does not help this system at this check.** The named atom is readable from the paragraph for about half of the questions (53 of 103). But OWN+A's title binding drops more than half of those (29), and the forced prefix makes the reader fill in in-text strings where the fact is not there. The net is −2.
- This agrees with lever B (RESULT_Z1_reask.md: 9 recovered, lost as many elsewhere) and with LMRC's observation the other way round: without a prefix, generative extractors under-report (recall 27–38 %). With a forced prefix they over-report. Both directions miss the abstention the task needs.
- No new run is planned from this result.

## 5. Research after the result (standing rule; primary sources, reading state in brackets)

- **Abstention.** SQuAD 2.0 (Rajpurkar, Jia & Liang, ACL 2018, P18-2124) [abstract via search]: systems "must not only answer questions when possible, but also determine when no answer is supported by the paragraph and abstain". A system with 86 % F1 on SQuAD 1.1 got 66 % F1 on 2.0. Our prefix removes the abstain option entirely: 102/103 and 103/103 facts written, including for random relations.
- **Type restriction.** RECENT (Lyu & Chen, Findings ACL 2021, 2021.findings-acl.34) [abstract via search]: entity types narrow the candidate relations for an entity pair, reported +6.9 F1 (GCN) and +4.4 F1 (SpanBERT) on TACRED. A later re-evaluation (arXiv 2305.09410) disputes the headline number (65.16 instead of 75.2). The direction (type constraints prune wrong relations) is the relevant part. The size is disputed.
- **Proposal (one paragraph, no run):**
  - For solver-named atoms, the check should test what the solver does not know, and stop testing what it already knows.
  - (a) Bind the subject by the chain, not by title. The atom's subject is the chain entity, so accept the fact if its object is grounded in the paragraph that was read. That addresses the 27 binding drops.
  - (b) Add a range-type test on the object for the relation: a place for place of death, a country for country of citizenship, a date for dates. The runtime's denote table (rt.den) or Wikidata types from the alias table could supply it. That addresses "Besucher", "Eldest" and "Welsh".
  - (c) Give the reader a way to abstain: a "none" continuation trained or accepted after the prefix.
  - Schätzung of the reach: at most the 29 dropped gold facts plus the 4 wrong-value losses. Many hop-1 atoms would still need a second round (66 atoms were still missing).
  - Any of this needs its own plan, measured alone against 658, and the user's yes. It is a proposal only.

## 6. Files

- Frozen: PLAN_Z1_pdr.md, pdr_items.py, pdr_score.py, test_pdr.py, z1_slot_pdr.sh. Pins: PLAN_Z1_pdr.sha256, DATA_Z1_pdr.sha256, ITEMS_Z1_pdr.sha256, expected_pdr.sha256.
- Post hoc: pdr_post.py (24275d69…), which writes ~/Dev/data/z1/pdr_mine/post.json (96a08d9d…).
- Data: ~/Dev/data/z1/pdr/ (items, reads, plan), ~/Dev/data/z1/pdr_mine/ (OUT.json, stdout.txt, post.json).

Sources: [P18-2124](https://aclanthology.org/P18-2124/), [2021.findings-acl.34](https://aclanthology.org/2021.findings-acl.34.bib), [arXiv 2305.09410](https://arxiv.org/pdf/2305.09410).
