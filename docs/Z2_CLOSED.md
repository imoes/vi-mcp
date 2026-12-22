# Z2 (finding rules by symbolic search) is closed

> **Correction, 2026-12-10:** Z2 is **not** closed. The user corrected this, relayed by the coordinating session. Their decision of 04.12.
> stands: "research and keep trying". Two failed tries end an approach, not the goal; ended are binder-G as the Z2 winner and the hashed
> library L-DEV. The text below is kept as written on 2026-12-08. The current state is in docs/RESEARCH_Z2_2026-12-10.md.

**The user stopped Z2 on 2026-12-08.** The strand proposed it after CORE3 failed; the decision reached the strand through the
coordinating session. No goal was met. Nothing new runs, and no result is withdrawn.

## What stays

- **binder-G2 without a library stays the default search** (arm B). The library arms and the CORE3 core shape are not adopted.
- All run data, scores, frozen lists and scripts are kept. Branch `sr-binder` holds the documents.

## What was measured

Z2 counts the tasks, of 40, on which an arm's median evaluations are below gp2 U's. The sets differ, so compare counts only within a row.

| Step | Set | Z2 count | Goal then | Document |
|---|---|---|---|---|
| binder-G | g8d | 22 | 35 | SR_BINDER_G8D.md |
| binder-G2 | g8e | 14 | 35 | SR_BINDER_G8E.md |
| Portfolio binder-G2 + gp2 (P1 / P2) | g8f | 19 / 18 | 35 | SR_PORTFOLIO_G8F.md |
| Teacher in front of the binder (TH) | g8h | 26 | 35 | RESULT_Z2_HY.md |
| Teacher, repair, binder (TR) | g8h | **27**, the highest count | 35 | RESULT_Z2_TR.md |
| Library L-DEV: B → B+L | g8h | 18 → 15 | above B, harm on at most 10 tasks | RESULT_SYMLIB_LDEV.md |
| Library changes W: B → weighted / helpers kept out of cores | blind_z2 | 23 → 14 / 20 | not below B, harm on at most 10 tasks | RESULT_SYMLIB_W.md |
| Core shape CORE3: B → C3 | blind_z2 | 23 → 24 | above B, harm bound, 20 of 40 class 4 pairs (got 9) | RESULT_CORE3.md |

The goal of 35 was dropped by the user on 2026-12-06 and replaced by "the library must not hurt". That was not met either.

## What we learned

- **A learned library beats a random one of equal size, but both slow the base search** (L-DEV: 311 against 299 solved pairs; B alone 328).
- **On the fresh set the library almost never helped**, and it harmed 23 to 31 of 40 tasks (W).
- **The missing core shape was real but small:** nine more pairs solved, none lost, all in one task (CORE3).
- **Not tested:** helpers that cost more in clause bodies. W's weights were a discount there, a mistake in its preregistration.
- **Open (Hypothese):** the greedy covering accepts short partial clauses, so a single longer clause is missed. Two ways around it were
  counted without search and missed read-outs fixed beforehand (RESULT_CORE3.md).

## If it is reopened

1. Start from a real need: rule learning on real data, not another synthetic set. g8h and blind_z2 are spent.
2. First compare the existing program Popper with arm B there. Popper won clearly against gp2 on its own example tasks (SYMBOLIC_REGRESSION.md, A2).
   - **Added 2026-12-08, missing in the first version:** Popper and binder-G2 have met once, on 80 of our synthetic tasks (L1S3,
     RESULT_STEP3_L1S3.md). binder-G2 solved 618 of 800 runs, Popper at best 141 of 400. The comparison was not matched: Popper had no
     negation in rule bodies, which 42 of the 80 references use.
