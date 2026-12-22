# PREREG Z13-4, amendment A1: arm L runs on the 35B

This amendment belongs to PREREG_Z13_4 (frozen 644b8f36, sha256 6518453966a37609cb264105318204c77851e263c7dad42c9afceafa4bbbd4cf).
The frozen file is not edited; this file names every change. It is committed before stage-2 part 3 pins any arm code, and before
any arm has run: at this commit no output of arm L or arm P exists (the data directory holds assignments, writer lines, checks,
questions, adjudication key and gold, nothing else).

## Decision and reason

- **User decision**, relayed by the coordinator and received here at 2026-12-03T17:56:09Z (date -u at receipt): Z13-4 moves to the
  35B as well. Arm L uses the 35B model behind the shared endpoint instead of the 27B.
- **Reason:** the 27B was stopped at 17:44:08Z for another evaluation and has no return time (coordinator). Z2 runs on the 35B
  since 17:51:42Z (coordinator).
- **When:** decided after the final gold (stage-2 part 2, 032fc343) and before any arm code was pinned or run.

## Changes

1. **§5, arm L.** "the 27B model behind the shared endpoint" becomes **"the 35B model behind the shared endpoint"** (the model
   file the coordinator names is Qwen3.6-35B-A3B-UD-Q4_K_XL). Everything else about L stays: the stage-A goal
   step `vi_mcp.inventory_rules.translate`, the per-question GBNF grammar, at most 3 rounds, temperature 0, thinking off, no
   max_tokens / n_predict, the final atom after the last round, an error ends as abstention.
2. **§5, the pin.** The model name is recorded as already registered, from the endpoint's /props or /v1/models at run start and at
   run end. If the two names differ, the run is a technical failure (§8.6).
3. **§5, load rules.** Unchanged: 1 request in flight, the coordinator's /slots rule, only 17:00–07:00Z. "Only after Z2 night 2 has
   finished" now reads **"only after Z2's run on the 35B has stopped"**. Z2 and arm L use the same endpoint, so they run strictly one
   after the other.
4. **§8, data.** "The 27B runs on the internal endpoint" becomes "the 35B runs on the internal endpoint". Nothing else in the data
   rule changes.
5. **Start of arm L** needs all of: this amendment and stage-2 part 3 checked by the coordinator; Z2's STOP on the 35B; a notice from
   this strand to the coordinator.
6. **Arm script.** session-86 targets the 35B endpoint and smoke-tests the grammar and thinking-off on the 35B with inputs that are
   not Z13-4 questions, before the pin. The arm author still never sees the questions, labels or outputs.

Nothing changes in §1–§4, §6, §7 (measures, bar, decision rule over all n items, a ≥ 299), the questions, the gold or arm P.

## No self-confirmation through the switch (checked)

Neither the 27B nor the 35B produced any part of the questions, the gold or the fact base.
- **Writers, labeller, adjudicator** were 8 subagents of this session, launched with the Agent tool as general-purpose and with no
  model override (writers 12:16:31–12:16:40Z, labeller 12:20:05Z, adjudicator 12:25:00Z). Their transcripts record the model
  `claude-opus-5-5` on every assistant turn (6 × 4 turns for the writers, 9 for the labeller, 9 for the adjudicator).
- **Appendices A–C** (the writer, labeller and adjudicator briefs) name no model and contain no output of any translator. The need
  sentences (table A2) and the briefs were written by this strand.
- **The fact base** kb.lp was extracted from a production copy by the fact loader (kb_meta.json: the copy, 29,881 facts, the facts'
  sha256; no model is named in it).
- **No arm has run**, so no output of either model has been seen by this strand before the pin.

## Limits (adds to §9)

- **Nondeterminism.** §9 named the 27B's measured rate: at temperature 0 it answered 10 % of identical short prompts differently
  under shared load (VI insight:8db20f3c…, 28.11.2026). **The 35B's rate under shared load is not measured.** The run is one draw.
- **Another evaluation on the same GPU.** The coordinator reports that an evaluation of another model runs in a separate container
  on the same GPU and does not batch with the 35B. It can slow calls; by that report it does not change answers (not measured here).
  The latency figures of arm L are therefore latencies under this contention.
- **The result is about the 35B.** It says nothing about the 27B. The model name implies a mixture of experts with about 3B active
  parameters per token (Hypothese from the name, not checked here). PLAN_Z13_IN_VI §2a reports the research prompt's latency on the
  35B model (median 1.25 s, p95 5.07 s); which model the stage-A prompt was developed on is not re-checked here.

## Addendum A1.1 — the stage-A prompt and the 35B (a §9 limit; asked for by the coordinator, received 17:58:42Z date -u)

Committed after A1 and before the stage-2 part-3 pin. **Possible home advantage.** PLAN_Z13_IN_VI §2a measured the research prompt
on the "35B model" (median 1.25 s, p95 5.07 s), so the stage-A prompt and grammar may have been developed or tuned on the 35B; which
model they were developed on is not checked here. Arm L may therefore have an advantage the 27B named in the frozen prereg would not
have had. The result is about the 35B with this prompt; it is not a comparison of models, and it says nothing about the 27B.
