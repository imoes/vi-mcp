# Z18 C-b PREREG (frozen): a gold-and-scorer check on the corrected FOLIO release

Status: FROZEN, 2026-12-15 (revision 1: the coordinator's draft check of 4270149b, fixes 1–5, folded in). Nothing has been counted.
Code, tests and pins: `PREREG_Z18C2.sha256`. The coordinator checks this freeze before the run.

**Scope.** This is a check of gold formulas and of our frozen scorer, not a reader result. No model runs. No reader output is read.
No claim about the reader R1.7 / R0.6 may be drawn from it. CPU only, public data.

## 1. Why

Z18 and Z18c scored FOLIO with the frozen solver `z18_fol` against FOLIO v0.0 validation (204 rows). There, 27 of 204 items were not
eligible: either a gold line did not parse, or the gold oracle differed from the label (RESULT_Z18C.md §1). Brunello et al. (arXiv
2606.02837v2, Table 1) report 117 of 275 FOLIO validation formulas (42.5 %) as incorrect, and 17 corrected NLI labels. They released
corrected formulas and labels. Two questions follow, and both concern the gold and the scorer, not the reader:

1. Does our frozen scorer decide the corrected gold the way the release's own Z3 labels do? If not, our scorer, not the gold, is the
   limit on FOLIO.
2. Does the corrected gold agree with its labels under our scorer more often than the original gold does? That would show how much of
   the FOLIO ineligibility in Z18 and Z18c is gold noise.

C-a (re-scoring the frozen reader outputs against the corrected gold) was dropped: the release is built on the Hugging Face
validation split with revised premise text. Only 13 of our 204 v0.0 rows align, and a floor of 30 applies (commit 0c5503ee,
`Z18C2_ALIGN.sha256`). The 13 holds under the probe's normalisation: case folded, whitespace collapsed, a final period stripped, and
the old premises split into sentences. Exact string matching gives 10 (the coordinator's independent count). A reader run on the release texts is arm C-c of the B prereg. It is not part of this document.

## 2. Sources and pins

| What | Where | Pin |
|---|---|---|
| corrected release | https://github.com/dslab-uniud/Fixing-FOLIO-and-MALLS | commit `bac88aa1ca01c4b2fcf7ca05dad0a2c5623b2588` (2026-11-13T14:23:36Z) |
| data file | `core/dataset/datasets/folio/dataset_rawpairs.jsonl` (275 lines: 73 `story_*`, 202 `concl_*`) | sha256 `9265b6d30f78e73d24b3676ce78de5e89939e89219de95956e863c8cd0262c30` |
| paper | Brunello et al., Fixing FOLIO and MALLS, arXiv 2606.02837v2 (03 Sep 2026), EMNLP 2026 | PDF sha256 `84253bd5…` |
| solver | `research/z18/z18_fol.py`, frozen with Z18 (commit 8e704c31) | sha256 `f4643e21f4e0cf8236b16716b16d68fbfa5e377d4850b910c0a9b6fec484b951` |
| clingo | Python package in the Z18b venv (the Z18c step-0 interpreter) | 5.8.3, checked at run start |

The release's data files are **not committed** to any repository. The run clones the release at the pinned commit and checks the
sha256 before it reads a line. A mismatch stops the run.

**Licences, as found, not resolved** (all read on 2026-12-15):
- Release README lines 77–80: "**Code**: MIT"; "**Curated FOLIO and MALLS subsets**: CC BY 4.0 (matching upstream licenses)". The
  repository has no LICENSE file; the GitHub API reports `license: null`.
- Upstream FOLIO on GitHub (Yale-LILY/FOLIO, our clone at 5d7bb84c, 2023-12-21): LICENSE file "Attribution-ShareAlike 4.0
  International"; the GitHub API reports `CC-BY-SA-4.0`.
- Upstream FOLIO on Hugging Face (yale-nlp/FOLIO, dataset sha 4c1f14bf, last modified 2023-12-21): the card metadata gives
  `license: mit` (API field `cardData.license`, tag `license:mit`). The dataset is gated ("auto"), and the card text itself returned
  HTTP 401 without a login, so it is not read.
- These three statements disagree: CC BY 4.0, CC BY-SA 4.0 and MIT. If the share-alike term of the GitHub upstream applies to the
  corrected data, CC BY 4.0 may not be the right licence for the release. We do not resolve this. We redistribute nothing, cite the
  paper and the repository commit, and publish only counts and our own code.

**Reading level of 2606.02837v2.** The full text was extracted from the PDF (pdftotext, 1350 lines).
- Read verbatim: the abstract, the Introduction with its Contributions, §2–2.1, Table 1, Appendix B (split structure), Appendix D
  (release schema, ids) and the start of Appendix E.
- A subagent read the HTML v2 verbatim up to the start of Appendix E.
- Not read: the rest of Appendix E, and Appendices F–N. v1 is not read.
- **Inconsistency, as found:** §2.2 says "we corrected 17 such labels (∼8.4% of the dataset)". 17/275 = 6.2 % and 17/202 = 8.4 %.
  Hypothesis: the 8.4 % is relative to the 202 conclusions, not to the 275 instances. The paper does not say which; we report the
  paper's words and the two ratios.

## 3. Units and inputs

- **Conclusion item**: one `concl_<s>_<row>` record, joined to `story_<s>` (all 202 have a story). Old arm: story
  `FOL_sentence_old`, conclusion `FOL_sentence_old`, `label_old`, `label_old_z3`. New arm: story `FOL_sentence_new`, conclusion
  `FOL_sentence_new`, `label`, `label_z3`.
- **Premise lines.** Old story: `FOL_sentence_old` split at newlines, empty lines dropped (the paper's example, Appendix E). New story:
  `FOL_sentence_new` is one ∧-conjunction. It is split at every `∧` at parenthesis depth 0 (the **top-level ∧ split**).
  - Semantically, a set of premises equals their conjunction, so the split does not change the label when the pieces are
    well-formed.
  - It is needed because the frozen parser lets a quantifier's scope reach to the end of the line (`z18_fol` docstring).
  - A piece with a free variable fails as `unparsed` (the parser's own rule) and is counted. It is not repaired.
- **Background knowledge.** The 6 records with `NLI_requires_more_info` carry an extra formula. The release's `label_z3` is computed
  "plus eventually the information in the NLI_requires_more_info" (Appendix D). In the new arm it is added as one more premise line,
  split at top-level ∧ in the same way. The old arm has no such formula. To keep the arms symmetric, the 6 items are **excluded
  from the primary H1, H2, K1, M2 and M3** (primary population: the other 196 conclusions). They are reported separately: old arm,
  new arm with the extra premise, new arm without it.
- **Normaliser.** Every FOL string passes `z18_fol.folio_formula` (canonical names), then `z18_fol.parse` (exactly as
  `z18c_breaks.parse_gold` does for FOLIO), then `z18_fol.decide_ast(premises, conclusion)`, unchanged. This includes the plural
  merge and the bounded domain (`MAX_FRESH` 4, `MAX_GROUND_NODES` 200 000, 10 s per solver call).
- **Timeout per item**: each item runs in its own process. If it does not finish in 120 s wall clock, it is killed and gets the
  class `item_timeout`. If the process dies without an answer (for example at the memory limit), the class is `item_crash`.
- **Decided**: the solver returns True, False or Uncertain. Every other outcome is a named failure class (`unnormalized`,
  `unparsed`, `too_big`, `inconsistent`, `timeout`, `item_timeout`, `item_crash`, `unstable_timeout` (K2)). A failure counts as
  not equal to any label. A missing label also counts as not equal.
- The release label vocabulary: `label` and `label_z3` are in {True, False, Uncertain}; `label_old` adds one missing value;
  `label_old_z3` adds `not_parsable` (39). We read "Uncertain" as our "Uncertain". These values were read as vocabulary only; no
  agreement was computed.

## 4. Measures (all reported, split by record type and by `corrected` yes/no)

- **M1 parse coverage**: the share of FOL strings accepted by `folio_formula` + `parse`. Reported by arm (old/new), by record type
  (story line or piece / conclusion) and by `corrected`.
- **M2 solver = label**: per conclusion item, the decided label equals `label_old` (old arm) or `label` (new arm). Reported by arm,
  by the conclusion's `corrected`, by the story's `corrected`, and by `is_original_correct`.
- **M3 solver = Z3**: our label equals `label_old_z3` or `label_z3` among the items where both are decided. Disagreements are listed
  in full: id and both labels.
- **Beside** (from RESULT_Z18C.md, not recomputed): the Z18c eligibility on FOLIO v0.0, 177/204.

## 5. Hypotheses, falsifiers, decision

**H1 (scorer validity on corrected gold).** Among the primary conclusion items where both our solver (new arm) and `label_z3` are
decided, our label equals `label_z3` in at least 95 % of them.
- Falsified if the point estimate is below 0.95. The point estimate decides.
- NOT TESTABLE if fewer than 30 items are jointly decided.
- The verdict line also reports the jointly decided count out of 196 (and out of 202), the Wilson 95 % interval, and the same
  agreement for the old arm against `label_old_z3`. The old-arm figure is descriptive only.
- Reason for 0.95: two deciders of the same formulas should agree except where our bounded domain (at most 4 fresh constants) or our
  plural and name merge changes the problem. We allow 5 % for that and list every disagreement.

**H2 (gold noise).** Our solver reproduces the label more often on the corrected gold than on the original gold.
- Test: paired over the 202 conclusions, outcome "decided and equal to the arm's label". Exact one-sided McNemar (binomial on the
  discordant pairs), α = 0.05.
- Falsified if new ≤ old on the point estimate.
- NOT SHOWN if new > old but p ≥ 0.05.
- NOT TESTABLE if there are fewer than 10 discordant pairs.
- **Decomposition (frozen).** Each item gets a state per arm: `equal` (decided, equal to the label), `unequal` (decided, different)
  or `undecided` (a failure class or no usable label). The discordant pairs are split four ways:
  - new right only: from old `undecided`, or from old `unequal`;
  - old right only: to new `undecided`, or to new `unequal`.
- The full 3 × 3 table is reported. The **carrier** of the new-right-only count is the larger of its two parts (`tie` if equal).
- The RESULT may speak of "gold content" (wrong formulas corrected) only if the carrier is old `unequal` → new `equal`. If the carrier
  is old `undecided` → new `equal`, the gain is reported as parse/decide coverage, not as gold noise.

**Control K1 (split rule).** For conclusions whose story has `corrected` = no, the old story text and the new story text are the same
formulas. Only the form differs: newline lines versus one ∧-conjunction split at top-level ∧.
- **Pre-check, string level, before the solver.** For every story with `corrected` = no, the old newline lines and the new top-level
  ∧ pieces both pass the frozen normaliser (`folio_formula`, `parse`, `to_text`) and are compared as lists. Classes: `equal`,
  `piece count differs`, `normalised text differs`, `parse failure`, each with its ids.
  - A `piece count differs` or a `normalised text differs` separates "the split rule is broken" (e.g. a premise that is itself a
    top-level conjunction) from "the release changed uncorrected formulas silently". The ids are read to say which.
- Our decided label must be equal in both arms whenever the conclusion is also `corrected` = no.
- Each disagreement is listed. If there is any disagreement, the split rule is reported as not label-preserving, and C-c may not use
  it unchanged.
- K1 does not stop C-b.

**Control K2 (determinism).** Every item is decided twice, in two full passes inside one run.
- An item whose outcome differs between the passes in any arm, where every differing arm shows a timeout class (`timeout` or
  `item_timeout`) in either pass, becomes `unstable_timeout` in **all** its arms. It is a failure in both arms, so it can never be a
  discordant pair. Its count is reported before the verdict table.
- Any other difference stops the run (`stop.json`), and nothing is reported as a result.
- Wall times go to `timing.json`. They are not part of the comparison.

**Verdict table** (first matching row, per hypothesis):

| row | condition | verdict |
|---|---|---|
| 1 | the release commit, the data sha256 or the clingo version mismatches, or K2 finds a non-timeout difference | STOP, no result |
| 2 | the hypothesis's own floor not met | NOT TESTABLE |
| 3 | its falsifier holds | FALSIFIED |
| 4 | H2 only: p ≥ 0.05 | NOT SHOWN |
| 5 | else | SUPPORTED |

## 6. Expectations (written before any count; Schätzung)

- M1: new-arm coverage above old-arm coverage. The paper finds 29 syntactically incorrect formulas in the original (Table 1).
- H1: SUPPORTED, with a few disagreements from the bounded domain and the plural merge.
- H2: SUPPORTED.
- K1: holds. Risk: a story with an unparenthesised quantifier before a depth-0 ∧.

## 7. Limits

- The release covers the FOLIO validation split of the Hugging Face version, not the v0.0 split of Z18. The numbers do not transfer
  item by item to Z18/Z18c.
- `label_z3` comes from the authors' Z3 encoding, which we do not run. Agreement with it is agreement of two tools, not a proof of
  correctness.
- Our solver is a bounded-domain decider, not a complete first-order prover. Its disagreements with Z3 are expected to cluster there.
- The paper's appendices E (rest) to N are not read, so nothing from them is used.

## 8. Sequence and run

1. Coordinator check of the draft (4270149b): done, fixes 1–5 folded in (revision 1).
2. Code and tests: `z18c2_gold.py` (CLI `run RELEASE_DIR OUT_DIR`), and `test_z18c2_gold.py` (18 tests, synthetic fixtures only).
   They cover the split rule, the background-knowledge premise and its exclusion from the primaries, the failure classes, the item
   timeout, the K2 merge and stop, the K1 pre-check, the H2 decomposition, the McNemar test, the Wilson interval and the verdict
   rows.
3. Freeze: status line FROZEN; `PREREG_Z18C2.sha256` pins this file, the code, the tests, `z18_fol.py` and the release file; commit.
   Coordinator check of the freeze.
4. Run on the workstation. Items run one at a time, each in its own child process, so there is one heavy process at a time:
   `OMP_NUM_THREADS=4 systemd-run --user --scope -q -p MemoryMax=8G PY -I z18c2_gold.py run RELEASE_DIR OUT_DIR`. PY is the Z18b
   venv interpreter. Its path, the clingo version, the release HEAD, the data sha256 and the `z18_fol.py` sha256 are recorded in
   `summary.json`. K2's two passes are inside this one run.
5. `OUTPUTS_Z18C2.sha256` over all outputs. Outputs go to the coordinator before any reading or paper text. Before the verdict table,
   the RESULT gives:
   - the excluded background items (6);
   - the `unstable_timeout` count;
   - the failure classes per arm;
   - the K1 pre-check classes.
