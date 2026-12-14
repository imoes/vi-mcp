# kit41 C8: does a seed-selection rule on a blind literal validation set carry over to a blind test set? — results

Prereg: `PREREG_kit41_c8.md`, frozen in 2de141ce (sha256 9d78263c…) before the sampler ran. Items and checks:
`PREREG_kit41_c8_ITEMS.md` (sha256 945becc9…). Every pin in `PREREG_kit41_c8.sha256` and `PREREG_kit41_c8_ITEMS.sha256` checks
OK. The items are V and T: 160 literal items each, from 320 worlds of an independent blind sampler. The family M stays sealed for
C7; no M item was answered, scored or read for this note.

**Short answer.**
- **No seed separated on V. All five were rejected.** This case was not pre-stated in the prereg; the reading is added after the
  result.
  - Each seed's facts_exact on V is 22–30 of 160, against a bar of 136. Each also fails T, at 27–32 of 160.
  - The registered verdict field reads "confirmed", because no seed is off the diagonal. That is trivial: a rule that rejects
    everything cannot be wrong on the diagonal. It neither supports nor refutes the rule.
- **The substantive finding is descriptive.** On the blind literal sets, all five kit40 adapters fail at reading.
  - On kit40's literal items they got facts_exact 87–160 of 160. Here they get 22–32.
- **Post hoc, the loss is almost entirely in negative-polarity sentences whose verb the adapters never met in that sense.**
  - Ten such verbs are read wrong in 3,069 of 3,220 pooled sentences (95 %).
  - The two negative phrasings built on "against", a word the training texts use, are read wrong in 1 of 725.
  - Untrained positive verbs mostly come out right: 324 errors in 3,850 positive sentences (8 %).

## Runs

**Answers.** The RTX 3060 wrote them with `phil_answers_k40.py reader` (unchanged, 25c7b29e…), for the five kit40 adapters on
`eval_c8_V.jsonl` (2790620e…) and `eval_c8_T.jsonl` (baf289d2…). They are in vi-ft-kits d5ba86f, `results/kit41-c8-3060/`.
- Its SHA256SUMS (file sha256 1c0a3764…) checks all 10 answer files OK. times.txt and gpu_log.csv were not fetched for scoring.
- Answer file shas:
  - V: run35 2b5bfdf2, run35s43 23a58419, s44 ae9a1e30, s45 02af6da8, s46 b02f38fb.
  - T: run35 df97133a, run35s43 f8cbf9fa, s44 8a4cb6f3, s45 92c4ff31, s46 8b04a2f7.
- 160 lines each, LF. Ids equal the item files. Finish is block_end everywhere except one stop in T s45 (the coordinator's
  count).

**Command.** The prereg's `score_c8.py` (f431178f…):
`score_c8.py eval_c8_V.jsonl eval_c8_T.jsonl NAME=answers_c8_V_NAME.jsonl,answers_c8_T_NAME.jsonl` for the five adapters.
- /usr/bin/python3.12, `-B` and PYTHONDONTWRITEBYTECODE=1;
- under `systemd-run --user --scope -p MemoryMax=6G -p MemorySwapMax=0`, with `OMP_NUM_THREADS=4`.

**Outputs.**
- Two separate processes, started at 23:14:38 UTC on 02.12.2026 (date -u).
- Both exit 0 with empty stderr. No bytecode was written.
- Both outputs have sha256 **73acfc9e1ec89a14301c1c6ed0787866060ffc5f1c5766a25f40d376efcfa074**.

**Recount: PASS.** The coordinator recounted at 23:15:43 UTC (date -u).
- They checked the prereg and ITEMS pins in vi-mcp-sr.
- They reran score_c8.py in a different environment: the ct312 venv, on their own copies of the answers and items from their
  vi-ft-kits clone at d5ba86f. The output sha was the same, exit 0, stderr empty, no `__pycache__`.
- They spot-checked one item, to see that the low numbers are real and not a scorer artifact. In V item 4 (world 10), s46 reads
  "Instance w gainsays statement s1 on the strength of origin fam_d" as `line(s1, pos, fam_d, w)`. The gold has `neg`. That is a
  real polarity error.

## Decision as registered

| Adapter | V facts_exact (CP 95 %) | T facts_exact (CP 95 %) | accepted (V ≥ 136) | passes T (T ≥ 136) |
|---|---|---|---|---|
| run35 | 25 (0.104–0.222) | 27 (0.114–0.236) | no | no |
| run35s43 | 22 (0.088–0.201) | 32 (0.141–0.270) | no | no |
| s44 | 26 (0.109–0.229) | 31 (0.136–0.264) | no | no |
| s45 | 25 (0.104–0.222) | 28 (0.120–0.243) | no | no |
| s46 | 30 (0.130–0.257) | 29 (0.125–0.250) | no | no |

- n = 160 per set and missing answers are 0 everywhere.
- The 2 × 2 table is rejected/fails T: 5. off_diagonal is [] and the verdict field reads "confirmed".
- **Reading (added after the result):** "no seed separated on V (all rejected)".
  - The prereg pre-stated only the mirror case, all accepted, as "no seed separated on V".
  - The prereg's other pre-stated reading also did not occur: s45 rejected and the others accepted.
  - kit40's question, whether such a rule catches a seed like s45, stays open. Here every seed is below the bar by more than 100
    items, so the rule had nothing to choose between.

**Sentence classes** (`posthoc_k40.classify`, from the scorer output), pooled over five adapters and both sets: 15,830 sentences.

| correct | omitted | substituted, argument 1 | substituted, argument 3 | substituted, other | extra | wrong predicate |
|---|---|---|---|---|---|---|
| 12,196 | 1,541 | 1,620 | 176 | 3 | 152 | 142 |

Argument 1 of `line` and `source` is the polarity.

## Comparison with kit40 (the same five adapters)

| Adapter | kit40 literal L, reader facts_exact (RESULTS_kit40) | C8 V | C8 T |
|---|---|---|---|
| run35 | 128 | 25 | 27 |
| run35s43 | 158 | 22 | 32 |
| s44 | 160 | 26 | 31 |
| s45 | 87 | 25 | 28 |
| s46 | 159 | 30 | 29 |

- kit40's literal items also came from an independent blind sampler. Its sentences use 23 sentence templates.
- C8's sampler spec asked for at least 6 wordings per predicate, and at least 5 for and 5 against for `line` and `source`, "including
  verbs a reader might rarely meet in this sense". It produced 60 templates in V and 60 in T (`diag_c8_wordings.py`, below).
- On kit40, s45 was the outlier (87). On C8, s45 is no longer separable from the others (25 / 28).

## Descriptive, post hoc (after the recount)

`kit41/c8/posthoc/diag_c8_wordings.py` (16f6ce6e…) was run twice, with byte-identical output 24c95e66….
- **Inputs:**
  - the kit35 training files the kit40 adapters were trained on: stage A `train.jsonl` (da1da2af…) and stage B
    `logic.train.jsonl` (863f6970…);
  - `eval_kit40.jsonl` (4dedd298…);
  - V, T and the 10 answer files.
- It uses `posthoc_k40.template`, `sentence_rows` and `classify` unchanged.
- **Template:** a sentence with subjects, origins, references and instances masked, plus the source kinds web and rag.
- **"Seen":** the template occurs as a whole sentence in a masked training user text.
- **rarest_word:** the content word of a template with the fewest occurrences in all training user text. It is a crude proxy for
  "the adapters never met this verb". Where the rarest word is not the verb, the verb's own count is not known from this script.

**1. Exact templates do not explain it on their own.**
- 3 of 60 C8 templates (V and T alike) occur verbatim in training. In kit40's literal items it was 6 of 23 templates, covering 454
  of 1,474 sentences.
- The adapters still read kit40 at 128–160 of 160 (s45 87). So a template the model never saw verbatim is usually read right.

**2. The errors sit in negative polarity.** Pooled over five adapters, V and T:

| Gold predicate:polarity | sentences | correct | omitted | substituted | wrong predicate | extra |
|---|---|---|---|---|---|---|
| line:neg | 2,770 | 616 | 990 | 1,157 | 7 | 0 |
| source:neg | 1,175 | 259 | 457 | 457 | 2 | 0 |
| line:pos | 2,655 | 2,381 | 2 | 181 | 91 | 0 |
| source:pos | 1,195 | 1,145 | 4 | 4 | 42 | 0 |
| verified | 1,075 | 923 | 0 | 0 | 0 | 152 |
| closed | 1,015 | 944 | 71 | 0 | 0 | 0 |
| unreviewed | 695 | 680 | 15 | 0 | 0 | 0 |
| author | 3,135 | 3,133 | 2 | 0 | 0 | 0 |
| foreign | 1,090 | 1,090 | 0 | 0 | 0 | 0 |
| peer_offers | 1,025 | 1,025 | 0 | 0 | 0 | 0 |

- The negative sentences hold 3,070 of the 3,634 errors: line:neg 2,154 and source:neg 916.
- The positive sentences hold 324: line:pos 274 and source:pos 50. The other predicates hold 240: verified 152 (extra), closed 71,
  unreviewed 15 and author 2 (all omitted).
- Their substitutions (1,614) almost equal the scorer's argument-1 substitutions (1,620). That is consistent with a polarity flip
  to `pos`, as in the coordinator's spot check. The position per polarity was not computed separately.

**3. Per verb: the two "against" phrasings are read; the ten untrained negative verbs are not.** Errors / sentences × 5 adapters:

| Negative wording (verb) | errors / sentences | rarest word, training count |
|---|---|---|
| line: disputes | 450 / 450 | disputes, 0 |
| line: gainsays | 415 / 415 | gainsays, 0 |
| line: rebuts | 450 / 475 | rebuts, 0 |
| line: undercuts | 425 / 470 | undercuts, 0 |
| line: contradicts | 414 / 440 | contradicts, 0 |
| source: denies | 235 / 235 | denies, 325 (see below) |
| source: belies | 209 / 210 | belies, 0 |
| source: is impugned by | 207 / 215 | impugned, 0 |
| source: is repudiated by | 178 / 180 | repudiated, 0 |
| source: refutes | 86 / 130 | refutes, 0 |
| line: "… tells against statement" | 0 / 520 | took, 18 |
| source: "… speaks against statement" | 1 / 205 | speaks, 2,595 |

- **"denies"** does occur in training: 325 times, all in `logic.train.jsonl`, and 0 in `train.jsonl`. It is used only for the
  author and for a peer's lack of knowledge, never as evidence (corrected 02.12.2026, see the note below).
- **The positive side**, with untrained verbs too: buttresses 20 / 490, bolsters 18 / 450, seconds 3 / 245, affirms 2 / 180,
  endorses 1 / 205, upheld 34 / 165, "finds backing" 10 / 215 (each with rarest word count 0).
  - The exceptions are "vouches for … on the strength of" at 177 / 390 and "corroborates" at 56 / 400.
- So an untrained verb is mostly read as **support**: 3,069 errors in 3,220 untrained negative sentences, against 324 in 3,850
  positive ones.
  - kit40 found the same direction for one verb (RESULTS_kit40_posthoc C3).
    - "opposes" did not occur as a kollektiv fact in the training rows.
    - s45 read it as support in 97 of 97 sentences, and run35 in 35 of 68 of one template.
    - The other seeds read it right.
    - That note ended: what a validation set needs is "unseen verbs of negation".
  - C8 supplies ten of them, and no seed reads them.
- Other classes:
  - `verified`: 152 extra atoms;
  - `closed`: 71 omissions, all on "All the evidence there will ever be about statement s is already in" (71 / 155).

## Reading

- C8 does not test the selection rule. The blind sets are too hard for every seed, so the rule rejected all five.
  - "Confirmed" here means only that nothing was off the diagonal.
- The kit40 reader does not generalise to evidence verbs it has not met. A negative verb it does not know is mostly read as
  support or left out.
  - This is post hoc. It rests on one sampler run, ten negative verbs and five adapters of one recipe and base model.
  - "Never met" is measured by word counts in the training user text, not by what the model knows from pretraining.
- **Hypothesis, not tested:** the trained readers map polarity from a small set of cue words ("against", "opposing", …) and default
  to `pos` for an evidence verb without a known cue.
  - That would explain the asymmetry: an unknown positive verb is right by default.
  - It would also explain why kit40, with fewer wordings, missed it.
- **Limits:**
  - one blind sample of 320 worlds;
  - V and T come from the same sampler and spec, so they share wordings. T is not independent of V in wording, only in worlds.
  - The template match is exact. A training sentence that differs by a word counts as not seen.

## Correction (02.12.2026, 23:22 UTC by date -u)

- **What was wrong.** The first version of this note (27996716) said that "denies" occurs in training only for the author.
- **Why.** That rested on the first 8 lines of a grep's frequency list, not on the whole list.
- **Who found it.** The coordinator, in their recount.
- **What the full count shows.** A grep of the kit35 split files gives these 325 occurrences:
  - 160 for the author: "x denies being the writer of …" 85, "Participant x denies composing …" 75;
  - 165 for a peer's lack of knowledge, the no-knowledge counterpart of `peer_offers`: "A peer within reach denies that it …" 28,
    "Someone else denies having knowledge …" 25, "… another member denies offering knowledge" 25, "A peer denies it knows …" 24,
    "A partner denies that it …" 23, "Someone out there denies knowing about …" 21, "Another member denies it knows …" 19.
- **What stays.** "denies" is never used as evidence against a statement. The table row and the reading are unchanged.

## Files (not in the repo, kept with SHA256SUMS)

The kit41 data directory's `c8scores/` holds:
- the downloaded answers (`answers/`, with vi-ft-kits' SHA256SUMS);
- both scorer outputs and stderr files;
- both runs of the post-hoc diagnostic.

Its SHA256SUMS has sha256 824dd46c… and covers the scorer and diagnostic outputs and their stderr files.
