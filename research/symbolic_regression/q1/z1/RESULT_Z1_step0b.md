# Z1 step 0b result — a Qwen3-8B teacher reads the same 198 fresh4 questions (25.11.2026, development probe)

Plan: PLAN_Z1_step0b.md, frozen 12:36:38 UTC (commit 9d354fd, PLAN_Z1_step0b.sha256) before any teacher read on a GPU.

**Run:**
- RTX 3070 slot; all start conditions met at 18:31:36 UTC (launcher log). Input hashes were checked against expected_b.sha256.
- Vision server stopped 18:31:37; 8B ready 18:31:43; reads exit 0 at 18:52:53, "complete", 198 of 198 questions.
- 462 paragraph reads, 1,177 s summed (about 2.5 s per paragraph). 11 of 462 were closed by the repetition guard.
- teacher_step0b.jsonl sha256 e50cc5ca…; the vision server was restored 18:52:54, probe "18:53:10Z vision chat probe OK: 'OK' stop".
- The analysis was the frozen eval_step0b.py (hash checked against PLAN_Z1_step0b.sha256), 18:55:05–18:55:17 UTC. Its output is
  step0b_result.json, sha256 f85f990c….

## Result by the frozen rule: NO-GO — teacher coverage < 50 %, the teacher path is closed at this size

> **Note added 02.12.2026 (step 1, post hoc): this coverage figure is questionable.** The base set counts a gold fact as "stated"
> when its object string occurs in the paragraph. Step 1's manual audit of its own 58-fact base set found 28 whose relation the
> text does not state (RESULT_Z1_step1.md, post hoc section). The 16/42 here was not audited; until it is, "closed at this size"
> is not established by this number. The harm condition (5 per 100) failed independently.
>
> **Correction 02.12.2026 (blind second annotation, RESULT_Z1_blind.md): "the teacher path is closed at this size" does not
> hold.** A frozen protocol (7557abd6) had this session and a blind annotator label the 42 facts. They agree on the split
> stated-or-inferable vs not stated with κ 0.951. On the 24 facts both call stated or inferable, the 8B teacher covers 15 =
> 62.5 %, above the 50 % line. Read with that base, step 0b falls in its own branch "NO-GO: the teacher reads the facts, the
> pipeline does not convert them" (harm 5.0 per 100 > 3). The frozen outcome stays as recorded; its reading is corrected.

| measure | value | threshold |
|---|---|---|
| coverage: unread stated gold facts in the teacher's reads | **16 of 42 = 38.1 %** | ≥ 50 % → **fails** |
| T-FIRST gain on the 98 PREF-wrong questions | **29** right | — |
| T-FIRST harm on the 100 PREF-right questions | **5** wrong | ≤ 3 per 100 → **fails** |
| T-FIRST extrapolated net per 400 (gain scaled to 98, minus harm rate × 302) | **+13.9** (an estimate) | ≥ +12 → holds |

Coverage decides the label: the plan names this case "teacher path closed at this size". The harm condition fails as well, so the
result would be NO-GO even with enough coverage.

**Descriptive arms** (named in the plan, not gating):
| arm | right of 98 PREF-wrong | right of 100 PREF-right | extrapolated net / 400 | harm / 100 |
|---|---|---|---|---|
| T-FIRST pref(pref(teacher, R3r), base) | 29 | 95 | +13.9 | 5 |
| M3 pref(pref(R3r, teacher), base) | 5 | 99 | +1.98 | 1 |
| T-ALONE (teacher reads only) | 31 | 85 | −14.3 | 15 |

**Against step 0 (same 198 questions, same coverage definition):**
- Sampling the 0.6B reader (K = 8) covered 9 of 42 unread facts. The 8B teacher covers 16 of 42.
- The teacher reads more, but less than the half that the plan judged necessary before the data.

## What this means (interpretation)
- A ≤ 9B teacher with the 0.6B reader's prompt still misses most (26 of 42) of the stated facts that both 0.6B readers miss. A
  student distilled from it is bounded by that. By the frozen rule, the distillation is not proposed.
- In place of R3r, the teacher's reads gain the most of any arm tried on these questions. Its +13.9 is above step 0's +6.98 and
  above the +12 threshold. But they break 5 of 100 right answers. T-ALONE breaks 15, so R3r and base reads still carry answers the
  teacher loses. This is development evidence on spent fresh4, read only after the rule was applied.
- Open, not tested (each would need a new plan and a go):
  - a teacher prompt written for the teacher, not the 0.6B prompt (the plan's limit);
  - a larger teacher outside the BabyLM bound, which BabyLM does not allow;
  - why the 26 facts are missed (not stated in the paragraph form the teacher sees, or read and lost by the parser).

## Limits
- fresh4 is spent: development evidence only.
- One teacher (Qwen3-8B Q4_K_M), greedy, with the untuned 0.6B prompt.
- The extrapolation is an estimate; n = 42 facts and 198 questions.
- Coverage counts a fact as read if the teacher's triples contain it (stated_recall matching). It says nothing about what a 0.6B
  student would learn.
