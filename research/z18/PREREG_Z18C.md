# Z18c PREREG (frozen): a code analysis of the ProverQA-hard and FOLIO breaks

Status: **frozen** after the coordinator's check of draft e66640fe (2026-12-15: OK in design, five changes, all made here: ties
count against H in F1, explicit verdict table with the floors, Wilson intervals beside F2, recovery overlap beside, full pins in
`PREREG_Z18C.sha256`). Code and tests are pinned with it. The coordinator checks this freeze before step 0. Nothing has been counted. No reader output of ProverQA-hard or FOLIO has been opened
for this strand; the only look at those files so far is the field names of the source records (`answer, conclusion_fol, context, id,
nl2fol, options, question, reasoning` for ProverQA-hard; `conclusion, conclusion-FOL, label, premises, premises-FOL` for FOLIO).

User decision 2026-12-15 (relayed by the coordinator, about 10:57Z): option b. CPU only, existing outputs and data only, no GPU, no new
model run, no new blind set. The inventory-conditioned reader (test of explanation (i)) stays parked.

## 1. Question

Z18b showed on fresh ProntoQA items that the plural surface form of universal sentences ("Xs are Y", also "All Xs are Y") is the
main break of the reader R1.7, and that the singular form ("Every X is Y") reads well. ProverQA-hard and FOLIO use real English words
and broke earlier in Z18 (statement predicates often absent from the context: RESULT_Z18 §5.4). **Is the plural universal surface
form also the main break on these two benchmarks, or is it something else (sentence shape, structure, naming of real words)?**

## 2. Inputs (read only; nothing else is opened)

| what | path (under the data directory of Z18) | sha256 |
|---|---|---|
| reader outputs R1.7 s1 / s2 / s3 (primary scoring set, Amendment 1) | `main/rerun/final/fol_R1.7_s{1,2,3}.jsonl` | 422e8c4f… / 3245d82a… / daaec430… |
| reader outputs R0.6 s1 / s2 / s3 (reported beside) | `main/rerun/final/fol_R0.6_s{1,2,3}.jsonl` | 973301f0… / 3621ebdd… / 34a6a5c4… |
| test items | `kit/items/items_proverh.jsonl`, `kit/items/items_folio.jsonl` | 57d463af… / 1f898d31… |
| gold labels | `step3/gold_proverh.jsonl`, `step3/gold_folio.jsonl` | b37b81b8… / ecca5f25… |
| gold FOL, ProverQA-hard (`nl2fol`, `conclusion_fol` only) | `src/ProverQA/dev/hard.json` | 79428ef6… (pinned in DATA_Z18.sha256) |
| gold FOL, FOLIO (`premises`, `premises-FOL`, `conclusion`, `conclusion-FOL` only) | `src/FOLIO/data/v0.0/folio-validation.jsonl` | 6922c988… (pinned) |
| primary score JSON (to check that step 0 reproduces it) | `main/score/score_primary.json` | 4ee8a90e… |
| reader training sentences (training-form count, beside) | `kit/data/r_train.jsonl` | 56594eed… |

Code used unchanged: `z18_fol.py` f4643e21…, `z18_score.py` 9854825c…, `z18_split.py` 8c11d631…. New code: `z18c_breaks.py` and
`test_z18c.py` (written after this plan is accepted, frozen by sha before any count). Full hashes go into `PREREG_Z18C.sha256`.
Not read: the E1.7 label outputs, `reasoning` and `options` text of ProverQA, anything of ProntoQA, any other strand's files.

Output: counts only (no sentence, formula or symbol text), as in `z18_explore.py`.

## 3. Units and alignment to gold FOL

- **Line** = one item sentence or the statement, exactly as in the items file. Its reader formula is the row with that key.
- **Gold line**, by exact string match after `strip()`: ProverQA-hard — the `nl2fol` entry whose key equals the sentence; the
  statement → `conclusion_fol`. FOLIO — the premise whose stripped text equals the sentence, with the `premises-FOL` entry at the
  same index; the statement → `conclusion-FOL`. If the exact match finds nothing, one fixed second rule: both sides with runs of
  whitespace made one space and one trailing `.`, `!` or `?` removed (matches by this rule are counted). No match, or two
  different formulas for one sentence → "no gold".
- Gold formulas are read by the frozen parser: ProverQA `canonical(parse(…))`, FOLIO `folio_formula`. A gold line that does not
  parse → "gold unparsed".
- **Gold oracle:** `decide(gold premises, gold statement)` with the frozen solver, `extra=0`, as the scorer.
- **Eligible item:** every line has a parsed gold line, and the gold oracle equals the gold label. Not eligible items are counted
  by reason (no gold, gold unparsed, oracle ≠ label) and leave the repair analysis.
- **Step 0 (check, blocking):** the code's `decide` on the reader lines of every item reproduces the frozen scorer's per-item result
  for all six reader runs. Any difference → stop and report; nothing else is counted.

## 4. The three classifications (by code, first match wins; fixed here)

Conventions: names are compared where the scorer compares them, after `canonical` and the item's `plural_merge` (the reader's
parsed lines of one item together, the gold lines of one item together). Traversal order is the AST order (left operand before
right, atom arguments left to right); variables are renamed by binding order for the skeleton. A line with several deviating
positions gets the kind of the first one in traversal order; all deviating pairs are counted beside.

### 4.1 Reader/parser failure class of a line (needs its gold line)

The **skeleton** of a formula is its canonical AST with predicates renamed `P1, P2, …` and constants `c1, c2, …` in order of first
occurrence. The **item name map** sends each gold predicate (and constant) to the reader name that sits in its position most often
over all skeleton-equal lines of the item (tie: the reader name equal to the canonical gold name if it is one of them, else the
lexicographically first).

1. `runaway`: the reader row ended as runaway.
2. `unparsed`: the reader line does not parse (sub-class: the parser's failure reason).
3. `structure`: skeleton differs from the gold skeleton. Sub-classes, first match: `polarity` (equal after removing every negation
   on both sides), `granularity` (different number of atoms), `connective` (anything else).
4. `constant`: skeleton equal, a constant differs from the item name map.
5. `naming`: skeleton equal, a predicate differs from the item name map. The deviating name pair (reader name, map name) gets a
   kind, first match, on the canonical names split at `_`:
   - `function-word`: equal after dropping the tokens is, are, a, an, the, be, been, being;
   - `inflection`: equal after a fixed lemma rule per token (ies→y, then trailing es, s, ed, ing removed);
   - `negation`: equal after dropping the tokens not, non, no;
   - `granularity`: the token set of one is a strict subset of the other's;
   - `different-word`: no token shared;
   - `other`.
6. `clean`: none of the above.

### 4.2 Surface form of a line (from the sentence and its gold formula)

1. `fact`: the gold formula has no quantifier.
2. `existential`: the outermost quantifier is ∃.
3. Universal (outermost ∀), split by the first finite form of be/have/do in the sentence (whole word, case-insensitive):
   - `univ-plural`: are, were, have, do, aren't, weren't, haven't, don't;
   - `univ-singular`: is, was, has, does, isn't, wasn't, hasn't, doesn't;
   - `univ-unmarked`: none of these words.
4. `other`: anything else (for example a negated quantifier at the top).

Reported beside, not used for the decision: the first word of the sentence (All, Every, Each, Any, Anyone, Everyone, No, If,
Some, other), and the count of universal lines where first word and verb rule disagree: a plural quantifier word (All) with
`univ-singular`, or a singular one (Every, Each, Any, Anyone, Everyone) with `univ-plural`.

Why number and not the quantifier word: Z18b separated "Xs are" and "All Xs are" (both failed) from "Every X is" (read well); the
break followed grammatical number, not the quantifier word (coordinator's check of this draft).

### 4.3 Rule shape of the gold formula

First match in this order:
1. `existential`: an ∃ anywhere;
2. `multi`: two or more quantifiers, or one quantifier and an atom of arity ≥ 2;
3. `univ-biconditional`: a ∀ and a ↔ anywhere;
4. `univ-disj-or-xor`: a ∀ and a ∨ or ⊕ anywhere;
5. `univ-conj-antecedent`: outermost ∀ whose body is → with a ∧ in its antecedent;
6. `univ-simple`: outermost ∀ whose body is atom → literal (a literal is an atom or a negated atom);
7. `ground-literal`: no quantifier, a literal;
8. `ground-compound`: no quantifier, anything else;
9. `other`.

## 5. Line repair (the counterfactual, by code)

**Repair of a set L of lines** = each line in L gets the gold formula written in the reader's own vocabulary (every gold predicate
and constant replaced by its item name map; a gold name the map does not hold keeps its canonical gold name); all other lines stay
as the reader wrote them (after the item's plural merge). A line outside L that is `unparsed` or `runaway` keeps the item a
failure of that class. Then `decide_ast` (frozen) again. An item is **recovered** by L if it was wrong before and is right after.
Consistency count (beside): the repair with L empty must give the step-0 result; items where it does not are counted and left
out of the repair counts.

Repairs per eligible item, each counted separately:
- `all`: every line (the ceiling in the reader's vocabulary; differs from the oracle only where the map merges two gold names, a
  count reported as `merge`);
- by surface class (§4.2): one repair per class, the lines of that class that are not `clean`;
- by failure class (§4.1): one repair per class;
- by rule shape (§4.3): one repair per shape, the lines of that shape that are not `clean`.

## 6. Hypothesis, decision and what falsifies it (fixed before counting)

**H (transfer of Z18b):** on this benchmark the plural universal surface form (`univ-plural`) is the main break.

Decided per benchmark on R1.7's median seed: s3 on both benchmarks (RESULT_Z18.md line 81, ProverQA-hard 156 / 500, and line 84,
FOLIO 76 / 204; both rows marked "(median)"). Population: the eligible items that are wrong before repair (W items). All counts
are over the eligible items only.

- **(F1)** the `univ-plural` repair recovers **≤** (not <) the recovery of some other single surface class (`fact`, `existential`,
  `univ-singular`, `univ-unmarked`, `other`). A tie is not ahead. F1 is decided whatever the number of `univ-plural` lines.
- **(F2)** the break rate (share of lines not `clean`) of `univ-plural` lines is ≤ that of `univ-singular` lines, on point
  estimates. The Wilson 95 % interval of both rates and both line counts are reported beside (decide nothing). Decided only when
  there are at least 30 `univ-plural` lines **and** at least 30 `univ-singular` lines over all eligible items; otherwise F2 is
  "undecided".
- **share** = recovered by the `univ-plural` repair / recovered by the `all` repair (0 if `all` recovers nothing).

Verdict, first matching row wins; every combination is covered:

| # | condition | verdict |
|---|---|---|
| 1 | eligible items < 50 % of the benchmark, or W items < 30 | NOT TESTABLE |
| 2 | F1 holds | FALSIFIED (a form that is not strictly ahead cannot be the main break; holds even with < 30 plural lines) |
| 3 | F2 undecided (fewer than 30 `univ-plural` or `univ-singular` lines) | NOT TESTABLE |
| 4 | F2 holds | FALSIFIED |
| 5 | share ≥ 0.5 | SUPPORTED |
| 6 | share < 0.5 | PARTLY (strictly ahead of every other surface class, not the main share) |

- **Robustness label:** the verdict is "stable over seeds" if R1.7 s1 and s2 give the same verdict, else "seed-dependent". R0.6's
  three runs are reported beside and decide nothing.
- **Recovery overlap (beside, decides nothing):** a single-class repair cannot recover an item that also has broken lines of
  another class. Per benchmark and run: the number of W items whose not-`clean` lines lie in exactly one surface class, in two or
  more, and in none (all lines clean, the break is elsewhere); and the `univ-plural` recovery restricted to the first group.

Reported beside (decide nothing): the recovered counts of every repair for all six reader runs; line counts by failure class ×
surface class × rule shape; the naming kinds; the eligible and gold-reason counts; the same surface-class count over the reader
training sentences (`r_train.jsonl`, needs no gold: plural/singular/unmarked by the §4.2 verb rule on sentences the training
target writes with an outer ∀); items whose statement predicates are absent from the context (as RESULT_Z18 §5.4).

## 7. Expectations (Schätzung, before any count)

- ProverQA-hard: H FALSIFIED. Hypothesis: its universal sentences are mostly singular ("If someone …", "Everyone who …") and the
  main loss is `naming` of multi-word real predicates (`granularity`, `function-word`) and `structure` on ⊕/∨ rules. Likely
  eligible share above 90 %.
- FOLIO: H PARTLY or FALSIFIED; `structure` the largest failure class. Eligible share lower (known label/FOL noise in FOLIO v0.0;
  Erinnerungswissen, not rechecked), possibly near the 50 % line.

## 8. Limits named now

- The classes are defined against gold FOL; a reader formula that is logically equivalent but shaped differently counts as
  `structure`. The repair measures it anyway (it can only help an item that was wrong).
- The item name map is built from the reader's own lines; if the reader is inconsistent in most lines, the majority is a weak
  anchor.
- These are existing, design-touched outputs: the result can steer a next recipe but is not an independent test (the ProntoQA
  contamination rule of RESULT_Z18 §5.5 applies here too: these 500 + 204 items count as design-touched afterwards).
- Read-check (GO given by the coordinator, only after the counts are frozen and sent): 20 lines per benchmark drawn by code
  (`random.Random(20261215)` over the sorted eligible lines of R1.7 s3), to see whether §4 assigns sensibly; it changes no rule
  and no count.

## 9. Sequence and run

1. This prereg, `z18c_breaks.py` and `test_z18c.py` (synthetic fixtures only) are committed together with `PREREG_Z18C.sha256`.
   Every line of the sha file passes `sha256sum -c` from the data directory of Z18 (the one holding `main/`, `kit/`, `step3/`,
   `src/`), with the code files given by their path relative to it through the worktree.
2. The coordinator checks the freeze commit and the sha file before step 0.
3. Step 0 (§3); if it does not reproduce, stop and report.
4. The counts; outputs go to the coordinator first.
5. Run on the workstation, one process: `OMP_NUM_THREADS=4 systemd-run --user --scope -q -p MemoryMax=8G PY -I
   z18c_breaks.py step0|count DATA_DIR OUT_DIR`, with PY the Z18b venv's interpreter (Python 3.12.3, clingo 5.8.3; system
   python3 has no clingo). Tests: `PY -m pytest -q -p no:cacheprovider test_z18c.py` (46 passed at the freeze).
