# RESULT Z13-2P — the same items in other words

Prereg: `docs/PREREG_Z13_2P.md`, frozen 2dbc0b29 (2026-11-29T11:12:37Z, sha list `docs/PREREG_Z13_2P.sha256`).
Scorer: `scripts/z13_2p_score.py`, commit ea3c7d53 (sha256 c7fd62e3…8b11). It was written after the freeze and after the 35B arms,
before any Z13-2P outcome was opened. It passed a self-test on Z13-2's known result first
(`scripts/z13_2p_score_selftest.sh`: +26.12 points, CI [20.23, 32.17]).

Scoring: one run, 2026-11-29 16:41:54–16:41:58 UTC, after all twelve arms had finished. The 35B arms ran 11:26–13:17 UTC and the
4B arms 16:03–16:39 UTC. Output `test_score_2p.json`, sha256 e1dad64fb80481173f0e011ee9280b86a58464653ff5df12fe29c03792ef3a66.
Every input hash is listed at the end.

## Verdicts by the frozen rules

| Line | Rule (§6) | Value | Verdict |
|---|---|---|---|
| T1, threshold | S goal right ≥ 90 % of the non-excluded P1 items | 420 / 490 = 85.71 % (one-sided 95 % CP lower bound 82.85 %) | **does not hold** |
| T1, prediction | S loses less than S_small | P1: S loses 14.29 points, S_small −0.61 (a gain). P2: 13.06 vs −0.20 | **not met (reversed)** |
| T2 | S − R_f on P1: the lower CI bound > 0 | +10.82 points, CI [2.81, 18.90], n = 490, McNemar p = 9.1·10⁻⁵ | **holds** |

The conditions behind the verdicts:
- **Exclusions:** 0 of 490 at P1 and at P2. The overall bound (163) and the per-type rule (a third of a type) do not apply, so
  every verdict stands.
- **Template baseline:** S_T is 490 / 490 = 100 %. It is not below 95 %, so the T1 verdict is not reported with an S_T caveat.
- **O:** O does not read the question, and it stays at Z13-2's 490 / 490 (§6, last line).
- **Validity (§6a):** every arm and level is within 5 % invalid. Only two 4B reader arms have invalid rows: R_f_small at P1 1 of
  490, and Z13-2's R_f_small template rows 6 of 490. No reader round has finish = length.

## Descriptive results

**T1 per arm and level** (goal right; the pair is against the same arm's template rows on the same ids):

| Arm | Template | P1 | P2 |
|---|---|---|---|
| S (35B) | 490 / 490 | 420 (−14.29 points, CI [−18.54, −10.31]) | 426 (−13.06, CI [−17.15, −9.29]) |
| S_small (4B) | 482 / 490 | 485 (+0.61, CI [−0.83, 2.07], McNemar p = 0.58) | 483 (+0.20, CI [−1.39, 1.80], p = 1.0) |

**T2, S − R_f** (right, paired, anchor-clustered CI):

| Pair | Template | P1 | P2 |
|---|---|---|---|
| 35B: S − R_f | +26.94, CI [21.12, 32.94] | +10.82, CI [2.81, 18.90] | +11.22, CI [3.25, 19.32] |
| 4B: S_small − R_f_small | (Z13-2) | +36.20, CI [29.34, 43.16], n = 489 | +35.51, CI [28.72, 42.45] |
| 27B, Z13-2 H1 recomputed | +26.12, CI [20.23, 32.17] | — | — |

Reader counts, right of 490:
- 35B R_f: template 358, P1 367, P2 371.
- 4B R_f_small: template 308, P1 307, P2 309.

The readers did not lose from the wording.

**T3, losses by cause** (`by_cause`, final round):
- S at P1: 70 goal_none; at P2: 64 goal_none. There is no wrong type and no wrong entity.
- S_small at P1: 5 goal_none; at P2: 6 goal_none and 1 wrong_type. Its template rows had 8 goal_none.

## Where the 35B's loss is (descriptive, read after scoring)

**All 70 P1 losses are in one type, count_containers.** It got 30 of 100 right at P1 and 36 of 100 at P2. The six other types
are 100 % at both levels. The 4B got 95 of 100 right on the same paraphrases.

- **The path to "none":**
  - 40 of the 70 failed P1 rows first emitted `count_guests` on the asked host.
  - The frozen validity check refused that ("count_of_a_non_node"), and the second round answered `goal(none)`.
  - The other 30 answered `goal(none)` at once.
  - Over P1 and P2 together (200 rows), the first round chose count_guests 77 times, count_containers 66 times and none
    57 times.
- **The wording:** the glossary intent for the type is "how many packaged application instances are currently up on the machine
  {host}" (`scripts/z13_2p_glossary.json`). Rule 1 bans the word "container", so the paraphrases say "app instances", "packaged
  application instances", "isolated app instances", and in German "Anwendungsinstanzen" or "gekapselte Anwendungen". The 35B
  reads this as guests (virtual machines) or as outside the fixed question set.
- **Language and host name** (P1, per 50 rows):

  | | host name contains "docker" | other host name |
  |---|---|---|
  | English | 5 of 27 right | 0 of 23 right |
  | German | 20 of 27 right | 5 of 23 right |

  The 4B shows no such split: 95 of 100 right, with misses in both cells.
  - **Hypothesis**, not tested: without the type noun, the 35B uses the host name as its cue for containers.
  - **Hypothesis**, not tested: the English phrasing ("app instances", "packaged application instances") is read more readily as
    virtual machines than the German.
  - Neither was predicted. Both were read post hoc from the same rows they describe.
- **On that type, the reader is better than the rule path.**
  - On count_containers at P1, R_f has 91 of 100 right and S 30.
  - On the other 390 P1 items, S has 390 and R_f 276.
  - So T2's drop from +26.94 to +10.82 comes entirely from one type's translation. It does not come from the rule path's
    solving or retrieval, which are held constant (§5).

## What the literature says about this (read 2026-11-29, after scoring)

- **Spider-Syn** (Gan et al., ACL 2021, https://aclanthology.org/2021.acl-long.195, arXiv 2106.01065, §4.2 Table 1).
  - Text-to-SQL parsers trained on Spider lose about 20–30 exact-match points when schema words are replaced by synonyms, for
    example RAT-SQL+BERT 69.7 → 48.2.
  - The authors attribute it to reliance on "the lexical correspondence" between question and schema (§4.6).
  - BERT models drop less, "but the drop is still significant" (§4.2).
  - Our rule 1 does the same thing: it removes the predicate's own noun.
- **Dr.Spider** (Chang et al., ICLR 2023, arXiv 2301.08881, §5.1 Table 3).
  - On column-synonym perturbations, every model drops 12.6–21.2 execution-accuracy points.
  - Codex is in Appendix B (Table 16). That table was read only through a summary, not verbatim. As summarised, Codex drops
    −13.7 on column-synonym, no less than the fine-tuned Picard's −13.8.
  - So "a larger pretrained model is more robust to synonyms", the basis of our prediction, has no support there either.
- **Reading.**
  - The size of the 35B's loss, 14 points overall and concentrated where a schema word was replaced, is in the range these
    benchmarks report.
  - The reversal (the 4B loses nothing) is not explained by them. It is our own observation on one type, with one paraphrase set
    and one run of each model.
  - Our prediction rested on FLD's null result and on the gaps of RuleTaker and CLUTRR (§2, §6). Those concern reasoning over
    paraphrased rules, not mapping a question onto a fixed predicate set. For the mapping step, the synonym-robustness work above
    is the closer literature, and it was not in §2.
  - This is a correction of the prereg's framing. The verdicts are unchanged.
- **Abstention:** Wen et al., *Know Your Limits*, TACL 2024 (arXiv 2407.18418), treats abstention as a capability with its own
  failure in both directions. The 35B's losses are all abstentions after an unsure mapping, not wrong atoms. The validity check
  turned a wrong type into "none" 40 times, and none of the 70 became a wrong answer.

## Limits, named

- **One paraphrase set and one run per model.** The 35B runs with speculative decoding (draft-mtp), and it has no repeat record.
  The user declined the proposed check at the freeze. The type concentration makes chance unlikely as the whole story, but its
  share is not measured.
- **The glossary intent is ours.** The intent for count_containers was written by us before the freeze, and the banned-word list
  made the writers follow it closely (§4b glossary echo). A different intent wording might not trigger the guest reading. That is
  a property of this set, not of "paraphrase" in general.
- **The back-mapper is one model family.** It found the type in every case (0 mismatches), so the paraphrases were recognisable
  to it and to the 4B. "Recognisable" is measured only by models.
- **The 4B's template rows come from Z13-2,** about 21 h earlier, with the same code, model and server build. The 35B's are from
  this run.
- **Facts and reference share one parser** (as in Z13 and Z13-2).

## Inputs (sha256)

- Z13-2 items `test_items.jsonl`: b643311c9a02b4025bb9ba8b09e059a29f09c9fda67fbff1b812ab50cfcfcd54
- `test_items_p1.jsonl`: 3be291ebba47d1d39165de219eb4c27f75f3b9265afdd2158ed522a059924b9b
- `test_items_p2.jsonl`: 151eb40e4926e4f8aa3eab6f3e39162cf367f246a9a744fdad67b58e51440432
- 35B arms:
  - `test_s_t.jsonl` 53b1720106e0bac27b8fd1cd296944d8e0b710e8bfbe27d122cb99d377d38c16
  - `test_s_p1.jsonl` 3d40f83df0965f8d8cfd03afca106d9af63c152b5ead7cb6dc47bf785237879c
  - `test_s_p2.jsonl` 4940ae5ece2d0d9c07ae3c7528d97d04d16d16c0a479adf466fcd4678e0681b2
  - `test_rf_t.jsonl` e4a0acf5f13ef1a6a8b44e8e866f3312883b220085511eba3d731683b0b358a2
  - `test_rf_p1.jsonl` fc69a8606dbf7a1fb6a8a24820b5150a3567bfed7463a9ef67566f0533f3b4ab
  - `test_rf_p2.jsonl` 59b42e4b95ce48b71118bc0ce2a6bd40124419febf84d353e16a0e9fb8dd8a61
- 4B arms:
  - `test_s_small_p1.jsonl` 795ec10f9e195c9ffc3d3320c8495ca501f02dd430ad6f1a967370cdb7fef134
  - `test_s_small_p2.jsonl` 334144e017487c74b35cd2ac10b78dc3b1b16e94bf177debb4c43a269938e325
  - `test_rf_small_p1.jsonl` b22b65c976957e3b3d3271003321673bf558ccc3bd2fa714bcf9aab10c5e4a9b
  - `test_rf_small_p2.jsonl` fdbf5745620e03bb68e421fd13298cf9209dabfbe6db7435675ff4bfee93ed10
- Z13-2 rows:
  - `test_s_small.jsonl` 374b64668e24da9ce4ed0b384cefd9d3ae901cb46e0be09f311c65b86b6f6426
  - `test_rf_small.jsonl` 686ee76d99ecd0ef84a7d87754a9e02b56ab0eeca651fc288d4b7f06bd14a009
  - `test_s.jsonl` c42514cf67feff2e6ff7f0f9d78893877450ee691386886bd59ad17776cd60fc
  - `test_rf.jsonl` 168210341725dbc1982711c4e7abb337d38f8262ee69537c0d82e4b5e2cd5d19
