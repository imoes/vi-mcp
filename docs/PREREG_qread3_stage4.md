# qread3, stage 4: does a mechanical clause split bring Qwen3-1.7B to the bar on the other family's text? — pre-registration (FROZEN)

**FROZEN 2026-12-13 (time in the freeze commit, from `date -u`), before any W text of this stage was written and before any reader call.**
Pins: `PREREG_qread3_stage4.sha256` (this file, the splitter and every program the run and the scorer import).

History: draft 60360323 (start 09:26:37Z, `date -u`); the coordinator checked it after 09:27Z and accepted the design for building, with two
required changes, both made in 751e93f7: the decision table covers every case, and strict and lenient exactness are computed side by side.

What ran before the freeze, and nothing else:
- the splitter on stage 2's spent W and T texts (development) and on stage 3's T texts (identity check);
- `make_worlds_s4.py`, once, into a scratch directory (§ Material, dry run);
- the tests, on synthetic texts, synthetic answers and a mock server. Stage 3's W texts were not read: the replay path is tested on synthetic
  stand-ins.

No writer saw a world of this stage, no reader was asked, and the splitter has not been run on stage 3's W texts or on any new W text.

**One look at stage 3's W text, stated:** before writing any rule, while checking the file format, I printed the first 1,500 bytes of stage 3's
`texts_W.jsonl` (the first text and part of the second). Nothing else of stage 3's W texts was read for this stage.

**Changes to the splitter after draft 60360323:** two, both before the freeze, neither from new data:
- an identifier followed by a comma ("doc_a, a web source, …") was capitalised at the start of a piece; it no longer is (found by the
  dev set's lost-fact count after the rewrite that added the rule trace);
- G1 now also counts the right side's own words (at least 2) before a copied subject. A synthetic test sentence ending in "was found and
  checked" was split into "… was found." and "Statement s1 checked." (found by a synthetic test).
On stage 2's W texts the dev numbers below are unchanged by both.

**The user's decision:** "5b", relayed by the coordinator (received just before 09:19:44Z, `date -u` on the coordinator's side). Its content,
in the coordinator's words: "a mechanical clause split, tested on Qwen3-1.7B. The 0.6B trained reader (a) comes only if (b) falls short."

## Question

Stage 3 (RESULTS_qread3s3, 4076bf50; prereg be54a443 with amendment 29bb3fbe) found that untrained Qwen3-1.7B reads one sentence per call
(arm S) perfectly on code-rendered text and fails on the other family's text:

| 1.7B, arm S, stage 3 | W L10 + L20 | W L40 | T L10 + L20 | T L40 |
|---|---|---|---|---|
| exact items | **76/159** (bar 136) | **2/79** (bar 68) | 160/160 | 80/80 |

1.7B with S, W sentences exact by the number of facts in the sentence (stage 3, scorer output 61db115c…):

| Rung | 1 fact | 2 facts | 3 facts | Facts left out / too many |
|---|---|---|---|---|
| L10 | 142/142 | 289/310 (93.2 %) | 13/20 (65 %) | 34 / 6 |
| L20 | 146/147 | 525/595 (88.2 %) | 51/85 (60.0 %) | 120 / 12 |
| L40 | 111/112 | 801/951 (84.2 %) | 209/366 (57.1 %) | 335 / 33 |

One-fact W sentences were 399/401. The errors sit in the sentences with two or three facts, and they are mostly facts left out. Stage 3 called
this a finding, not an explanation.

**Question:** if code first splits each W sentence into clauses that stand alone, and 1.7B reads each clause in its own call, does 1.7B then
reach the bar on W?

**Hypothesis (from stage 3's finding, stated so that it can fail):** 1.7B fails on W because one call must yield two or three facts, not
because of the other family's wording. If that is right, the sentences the splitter turns into one-fact pieces should be read about as well as
one-fact W sentences (399/401 in stage 3).

## The splitter

**Pure code, no model, no access to the facts.** `split(text)` returns the pieces of one sentence. A sentence the rules cannot split safely
stays one piece, unchanged. No word is invented. The only changes are:
- a copied subject;
- a statement name in place of "it" or "its";
- a capital letter (never on an identifier) and a final period.

**Rules**, applied to the sentence without its final period:

| Rule | What it does |
|---|---|
| R1 | split at "; " |
| R2 | split at the clause connectors ", and ", ", while ", ", whereas ", ", but ", and at the commas of a list "A, B, and C" |
| R3 | split at a bare " and " when the right side starts with a verb-like word (a verb phrase that lost its subject) or with a determiner (a clause with its own subject) |
| R4 | split at ", which " when the word before it is a statement name; "which" becomes that name |
| R5 | subject copy: a right side that starts with a verb-like word gets the left clause's words up to and including its first identifier, if that is at most 4 words ("y made s3 and supplied evidence …" → "y supplied evidence …"). If the right side's first word occurs in the left clause, the left clause's words before it are copied instead (head repetition) |
| R6 | pronoun: in a piece that names no statement, "it" and "its" become the last statement name before the piece |

**Guards.** A split is kept only if all of these hold:

| Guard | Condition |
|---|---|
| G1 | each side has at least 3 words, and the right side has at least 2 words of its own before a copied subject ("was found and checked" stays one: a participle is not a clause; "and remains unreviewed" is split) |
| G2 | each side names a statement, or holds a pronoun that R6 can resolve |
| G3 | a right side that starts with a preposition is never split off ("evidence for s2 from fam_a and for s3 from fam_c" stays one piece) |
| G4 | a right side that needs a subject (R5) and finds none is not split off |
| G5 | a right side that starts with "the / its / a passage" and names no source is not split off. This is domain-specific: in the definition of `verified`, "checked against R **and** the passage stating it was found" is one fact |

**What the splitter does not do:** it does not distribute coordinated noun phrases. "w and z each provide evidence for s2 from fam_b", "from
both fam_a and fam_b", "both for and against" and "the rag sources doc_b and url_b both speak against s3" stay one piece with two facts. That
would be a rewrite, not a clause split. Those sentences are a named class of their own (below).

**Development (in-sample, spent data).** The rules were written and adjusted on stage 2's 240 W texts only (`qread3s2/texts/texts_W.jsonl`,
sha256 060632db…). That set had the same writer, prompt and code check as stage 3. The frozen splitter (sha256 ef9fe91e…) gives on that set:

| Rung | 1 fact: split | 2 facts: fully split | 3 facts: fully split | Facts lost by the split |
|---|---|---|---|---|
| L10 | 0 of 137 | 254 of 330 | 6 of 12 | 0 |
| L20 | 0 of 156 | 493 of 589 | 52 of 85 | 0 |
| L40 | 0 of 128 | 797 of 964 | 223 of 366 | 2 (one sentence) |

- **"Fully split"**, decided by code from the gold facts, without a model:
  - as many pieces as facts;
  - every fact's names (statement, instance, origin, source) all inside one piece;
  - every piece holding the names of at least one fact.
- **"Lost":** a fact whose names lie in no single piece. No reader can recover it from one piece. The one case is a fronted "From fam_a, …,
  while v and w each …".
- **Stage 2's T texts:** 0 of 5,576 sentences are changed. So the splitter is the identity on code-rendered text, and T is not read in this
  stage (§ What stage 4 cannot show).
- **The splitter is frozen by sha256 at the freeze.** After the freeze, no rule changes. These dev numbers are in-sample and decide nothing.

## Material

**New W texts on a new draw (primary), and stage 3's W texts (replay, deciding nothing).**

Why new texts decide:
1. **The rules came from W text.** I built them on stage 2's texts and have not run them on stage 3's. But stage 3's W texts are the ones whose
   failures produced this hypothesis. Rules tested on them would test the design on the data that suggested it.
2. **A fresh draw is cheap.** In stage 3, writing W took 18 minutes (12:49:46Z–13:07:41Z) and the audit about 4 minutes of four subagents
   (RECORD_qread3s3_texts).
3. **The control runs on the same texts in the same run** (arm S below), so the baseline does not have to come from another run.

Why stage 3's texts are read too: they link this stage to the coordinator's baseline numbers (76/159, 2/79 and the fact-class table above)
without a second assumption. On them, the stage-3 S answers already exist. Only the pieces are new calls, plus 40 S repeats that check that
this run's server reproduces stage 3's S answers byte for byte.

**Worlds:**
- `s2_common.worlds` with a new seed, **51215**, the same three rungs (L10 8–12 facts, L20 18–22, L40 36–44) and 80 worlds per rung.
- Excluded: any world whose facts equal an item of V, T, M, N, P, a stage 2 world or a stage 3 world.
- Ids `s4:<rung>:<n>`, renamed before anything is rendered (as in stage 3). The gold path is `philosophy_train.verdict`.
- **Dry run before the freeze** (`make_worlds_s4.py` into a scratch directory, 2026-12-13 09:32:16Z–09:32:17Z, exit 0):
  - 240 worlds; 0 excluded, 0 repeated, 0 failed verdicts; 998 keys excluded (758 as in stage 3, plus stage 3's 240);
  - facts per world L10 8–12, L20 18–22, L40 36–44; statements L10 2–3, L20 3–4, L40 5–7;
  - T rendered in memory: the splitter leaves all 5,628 sentences unchanged;
  - sha256: worlds 99a600d4fd5844bc…, prompts dccabdb9e3605611….
  No model saw them. **The frozen run must reproduce these two sha256**, and the tests check the seeded redraw.

**Writer W:** OpenAI `gpt-6.1-sol` through the Codex CLI 0.169.0, stage 2's `write_w_s2.py` unchanged (command, prompt, code check, at most
three attempts). **The coordinator confirmed** (2026-12-13, after 09:27Z) that the user's Codex decision of 10.12 covers this draw: synthetic
qread3 test worlds, the same isolated command and the same model, as carried over in stage 3. The coordinator names the new draw to the user. The CLI version is read again before the
draw and recorded.

**Audit:** stage 2's `AUDIT_PROMPT`, Claude subagents, each in its own empty directory, and stage 2's exclusion and 20 % measurability rules.

**No T writer.** T would be rendered by code, but it is not read. The splitter leaves it unchanged, so on T the split arm would be the S arm.

## Reader and server

- **Qwen3-1.7B only**, the Q8_0 GGUF pinned in stage 2 (revision 90862c4b…, sha256 061b54da…), in its own container from stage 2's image
  (`server-cuda-b12973`, image id aeea46f3…).
- All layers on the GPU, `--jinja`, `-c 24576 -np 4`.
- Build, model id and slot count are read before the run, pinned in the run command and checked at the start and end of every block.
- **The request is stage 3's S call, unchanged:** temperature 0, seed 0, thinking off, `cache_prompt` false, the GBNF grammar for one line,
  one request at a time, and no token cap.
- **The prompt head is stage 3's o0:** the system text with the SEVERAL sentence and the five Claude-written examples in stage 2's order. A
  piece is sent exactly like a sentence in S: `Situation:\n[1] <piece>\n<question>`. The grammar allows "unknown" for a piece without a fact.
- **4B is not run.** The question is about 1.7B. Whether splitting costs 4B anything (stage 3: 2716/2728 W sentences with S) is not asked.

## Arms

| Arm | Unit per call | Calls | On which texts |
|---|---|---|---|
| **S** (control, the unsplit text) | one W sentence, as `[1]` | one per sentence | new W; stage 3 W only as 40 repeats |
| **P** (split) | one piece, as `[1]` | one per piece of a sentence the splitter splits; an unsplit sentence uses its S call (like C's o0 in stage 3) | new W and stage 3 W |

**Assembly of P:**
- A sentence's line is the multiset sum of its pieces' atoms. "unknown" adds nothing. If every piece says "unknown", the line is "unknown".
- **Duplicates.** Within one sentence's line, an atom written more than once is kept once, and the extra copies are counted (Aharoni &
  Goldberg's "repeated" class, 1805.01035 §5). For P the copies usually come from two pieces of the same sentence; the same rule applies to S's
  lines. Gold never repeats a fact within a world (`s2_common.draw`), so removing an exact duplicate can never turn a wrong line right by adding
  a fact.
- **Two readings of exactness (the coordinator's point 2):**
  - **lenient**, with the duplicate removal above, is the **reading of record**;
  - **strict**, without it, is stage 3's reading (stage 3's baseline numbers are strict).
  - E1, E2 and falsifier 2 are computed under both. If strict would reverse a decision, both are reported, and the verdict says so in its
    first line.
  - Counted per arm: items exact only under lenient (exact only because a duplicate was removed), and sentences likewise.
- The lines are joined by `s3_common.assemble` and scored by stage 2's `item()`, unchanged.

**The pieces of an unsplit sentence are S's call itself.** So on unsplit sentences P equals S by construction. The scorer refuses (exit 7) if
they differ.

## Measures, bars and decisions

**Exact item** and **right verdict** as in stages 1–3 (stage 2's `item()`). Deciding items are the new W worlds that pass the code check and
the audit.

| Cell (new W) | n | Bar "reads" | "Fails" |
|---|---|---|---|
| W L10 + L20 | n_deciding ≤ 160 | ≥ ⌈0.85 n_deciding⌉ | < 0.50 n_deciding |
| W L40 | n_deciding ≤ 80 | ≥ ⌈0.85 n_deciding⌉ | < 0.50 n_deciding |

These are stage 3's W bars, with stage 3's "not measurable" rule (more than 20 % of a rung's 80 worlds excluded) and its "undetermined" rule
(n_deciding < 40, bar not lowered).

### E1, decides: does splitting help?

- P against S, exact McNemar on all deciding new W items (about 238), two-sided, α 0.05. One test, so no correction.
- **"Splitting helps"** if p < 0.05 and P has more exact items. **"Splitting hurts"** if p < 0.05 the other way. Otherwise **"no difference
  shown".**

### E2, decides: does 1.7B read W with P?

**"1.7B reads W with P"** if both W cells read. "Undetermined" and "not measurable" as in stage 3.

**S's own E2 on the new draw** (both W cells, the same bars) is computed as well. It decides no step by itself, but it names whether stage 3's gap
reproduced: **"the gap reproduced"** if S does not read W on the new draw, **"the gap did not reproduce"** if S reads W, and "undetermined" or
"not measurable" as for P.

**Every combination of E1 and P's E2 has a named reading** (the coordinator's point 1):

| E1 | E2 for P | Reading | Next step |
|---|---|---|---|
| helps | reads | the 1.7B gap on W was the number of facts per call (if S reads the new draw as well: "the gap did not reproduce, and splitting still adds items") | the user's decision; (a), the trained 0.6B reader, is not needed for this gap |
| helps | does not read | splitting helps, but not enough | report the per-sentence rate reached against ≈ 0.992 (W L40) and ≈ 0.981 (W L10 + L20) from stage 3; by the user's 5b, (a) comes next, with its own prereg |
| helps | undetermined or not measurable | splitting helps; whether it reaches the bar cannot be decided on this draw (too few deciding W worlds) | report the rates as above; the user decides between a new draw and (a); no new run without a prereg |
| no difference shown | reads | P reads W, but not shown to be better than S. If S reads too: "the gap did not reproduce on the new draw", so this draw cannot say whether splitting is needed. If S does not read: "P reads and S does not, but the difference is not shown" | the user's decision |
| no difference shown | does not read | **falsified:** splitting does not help 1.7B on W | (a) comes next, with its own prereg |
| no difference shown | undetermined or not measurable | no help shown, and the bar cannot be decided | (a) comes next; the undecided bar is named in the report |
| hurts | reads | splitting costs items, yet P still reads; then S reads as well, so "the gap did not reproduce", and splitting is not adopted | the user's decision |
| hurts | does not read | **falsified, and harmful:** splitting makes 1.7B worse on W | (a) comes next, with its own prereg |
| hurts | undetermined or not measurable | harmful; the bar cannot be decided | (a) comes next; the undecided bar is named in the report |

### The falsifiers

1. **Main (E1):** "no difference shown" or "hurts" means that splitting does not help.
2. **Mechanism (fixed before any call):** take the "fully split" class of the new W sentences, decided by code before the run. If P's exact
   sentences there are **not more than** S's exact sentences on the same sentences, the hypothesis is false. The failure is then not the number
   of facts per call. This is a plain count, with no test, so that a null cannot hide behind a p value.
3. **Mechanism, the other side:** if P on fully split two-fact sentences stays clearly below one-fact W sentences in the same run (below 95 %
   while one-fact sentences are at or above 99 %), then splitting removed the count but not the problem. That points to the wording of the
   pieces. It is reported and decides nothing.

### Reported, deciding nothing

- **Per class of sentence** (1, 2, 3 facts × fully split / partly split / not split / lost), per rung and arm: sentences exact, facts left out,
  facts too many, duplicates removed.
- **Per rule that fired** (R1–R6): P's and S's exact sentences among the sentences where that rule fired. 1906.01038, Table 9, found split
  accuracy to vary strongly by construction.
- **The rung gradient.** Stage 3's two-fact rate fell from 93.2 to 84.2 % between L10 and L40. Does it remain within fully split sentences?
- **Per-sentence rates** against stage 3's estimated needs (≈ 0.981 and ≈ 0.992).
- **Strict exactness** (no duplicate removal), both arms, every table; and the items and sentences exact only under lenient.
- **The replay on stage 3's W texts:** P against stage 3's S answers, the same tables as above, and the 40 repeats (byte-identical expected;
  a difference is reported and decides nothing).
- **The splitter's own account** on the new W texts and on stage 3's W texts, computed before the first call and written into the run record:
  pieces per sentence, fully split / partly split / not split / lost, per rung and number of facts.

## Predictions (author's, before any data; estimates)

- E1 "splitting helps": 80 %.
- 1.7B reads W L10 + L20 with P: 30 %. Reads W L40 with P: 5 %. Reads W (both cells): 5 %.
- On fully split two-fact sentences, P ≥ 97 % exact: 55 %.
- The rung gradient disappears within fully split sentences (L10 and L40 within 2 points): 40 %.
- Basis:
  - one-fact W sentences 399/401 in stage 3;
  - about a fifth of the multi-fact sentences stays unsplit or only partly split (dev: 336 of 1,883 two-fact and 182 of 463 three-fact sentences
    are not fully split), and 1.7B reads those as in stage 3;
  - W L40 needs about 0.992 per sentence.

## Cost

| Block | Calls (estimate from the dev ratio: 4,289 new piece calls per 2,767 W sentences) |
|---|---|
| S on new W | ≈ 2,770 |
| P on new W (pieces of split sentences only) | ≈ 4,300 |
| P on stage 3 W | ≈ 4,300 (counted exactly before the run) |
| R: 40 S repeats of stage 3, then 40 of new S | 80 |
| Pilot: stage 1's four situations and 10 P calls on stage 2's spent W texts | 14 |
| **Total** | **≈ 11,460** |

- **Wall time:** stage 3 measured 0.43 s per S call for 1.7B. That gives about 1.4 h. The piece calls are shorter, so this is an upper estimate.
- **Host:** the RTX 3070, in a slot from the coordinator. Smoke tests count against the slot too.
- **Container log:** saved under `~/Dev/data/qread3s4/` before any `docker rm`, then grepped with stage 3's pattern (the rule after stage 3's
  deviation).
- **Writing W:** about 20 minutes of Codex CLI. **Audit:** four Claude subagents.

## Programs (pinned at the freeze; all CPU, no model call)

All in `research/philosophy/qread3s4/`, written before the freeze:

| Program | What it does |
|---|---|
| `split_s4.py` | the splitter (above); frozen by sha256 |
| `s4_common.py` | seeds, blocks, the piece calls, the assembly with duplicate removal, the class of each sentence |
| `make_worlds_s4.py` | the draw (seed 51215) with the exclusions, the writer prompts; T rendered only to check that the splitter leaves it unchanged |
| `make_calls_s4.py` | one call file: pilot, S.W.<rung>, P.W.<rung>, P.W3.<rung> (stage 3's texts), R3 (40 of stage 3's S calls again), R (40 new S calls again); it prints the splitter's account on the new and on stage 3's W texts |
| `run_s4.py` | a thin wrapper around stage 1's runner, as `run_s3.py` |
| `score_s4.py` | the assembly under both readings, `item()` for every item, E1, E2 for P and S, the falsifiers, the named reading of the decision table, the strict reversals, the classes, the rules, the replay and the repeats; refuses missing inputs (exit 5), stage 3 inputs or a call file not their pin (exit 3), incomplete blocks (exit 6), and pieces that are not the splitter's, a missing piece answer or a P line that differs from S on an unsplit sentence (exit 7) |
| `test_s4.py` | tests (below) |

**Tests:** `test_s4.py`, **68 checks, all passed before the freeze** (2026-12-13). Among them:
- the splitter on 18 hand-written cases covering every rule and guard, and on the dev set's numbers above;
- the identity on stage 2's and stage 3's T sentences (no T sentence changes);
- no piece contains a word that is not in its sentence, apart from the copied subject, the statement name for a pronoun, a capital letter and
  the period;
- the seeded redraw and the exclusions;
- the call file: counts, heads (o0), one-line grammars, unique ids, the reuse of S for unsplit sentences;
- the runner against a mock server, as in stage 3;
- the scorer on synthetic runs:
  - a perfect reader;
  - a reader that drops the second fact of every two-fact sentence: S is wrong, and P is right on fully split sentences;
  - a reader that repeats an atom on two pieces: the duplicate is removed and counted;
  - a reader whose pieces all say "unknown": "falsified, and harmful";
  - all 36 combinations of E1, P's E2 and S's E2 have a named reading;
  - every refusal.

## Run

**Order:**
1. Done: the coordinator checked the draft; the programs and tests were written, the dry run made, and this version frozen with the pins.
2. The coordinator checks the frozen version.
3. `make_worlds_s4.py` reproduces the dry run's sha256.
4. W is written, then the audit runs.
5. The splitter's account on the new W and on stage 3's W goes into the run record, before any call.
6. `make_calls_s4.py`, then the run record with every sha256.
7. A 3070 slot from the coordinator, the pilot, the run.
8. Scoring. The coordinator scores first, as in stages 2 and 3.

**Rules from stages 2 and 3, unchanged:** void attempts, at most three attempts per block, a void block stops the run, and the coordinator's go
before a restart.

## What stage 4 cannot show

- **Noun-phrase coordination.** It is not split, so those sentences keep two or three facts per call. Whether distributing them would help is a
  further rewrite, not tested.
- **One writer.** The rules were developed on one writer's style (`gpt-6.1-sol`) and are tested on the same writer. Another writer's
  constructions may escape them.
- **The closed format.** Guards G2 and G5 use the format: every fact names its statement, and `verified` is defined as a conjunction. Real text
  has neither.
- **Whether a reader would need the split.** A parser for this closed vocabulary could replace the reader altogether. That is not the question.
  The question is whether a small reader reads once each call carries one fact.
- **4B, T, voting and trained readers** are not run.

## Literature

From the VI (insight a2978ebe, primary PDFs read 2026-12-02, quotes checked with grep):
- **Split and Rephrase** (Narayan et al. 1707.06971, §3.2) defines a split as a partition of meaning: the pieces' meanings form a disjoint union.
- **Aharoni & Goldberg** (1805.01035, §1/§5, Table 7) count unsupported, repeated and missing facts as error classes. Here, "repeated" is the
  duplicate count and "missing" is facts lost by the split plus facts left out.
- **BiSECT** (Kim et al. 2109.05006, §3.3) treats "conjunction with subject" as a regular split category, so a syntactic clause rule splits
  coordinations too. Here, guard G2 needs a statement on both sides.
- **CORE** (Jiang et al. 2407.03572): decompose-then-verify scores "can be manipulated by adding obvious or repetitive subclaims". That is why
  the duplicates here are counted and not silently merged.
- **kit40 C5** (vi-mcp-sr RESULTS_kit40_c5.md, a01e2cb6): in an earlier project run, a split at "; " and ", and" removed every omission of
  that class. On one-fact ", and" sentences, the reader then repeated the same atom on both piece lines. The splitter here does not split
  one-fact sentences (0 of 421 in the dev set), and duplicates are removed and counted.

**Rule-based splitting, and splitting before extraction.** A subagent read these from the arXiv PDFs (`pdftotext`) on 2026-12-13 (report
about 09:40Z). I checked the Table 1–3 rows of 2604.02866 and the key numbers of 1906.01038 and 2509.17289 in the downloaded text.
- **Niklaus, Cetto, Freitas, Handschuh 2019, "Transforming Complex Sentences into a Semantic Hierarchy"** (ACL 2019, 1906.01038):
  - 35 hand-crafted rules over parse trees (Table 1).
  - Table 9, about 100 Wikipedia sentences per construction (fired / correct):
    - coordinate clauses 93.8 / 99.1 %;
    - coordinate verb phrases 85.3 / 89.2 %;
    - non-defining relative clauses 88.9 / 70.8 %;
    - coordinate noun phrases 48.7 / 82.1 %;
    - total over 1,165 sentences 81.1 / 82.0 %.
  - Table 10, errors: missing parts 37 %, wrong referent 20 %.
  - Table 5: with the split in front, Open IE systems change by −20 % to +597 % (relative; recall drops for ClausIE −20 % and OpenIE-4 −1 %).
  - **Relevance here:** clause coordination is the construction rules split most reliably. Relative clauses and referents are where rules
    err. So the scorer reports results **per rule that fired** (§ Reported).
- **DisSim** (Niklaus et al. 2019, 1909.12140): the same 35 rules as a framework; no split accuracy of its own (it refers to 1906.01038).
- **Graphene** (Cetto et al. 2018, 1807.11276, §4.2): with the split in front, Open IE area under the curve changes by −18 % to +63 % depending
  on the system. The effect sizes depend on the matching function (1906.01038, footnote 8).
- **Pommeret et al., "LLM-based Atomic Propositions Help Weak Extractors"** (2604.02866). This is the closest design: the propositions come
  from a model (Qwen3-32B distilled into Qwen3-0.6B), and untrained Qwen3-0.6B and Qwen3-4B extract from them.
  - Table 1, SMiLER macro average, accuracy direct → propositions: 0.6B 30.8 → 38.9, 4B 75.7 → 65.5. Entity recall drops to 82.9.
  - Table 2, DocRED F1, sentence → proposition: 0.6B 12.1 → 10.6, 4B 19.5 → 14.9.
  - Table 3, CaRB F1: 0.6B 12.4 → 15.2, 4B 38.7 → 33.2.
  - **So splitting helped the weaker reader on some benchmarks and hurt the stronger reader on all three.** Their split loses entities. Here
    the splitter keeps every identifier by guard, and the loss is counted before the run (2 facts in the dev set). Their "union" fallback
    (Table 3) is not an arm here, because a union of two readings cannot be scored as one exact line.
- **CoDe-KG** (Anuyah et al. 2509.17289, Table 11): LLM decomposition in front of extraction, 398 gold triples from PubMed. F1 is 92.4 with the
  decomposition and 57.2 without it (recall 92.9 against 46.2). The extractor of the ablation is not named in the table.
- **None of these papers** splits by rules in front of a reader of 1.7B, works on synthetic sentences, or measures the splitter's errors apart
  from the reader's. Here the splitter's account is fixed by code before any call.
