# Reader chain: design note (step 1, before any code)

**Status.** Design only. No code, no model call and no data access follow from this note until the coordinator has reviewed it.
Written 2026-12-26 (started 11:23:44Z, `date -u`) on branch `reader-chain`, from main 27007e22.

**Task.** The user decided on 2026-12-26, relayed by the coordinator: "4: Leser-Kette standardisieren: Zerlegung in Teilsätze, dann
ein Satz pro Aufruf mit Qwen3-4B, dann clingo. ja" ("standardise the reader chain: split into clauses, then one sentence per call
with Qwen3-4B, then clingo").

**Source of what follows.** The chain as Z18FT ran it:
- the result is `research/z18/RESULT_Z18FT.md` at commit 32234ac4 on the local branch `z18`;
- the same files are public on `research-export-20261222`, commit 7b7bf3f5;
- every statement below about the existing code cites a file in `research/z18/` at that commit.

## 0. Two points where the request and the tested chain differ (decision needed before code)

| | the request | what Z18FT tested (evidence) |
|---|---|---|
| D1 model | Qwen3-4B | **Qwen3-1.7B** with LoRA adapters: the vocabulary writer V, the reader W (the B adapter of the same seed) and the fallback reader R1.7 (`PREREG_Z18V.md` §2; `z18inv_slot.py:30` `BASE = "Qwen/Qwen3-1.7B"`; `RESULT_Z18FT.md` §8 "One base model family (Qwen3-1.7B …)"). Qwen3-4B appears in Z18 only as a literature figure (`PREREG_Z18V.md` line 22, 2601.09446). |
| D2 splitting | "clauses" (Teilsätze) | **sentences**: a regex splits a context after `.`, `!` or `?` when whitespace and an upper-case letter, digit or quote follow; a FOLIO premise list is taken one item per sentence (`z18_split.py`, sha pin `8c11d631…` in `z18ft_data.py:43`). Nothing below sentence level was tested. |

D1 and D2 matter because the support for the chain was measured on exactly what was tested:
- H-T SUPPORTED: R-U 255 against R-B 252 on F, seed 2;
- S-b SUPPORTED: R-G 361 against C 347, Holm p 0.00131.

A 4B reader or a clause splitter is a **new configuration**:
- its accuracy is unknown;
- no adapter exists for it;
- the regression test in §4 cannot reproduce Z18FT numbers with it.

**Proposal.**
- **Version 1.0** of the standard is the tested chain: Qwen3-1.7B with the Z18 adapters, sentence splitting.
- **Qwen3-4B** enters later as a model swap behind the same interface, as version 2.x. It needs its own preregistered check, with
  adapters trained by the Z18 recipe or a prompt-only reader, against version 1.0 on dev data.
- **Clause splitting** would be a third, separate change.

The user decides; the coordinator relays.

## 1. The chain (what is standardised)

For one item (context sentences + a statement to decide):

1. **Split (code).** `split_sentences(context) → [sentence]` and `statement(question) → sentence`: `z18_split.sentences` and
   `z18_split.statement`, unchanged.
2. **Vocabulary (model, one call per item).** V writes one line listing predicates with arity and constants for all sentences of
   the item. The prompt is `z18v_data.V_PROMPT`: "List the predicates with their arity and the constants needed to write these
   sentences in first-order logic.\nSentences:\n{}". The line is parsed by code (`z18v_items.parse_v_line`, `inv_text`).
3. **Read (model, one call per sentence).** W writes one first-order formula per sentence and per statement, given the
   vocabulary. The prompt is `z18inv_infer.PROMPT_INV`: "Use only these predicates and constants.\n{}\nWrite this sentence as one
   first-order logic formula.\nSentence: {}".
4. **Derive (code).** `z18_fol.decide(premise_lines, conclusion_line)` parses and normalises each formula and grounds it over a
   finite domain. clingo then decides True, False or Uncertain. Otherwise the result is one named failure class: `runaway`,
   `unparsed`, `unnormalized`, `too_big`, `inconsistent` or `timeout` (`z18_fol.py:28`). The limits are `MAX_FRESH` 4,
   `MAX_GROUND_NODES` 200,000 and `SOLVER_SECONDS` 10.
5. **Route rule (code).** **R-U**: W's label; if W's theory fails, "Uncertain".
   - This is the rule H-T supported: the second reader R1.7 is not needed (`RESULT_Z18FT.md` §7).
   - Version 1.0 has no R1.7. R-B, R-C and R-G are not part of the standard; for R-G see §5.

The user's words "one sentence per call" match step 3. Step 2 (one call per item) is part of the tested chain, because W was
trained to read *with* a vocabulary; without step 2 the reader is R1.7, which on F answered "Uncertain" or nothing in 76 of 77,
85 of 85 and 80 of 81 routed cases.

## 2. (a) Where the code lives, and its interface

**Place.**
- `research/reader_chain/` on main. It is research code, outside the package: `deploy/*` installs `vi_mcp/` and
  `clingo_object/`, not `research/`.
- It does **not** go into `clingo_object` now. That package is shipped (deb, rpm, Arch, wheel), so a change there is a release,
  which goes to the user through the coordinator. Moving it there later is a separate decision.
- `research/z18/` is not on main. The module therefore carries frozen copies of `z18_split.py`, `z18_fol.py` and the parsing helpers
  of `z18v_items.py`, each with its sha256 at 32234ac4 pinned in a test that also compares them byte for byte with
  `research-export-20261222`.

**Interface** (Python, standard library + `clingo`; the HTTP client uses `urllib`, no new dependency):

```python
split_sentences(context: str | list[str]) -> list[str]
statement(question: str) -> str
write_vocabulary(sentences: list[str], client: Client) -> Vocabulary          # one model call
read_sentence(sentence: str, vocab: Vocabulary, client: Client) -> Reading    # one model call
derive(premises: list[Reading], conclusion: Reading) -> Verdict               # code only
answer(context, question, client) -> Verdict                                  # 1-5 above, rule R-U
```

- `Reading` = {`text`, `end`: eos | newline | runaway}.
- `Verdict` = {`label`: True | False | Uncertain, `failure`: None | one of the six classes, `route`: "W" | "fallback-uncertain"}.
- Every verdict names its reason. A failure is a named class, never a silent "Uncertain"; the route field says when R-U replaced a
  failure by "Uncertain".
- The coordinator's draft had `read_sentence → facts` and `derive(facts, program)`. The tested reader writes one **formula**, not
  facts, and the clingo program is generated by code from the formulas (`z18_fol.asp_program`). So `derive` takes readings; no
  hand-written program is passed in.

**Versioning.** `CHAIN = {version, prompts, splitter sha, fol sha, model ids, adapter sha256s}` in one module constant, written into
every output's meta file.

Version 1.0 pins:
- base `Qwen/Qwen3-1.7B`;
- V seed 2 adapter `67939e14…`;
- B seed 2 adapter `f15f8e74…` (both from `KIT_Z18FT.sha256` / `kit_route_r2/expected.sha256`);
- both prompts above, verbatim;
- clingo 5.8.3.

Seed 2 is the deciding seed of H-T. A prompt, splitter or model change bumps the version.

## 3. (b) Code instead of AI

The model translates, and nothing else:
- one vocabulary line per item;
- one formula per sentence.

Everything else is code:
- splitting and statement extraction;
- parsing the vocabulary line;
- parsing, normalisation, plural merge, grounding and the domain bound;
- the clingo decision;
- the six failure classes;
- the route rule.

No model judges, repairs or retries a formula. A formula that does not parse is `unparsed`, not re-asked.

## 4. (c) Which server it runs against

**Two backends behind one `Client` protocol:**

1. **`OpenAIClient`.** Any OpenAI-compatible `/v1/chat/completions` endpoint.
   - URL, model name per role (vocab, reader) and an API-key environment variable come from a configuration file or the
     environment. There is no default host; the public repo names no host.
   - Each request is a single user message, with `temperature: 0` and `stop: ["\n"]`, the tested end of a line.
   - Thinking is off: `chat_template_kwargs: {"enable_thinking": false}`.
   - **No `max_tokens`.** `finish_reason == "length"` becomes the class `runaway`, as in `z18_infer.py`.
   - LoRA serving is the endpoint's job (for example a LoRA-capable server given the adapter). The client sends the model name
     configured for the role.
2. **`TransformersClient`.** The exact Z18FT generation, for the regression check only (`z18_infer.py`, `z18v_infer_a1.py`):
   - transformers + PEFT, bf16, greedy;
   - `max_new_tokens` unset, `max_length` = the model's context;
   - stop at EOS or at the first token containing a newline.

Whether an endpoint gives the same formulas as the transformers path is a **hypothesis**:
- quantisation, a different attention kernel and batch composition can change greedy output;
- §5 R2 measures it before any strand relies on an endpoint.

GPU and the GPU host: every run needs a slot from the coordinator first.

## 5. (d) Regression test: reproduce, do not experiment

No blind or test set is opened. No new item is built.

**R0: code equivalence, CPU, exact. Gate: identical, no tolerance.**
- The new `derive` + R-U runs over the **stored raw outputs** of Z18FB on D, the dev set (ProverQA dev medium, 500 items,
  `<data root>/z18/z18fb/slot1/out/inv_W_s*.jsonl`).
- It must reproduce every stored per-item prediction and failure class, and the published, recounted totals of `RESULT_Z18FB.md`:
  - W seed 2: 251;
  - fallback seed 2: 272 (= 251 + 21).
- The R-U total on D is a new descriptive count, reported and not gated.
- **Optional, coordinator's call:** the same over the stored Z18FT outputs on F.
  - It uses only stored outputs and the frozen score files; no item text is read and there is no model call.
  - It must give R-U 255 and R-B 252 on seed 2.
  - F is Z18FT's closed evaluation set, not a blind set. Whether a regression may touch it is for the coordinator to rule.

**R1: generation equivalence, GPU, transformers backend.**
- `TransformersClient` regenerates V and W seed 2 on D, the whole dev set or a fixed seeded sample.
- It is compared line by line with the stored raws.
- Batch size differs from Z18FB (one sentence per call against batch 8), and bf16 batching can change greedy output. So byte
  identity is expected but **not assumed**.
- Gate, fixed in the test before the run (proposal):
  - ≥ 99 % identical lines;
  - per-item verdict total within ±3 of 251.
- Every differing line is listed with its class.

**R2: backend parity, GPU, endpoint (only if a strand wants the endpoint).**
- The same comparison through `OpenAIClient` against the R1 outputs.
- Gate proposal: ≥ 97 % identical formulas, R-U total within ±5 of the R1 total on D.
- Until R2 passes, the endpoint path is marked "not reproduced".

The thresholds in R1 and R2 are proposals (Schätzung) for the coordinator to fix before any run. The test files hold no item text,
only ids, hashes and counts, like the Z18 scorers.

## 6. (e) How kits and strands switch, and what is out of scope

**Switching.**
- Opt-in per strand: a strand adopts the chain in its **next** prereg by naming `reader_chain` and its version.
- Frozen preregs keep their frozen code, for example kit42's reader and qread3. Nothing running changes.
- A kit that ships the chain copies the module plus its pinned adapters and lists their sha256 in the kit's SHA256SUMS.

**Out of scope for version 1.0:**
- training (the adapters are frozen);
- the R1.7 fallback and the route rules R-B, R-C and R-G;
- the chain-of-thought gate of S-b (R-G):
  - it needs a separate chain-of-thought model (C);
  - its gain (+2.8 points over C) was measured with C at 1.7B;
  - it can become an optional component later with its own check;
- the open proposals of RESULT_Z18FT §9 (a lazy R-G, a W-seed majority, R-U inside R-G);
- Qwen3-4B and clause splitting (§0);
- any MCP tool or server change in `vi_mcp`;
- languages other than English;
- formats other than ProverQA/FOLIO-style first-order logic.

**Bounds the standard inherits** (`RESULT_Z18FT.md` §8):
- one base model family, one prompt per role, one parser, n = 500 per set;
- F's difficulty is unknown;
- W's answers on kept items are right 53–58 % of the time on F, below chain of thought's decisive answers (69.6 %);
- the chain is parsimonious, not strong.

## 7. Next steps after review

1. The coordinator and the user decide D1 (model) and D2 (splitting) and fix the R1/R2 thresholds.
2. Code: the module and the R0 test (CPU), committed locally.
3. R1 on a GPU slot from the coordinator.
4. Report with hashes; the coordinator recounts.
5. A push or release only through the coordinator, with the user's yes.
