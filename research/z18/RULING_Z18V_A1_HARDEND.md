# Z18V Amendment 1 — coordinator ruling on the HARD_END stop (blind, before unseal)

Written by the coordinator on 2026-12-19, starting at 19:02Z (`date -u`). Frozen prereg: `PREREG_Z18V.md`, sha256
`cf4b4cc162927eb6f7aef06c7f756d1d037c10f8aa35472b3080a3f2d2ef63b1`. This hash matches `PREREG_Z18V_A1.sha256` and
commit 9cf216cb. At the time of this ruling nobody has read any V, W or W-other output. The ruling is therefore blind to the
outcome.

## What happened

- The slot stopped at HARD_END. Slot log: `2026-12-19T19:00:00Z inv_Wother_s3 exit=timeout seconds=45171`, then
  `STOP after failed step inv_Wother_s3`.
- Done markers exist for `lstar`, `vocab_V_s1..3`, `inv_W_s1..3`, `inv_Wother_s1` and `inv_Wother_s2`. Only `inv_Wother_s3`
  has no done marker. It is partial: the last progress line, at 18:57:14Z, read 8,928 of 10,468 rows, and the file had 9,464
  lines at the stop.
- 15 genuine batch-1 runaways in `inv_Wother_s3`, all with `oom_total_len` 37,040. 0 `infra` rows in any step.

## The conflict (a defect of the prereg; the author named it, 2026-12-19T19:00:36Z)

- §11.4 item 4, the gate: NOT TESTABLE if "the preflight is missing; a V or W output file of any seed is missing; > 5 infra
  items". Also: "W-other is a sanity control and FOLIO is descriptive; both are reported per class and never gated."
- §11.7, the cost section: "If the slot reaches it before all outputs exist, a missing output makes the result NOT TESTABLE
  (§4 row 1)."
- §4 row 1: "a missing seed or a missing output line". Rows 2–4 use only W and the baseline. The W-other sanity check
  "does not change the verdict".

## Ruling: §11.4 governs

1. **Specific rule before the general phrase.** §11.4 item 4 is the operative decision rule of Amendment 1. It is applied
   before the frozen verdict, it lists exactly which missing files make the result NOT TESTABLE, and it says explicitly that
   W-other is never gated. §11.7 is a cost estimate, and its sentence points back to §4 row 1 without adding a rule of its
   own.
2. **Only this reading keeps the three clauses free of contradiction.** §4 row 1 guards the inputs of the verdict: rows 2–4
   read only W and the baseline, and the W-other check "does not change the verdict". Reading §11.7 as gating on W-other
   would let a file that cannot change the verdict decide it. That contradicts §4 itself and §11.4. Reading "a missing
   output" as "a missing output that enters the verdict" makes §4, §11.4 and §11.7 agree.
3. **Intent of HARD_END.** §11.7 says HARD_END "only bounds a hung or exploding run". The coordinator, who set HARD_END
   and reviewed §11.7, did not intend it as an additional gate.
4. **Correction.** Between 18:57Z and 19:01Z the coordinator called the outcome "NOT TESTABLE" in its status object, to the
   user and to the run's author. That reading applied §11.7 literally and overlooked §11.4. It is withdrawn here.

## Consequences

- The gate (`z18v_gate_a1.py`) and the frozen scorer run on the existing outputs. The gate still applies its own conditions
  (preflight, V/W files, more than 5 infra items per seed).
- `inv_Wother_s3` counts as **missing**. Its partial file is used for no test. If its failure classes are reported, they are
  labelled "partial, cut at HARD_END".
- The W vs W-other sanity check is reported for s1 and s2. For s3 it is named missing, with the reason HARD_END. If s3 is W's
  deciding seed, the RESULT says that the sanity check for the deciding seed is missing.
- The RESULT names the conflict as a prereg defect, quotes both clauses, and states that this ruling came from the
  coordinator after HARD_END and before unseal.
- Whether to resume `inv_Wother_s3` after the deadline stays with the user. It is no longer needed for the verdict. If it is
  ever run, it is labelled post-deadline.

## Sealed output hashes at ruling time (sha256, 2026-12-19T19:01:38Z)

```
c4efb20ecc0f7b1d9200a601808a7783f79de9b9544543f0d0546d32ebf715bb  lstar.json
e8b6e2b6929ca5b846846268104d2433395e456f7cc1d53e9ecce6855870e367  vocab_V_s1.jsonl
6a8057c4d28133922de2caada16f803690283b2bf3229d699607870587944af6  vocab_V_s2.jsonl
ed00cae6e8bed486d61d48d7412b65bcf213dd1dda1700d03a6f7fd6c856513a  vocab_V_s3.jsonl
b277b0f733bf440e1741b5de6fab61b57980c2720bd59ba48d9326e839478442  inv_W_s1.jsonl
70e01066f4eb6885b2f5c0d87dde1388532f27e0f81e27efdb67a7337a989479  inv_W_s2.jsonl
ea1ee2eba93f55d35e216e72afd19f65f19ae6835ef61c27797dfb0297cfea43  inv_W_s3.jsonl
5bb4629b861a4ff7dcc4fddcd60f1e17d7fb7aa9077d8fd4c1b11c01f0500222  inv_Wother_s1.jsonl
a8b0e997d1d6054948583670fe53c821a7493e82155314aa7aa41cf56eda2cc9  inv_Wother_s2.jsonl
b157cd8fa802028c8ad5526497ae22a3b8c27b0d0f385598e597b1ce792ebad2  inv_Wother_s3.jsonl   (partial)
```
