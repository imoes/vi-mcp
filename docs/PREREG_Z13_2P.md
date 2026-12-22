# PREREG Z13-2P — the same items, asked in other words

**Status: FROZEN 29.11.2026 (v3 plus the inputs of the arms and the user decisions at the freeze; sha256 in docs/PREREG_Z13_2P.sha256). The user approved the test run (§9).**

v3 (29.11.2026) makes four changes:
- The large-model arms run on the 35B, with a 35B template baseline (§5).
- The writer gets a banned-word list, a protocol change made in the calibration (§4).
- The development pilot is done; its results and the values it fixed are in §4a.
- New limits are named (§6a, §7), and the resources are recomputed (§8).

v2 (29.11.2026) added the
coordinator's review points: a development pilot before the freeze (§4a), T1's denominator and an overall exclusion bound (§6),
the validity rules (§6a), T2's falsification point (§6), subagent cost (§8) and a hard stop (§8). It is a separate prereg after
Z13-2's freeze, on Z13-2's frozen items, and it adds no hypothesis to Z13-2 (user decision 28.11.2026, relayed: "Grenze benennen +
später Paraphrase-Arm (Empfohlen)").

## 1 Question

Z13-2 asks every question in one of 42 template sentences. The generator copies each goal constant into the question verbatim
(development: 246 of 246), so the translating arms only choose a predicate and copy names (PREREG_Z13_2 §10; post-hoc literalness
audit `literal_audit.json` 76ba626b…5c2f). **How much of the rule path's advantage survives when the same items are asked in words
that do not read the goal atom aloud?** Two parts:
- **Translation:** how often S (27B) and S_small (4B) still produce the gold goal atom.
- **End to end:** does S still beat R_f (H1) on the paraphrased items? R_f reads the same paraphrased question.

## 2 What the literature says, and what it does not (read in full on 28.11.2026)

- **RuleTaker (Clark et al., 2002.05867, §4.4, Table 5).**
  - Method: crowdworkers rewrote the *theories* (facts and rules) into ParaRules. "Rephrasings were automatically checked to make sure
    that all the key attributes were mentioned (and no others included), and rejected otherwise". Train, dev and test use different
    template partitions.
  - Result: a RoBERTa trained only on templated English scored 66.6 % zero-shot on ParaRules vs 99.2 % on its own DMax test. Trained
    with ParaRules, it reached 98.8 %.
  - Limits for us: the questions stay generated, and the model is a fine-tuned classifier. Their check *requires* the key words; our
    check (§4) does the opposite.
- **CLUTRR (Sinha et al., 1908.06177, §3.3–3.5, §4, App. 1.6, Tables 3–4).**
  - Method: AMT workers turn the given facts into a story. They must mention every fact and must not mention the implied target fact.
    A second set of workers peer-reviews each story (good/bad: grammatical, mentions the facts, does not reveal the implied fact).
    79 % passed with all reviewers agreeing.
  - Diversity: paraphrases of one clause share little wording (unigram Jaccard 0.201, bigram 0.0385). 20 % of the paraphrases are
    held out for test.
  - The query itself is not put into words (a K-way classification), "to avoid the pitfall of revealing information about the
    answer in the question".
  - Averages over the noise settings: BiLSTM-Attention 0.47 with crowd paraphrases (App. Table 3) vs 0.83 with bAbI-style toy
    placeholders (App. Table 4); BERT 0.23 vs 0.58; the graph model (symbolic input) 0.82 in both.
  - All of these models are trained on the task. BERT is the only pretrained one, and only the BiLSTM gap is the "0.47 vs 0.83" cited
    in the request.
- **FLD (Morishita et al., 2308.07336, §7.2, Table 8, App. F.1, G).**
  - Setup: a prover is trained on a corpus with *less* linguistic diversity ("one natural language template for each logical
    statement and limited vocabulary (sized 100)") or with *more* ("up to five templates", vocabulary 5000). It is then transferred to
    other corpora.
  - Result: average few-shot proof accuracy RT 61.6 vs RT.PR 61.8, and FLD.2 70.4 vs FLD.3 70.7. The authors conclude "LMs are
    self-sufficient on the linguistic aspect". Difficulty comes from proof depth and the variety of deduction rules (§7.1), complex
    formulas (§7.3) and distractors (§7.4).
  - **This does not support "difficulty comes from the distance between the text and the formal form"** for pretrained models.
    It corrects the framing under which this arm was requested, where FLD was cited as pointing the same way; it points the other way.
- **What none of the three measures:** a prompted, not fine-tuned, language model turning a *question* into a goal atom under a
  grammar. The two gaps (RuleTaker, CLUTRR) are for models trained on templated or toy text; FLD's null result is for models
  trained on its corpora. So the size of a paraphrase drop for our arms is open; its direction is the only safe expectation.

## 3 Items

- Z13-2's frozen items. Z13-2's test was scored on 28.11.2026 (`test_score.json` f4c24ad2…29a2), and the coordinator recounted
  it byte-identical on 29.11.2026. Test: 490 items (absence 46, consistency 94, containers 100, guests 52,
  stopped 52, > 2 hops 100, set 46). Development: 193 items.
- Item id, goal and reference are unchanged; only the question text is new. The writer never sees a reference (§4).
- **Two levels per item:**
  - **P1, predicate in other words.** The entity names stay verbatim. The question contains no word of the predicate and no word
    sequence of any template.
  - **P2, P1 plus a surface variant of every name** (the fully qualified name, upper case, or the name inside a longer phrase). Each
    variant must still resolve to exactly one entity under a fixed normalisation (§4 rule 4); typos are not used, since they would
    change what a correct answer is.
- One paraphrase per item and level: 980 test questions and 386 development questions.

## 4 Who writes the paraphrases, and how independence from the gold atom is checked

**Writer: a separate model session that sees only an intent card.**
- The card: the question's language, the entity names, and the intent in plain words from a fixed glossary written once and
  frozen before any test card is made.
- The glossary describes each type without the predicate's words. For example, count_stopped: "how many of the virtual machines
  listed under this Proxmox server are switched off". Every glossary entry must itself pass rules 1–2.
- The card carries a register drawn by a seed: chat message, ticket text, terse command, or polite request.
- **Banned-word list.** This is a protocol change made in the calibration, before the freeze. User decision, relayed
  29.11.2026: "Verbotene Wörter nennen (Empfohlen)".
  - Every card lists the words of rule 1: the gold predicate's words, with the prefix rule explained.
  - Every batch lists the rule-2 template 4-grams of its cards' languages.
  - Rules 1 and 2 themselves are unchanged.
  - The test cards get the list from their first round on. In the pilot it applied from round 3 (§4a).
  - The writer instruction text is frozen in `scripts/z13_2p_pilot.py` (`WRITER_RULES`, `REWRITE_NOTE`, `BANNED_NOTE`).
- The writer gets no template sentence, no goal atom syntax, no reference and no answer. The banned 4-grams are word sequences,
  not whole templates. It is told the CLUTRR rule: do not
  reveal anything the answer depends on.
- The writer is a Claude session (a fresh subagent per batch, with no access to this repository or the data directory); the
  translators are Qwen models. Writer and translator are therefore different model families.
- Decided (user, relayed 28.11.2026): "Nur Modell". No person writes or reviews paraphrases, so meaning fidelity is checked by
  machine only (§7).

**Fixed rules (no model; a failing paraphrase is rewritten at most twice, then counted as "not paraphrasable" with its rule):**
1. **No predicate word.** The literalness measure of `literal_audit.py` (lowercase; prefix match ≥ 4 characters) finds no word of
   the gold predicate.
2. **No template wording.** No word 4-gram shared with any of the 42 template sentences, and unigram Jaccard ≤ 0.5 with the
   item's own template sentence, over lowercased words with the entity names removed (names must stay in P1, so counting them
   would set a floor that depends on the template's length). Reason for 0.5: none of the three papers gives a bound between a
   paraphrase and its source. CLUTRR reports a *mean* of 0.201 between two crowd paraphrases of the same clause (Table 1), a
   description, not an acceptance rule. Rules 1 and the 4-gram ban already exclude the template's wording, so the Jaccard bound
   is a loose backstop, and the observed distribution per level is reported next to CLUTRR's 0.201.
3. **Names (P1).** Every entity name occurs verbatim as a whole word, and no other inventory name occurs.
4. **Names (P2).** Every name occurs in a variant that the frozen normalisation maps back to exactly one inventory entity, the gold
   one. The normalisation: lowercase, strip the domain suffix, strip surrounding punctuation. No other inventory name occurs.
5. **Question form.** One question, at most 40 words, and no number that is not part of a name. A number could be an answer.
   Reason for 40: no paper gives one (RuleTaker and CLUTRR paraphrase contexts, not questions). The 42 templates have 6–16
   words (whitespace tokens, counted 28.11.2026); 40 leaves room for a ticket-style register (a sentence of context before the question) while keeping one question.
   The length distribution per level is reported.

**Meaning check (machine only, blind; user decision "Nur Modell"):**
- A **fresh back-mapping session per batch** maps each paraphrase to (type, entity, second argument). It is never the session that
  wrote the batch, and it has seen neither the intent cards nor the gold. It gets the paraphrases in a seeded order and the
  plain-language glossary as a list of choices.
- **Exclusion rule (fixed now, because no person decides):** a paraphrase whose back-mapping differs from the gold in any part is
  sent back to a fresh writer session once, with only the instruction to rewrite and no hint of which part went wrong. If the
  rewrite also fails the back-mapping or a rule of 1–5, the item is **excluded** at that level, with the failing part (type,
  entity, second argument, or rule number) as its reason. Excluded items are counted per level, type and language, and they are
  never scored at that level. All arms are scored on the same remaining ids (Z13-2's `row_sets` and one id set).
- **Reported per level:** the back-mapping mismatch rate in the first pass and after the rewrite, with its causes.
- **Named bias:** requiring a strong model to recover the intent selects paraphrases that a strong model can translate, so T1
  is measured on the paraphrases a strong model could map back. Its observable is the exclusion count per type and level: a
  type with many exclusions is a type whose free wording this arm under-samples. If a type loses more than a third of its items at
  a level, its T1 result at that level is reported as descriptive only.

**Leak checks before freezing the paraphrase set:**
- Every paraphrase is checked against its item's reference: no answer value occurs (counts, names of answer guests, OS strings,
  images, units other than the asked one). This check runs mechanically and reports only counts.
- No paraphrase is shown to any translating or reading arm before the set is frozen by sha256.

## 4a Development pilot (calibration before the freeze)

Calibration comes before the freeze (user rule). Before this prereg is frozen, the whole paraphrase pipeline of §4 runs on the
**193 development items** at both levels (386 cards):
- writer, fixed rules 1–5, back-mapping, rewrite, exclusion and leak check.
- **No translating or reading arm runs on them.** No 27B or 3070 call is made.
- The test cards are made only after the freeze.

**Reported from the pilot** (counts and distributions only, no names):
- Exclusions per type × level × language, with the failing part (type, entity, second argument, rule number). Also the
  first-pass and after-rewrite back-mapping mismatch rates.
- Rule failures per rule (1, 2-4gram, 2-Jaccard, 3, 4, 5) in the first pass and after the rewrite. Each paraphrase is counted
  under every rule it fails.
- The distributions per level: unigram Jaccard with the item's template (names removed), and length in whitespace words.
  Reported as min, quartiles, 95th percentile and max, next to CLUTRR's 0.201 (§2).
- Glossary entries that fail rules 1–2 or cause most back-mapping mismatches.

**How the two open values are fixed from the pilot.** The rule is stated now, before any pilot number exists:
- **Jaccard bound (now 0.5).**
  - Kept at 0.5 if, at each level, at most 5 % of the first-pass paraphrases that pass rule 1 and the 4-gram ban fail on
    Jaccard alone.
  - Otherwise it is set to the pilot's 95th percentile of Jaccard among paraphrases that pass all other rules and the
    back-mapping, rounded up to the next 0.05, at most 0.6.
  - Reason: the bound is a backstop behind rule 1 and the 4-gram ban (§4 rule 2). It must not be the main filter.
- **Word cap (now 40).**
  - Kept at 40 if, at each level, at most 5 % of the first-pass paraphrases exceed it.
  - Otherwise it is set to the pilot's 95th percentile of length, rounded up to the next 5 words, at most 60.
- **Glossary.** An entry the pilot shows to fail rules 1–2, or to cause more than a third of its type's back-mapping
  mismatches, may be rewritten once before the freeze. The change is recorded with the pilot numbers as its reason. After the
  freeze the glossary is fixed.
- The pilot's paraphrases of development items are never used by any arm. They and the pilot report are kept with sha256.

**Order:**
1. Coordinator check of this draft.
2. User's resource OK (§8).
3. The development pilot.
4. The values fixed by the rule above, written into §4 and §9.
5. Freeze (sha256).
6. Test cards.
7. Paraphrase set frozen (sha256).
8. Arms.

### 4b Development pilot result (29.11.2026, 10:26–10:37 UTC: first writer prompt to last back-mapping output, file times)

The pilot ran in 37 Claude subagent sessions on the default model, never Fable:
- 32 were approved first; 5 more were approved for round 3 (user decisions, relayed).
- 28 writing sessions (16 + 7 + 5) and 9 back-mapping sessions (5 + 1 + 3).
- Every session made exactly 2 tool calls, a Read of its own prompt file and a Write of its output. So no session saw the
  repository or the data directory.
- No 27B, 35B or 3070 call was made, and no test card was made.

**Code and data.** Code: `scripts/z13_2p_pilot.py`, `scripts/z13_2p_glossary.json`.
- Commits: 3d50464d; a0c8b894; 2a78f17d; 8f81973f.
  - a0c8b894: the leak check counted the consistency label as an answer value. That was 11 false leaks, fixed before any
    decision of round 1.
  - 2a78f17d: back-mapping only for attempts not already forced to a rewrite. The calibration needs only the rest.
  - 8f81973f: the banned-word list, from round 3 on.
- Data in the data directory: `pilot_report.json` (sha256 125a045d…626e), `attempts.jsonl`, `state.json` and `cards.jsonl`
  (5ae9c83d…8a85).

| Round | Writer instruction | Cards | Clean | r1 | r2 4-gram | r2 Jaccard | r3/r4 | Back-mapped | Mismatch |
|---|---|---|---|---|---|---|---|---|---|
| 1 | without list | 386 | 220 | 118 | 62 | 5 | 1 | 220 | 0 |
| 2 | without list, rewrite | 166 | 49 | 84 | 39 | 9 | 1 | 50 | 0 |
| 3 | **with banned-word list**, rewrite | 117 | 116 | 0 | 0 | 0 | 1 | 116 | 0 |

- **Effect of the list, by type.** Rule-1 and 4-gram failures in round 3 were 0 in every type.
  - count_containers went from 59/60 cards with "container(s)" in round 1, and 52/59 still failing in round 2, to 51/52 clean
    in round 3. The one failure was an r4 name-variant miss.
  - Caveat: round 3 contained only the cards that had failed twice, so the list's effect is not separated from that selection.
    The test applies the list from round 1, so the test's own round-1 rate is the measurement.
- **Final:** 385 of 386 accepted. 1 excluded: count_containers P2, "not paraphrasable: r4".
  - No type loses more than a third at either level.
  - Leak check: 0 failures after the label fix.
- **Back-mapping:** 0 mismatches in 386 back-mapped paraphrases. A control showed that a wrong entity is detected. The meaning
  check therefore did not discriminate in the pilot (§7).
- **Values fixed by the §4a rule:**
  - **Jaccard bound stays 0.5.** In round 1, 0 of 112 (P1) and 0 of 109 (P2) paraphrases passing rule 1 and the 4-gram ban failed
    on Jaccard alone. The p95 of otherwise-passing paraphrases was 0.333.
  - **Word cap stays 40.** 0 of 193 per level were over it. The p95 length was 22 (P1) and 21 (P2) words; the maximum was 26
    over all rounds.
  - **Glossary unchanged.** Every entry passes rules 1–2 (maximum Jaccard with its type's templates 0.32), and no entry caused a
    back-mapping mismatch, so the rewrite condition was not met.
- **Distributions per round and level** (Jaccard with the item's own template; words):

  | Round/level | Jaccard median | Jaccard p95 | Jaccard max | Words median | Words p95 | Words max |
  |---|---|---|---|---|---|---|
  | 1/P1 | 0.182 | 0.389 | 0.667 | 12 | 22 | 25 |
  | 1/P2 | 0.167 | 0.375 | 0.667 | 14 | 21 | 25 |
  | 2/P1 | 0.200 | 0.500 | 0.667 | 12 | 21 | 23 |
  | 2/P2 | 0.211 | 0.556 | 0.714 | 14 | 21 | 25 |
  | 3/P1 | 0.111 | 0.300 | 0.364 | 13 | 21 | 24 |
  | 3/P2 | 0.118 | 0.333 | 0.400 | 14 | 23 | 26 |

- **Glossary echo (descriptive, English paraphrases only).** This is the unigram Jaccard between a paraphrase and its own
  glossary intent, names removed (`glossary_echo_en.json`, sha256 399e8591…24bc). German paraphrases share few words with the
  English glossary by construction, so they are left out.
  - Rounds 1–2: median 0.22–0.24 for count_containers, 0.14–0.17 for the other types.
  - Round 3 (with list): median 0.41 for count_containers, 0.31 for the others.
  - So with the list, the writer leans on the glossary's own wording, for example "packaged app instances" for containers.
  - That moves literalness from the template to our glossary (§7). It is confounded with round 3's selection of hard cards.

## 5 Arms (all with Z13-2's frozen code, prompts and grammars; only the question text and the large model differ)

| arm | what | calls |
|---|---|---|
| S | **35B** goal translation, grammar with change 8, fetch and clingo, paraphrased question | 980 short (+ ≤ 2 repairs) |
| S_T | **35B template baseline**: S on the original Z13-2 template questions | 490 short (+ ≤ 2 repairs) |
| S_small | 4B, same as S | 980 short, 3070 slots |
| R_f | **35B** reader on O_min's pages, paraphrased question | 980 long |
| R_f_T | **35B template baseline**: R_f on the original template questions | 490 long |
| R_f_small | 4B reader, same as R_f | 980 long, 3070 slots |
| O, O_min | oracle goal (no model) | 0: unchanged from Z13-2 by construction; reported as a check |

**Why a 35B template baseline.** User decision, relayed 29.11.2026: "Und qwen35b ist schneller bin dieses Modell her". So the
large-model arms use `/qwen35b` (Qwen3.6-35B-A3B-UD-Q4_K_XL) instead of the 27B.
- If the 35B answered only the paraphrases, a drop against Z13-2's 27B template rows would mix "other words" with "other model".
- So the 35B also answers the 490 original template questions (S_T, R_f_T). Every paired comparison of large-model arms
  (T1, T2, T3) is within the 35B: paraphrase against S_T or R_f_T on the same ids.
- Z13-2's 27B rows are reported next to them, descriptive only.
- S_small and R_f_small (4B on the 3070) stay as they are, paired with Z13-2's 4B rows (same model, same server set-up).

**35B checks** (read-only, 29.11.2026 10:27 UTC, `/props` and `/slots`):
- build `b1-81ff0ca`, the same as the 27B in Z13-2; 4 slots, all idle at that time; `n_ctx` 131072; no vision.
- The longest Z13-2 reader prompt was 15,250 tokens (R_f, 27B tokenizer; the 35B is of the same Qwen family). It fits.
- Not checked, because they need a model call: the GBNF grammar path with the 35B, and whether speculative decoding is active.
  See §6a.

**Inputs of the arms** (decided 29.11.2026, before the freeze):
- **Pages.** All arms read the inventory page texts from the existing copy `vi-prodcopy-2311` (23.11.2026), **read-only**.
  `Pages.from_db` opens it with `mode=ro` (`scripts/z13_2_solve.py:35`). No new copy is made.
  - User decision, relayed: "Ja, nur lesend (Empfohlen)".
  - **Stop rule before any arm:** re-extract the inventory facts from this copy, read-only, with the same `kb_pages` rules. The
    sha256 must equal Z13-2's `kb.lp` (0dd7f508…). If it differs, nothing runs and the coordinator is told; the references
    would no longer match the pages.
  - After the Z13-2P run the copy is deleted, with -shm/-wal if present, after a `fuser` check. Its sha256 goes into a KEEP file.
- **Candidates of S and the search rows.** Every 35B arm reuses Z13-2's search rows (`test_search.jsonl`, sha256 1f20b1cd…),
  which were searched with the template questions.
  - Coordinator decision, option (a). A new search would need a writable copy, which is not approved.
  - Retrieval is therefore held constant across S_T and S. T1 measures translation only, and **T2 is named "end to end except
    retrieval"**.
  - The P2 name variants still reach the grammar: `names_for` lowercases the question, and a host's FQDN contains the short name
    as a whole word.
- **Items per level.** The arms read item files that equal Z13-2's test items, except for the question text: the accepted
  paraphrase of that level. Excluded items are left out of that level's file. Ids, goals and references are unchanged.
- **3070.** The 4B arms start only on the coordinator's "3070 free" (other work on the 3070; the user's booking 21:30–06:00
  UTC). The 35B arms and the writing do not depend on it.

S_unres is not run; change 8's restriction is part of what P2 tests.

## 6 Hypotheses and predictions (to be fixed before any paraphrase is translated)

- **T1 (translation, primary):** goal right on P1 and on P2, per arm, paired with the same items' template result (exact
  McNemar, anchor-clustered CI). For S, the template result is the 35B baseline S_T. For S_small, it is Z13-2's S_small row.
  - Prediction [direction]: S loses less than S_small. Basis: FLD's null result for pretrained models, and RuleTaker's and
    CLUTRR's gaps for weaker, task-trained models.
  - [threshold]: S goal right ≥ 90 % of the **non-excluded P1 test items**. The user decided that the threshold is for P1 only.
    - **Kept for the 35B, with this reason (stated before any 35B output):**
      - The threshold was not derived from the 27B's own score. It rests on §2: FLD's null result for pretrained models, which
        is not specific to one model.
      - The 35B is a pretrained model of the same family, under the same grammar, prompts and fetch.
      - What changes with the model is the template baseline. S_T is reported next to T1, and a T1 rate below S_T's is read as
        the loss from wording.
      - If S_T itself is below 95 %, T1's threshold verdict is reported together with S_T, so that a low T1 is not read as a
        wording effect alone.
    - Denominator: the P1 items left after §4's exclusion that have a valid S row, out of 490.
    - Invalid rows are not in the denominator. They are counted under §6a.
    - The one-sided 95 % Clopper–Pearson lower bound is reported next to the rate. The verdict uses the rate.
    - P2 and S_small are descriptive; their size is open (§2).
  - **Overall exclusion bound:** if more than a third of all P1 test items are excluded (more than 163 of 490), T1's threshold
    gives no verdict. T1 is then reported as descriptive only, with the exclusion count as the reason. The per-type rule of §4
    (more than a third of a type's items) applies in addition.
- **T2 (end to end):** H1 on the paraphrased items with the 35B. S − R_f is computed with Z13-2's method: paired, on the non-excluded P1 ids where both
  arms have a valid row, with an anchor-clustered bootstrap CI (10,000 resamples, seed "z13-2p-2026").
  - Prediction [direction]: H1 holds on P1.
  - **Falsification point:** T2 holds iff the CI's lower bound is > 0. If it is ≤ 0, T2 does not hold.
  - P2 is reported the same way, descriptive.
  - If T1 is descriptive under the overall exclusion bound, T2 is descriptive too, for the same reason.
- **T3 (where the loss is):** a translating arm's losses split by cause (`by_cause`: wrong type, wrong entity, goal none) and by
  level. Descriptive. P2 isolates the entity side; P1 isolates the predicate side.
  - The same difference on the template baseline (S_T − R_f_T) is reported next to it. Z13-2's 27B H1 (+26.12) is reported
    descriptively.
- A drop is read as a property of the wording only when O stays at Z13-2's value; O does not read the question.

## 6a Validity (carried over from PREREG_Z13_2 §7)

- **Invalid rows ≤ 5 % per arm and level.** A model call failing after 3 attempts makes the row invalid, not wrong.
  - An invalid row is counted per arm, level and type, and it is not scored.
  - An arm above 5 % at a level is reported as invalid at that level.
- **A known source of invalid rows, expected and not fixed** (the frozen code is not changed):
  - The 4B reader's first reply can run until the context is full.
  - The frozen parse retry then exceeds the context, and the server answers HTTP 400 three times.
  - In Z13-2 this made 6 of 490 R_f_small rows invalid (`truncated = 1` in the server log; Z13-2 diary 28.11.2026).
  - The 27B readers had 0 such rounds in 1,228.
  - Paraphrased questions can change that rate, so it is reported per arm, level and type.
- **Server record at each run's start and end:** build, parallel slots, and the `cache_prompt` / `n_cache_reuse` fields as read
  from `/props` and `/slots`. In Z13-2 these fields read null; that is recorded as such.
- **No repeat check** is planned for the 4B arms, whose code, model and server are Z13-2's. Z13-2's repeat check passed there:
  goal atoms identical 40/40 ×3, reader right max–min 0.
- **35B: speculative decoding (draft-mtp), a named limit.**
  - The VI records that the 35B server was started with `--spec-type draft-mtp` (insight:df4dccd9, 18.11.2026).
  - `/props` does not show it, so whether it is active now is not checked.
  - llama.cpp reports that greedy output can diverge with draft-mtp: issue #23335 (draft-mtp changes deterministic output on a
    Qwen3.6 MTP model) and #25618 (greedy output diverges from vanilla on quantized targets). PR #31504 names batched
    verification among the causes.
  - The 35B has no repeat record of its own.
  - **Observation point (proposed; the user declined it at the freeze, "Nein", so it is not run):** a second run of the 35B template baseline on Z13-2's 40
    repeat items (`test_repeat_items.jsonl`), S_T and R_f_T, which is 40 short + 40 long calls. Compare goal atoms (§7 rule of
    Z13-2: identical on ≥ 39 of 40) and the reader's right max–min across the two runs. If the goal atoms differ on more than 1
    of 40, T1 is reported as not robust to rerunning.
- **GBNF with the 35B is untested.** It is checked in the first smoke of the run, before any scored row:
  - 5 development items through S on the 35B with the frozen grammar, then 5 through R_f.
  - Pass: every call returns HTTP 200 and a reply that parses.
  - Known failure mode on this endpoint: the VI records a state in which every request returned "3333…" and `json_schema`
    requests ended in HTTP 500 "Unexpected empty grammar stack" (erkenntnis:3678e4d8, 09.11.2026). A smoke failure stops the run
    and goes to the coordinator; the server is not restarted by us.
- No host, unit or image name in code, prompt or glossary (grep test, as in Z13-2). Names reach a paraphrase only from its card.

## 7 Limits known now

- The writer is one model family and one generation process; a person-written set would be more independent.
- **Meaning fidelity is checked by machine only** (user decision "Nur Modell"): no person reads a paraphrase. The back-mapping
  session is of the writer's model family, so a shared misreading of an intent can pass unseen.
  - In the pilot it found 0 mismatches in 386 (§4b). The check did not discriminate there, so its power is unknown.
- **Naturalness and the banned-word list (selection effect).** Naturalness is not measured.
  - Telling the writer the banned words can produce stilted or roundabout wording.
  - In the pilot, English paraphrases written with the list echoed the glossary more: median Jaccard with the glossary intent
    0.41 and 0.31, against 0.14–0.24 without the list (§4b).
  - So part of the literalness moves from the template to our glossary. T1 then measures translation from glossary-like
    wording, not from free wording.
  - This is reported. A Jaccard bound against the glossary is not added, because that would be a further rule decided after
    seeing pilot numbers; it is left for the coordinator and the user.
- **Large model changed from Z13-2.** T1–T3 are within the 35B (§5). Their link to Z13-2's 27B result is descriptive only.
- The exclusion rule (§4) makes the paraphrase set a selection; its size per type is the observable of that bias.
- The glossary itself is a wording; rules 1–2 keep it away from the templates, but it is still ours.
- Real user questions (search logs) were not chosen: they carry no gold goal and are internal data. They could be a later,
  descriptive arm.
- 980 paraphrases at one per item and level: the spread over wordings within an item is not measured.
- No repeat check on the paraphrased items (§6a). The server's nondeterminism under shared load and prefix caching (Z13-2
  diary 29.11.2026) applies unchanged. A single run's reader score carries Z13-2's repeat bound, not its own.

## 8 Resources (estimate; the user approves these numbers before anything runs)

**Claude subagents** (writer and back-mapping; fresh session per batch, no repository or data access).
- Batch sizes: 25 cards per writing batch; 50 paraphrases per back-mapping batch.
- A rewrite batch is a fresh writer session with only the failed cards, at most 25.
- Rates for the test, which uses the banned-word list from round 1: the pilot's round 3, the only round with the list, had 1 of
  117 failing (0.9 %) and 0 back-mapping mismatches.
  - That round held only the hardest residue of cards, so the rate is an estimate.
  - A margin of 10 % failures is planned on top.

| Phase | Cards | Writing batches | Rewrite batches | Back-mapping batches | Sessions |
|---|---|---|---|---|---|
| Development pilot (§4a), done | 386 | 16 | 12 (7 + 5) | 9 (5 + 1 + 3) | **37** (used) |
| Test, at round 3's rate (0.9 %) | 980 | 40 | 1 | 20 | 61 |
| Test, with a 10 % margin (planned) | 980 | 40 | 4 | 22 | **66** |

- Rewrite batches: 980 × 0.009 ≈ 9 cards → 1 batch; with the margin, 98 cards → 4 batches.
- Back-mapping batches: (980 + 9) / 50 → 20; (980 + 98) / 50 → 22; rounded up.
- If the test's first round fails more than 10 %, the sessions are recomputed and sent to the user before more are started.

**Production model calls** (test only; the pilot made none). The 35B times are estimated from token counts:
- Z13-2's test rows (28.11.2026): S 308 prompt tokens per call and about 15 generated tokens; R_f 2,668 prompt tokens per call
  on average and about 45 generated tokens (140 reply characters).
- The 35B's measured speed on real prompts: about 842 prompt tokens/s and 81.5 generated tokens/s (VI insight:8c0fa661, 28
  AIKB questions of about 1,100 prompt tokens).
- So the compute time is about 0.6 s per S call and 3.7 s per R_f call at one request in flight on an idle server.
- Shared load and longer prompts make it slower. Prefill speed on prompts of up to 15k tokens was not measured. The upper end of
  the ranges below is a hypothesis.

| Server | Arm | Calls | Estimate |
|---|---|---|---|
| 35B | S + S_T | 980 + 490 = 1,470 short, plus at most 2 repairs each | 0.5–1.5 h |
| 35B | R_f + R_f_T | 980 + 490 = 1,470 long, under the long-prompt lock and the probe guard | 1.5–3 h |
| 35B | smoke (§6a) | 5 + 5 development calls | minutes |
| 35B | draft-mtp observation point, only if the user approves it (§6a) | 40 short + 40 long | about 5 min |
| 3070 | S_small, R_f_small | 980 + 980, plus parse retries | about 1.5 h (from Z13-2: both 490 took 18:35–19:19 UTC) |

- **35B load rules.**
  - At most 2 requests in flight, with Z13-2's probe guard and the long-prompt lock (prompts over 48,000 characters).
  - Short prompts by day on working days or in a coordinator slot.
  - Reason: the VI calls the 35B a production model (insight:df4dccd9). Its slots were idle at 10:27 UTC on 29.11, and the VI
    records no steady client. It is shared, with a load we do not know.
- The 3070 runs only in coordinator slots, outside the user's booking 21:30–06:00 UTC, with the vision server stopped and
  restored by an EXIT trap.

**Hard stop for the whole run: Monday 2026-12-07 07:00 UTC.** It covers the pilot, the freeze, the test cards and every arm.
- What is not done by then is not run.
- Partial rows are reported with their counts.
- An extension needs a new user decision.

## 9 Decisions and what is still open

**Decided (user, relayed 28.11.2026):**
- Writer: "Nur Modell" (no person writes or reviews; §4, §7).
- Levels: "Ja, P1 und P2 (Empfohlen)": the S ≥ 90 % threshold is for P1 only; P2 is descriptive.

**Decided (user, relayed 29.11.2026):**
- "Erst Probelauf (Empfohlen)": the development pilot first. It is done; 37 sessions were used, 5 of them approved for round 3.
- "Und qwen35b ist schneller bin dieses Modell her": the large-model arms use the 35B, with a template baseline (§5).
- "Verbotene Wörter nennen (Empfohlen)": the writer gets the banned-word list (§4).

**Decided at the freeze (user, relayed 29.11.2026, verbatim):**
- Test: "Ja, freigeben (Empfohlen)", with the §8 budget and two conditions:
  - If the first test writing round fails on more than 10 % of the cards, the sessions are recomputed and go back to the user.
  - If the 35B smoke fails, the run stops and is reported. The server is not restarted by us.
- draft-mtp repeat: "Nein". The 40 + 40 observation point of §6a is not run, so draft-mtp is a named limit only.
- Glossary similarity: "Nur als Grenze nennen (Empfohlen)". No new rule. The glossary echo is measured in the results and named
  as a limit (§7).
- Pages: "Ja, nur lesend (Empfohlen)", the 23.11 copy read-only (§5, inputs).
- Search rows: reuse Z13-2's (coordinator decision, §5).

**Fixed by the pilot (§4b):** Jaccard bound 0.5 and word cap 40, both kept by the §4a rule with the pilot numbers as the
reason. The glossary is unchanged.

**Approved by the user at the freeze** (resources of §8):
- 66 subagent sessions for the test.
- 35B calls: 1,470 short and 1,470 long, plus the 10-call smoke.
- 3070 calls: 980 + 980.
- The hard stop of 2026-12-07 07:00 UTC.
- Declined at the freeze: the draft-mtp observation point (40 + 40 35B calls, §6a).

**Decided at the freeze:** no Jaccard bound against the glossary ("Nur als Grenze nennen"); the echo is a named limit (§7).

**Deviation before the freeze (recorded):** testing the script's new test options produced the 980 test cards once, in a
scratch directory. That was before the freeze, against §4a's order.
- The cards had sha256 66c3e865cbe64dd985686d6923e0cf6d25f815be82886d4e56f16a2a3370b567 and were deleted at
  2026-11-29T11:12:37Z.
- No writer, back-mapper or model saw them, and no paraphrase was written.
- The cards follow deterministically from the frozen items, the glossary and the seed "z13-2p-test-2026". So the test cards
  made after the freeze must have the same sha256. This is checked; a different sha256 stops the run.

**Before anything runs:** Z13-2's test is scored and recounted (done 28./29.11.2026), and the development pilot is done
(29.11.2026). Then: coordinator check of v3, the user's resource OK, freeze (sha256), test cards, paraphrase set frozen, smoke,
arms.
