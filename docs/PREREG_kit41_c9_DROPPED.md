# kit41 C9: dropped from the RTX 3060 queue (06.12.2026)

**Decision.** The user dropped C9 on 06.12.2026. The coordinator asked the user in their own window and relayed the answer; this
session received it at 13:43:47Z (date -u).
- C9 is removed from the queue. The queue is now: C7 (running) → C10.
- No C9 TASK was ever written or pushed. No C9 kit, adapter or answer exists.

**Reason.** C9's primary test H9 is "follow" by `score_c4.judge`: does the **model's own verdict** follow a forced Facts block (PREREG_kit41_c9, "Scorer")?
- That measures the model deriving a verdict.
- Under the user's project rule of 06.12.2026, everything that can be written as a program is code, and the AI only evaluates
  (vi-mcp-sr GOALS.md a4d7e6ad; VI insight:b42bbc75). On the Z4 path, clingo's `evaluate` derives the verdict from the facts the model reads.
- So C9 would only be a comparison arm, and its question does not arise on the reader + clingo path.

**What stays.** The frozen plan is kept unchanged as the archive record:
- `PREREG_kit41_c9.md` and its `.sha256`;
- `PREREG_kit41_c9_ITEMS.md` and its `.sha256`;
- `DRAFT_PREREG_kit41_c9.md`.

Nothing in them is edited. If C9 is ever run, it runs as a labelled comparison arm, under a new decision.

**Reading label for the earlier candidates** (no frozen verdict changes). C4 and C6 also decide on the model's own derived verdict
(C4: follow on a forced block; C6: H1 follow and no-harm on arm 1). Under the 06.12 rule they are read as **comparison arms**.
C7, C8 and C10 decide on reading (arm 2, facts_exact, sentence classes), so they lie on the path.
