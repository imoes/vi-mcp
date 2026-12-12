# RESULT Z1 lever A, stage 0: answer as English Wikidata label: **FALSIFIED** (10.12.2026, spent gate questions, CPU + public API)

- **Plan:** PLAN_Z1_wdlabel.md, frozen in 98cd6d54 (sha 1f721837…). Amended once, in §9 (83807ad5), after the resolver stopped on a transient API error and before any output was read. The amendment is client only: back-off on `cirrussearch-too-busy-error`, capped retries, and a 2 s pause. The coordinator checked both commits before each run.
- **Run:**
  - answers.json: 16:44Z, 658 asserted, sha 06fbda91….
  - Resolver: 16:44–16:49Z, stopped; resumed 16:51Z from the same cache, ended 19:09:39Z with exit 0.
  - Pins in `RUN_wdlabel.sha256` of the data directory: resolved.json c533ecb0…, cache.jsonl 2b4718f1… (1,392 responses), log.txt 93ba0e9a… (1,562 lines).
- **Count:** the coordinator ran `wd_stage0.py score` first: OUT.json 7eaced8b…. My recount gave a **byte-identical** file. I read the numbers only after the hashes matched.

## 1. The count (frozen bars)

| | right of 1,000 |
|---|---|
| before (A1 + OWN+A, S1 where N gives none) | 658 |
| after (each answer replaced by the resolver's label) | **648** |
| gains / losses / net | 4 / 14 / **−10** |

- **Bars:** PASS needs net ≥ +20 with losses ≤ 6; FALSIFIED is net ≤ +5. **The outcome is FALSIFIED.**
- **The prediction was wrong.** PLAN §5 had predicted about 100 replaced answers, about 30 gains and 8 losses (net about +22), and FALSIFIED as the least likely outcome. In fact 40 were replaced, 4 gained, 14 lost.
- **Gains by type:** inference 3, compositional 1.

## 2. The main finding is not the net: most answers already are the label

What the resolver did with the 1,000 answers:

| reason | right before | missed before | total |
|---|---|---|---|
| same label: the answer already is the English label of a type-fitting entity | 539 | 139 | **678** |
| no candidate: no hit whose label or alias equals the answer | 33 | 121 | 154 |
| skipped: empty answer, date, or date question | 58 | 66 | 124 |
| **replaced** | 26 | 14 | **40** |
| tie | 2 | 2 | 4 |

- 678 of the 1,000 answers already are today's English Wikidata label of a matching entity. Only 40 were replaced.
- Of the 342 misses, 139 are a label already and 121 have no candidate. A label lever cannot touch either group.
- **So most form misses are not a label problem.**
- **The hypothesis "gold = today's English Wikidata label" is not tested by this stage.** The mechanism check (PLAN §4) needs at least 10 replaced questions among the judge's form-only misses. It found 7, of which 4 are right after. So its verdict is *undetermined*, not "supported" and not "not supported".

## 3. Why 103 here and 97 in RESULT_Z1_miss_gate (not a contradiction)
- **103, the frozen definition used here** (wd_stage0.py, `score`): every one of the 342 A1 misses whose judge label is given = "same" and none of whose gold facts is labelled "other". That gives 103: 97 in the class gold and 6 in the class text.
- **97, the post-hoc count in RESULT_Z1_miss_gate.md §"post hoc":** the same condition, restricted to the 145 questions of the class gold.
- In the class text a fact is missing from the paragraphs, but the answer can still be the same thing as gold.
- Of the 103, the resolver found no candidate for 73, the same label for 22, a tie for 1, and replaced 7.

## 4. The 14 losses and 4 gains, read by hand
All 14 losses are in the frozen sample of 20, so it covers them all. The answer_id check below is **post hoc** and reads gold.

| loss | n | gold entity (answer_id) among the candidates |
|---|---|---|
| **wrong entity**: "British" → "Welsh" (Q9309, a candidate whose alias matched "British") | 6 | no (gold Q145 or Q174193) |
| wrong entity: "Panamanian" → "Liga Panameña de Fútbol" | 1 | no |
| wrong entity: "Taichang" → "He Mian" (5 hits, one human passed) | 1 | no |
| wrong entity: "Sir Thomas Hervey" → "Thomas Hervey" (another person of that name) | 1 | no |
| **right entity, today's label differs from gold**: John I, Duke of Brabant → John the Victorious; Mariniana → Egnatia Mariniana; Louis, Count of Évreux → Louis of Evreux; Chantal de Chevron-Villette → Princess Chantal, Duchess of Castro; Sancho IV of Castile → Sancho IV of León and Castile | 5 | yes |

- **All 4 gains are the right entity:** Pandit Shankar Ghosh → Shankar Ghosh; Richard I, Duke of Normandy → Richard I of Normandy (twice); Mary of Great Britain → Princess Mary of Great Britain.
- So among replacements that hit the right entity, today's label equals gold in 4 and differs in 5 (post hoc, n = 9).
- The rest of the losses come from the coarse type table (PLAN §7): a nationality question accepts any non-human entity, so a language item can match a demonym.

## 5. Where the gold string comes from (research after the result, primary source)
Ho et al. 2020, "Constructing A Multi-hop QA Dataset for Comprehensive Evaluation of Reasoning Steps" (COLING; arXiv 2011.01060, full text read 10.12.2026), §2.1 and §3.2:
- Task definition: "find an answer A (a textual span in D) for Q".
- §3.2: "Because our dataset is a span extraction dataset, the answer is extracted from the Wikipedia article of each entity … The requirement here is that the value o1 must appear in the Wikipedia article for the entity e1."
- For bridge questions: "The span extraction answer requirement is that p1 must mention e2."
- **The paper does not say which name of the entity becomes the span.** The README of the released data (github.com/Alab-NII/2wikimultihop) adds `answer_id` and `id_aliases.json` "due to the multiple names of an entity in Wikidata".

**Post hoc check on these questions (wd_post.py, output sha c7e3f1a8…; first run 2da72e3e… had the same numbers under a wrong label, see the correction below):**
- The gold string stands in the **2 gold paragraphs the reader saw** for 652 of the 658 right questions and 332 of the 342 misses.
  - *Correction 10.12.2026:* the first version said "the question's 10 paragraphs". The gate items hold only the 2 gold paragraphs (qread_rows.py `items`; all 1,000 items have 2). The numbers are unchanged.
- For the 103 form-only misses: gold in 102, the system's answer in 100. **Both forms are spans of the text**; the system picked another mention of the same entity.
- 12 seeded examples (seed "z1-wdlabel-post-2026-12-10"; the sentence was searched in the 2Wiki context, all ten paragraphs): in 11 of them, gold is the mention in the sentence that states the relation, with or without a title.
  - Gold has the title in 5: "Duke Henry of Mecklenburg-Schwerin", "Captain David Alexander Grant", "Christian August of Holstein-Gottorp, Prince of Eutin", "Princess Madeleine, Duchess of Hälsingland and Gästrikland", "Francis I, Holy Roman Emperor".
  - Gold lacks the title in 3: "Alexander III of Russia" (text "Tsar Alexander III of Russia"), "Beltrán de la Cueva, 1st Duke of Alburquerque" (text "Don …"), "Maria Feodorovna" (text "Empress Maria Feodorovna of Russia").
  - The 12th is another name: gold "Guru Ram Das" for the system's "Bhai Jetha", the same person ("Bhai Jetha, who later became Guru Ram Das").
- **Hypothesis, not tested:** the generator took the mention of e2 in p1 that matched one of e2's Wikidata names of the 2019 dump. Then gold is a span *and* a 2019 name, and both conditions are needed. That fits the 4/5 split in §4, since today's label is not the 2019 name that matched.

## 6. Consequence
- Lever A is closed as frozen: FALSIFIED.
- **Both code levers on the answer form are closed now:**
  - choosing the form from the paragraph (RESULT_Z1_form.md, dropped 08.12.);
  - the Wikidata label (this result).
- The 132 form-only misses stay as a known limit of the official alias EM for this system. They are not counted as fixable by code.
- Following the miss ranking, the next lever is read_reader, the 72 facts N did not read: lever B, ask hop 2 again with the bound name. It needs a slot on the RTX 3070, which is booked until 12.12.2026 08:00Z.

## 7. Limits
- One system, on 1,000 spent questions used several times. This stage only selects; nothing here is a claim for fresh data.
- Today's Wikidata, not the 2019 dump. The type table is coarse (PLAN §7).
- §§3–5 are post hoc and exploratory. The answer_id check and the 12 examples read gold, after the count.

## Files
| file | sha256 / role |
|---|---|
| PLAN_Z1_wdlabel.md | 593e01d2… (after amendment 1) |
| wd_resolve.py, wd_stage0.py, test_wd_resolve.py | frozen code (pins in PLAN_Z1_wdlabel.sha256) |
| wd_post.py | post-hoc analysis of this result (new, decides nothing) |
| data: wdlabel/resolved.json, cache.jsonl, log.txt | c533ecb0…, 2b4718f1…, 93ba0e9a… |
| data: wdlabel_mine/OUT.json, wdlabel_coord/OUT.json | 7eaced8bf55b97dd0a27ff8042843e6878ff0f3f229b463f5f9f04124e5f2285 (both) |
| data: wdlabel_mine/post.txt | c7e3f1a80752fd7477de09368fe47f4303a8d66bb8a400da20402fb113408712 (labels corrected; first run 2da72e3e…, same numbers) |
