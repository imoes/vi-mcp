# Z17 stage 2: the sentence plan in clingo, on the dev items

Under PREREG_Z17 (frozen ebcc8705 + Amendment 1), after the stage-1 gate (050add36, recounted by the coordinator: 230/230). Stage 2 is
development on the 300 dev items; nothing here is a test result. Model calls (dev round trip, dev judge) wait for a night window
booked by the coordinator; none has been made. All times 06.12.2026, `date -u`.

## 1 Sentence plan (rule-only, `research/z17/grammar/plan.lp` + `plan_de.lp` / `plan_en.lp`)

The coordinator asked for the sentence plan as clingo rules like the morphology. Input: the item's target as facts (mechanical
conversion in `scripts/z17_grammar.py item_facts`: atoms get integer ids, names become strings). Rules:
- **One sentence per derived target atom**, each derived atom explained exactly once (no repeated subtree; s(CASP) "justified above"
  is realised by never explaining an atom twice). Order: shown atoms first, then by level (higher first), then by id.
- **Main clause** = the derived atom (V2); **", weil"** / **"because"** + its reasons as subordinate clauses (verb-final in German),
  joined by "und"/"and", commas for three or more.
- **Default-negated literal** (`because_not`) as the last reason: "und es nicht ableitbar ist, dass …" / "and it cannot be derived
  that …" (verb-final matrix under *weil*, comma before *dass*).
- **Classical negation** in a reason or head: the clause with *nicht*/*kein* (stage-1 rules).
- **Entities:** named by "definite article + class noun + name" (the class atom is a target atom, realised by the NP); a class atom
  that is itself a reason is a copula clause with the bare name ("weil alpha ein Gebäude ist").
- **Aggregation:** reasons with the same relation, the same subject and the same polarity become one clause with coordinated objects
  ("weil das Gebäude eta das Gebäude alpha und die Abteilung delta liest"; with prepositions repeated per conjunct and contracted where
  due: "vom Kunden alpha und von der Abteilung beta abhängt"). Same property with different subjects of one class would become a
  plural subject (rule present; it does not occur in the dev items because one support never has it).
- **Orthography as rules:** the comma before *weil*, between listed reasons and before *dass*; the full stop after the last word;
  the capital at the sentence start (a table of closed-class words; names keep their spelling).
- **Provenance for items** (`common_item.lp`): every token realises a target atom (holds / because / because_not), every target atom
  is realised, every grammar token of a placed clause is mapped to a target atom. An aggregated predicate stands for several target
  atoms: the same morpheme is emitted once per atom on the same key and printed once (the printer's only addition in stage 2).

## 2 Checks on the 300 dev items (no model)

- **Rendered:** German 300/300, English 300/300; exactly one answer set each (2 requested); 0 `no_output` (F9's class).
- **Item-level M3:** an injected token without a target source is refused on 300/300 items per language, a target atom without a
  token likewise; without `common_item.lp` all 1,200 are accepted.
- **Sentence count = number of derived target atoms:** 0 mismatches in 600 texts.
- **Stage-1 regression:** both gold suites still 230/230 exact and unique, M3 230/230.
- **Features seen:** "nicht ableitbar" in 99 German dev texts, classical negation in 25, coordinated objects (e.g. d008, d166).
- **Reading (by me, the grammar author, so not a test):** the texts read as grammatical German and English; their content is often
  odd ("der Schrank beta arbeitet beim Praktikanten epsilon") because the programs are random — a named property of the synthetic
  domain, not of the grammar.

## 3 Still to do before the night window

- Arm T renderer (templates joined with "weil … und …", no reordering), arms S0/S5 prompts, the back-translator prompt and its GBNF
  over the item's atoms, the parser of its output and the scorer; the mutations M1 (drop one target atom or edge before rendering) and
  M2 (render default negation as classical); the negative control N (mechanical errors injected into G texts); the judge prompt;
  dry runs of all of it without a model.
- Then: ask the coordinator for the night window; dev round trip and dev judge; freeze grammar, prompts and scripts in the stage-2 pin.

## 4 Round-trip tooling (no model; 1e6790e4 and the run driver)

- `scripts/z17_roundtrip.py`: arm T, back-translator prompt + GBNF + parser + exact-set score, M1, M2, N, judge prompt + GBNF, S0/S5
  prompts. Selftest on the 300 dev items: T renders 600/600; every target line matches the GBNF line form (300/300); parsing the
  target text gives the target back (300/300); M1 eligible 165 (a leaf reason whose entities stay named elsewhere; an earlier rule
  without that condition left 8 class atoms unrealised, which the provenance constraints refused — fixed before any model call),
  M2 eligible 99, both render 165/165 and 99/99; N injects one error into 600/600 texts (DE: verb position 120, agreement 117,
  case/article 37, separable prefix 26; EN: agreement 236, article 64).
- `scripts/z17_run.py`: the driver; every result written at once, resumable by (part, id, lang); /props of both endpoints at start and
  end; a corrupted-output scan (a character repeated 20 times, "333"); refuses one endpoint for both roles. Dry run (fakes) on 300 dev
  items: all 18 part × language cells run (4,728 rows), and a second call adds no row. The fakes return the expected answer, so the
  dry numbers prove only the wiring.

## 5 Project rule check: what a language model does in Z17, and whether code could do it

User rule 2026-12-06 (relayed by the coordinator; VI insight:b42bbc75), verbatim: "alles was wir in python/clingo als programm
schreiben können sollte auch als code vorliegen, die ki bewertet nur, der rest ist code. Das ist eine projekt regel".

**Code (clingo or Python, with tests):** derivations and their check (z17_stage0.py), item generation, the grammar and the sentence
plan (research/z17/grammar/*.lp), provenance, arm T, M1, M2, the error injection N, the back-translator's output grammar (GBNF) and
parser, scoring, sampling, the run driver and its window stop.

**Language model, and why it is not code:**

| step | model | role | why not code |
|---|---|---|---|
| back-translator (H1, H2, C1, M1, M2) | Qwen3.6-35B | reads free text into facts (evaluation) | a parser written from our own grammar would read back what the grammar writes and confirm itself (the same-grammar round trip of PENG-ASP, Schwitter 2018 p. 6); the measure needs an independent reader |
| grammaticality judge (H4, H5, N) | Qwen4 | judges | judgment by definition; its validity is checked by the code-made errors N |
| S0, S5 | Qwen4 | write text | comparison arms only (the published Map–Summarize methods), never the path |
| C1 reference texts (stage 3) | a Claude subagent | writes text | a control: the reader's ceiling on text that does NOT come from our code; arm T is the code-made alternative and is also round-tripped. **Open for the coordinator:** keep C1 as a named exception, or replace it by T |
| lexicon writer (stage 0, done) | a Claude subagent | chose lemmas, copied forms from de.wiktionary | lemma choice under quotas is a judgment; **the form copying is programmable**: proposed new code check before stage 3 — a script re-fetches each recorded revision and compares every form, printing only counts for the sealed lexicon |
| minimal-pair writers (stage 1, done) | Claude subagents | wrote gold strings | an independent reference for the grammar; code written by the grammar author would confirm itself. Done before the rule; named |
| my reading of dev texts | Claude (me) | evaluation | not a measure; development only |

**Coordinator's decisions on the two open points** (received 06.12.2026 after 13:12Z):
- (a) C1 stays a **named exception**: it measures the reader's ceiling on natural text; arm T would measure a different thing
  (templates). It is a control, not the path.
- (b) **Code check of the lexicon forms** before stage 3: a script re-fetches every recorded de.wiktionary revid and compares each
  form; for the sealed test lexicon it prints counts only.

**Window change:** with the user's weekend rule (VI insight:b84e1a0e) the coordinator changed the Z17 dev booking to Sunday
2026-12-06 from his message until the unchanged hard stop 23:40:00Z (no request after 23:30Z), same limits; the start waits for the
user's word.

## 6 Dev model runs, Sunday 2026-12-06 (development only; nothing here is a test result)

Endpoints: back-translator Qwen3.6-35B-A3B (UD-Q4_K_XL, build b1-81ff0ca), judge/arms Qwen4-35B-A3B (Q8_0, build b12977-1579b0254),
read from /props at the start and end of every run; all slots free at every preflight. One request in flight. Times `date -u`.
The user did not answer "start now"; the armed launcher started at the booked 20:00Z.

**Pilot, 10 dev items, all parts, prompts v1** (20:00:16Z–20:34:09Z):
- G exact DE 1/10, EN 2/10; T exact 1/10 each. Misses, almost no extras: the v1 reader left out the holds() of reasons and the
  class atoms carried by NPs ("der Rechner alpha" → computer(alpha)).
- Judge on N: DE 5/10 flagged, EN 6/10 (bar 90 %). On G: 10/10 grammatical in both languages; on T DE 1/10 (T's German is weil +
  verb second, which written German does not allow: a correct rejection).
- Three Qwen4 S0/S5 calls hit the 600 s read timeout (30 of the 34 minutes). Hypothesis: endless free-text generation (no cap).
- Per call: back-translator 1.4 s mean (max 2.7), judge 0.3–0.4 s, arm 1.4–2.0 s when not hung.

**Instrument changes (dev; each variant in its own directory, earlier rows kept):**
1. Reader prompt **v2** (`BT_SYSTEM_V2`): an explicit procedure (class nouns, every claim and every reason as holds, one line per
   reason, default negation, classical negation) and one worked example in nonce words (no predicate of any lexicon).
2. **Runaway guard** (code, not a token cap): the client streams; a back-translator request ends when 30 complete lines in a row
   add no new fact, a free-text arm request on the corruption pattern or a line seen three times. Trigger: a v2 reader call decoded
   42,661 tokens in one slot (/slots 20:47:27Z); our driver was stopped, the slots were free at 20:47:49Z. A first guard (stop at the
   first repeated line) was wrong — a reader may name a class again per sentence — and was replaced before any score was taken from
   it; the one row it had cut was rerun. The final guard stops 0 of 113 v2 reader outputs.
3. **N generator** (two faults of mine): English agreement swaps on verbs whose past equals the base ("read", "set up") produced
   grammatical past tense — now excluded by a closed list; German verb_position could cut a clause at "und" and produce word salad —
   it now moves the clause-final finite verb. Selftest on the 300 dev items (seed z17/selftest-rt): DE agreement 164,
   verb_position 49, case_article 57, separable_prefix 28, none 2; EN agreement 234, article 66. The selftest otherwise unchanged:
   T 600/600, GBNF 300/300, parse 300/300, M1 165/165, M2 99/99.
4. Judge **v2**: a checklist of general grammar categories (example verbs not from the lexicon); **v2s**: the same prompt per
   sentence, the item grammatical iff every sentence is.

**10 items, reader v2** (20:37Z–20:49Z): G exact DE 4/10, EN 4/10; T DE 2/10, EN 6/10. Judge v2 (whole text): N flagged DE 7/10,
EN 8/10 (old N), G judged grammatical DE 7/10 — three false alarms on grammatical text. Judge v2s: N 7/10 each (old N), G DE 9/10.

**Proposed reader closure** (code; not a measure until the coordinator decides): "H because B" asserts H and B, "H because N cannot
be derived" asserts H, so `close()` adds those holds() to the reader's output. Exact raw → closed: pilot G DE 1→3, EN 2→4; v2 G DE
4→7, EN 4→9 (of 10).

**50 dev items, reader v2** (20:51:12Z–21:02:59Z, judge per sentence; whole-item judge on the same items 21:03:13Z–21:04:56Z):
exact raw → closed: G DE 24 → 34/50, EN 28 → 42/50; T DE 18 → 37/50, EN 27 → 38/50. M1 detected DE 29/29, EN 28/29; M2 recovered
DE 11/13, EN 13/13. 0 call errors; 3 guard stops, all item d013 DE (36 lines, 6 distinct). Remaining reader misses after closure
(G, 100 texts): 30 missing because, 26 missing holds, 27 extra holds, 11 extra because, 4/3 missing/extra because_not — real
reading errors (an edge read the wrong way, "weil" vs "nicht ableitbar" scope, a class read off the wrong NP), not formatting.
Judge-unit comparison and its rule: PREREG Amendment 2 (§11). Per sentence won (N 78 vs 70 of 100); German N 31/50 fails the 90 % bar
on dev, English 47/50 passes. Driver defaults are now `--bt-prompt v2 --judge v2s` (the amendment's settings).

**S0/S5 on the same 50 dev items** (21:07:00Z–21:26:21Z, arm timeout 120 s plus the guard, frozen prompts): exact raw → closed:
S0 DE 10 → 11/50, EN 16 → 16/50; S5 DE 20 → 37/50, EN 24 → 35/50. 0 call errors, 0 timeouts, 0 arm guard stops; 2 reader guard
stops (S0 DE, S5 DE). Arm call 2.8 s mean, 11.7 s max. The pilot's three 600 s hangs did not recur; their cause stays a hypothesis
(the arm guard never fired, so an endless arm generation is not shown). At the preflights other requests were in flight (one slot
busy on each endpoint at 21:07:00Z, one on the aux endpoint at 21:26:21Z; not ours). No Z17 model request after 21:26:21Z tonight.

## 7 Server health check for stage 3 (2026-12-07, code and mock tests only, no model call)

**Why.** On 2026-12-07 the reader's shared endpoint returned only garbage for more than 1.5 hours: all logits NaN. Z17 sent it nothing
that day. The driver's check, a pattern for repeated characters, could not have seen it in the reader or the judge: both write under a
GBNF grammar, so a broken model still writes well-formed facts and verdicts. It would have been scored as wrong answers. The driver
also only recorded the pattern and did not stop.

**What (`R.health`, `scripts/z17_run.py`).**
- Both endpoints get a probe before the first item and after every item: no grammar, logprobs on, prompt cache off. It is not ok on a
  null logprob, a repeated-character reply, a wrong answer, missing logprobs, a timeout or an error. No token cap.
- An item's rows reach results.jsonl only after the probe behind them is ok. Otherwise they go to quarantine.jsonl with the reason, the
  run stops, and a resumed run does that item again. A repeated-character reply in a scored request stops the run the same way.
- The scored requests are unchanged. meta_end.json holds the probe counts and the number of quarantined rows.

**Checked.** tests/test_z17_health.py, 9 passed against a mock server. In the main case the server turns NaN in the second item while
its replies stay well-formed: the pattern flags none of them, the probe stops the run, and the resumed run has the same rows as a
healthy one.

**Limits.**
- A probe may land on another server slot than the scored request. A fault confined to one slot could be missed; whether the NaN fault
  can be confined so is not known. Logprobs on every scored request would close this. That changes the request, so it needs a dev check
  first that the outputs stay the same.
- A fault that begins and heals between two probes is missed.
- That the real server streams logprobs in the form the mock uses is not yet checked by this code; if not, the probe says
  `no_logprobs` and the run does not start.

**Decided (coordinator, 2026-12-07).** Logprobs on every scored request get a dev-only equivalence check in the next booked weekend
window: the same dev items with and without logprobs. If every output is identical, the change is proposed as an amendment before
stage 3. Otherwise the probe stays as it is.

## 8 Server setting of the judge/arm model (2026-12-07, code and mock tests only, no model call)

**What changed.** The shared Qwen4 server was recreated at 2026-12-07T14:02:19Z with MTP draft length n-max 2 instead of 1 (reported by
the coordinator). The dev runs of 06.12.2026 (§6) used n-max 1, stage 3 will use n-max 2 unless it is changed again. Affected: the
judge, S0 and S5. The reader runs on the other server. Accepted drafts should not change greedy output, but other batch shapes may
change the numerics. That is not measured yet.

**Correction to our own record.** The field `speculative` in the meta files of the dev runs is always null: the code read a key that the
server does not have. The right key in /props would have misled too: it names the request default ("none") while /slots of the same
server shows `draft-mtp`. No API field shows n-max, so the dev files cannot confirm n-max 1; that rests on the report.

**Recorded from now on (`scripts/z17_run.py`).**
- `--server-note` is required for a real run: n-max of both servers and how it was read.
- Per reply the tokens generated, drafted and accepted (llama.cpp sends them in `timings`). The scored requests are unchanged. A reply
  ended by the runaway guard has none.
- servers.jsonl gets one appended line at every start and end, because a resumed run overwrites the meta files.
- The server's `media_marker`, random per process (llama.cpp 1579b0254, `get_media_marker`). If it, the model or the build changes
  during a run, the run stops as `server_changed` and the item is run again.

**Checked.** tests/test_z17_health.py, 12 passed against the mock server.

**Planned, in the same booked weekend window as the logprobs check (§7).** The 50 dev items in three passes: A as in stage 3, B the same
again, C with logprobs. Compared as exact strings: the S0/S5 texts and the judge verdicts.
- A against B: how much the server varies by itself. Without this a difference could not be put down to n-max.
- A against the stored runs of 06.12.: n-max 1 against 2, plus everything else that differs between the days.
- A against C: logprobs.
If A differs from 06.12., the coordinator is told before stage 3.

## 9 Lexicon forms checked against Wiktionary (2026-12-07, no model)

`scripts/z17_lexcheck.py` (§5 b) fetched every recorded revision and compared the German forms with its inflection table. Dev lexicon: 30
entries, 0 faults. Sealed test lexicon: 30 entries, 0 faults (counts only, nothing shown). The check finds planted wrong forms
(tests/test_z17_lexcheck.py, 6 passed). Not checked, because no table holds them: verb frame, case and preposition, one adjective
stem per lexicon, all English forms.

## 10 C1 texts for the gate (2026-12-07, before any reader has seen them)

- A Claude subagent wrote 100 texts (50 gate items d051–d100, German and English) from the facts and the English predicate meanings, by
  `scripts/z17_c1_brief.txt` (committed as a912954b before it started). One rule was added while it worked: delete nothing, write only
  its file.
- File c1.jsonl, sha256 52ca63efc75676edfc2992fc1ea151cf4900751f5985d875a6d445185a33bdd4. Input: items 4bd7d70c…, predicates 909340e1….
- Blindness: by its transcript it read only its two input files, wrote one file and ran one check of that file. Not excluded: what this
  machine's memory hooks may have shown it.
- Checked by code: 100 of 100 texts, every name present and in lower case, no notation, every text ends with a full stop and splits into
  sentences without loss, none equal to G's text. About 3 sentences and 36 words per text; 17 of the 50 items hold a "cannot be derived".
- The content was not read or corrected by me. A fact that the writer left out counts against C1, as registered.

## 11 Booked windows (set by the coordinator, 2026-12-07; the coordinator reports the user's "ok" for the weekend)

- Saturday 2026-12-12 08:00Z–14:00Z: tune, gate, passes A/B/C.
- Sunday 2026-12-13 08:00Z–18:00Z: stage 3, only if the gate says open. If it says closed, the coordinator is told at once and Sunday is
  released.
- Before the sealed set is opened: the gate's output and the ledger go to the coordinator, who recounts them and tells the user. PREREG §6
  also asks for the user's decision on stage 3; the reservation of the weekend is not that decision.
- MTP n-max of both servers is read by the host session at the start of each window (`--server-note`).
