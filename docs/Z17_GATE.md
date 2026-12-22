# Z17: when the sealed test set stays closed (2026-12-07)

Numbers and partial-opening rule accepted by the coordinator on 2026-12-07 (after 14:17Z); z17_gate.py was read by the coordinator at 2ca2de20.

Rule as code: `scripts/z17_gate.py`, tested in `tests/test_z17_gate.py`. It runs on dev items in the weekend window of
12.12.2026 and prints go or no-go. Not a test result and no change of a registered bar.

**Gate items:** d051–d300 (250 items), which no reader or judge has seen. d001–d050 shaped the prompts and do not count. C1 texts: 50
of the gate items, written beforehand by a blind subagent. The gate is run **once** per frozen set of instruments, and these items
serve **at most twice in all**: each further try with changed instruments would select on them. The code keeps a ledger
(`research/z17/gate_ledger.jsonl`) and refuses a third reading; new dev items are then needed.

## 1 The numbers (per language)

| instrument | measured on | go | registered bar on the test |
|---|---|---|---|
| reader | G texts, closed score | at most 6 of 250 wrong (2.4 %) | at most 20 of 600 (3.3 %) |
| reader | C1 | at least 48 of 50 | 95 % of 100 |
| reader | M1 omission detected | at least 95 % | 95 % |
| reader | M2 negation kind recovered | at least 95 % | none named |
| judge | N, planted errors found | at least 92 %, and at least 80 % of every error type with 20 or more cases | 90 % |
| judge | G texts flagged | at most 6 of 250 | at most 20 of 600 |

Missing or failed calls count against the instrument.

**Why not 95 % for the reader.** C1 at 95 % and H1/H2 at 3.3 % failures do not fit together: a reader that errs on 5 % of perfect texts
gives a perfect grammar a 3 % chance to pass H1. So the gate's main number is the reader on G texts. C1 says whose fault a failure is.

| true failure rate | gate passes (G, ≤ 6 of 250) | test passes (≤ 20 of 600) |
|---|---|---|
| 1 % | 0.99 | 1.00 |
| 2 % | 0.76 | 0.99 |
| 2.5 % | 0.57 | 0.92 |
| 3.3 % | 0.28 | 0.58 |
| 5 % | 0.03 | 0.03 |

The gate is stricter than the test on purpose: a wrong no-go costs a weekend, a wrong go costs the test set. Exact binomial.

## 2 What a failing instrument takes down

| fails | not measurable | still measurable |
|---|---|---|
| reader German | H1 (F3/F4), German F6/F8 | H2, H3, F9, H4, H5 |
| reader English | H2, English F6/F8 | H1, H3, F9, H4, H5 |
| judge German | H4 (it needs both languages), H5 (German only) | H1, H2, H3, F9 |
| judge English | H4 | H1, H2, H3, F9, H5 |

**Partial opening (what the code does).**
- **Reader fails in either language: the set stays closed.** H1 and H2 are the main claims. And while it is closed, the grammar can still
  be changed, which §3 suggests it needs.
- **Only a judge fails: open, without judge calls in that language.** The grammar is frozen by then, and its texts are stored. A judge
  improved on dev items only can read the same texts later, so nothing is spent for H4/H5. Condition (coordinator): that judge is
  frozen by sha before its first call on these texts, and nobody reads them until then.
- Spending the set is not final: a new seed and a new test lexicon make another one. That is then a second test and is reported as such.

## 3 Why the instruments fail now (dev run of 06.12.2026, d001–d050)

Reader, closed score: 16 of 50 German and 8 of 50 English G texts wrong. Read by hand:
- **Word meaning, 8 German items.** "Rechnung" becomes `report`, "arbeitet bei" becomes `waits_for`. The reader sees only English
  predicate meanings.
- **The output format, about 6 items in each language.** "weil … nicht ableitbar ist, dass N" also produces `holds(N)`, or a reason is
  listed as a fact but not as a reason.
- **One endless list, one real ambiguity** (German): "Die Datenbank delta liest die Abteilung eta" has two grammatical readings, because
  nominative and accusative look the same. 38 of the 300 dev items hold such a main clause. Correction after a count: of the 8 such atoms in
  d001–d050 the reader missed this one; that the ambiguity was the cause is a hypothesis. The ambiguity itself is a fact, so it is fixed.

Judge, German N: agreement 19 of 21 found, verb position 8 of 12, case 4 of 12, separable prefix 0 of 5. It also flags 5 of 50 German and
2 of 50 English G texts that look correct to me, so **H4 would probably fail on false alarms alone, in English too**. And the N generator
is partly wrong: "auf dem Rechner wartet" (from "auf den") is correct German, so a judge is right not to flag it.

## 4 Proposed changes, dev items only, same models

Decided 2026-12-07: R-a, G-a, N-a and J-a are built (PREREG_Z17 Amendment 3). R-b is refused for now: with the German words a wrong noun in
our lexicon would go unnoticed. J-b is not built.

| | change | kind |
|---|---|---|
| R-a | reader: one sentence per call, answer as a rule (`H <- B, not N`), code expands it to holds/because/because_not. The format errors then cannot be written. Same for every arm | prompt and code |
| R-b | reader also gets the German word of each predicate. §4.1 forbids this ("never the lexicon mapping word → predicate"), so it is an amendment: H1 would no longer test the choice of words, which comes from the dictionary, only the grammar | amendment, only if R-a is not enough |
| G-a | grammar: no main clause whose subject and object cannot be told apart | grammar, before the freeze |
| N-a | N generator: no swap that leaves a correct sentence | code |
| J-a | judge: read the probability of "ja" from the same call, threshold fixed on d001–d050 | prompt and code |
| J-b | judge: compare the sentence with its mechanical variants (other case, verb position, prefix) by probability; flagged if a variant is more likely. It then only finds listed error types | new instrument, amendment |

J-a and J-b need logprobs; J-b also needs the probability of a given text. Neither is checked on the real server yet.

**Saturday:** variants on d001–d050, freeze, gate once on d051–d300, then the server check A/B/C (docs/Z17_STAGE2.md §8). Estimate 3–4 h.

## 5 Sources (read in the originals for this section, not in full)

- Hu & Levy, arXiv 2305.13264v2: yes/no questions about a sentence are generally worse than comparing probabilities, and judging a
  sentence alone is worse than judging a pair (results 2 and 3). Our judge is the weakest form they test.
- Ide et al., arXiv 2408.09639v2, Table 3: of two methods, the probability of yes/no and the sentence probability inside a template, the
  better one beats plain sentence probability for every model: 84–89 % on English pairs, 83–88 % on Chinese. No German.
- MultiBLiMP, arXiv 2504.02768v4: 94–99 % on German over the models listed, by comparing probabilities, agreement errors only. It says nothing on
  case, verb position or prefixes, where our judge fails.
- Crysmann et al., COLING 2008 (C08-1020): a pattern-based checker was best for detecting errors in German and English; deep grammars
  added the correction. So a rule-based checker is an option without any model; not tried here.
- Allamanis et al., arXiv 2402.08699v2 (limitations): in a round trip the two directions are coupled, so a weak one spoils the measure.
