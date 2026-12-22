# Z17 gate reading 1 (2026-12-13): the failures by named class

Run: `gate_v3e`, items d051–d300, reader v3e, judge v2p with tau de 2.12685 / en 0.0094 (run record `sat_20261213/RUN_RECORD.md`,
ledger commit ec8c0296). The verdict is no-go (`z17_gate.py` exit code 3), recounted by the coordinator.
Written 2026-12-13 after the gate reading. The counts come from `scripts/z17_failures.py` (commit 3c1319a0) over the gate's
`results.jsonl` (sha256 7a9dcddf…, `sat_20261213/gate_SHA256SUMS`). The classes are mechanical rules, listed in the script's docstring;
the first rule that matches decides.

**Caveat for any amendment.** This analysis reads gate items. A fix derived from it and then measured on the same gate items is not
a blind test. The prereg forbids choosing on gate items (`z17_select.py` refuses them), and that rule is about the same risk.

## Correction

At about 12:12Z I told the coordinator that no G, T or C1 item contains a classical-negation atom. That was **wrong**: my check
looked only at the predicate name before the first parenthesis. Counted correctly, 46 of the 66 failed G rows and 12 of the 31 failed
C1 rows miss a classical-negation atom. On the tune items (d001–d050) such items are rare: 2 failed G rows per language for v3 and
v3e. Tune could therefore barely see the class, but not "not at all", as I had said.

## Reader: G texts (bar: at most 6 wrong of 250 per language)

| Class | de | en | What the reader does |
|---|---|---|---|
| plain_negation_as_not | 23 | 23 | writes `not p(x)` (default negation) for a plain "ist nicht p" / "is not p"; should be `-p(x)` |
| entity_slip | 8 | 6 | writes another entity than the sentence names, mostly `eta` or `theta` for `zeta` |
| class_line | 2 | 2 | a class fact missing or invented (`holds(invoice(gamma))` with no such sentence) |
| dropped_reason | 0 | 2 | leaves out the reason "x is an invoice" |
| **failed** | **33** | **33** | of 250 each |

Examples (2 per class; complete rows in `results.jsonl`):
- plain_negation_as_not, d058 de: missing `because(public(epsilon),-expensive(epsilon))`, `holds(-expensive(epsilon))`; extra
  `because_not(public(epsilon),expensive(epsilon))`. d063 de: the same pattern with `outdated(alpha)` / `-expensive(alpha)`.
- entity_slip, d057 en: sentence "The department epsilon belongs to the cabinet zeta because …". The reader's own "# " line is
  correct, its rule line is `belongs_to(epsilon,eta) <- helps(zeta,epsilon).` d095 en: "The intern theta lies in the intern zeta …" →
  `lies_in(theta,theta) <- reads(zeta,theta).`
- class_line: d140 de, extra `holds(invoice(gamma))`; d117 en, missing `holds(database(gamma))` (gamma appears only as an object).
- dropped_reason: d167 en, "… because delta is an invoice and it cannot be derived that …" → `defective(delta) <- not expensive(delta).`;
  d174 en, missing `because(outdated(eta),manual(eta))`.

## Reader: C1 texts (bar: at least 48 of 50 per language)

| Class | de | en | What the reader does |
|---|---|---|---|
| plain_negation_as_not | 6 | 6 | as above |
| self_loop | 3 | 4 | a rule with its own head as reason, e.g. `switches_off(theta,delta) <- switches_off(theta,delta).` |
| dropped_reason | 2 | 1 | a reason of a free sentence is left out |
| class_line | 1 | 2 | a class fact invented |
| direction_swap | 1 | 1 | "A, and therefore B" read as B because… reversed: `monitors(delta,eta) <- sets_up(eta,delta).` |
| other | 2 | 2 | invented reasons from a "Da … ist" clause (d074); an invented fact `holds(manages(eta,theta))` (d091) |
| **failed** | **15** | **16** | of 50 each |

Examples:
- self_loop, d052 de: "theta schaltet delta ab; deshalb gehört delta zu theta, und deshalb liegt delta auch in theta." → extra
  `because(switches_off(theta,delta),switches_off(theta,delta))`. d057 en: extra `because(helps(zeta,epsilon),helps(zeta,epsilon))`.
- direction_swap: d060 de, "Das Handbuch delta überwacht den Kunden eta, und deshalb wird delta von eta eingerichtet." →
  `monitors(delta,eta) <- sets_up(eta,delta).`; d059 en, "delta waits for theta, and that is why theta refers to delta." →
  `waits_for(delta,theta) <- refers_to(theta,delta).`
- dropped_reason: d053 de, missing `because(accesses(epsilon,gamma),reads(epsilon,gamma))`; d072 en, missing
  `because(sets_up(eta,delta),helps(delta,eta))`.
- class_line: d081 de, extra `holds(database(beta))`, `holds(database(gamma))`; d078 en, extra `holds(cabinet(eta))`.
- other: d074 de/en, extra edges from "Da alpha ein Praktikant und veraltet ist, …"; d091 de, extra `holds(manages(eta,theta))`.

The C1 sentences carry several claims, or a reason before its claim ("A; deshalb B"). The v3 format asks for one claim line per sentence.
The self_loop, direction_swap and dropped_reason classes all occur in such sentences. That is a hypothesis from the examples, not
counted.

## Reader: M2 (bar: 95 %)

0 of 86 recovered per language. All 172 rows are plain_negation_as_not. The diagnosis sent to the coordinator at about 12:12Z holds:
- the renderer, the grammar (`gbnf_bt_v3` allows `-` in a rule body) and `expand()` are correct; a counter-check shows
  `expand("expensive(theta) <- -active(theta), customer(theta).")` gives the M2 target;
- no row of gate_v3e, tune_v3 or tune_v3e contains a `-` literal, while tune_v2 has 6;
- reader v2 recovered 24 of 26 on 06.12.

Corrected: the statement in that report that "no g/t/c1 item contains a classical-negation atom" was wrong (see the correction above).

## Judge: planted errors N (bar: at least 92 % overall and 80 % per type, at most 6 G texts flagged)

| Language | Found | By type (found/planted) | G flagged |
|---|---|---|---|
| de | 163/248 (65.7 %) | agreement 115/148, verb_position 38/52, case_article 9/27, separable_prefix 1/21 | 4/250 |
| en | 198/250 (79.2 %) | agreement 159/208, article 39/42 | 3/250 |

Misses by reason: `below_threshold` = the judge's own text said no on some sentence but the score stayed below tau; `judged_yes` =
yes on every sentence.

| Language | judged_yes | below_threshold |
|---|---|---|
| de | 57 (separable_prefix 19, case_article 13, agreement 13, verb_position 12) | 28 (agreement 20, case_article 5, verb_position 2, separable_prefix 1) |
| en | 51 (agreement 49, article 2) | 1 (article 1) |

Examples:
- de separable_prefix, judged_yes: d053 "Der Schrank epsilon zugreift auf den Praktikanten gamma, …" (score −3.35); d055 "Der Rechner gamma
  zugreift auf den Kunden delta, …" (−2.56).
- de case_article, judged_yes: d069 "Die Rechnung delta verwaltet dem Kunden epsilon, …" (−4.58).
- de agreement, below_threshold: d062 "Der Schrank epsilon sind aktiv, …" (verdict "nein: Kongruenz", score 0.50 < 2.13).
- de verb_position, judged_yes: d059 "…, weil der Rechner delta wartet auf den Rechner theta." (−8.97).
- en agreement, judged_yes: d053 "… because the intern gamma are outdated …" (−0.69 < 0.0094); d054 "The database eta switch off …" (−2.23).

By Z17_GATE.md, a judge failure alone does not keep the set closed: the language then opens without judge calls. The reader decides
the gate.

## What the classes say about a second reading (assessment, not a decision)

- **G**: fixing plain_negation_as_not completely would leave 10 failures per language (bar 6). Reaching the bar also needs most entity
  slips fixed. Checked per slipped atom, whether the wrong entity occurs in the reader's own sentence:
  - only d057 and d128 write an entity the sentence does not name (`eta` for `zeta`). Restricting each sentence's grammar to its
    named entities (a code fix) would catch 2 of 8 de and 2 of 6 en;
  - the other 10 rows are reflexive doubles: `works_for(eta,eta)` for `works_for(eta,zeta)`, and likewise d095, d184, d204, d268,
    d271, d272, d279;
  - in 13 of the 14 rows the lost entity is `zeta`; d268 de loses `beta`. Hypothesis: `zeta` and `eta`/`theta` share tokens under the
    grammar. Not tested.
- **C1**: with plain negation fixed, 9 (de) and 10 (en) failures remain against a bar of 2. They are self_loop, direction_swap,
  dropped_reason and other classes in multi-claim sentences. Tune has no C1-type texts (C1 texts are gate items d051–d100), so a fix
  cannot be selected on dev items without new C1-style dev texts.
- My assessment: a realistic path to the reader bar in reading 2 **today** does not exist. Reading 2 is the last one. A fix designed
  from these gate failures and tuned without C1-type dev texts would most likely spend it on a predictable no-go. I recommend keeping
  the last reading until the fixes have been developed and measured on new dev material (d001–d050 plus fresh C1-style texts).
