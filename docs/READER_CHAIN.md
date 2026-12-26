# Reader chain: design note, revision 2 (before any code)

**Status.**
- This is design only. No code, no model call and no data access follow from this note until the coordinator has reviewed this revision.
- Written 2026-12-26 on branch `reader-chain`, from main 27007e22. Revision 1 is commit 27d1a651.

**Decision this revision implements.**
- The user approved on 2026-12-26: "4: Leser-Kette standardisieren: Zerlegung in Teilsätze, dann ein Satz pro Aufruf mit Qwen3-4B, dann
  clingo. ja" ("standardise the reader chain: split into clauses, then one sentence per call with Qwen3-4B, then clingo").
- After revision 1 showed that this chain is not Z18's, the user chose: "ja, A als Version 1.0 weitergeben" ("yes, pass on A as
  version 1.0"). Both decisions were relayed by the coordinator.
- **Version 1.0 is chain A, from qread3 (goal Z4).**
- Z18's chain (Qwen3-1.7B with LoRA, first-order logic) is a named research variant. It is not part of version 1.0 (§6).

**Sources.** Every number below was checked by me in the source named next to it, on 2026-12-26.

## 0. What is tested and what is not

| Part of the request | Tested? | Evidence |
|---|---|---|
| one sentence per call, untrained Qwen3-4B | **yes**: arm S reaches every bar | `docs/RESULTS_qread3s3.md` at 4076bf50: S 468 of 478 items exact, against 341 for the whole text in one call (arm A); exact McNemar p_holm 2.2e-34. Cells: T L10+L20 160/160, T L40 80/80, W L10+L20 157/159, W L40 71/79 (bars 136 and 68). Per-sentence rate W 2716/2728 (0.9956). |
| the same with an order vote (arm C) | yes, reads as well, not better | C 470/478; C against S "undetermined" (4 discordant pairs). C costs three calls per sentence. |
| **clause split ("Teilsätze") in front of 4B** | **no** | Stage 4 tested the clause splitter only in front of Qwen3-1.7B (paper §5.48; RESULTS_qread3s4, vi-mcp-sr 3b29ff53). There the split helped: exact items 109 against 71 of 240, p 4.5e-7. It did not reach the bar, and it cost 1.86 times S's calls. Fully split two-fact sentences were read at 92.8 %, against 99.7 % for one-fact sentences the writer wrote. |
| **sentence splitting of free text** | **no** | Stage 3's texts are numbered sentences, and stage 3 used no splitter (RESULTS_qread3s3, Limits: "no sentence splitter"). |
| clingo deciding from the facts | yes, by construction | The gold of every world is `philosophy_train.verdict(pkg, facts)` over the kollektiv package `kollektiv120.py` (sha256 e5e6a546…; `research/philosophy/qread3s2/s2_common.py`). An exactly read item therefore gets the gold verdict. |

**Consequences for version 1.0:**
1. **The clause split enters version 1.0 only if the named comparison in §5 (gate G1) shows that it helps the 4B.** Until then, version 1.0
   is the tested chain: one call per numbered sentence. The user's wording includes the split, so if G1 fails, the coordinator must
   tell the user that the split is left out and why.
2. **Domain (hypothesis).** Chain A is measured only on our own kollektiv texts: eight predicates, one to three facts per sentence,
   numbered sentences, verbatim identifiers, two writer families. **That it works beyond these texts is a hypothesis**, not a
   result.
3. **Input format.** Version 1.0 takes numbered sentences (`[n] …`) or a list of sentences, which is the tested input. Splitting free
   text into sentences is not part of version 1.0. A caller who passes free text is refused with a named reason; nothing is
   split silently.

## 1. The chain

For one item (a text of sentences and the fixed question):

1. **Clause split (code, conditional on G1).** The stage-4 splitter, unchanged:
   - `split_s4.py`, vi-mcp-sr c6b56692, sha256 ef9fe91e3e7064d85f4bf3c3d6dc5f047aed9ff581afd817fb162d6ff3fdd1b3.
   - It has six surface rules and five guards, uses no model and has no access to the facts.
   - A sentence it cannot split safely stays whole.
   - On code-rendered text it changes no sentence.
2. **Read (model, one call per sentence or piece).** Stage 3's arm S call:
   - **Prompt:** the head is stage 1's system text with the SEVERAL sentence plus the five Claude-written examples in order o0. The
     sentence is sent as `[1]`.
   - **Grammar:** the one-line grammar `make_qread3.grammar(1)`, which forces `Facts:\n[1] <facts or unknown>\n\nStatements: …`.
   - **Parsing:** code takes line [1]'s atoms (`s3_common.lines_of`, `reading`).
   - **Pieces (P arm):** the sentence's line is the sum of its pieces' lines (stage 4's rule).
3. **Derive (code).** The item's facts are the union of its lines. `derive_facts(facts, program)` runs clingo through
   `philosophy_train.verdict` with the pinned kollektiv package. It returns the verdict, or a named failure (`void`, `unparsed`,
   `verdict_failed`).

The model only translates one sentence into facts. It does not vote, repair, retry or judge (§3).

## 2. (a) Where the code lives, and its interface

**Place:**
- `research/reader_chain/` on main. It is research code and not packaged: `deploy/*` installs `vi_mcp/` and `clingo_object/`, never
  `research/`. So no release is involved.
- `clingo_object.philosophy_train` is imported read-only and not changed.

**Frozen copies, each pinned by sha256 in a test:**
- `split_s4.py` (vi-mcp-sr c6b56692), because it is not on main;
- the call builder and parser parts of stage 3 (`s3_common`, `make_qread3.grammar`), which are on main and are imported where possible
  rather than copied.

**Interface** (standard library plus `clingo`; HTTP through `urllib`):

```python
sentences(text: str | list[str]) -> list[str]                  # numbered "[n] ..." or a list; free text refused (named reason)
split_clauses(sentence: str) -> list[str]                      # split_s4.split, unchanged; used only if CHAIN.clause_split
read_sentence(sentence: str, reader: ReaderPin, client) -> Reading
derive_facts(facts: list[str], program: ProgramPin) -> Verdict # code only: clingo via philosophy_train.verdict
answer(text, reader, program, client) -> Verdict               # steps 1-3
```

- `Reading` = {`facts`, `raw`, `finish`, `void` reason or None}.
- `Verdict` = {`verdict` or None, `failure` class or None, `per_sentence` readings, `chain` version}.
- Every failure is named. Nothing becomes a default answer silently.

**The reader is pluggable** (forward compatibility with qread3 stage 5). A `ReaderPin` holds:
- `model`: the GGUF sha256, revision and quantisation;
- `adapter`: a LoRA GGUF sha256, or None;
- `prompt`: `o0-five-examples` or `short`;
- `grammar`;
- the server build.

Version 1.0's pin:
- untrained Qwen3-4B Q8_0, revision bc640142…, GGUF sha256 8c2f07f2… (PREREG_qread3_stage3 lines 125–128);
- no adapter, prompt o0, grammar `make_qread3.grammar(1)`;
- server build `server-cuda-b12973`.

Stage 5's trained readers fit the same pin:
- Qwen3-0.6B plus a LoRA GGUF (`adapter_sha256` = the GGUF sha256), with the short prompt (PREREG_qread3_stage5, reader table).
- On stage 5's dev set they reach 18–19 of 19 items at the chosen epoch. The untrained baseline B1 reaches 12 of 19: that is
  **untrained Qwen3-1.7B**, not 4B. The 4B has not read stage 5's dev set (RESULTS_qread3_stage5_DEV, vi-mcp-sr 5c996a60).
- Their W5 test is still pending. A trained reader replaces the 4B only after its own result and the user's decision, as a new chain
  version.

**Versioning.** One constant, `CHAIN`, holds:
- the version;
- the `ReaderPin` and the `ProgramPin` (the kollektiv package sha256);
- the splitter sha256 and the `clause_split` flag;
- the prompt and grammar sha256s.

`CHAIN` is written into every output's meta file. Any change to it bumps the version.

## 3. (b) Code instead of AI

- **Code:** sentence selection, the clause split, the call and its grammar, parsing the reply, the union of lines, the clingo verdict and
  every failure class.
- **Model:** one call per sentence (or piece), which turns it into facts. Nothing else.
- **Rules:**
  - A reply that does not match its grammar is `void` and is not re-asked.
  - There is no vote. Arm C reads no better than S for the 4B and costs three calls.
  - No model checks another model's facts.

## 4. (c) Which server it runs against

**Server:**
- An OpenAI-compatible `/v1/chat/completions` endpoint that also accepts llama.cpp's `grammar` field. That is the tested server:
  llama.cpp, image `server-cuda-b12973`.
- URL and model come from configuration or the environment. There is no default host, and the public repository names none.

**Request**, exactly stage 3's (`research/philosophy/qread2/run_qread2.py:73`):
- `temperature 0`, `seed 0`, `cache_prompt false`;
- `chat_template_kwargs: {"enable_thinking": false}`;
- the `grammar`;
- **no `max_tokens`**.

**Refusals:**
- An endpoint that rejects `grammar` is refused with a named reason ("grammar unsupported"). The grammar is part of the tested chain;
  stage 5's pass without a grammar decided nothing.
- `finish_reason == "length"` is a void reading.

**Health:** stage 3's "Say only: OK" probe before a run. The model id and build are read from the server and checked against the
`ReaderPin`.

**GPU:** every run needs a slot from the coordinator.

## 5. (d) Regression and the named comparison

No blind or test set is opened: stage 5's W5 test set is untouched. Only stage 3's and stage 4's texts are used. Both are evaluated
sets, not blind ones.

**R0: code equivalence (CPU, exact, gate "identical").**
1. **Scoring:** the new parser plus `derive_facts`, over the **stored** stage-3 4B answers (`<data root>/qread3s3/run_4b`, SHA256SUMS
   5c000e06…). They must reproduce the per-item exactness of the stored scorer output (61db115c…): 4B S 468 and C 470 of 478, cell by
   cell.
2. **Verdicts:** `derive_facts` on the gold facts of every stage-3 and stage-4 world must reproduce the stored gold verdict.
3. **Splitter:** the frozen copy is byte-identical to `split_s4.py` (ef9fe91e…). Its pieces must equal the pieces recorded in the
   stage-4 call file (`<data root>/qread3s4/calls/calls_s4.jsonl`), sentence by sentence.

**G1: the named comparison, and the gate for the clause split (GPU, one run).**
- **Calls:** the frozen stage-4 call file, **unchanged**, sent to the version 1.0 reader (4B) instead of the 1.7B: 11,396 calls (paper
  §5.48).
  - Its blocks give the comparison and a reproduction check in one run.
  - The cost is about 2.5 h at stage 3's 0.78 s per 4B call (Schätzung).
- **Scoring:** stage 4's frozen scorer, `score_s4.py` (vi-mcp-sr c6b56692).
  - It pins stage 3's **1.7B** S files (`S3_RUN_DIR`). For G1 those pins become stage 3's 4B S files, which are covered by the
    run_4b SHA256SUMS 5c000e06….
  - That is the only change, and it is named as a deviation.
  - The scorer already reports both exact items and right verdicts (`score_s2.item`, unchanged).
- **Primary comparison: 4B-P (clause split) against 4B-S (plain sentence calls)** on stage 4's 240 new W worlds (seed 51215). The 4B has
  never read these.
  - Measure: exact items, lenient and strict as in stage 4.
  - Test: exact McNemar, one-sided (P better), α 0.05.
  - **The split enters version 1.0 only if P is significantly better under both readings and is not harmful.** Harmful means more items
    turned right→wrong than wrong→right against S, the stage-3 rule.
  - Otherwise version 1.0 keeps plain sentence calls, and the split stays out.
- **Prior expectation (Schätzung).** 4B-S is near the ceiling: 157/159 and 71/79 on stage 3's W texts. So a significant gain for P is
  unlikely. Splitting may even hurt, because pieces were read worse than written one-fact sentences in stage 4.
- **Trivial baselines it has to beat, named in advance:**
  - **Whole text in one call (4B arm A).** This is the non-trivial old way. On stage 3's texts it scored 341 of 478. In G1 it is cited
    from stage 3, not re-run.
  - **The constant verdict.** At verdict level, every item gets the most frequent gold verdict of the 240 worlds. It is counted by code
    from the gold verdicts alone before any answer is read. Both S and the chosen chain must beat it in verdict-correct items. This
    is reported as the secondary measure, because exact reading implies the right verdict but not the reverse.
- **Reproduction inside the same run:**
  - Block `R3` re-sends 40 of stage 3's S calls. With the 4B they must be **byte-identical** to the stored stage-3 4B answers, because
    the server build, GGUF and request are the same. Stage 3's own repeat check was 40/40 byte-identical.
  - Block `P.W3` replays the split on stage 3's W texts, with stage 3's stored 4B S answers as S. This is reported only.
- G1 needs a short prereg addendum before the run: the decision rule above, the pins and the cost. The coordinator reviews it and
  gives the GPU slot.

**R2: endpoint parity (only if a deployment uses a server other than the pinned llama.cpp build).** The same R3 calls must come back
byte-identical. If they do not, the deployment is marked "not reproduced", and its identical-reading rate is reported.

## 6. (e) How kits and strands switch, and what is out of scope

**Switching:**
- Adoption is opt-in per strand. A strand names `reader_chain` and its version in its **next** prereg.
- Frozen preregs keep their frozen code; this includes qread3 stage 5, kit42 and Z18.
- A kit that ships the chain copies the module and lists its pins in the kit's SHA256SUMS.

**Out of scope for version 1.0:**
- **Z18's chain as variant B:**
  - Qwen3-1.7B with LoRA, first-order logic, `derive_fol`.
  - Carrying it would mean vendoring `z18_fol.py` (487 lines), its adapters and a transformers path, plus their own tests. That is
    not free, so it is left out.
  - The interface keeps `derive` pluggable, so B can be added later as a named variant.
  - Its standing: RESULT_Z18FT §3 (32234ac4) has the route at 255 of 500 against the chain-of-thought model's 347.
- Splitting free text into sentences.
- Any vote (arms C and V).
- Training: stage 5's readers enter only as a later version.
- Any `vi_mcp` or MCP change.
- Languages other than English, and domains other than the kollektiv texts (§0, hypothesis).

**Bounds inherited from stage 3** (RESULTS_qread3s3, Limits):
- one run per reader, one quantisation (Q8_0), one writer per family;
- Claude-written examples, temperature 0;
- the audit is Claude's;
- the format is numbered sentences with verbatim identifiers and one to three facts per sentence.

## 7. Next steps after review

1. The coordinator reviews this revision.
2. Code: the module and R0 (CPU), committed locally.
3. The G1 prereg addendum, then the coordinator's review and a GPU slot.
4. The G1 run and score. The coordinator recounts.
5. The coordinator reports to the user whether the clause split is in version 1.0.
6. Push or release only through the coordinator, with the user's yes.
