# RESULT Z13-7: the offer's left boundary excludes "/" — FAIL (a control failed)

**Verdict: FAIL**, decision condition 2 of PREREG_Z13_7 §6. The control "the unit offer is identical under old and new" failed on
8 of 1,199 items. By the frozen text, nothing after the controls was read: **steps 6 and 7 (cost, clean, gain, read items) were not
computed, by design.** FAIL is final for this prereg (coordinator, 2026-12-16).

## 1 What ran

- Prereg docs/PREREG_Z13_7.md, frozen with code and tests at a9e46ab8. docs/PREREG_Z13_7.sha256 lists 5 files; the coordinator's
  check and GO came before any count.
- Step 3 (date -u 11:53:05Z): `sha256sum -c` 5/5 OK, and the 8 unit tests passed. The logic tree was at 3de7a36b6dbd…, clean.
- Steps 4–5: `scripts/z13_7_count.py` (sha 2d817e2a…) ran as one process on the research host, under `systemd-run --user --scope -p
  MemoryMax=4G` with OMP 4.
  - Started 2026-12-16T11:53:13Z, ended 12:08:27Z, rc 3 (the script's "control failed" exit).
- Inputs: kb 0dd7f508… (485 units, 553 images).
  - Z13-4: questions 0ed78e98…, gold 830a7ad2…, arm L 9552493c….
  - Z13-6: questions c497f13a…, gold 3f6bf75b…, LVc e2b47418….
- Outputs (internal, `~/Dev/data/z13-7/`): `COUNT.json` a16cde3eab16b539197ca07aec902c6041fb08adbbdcc8c68575a805d99eec6e,
  `count.stdout` 7839a14d…, `run.log` e955cf62…. stderr was empty.

## 2 Counts

| step | measure | count |
|---|---|---|
| 4 | harness: old offer sizes = recorded sizes (Z13-6) | 599 / 599, 0 mismatch |
| 5 | unit offer identical under old and new | **8 items fail** of 1,199 |
| 5 | new ⊆ old | 0 fail |
| 5 | identical offer on questions without `/` | 0 fail |
| 5 | equivalent prefixes kept | 0 items where the case occurs, so 0 fail; the exception is tested only by the unit tests |
| 6, 7 | dropped images, cost, clean, gain, read items | **not computed** (stop by design) |

## 3 Recount

The coordinator recounted steps 4–5 on 2026-12-16, as relayed by the coordinator:
- `z13_7_count.py` rerun from a detached worktree of a9e46ab8, with inputs whose shas equal the COUNT.json meta and logic tree
  3de7a36b clean.
  - Run 12:20:02–12:33:30Z, rc 3, stderr empty.
  - COUNT.json byte-identical (cmp, a16cde3e…); count.stdout 7839a14d…, the same.
- An independent check with the coordinator's own regex, not `z13_7_offer`: a unit is dropped if it occurs at the old boundary but
  only directly after `/`. Over 1,199 items and 485 units this gives 8 items and 8 units, all without a systemd suffix. That matches
  the failed control and the diagnosis in §5.

## 4 Reading

- The harness matched, so the count script sees the same offer the recorded run saw.
- The failing control says that the new boundary also changes the **unit** offer on 8 items. All 8 contain a `/`, because the
  no-`/` control held.
- §3 of the prereg applies the rule to every entry, units included. The control assumed that no unit is ever written directly after a
  `/`. On these inputs that assumption is false. Which of the two (the rule's scope or the control's premise) is wrong is not decided
  here. The post-hoc diagnosis in §5 looks at it and decides nothing.
- The question of the prereg (does the boundary remove the wrong image offer without removing a needed one?) stays **unanswered**.
  A changed rule needs a new prereg with fresh controls (Z13-8).

## 5 Post-hoc diagnosis (decides nothing)

The coordinator asked for this diagnosis after the FAIL. Its only purpose is to show whether a follow-up prereg makes sense.
- Script `scripts/z13_7_diagnose.py`, committed before its run (3f53166a, sha 01793e9d…). It reads questions and the kb only. It
  never reads gold or arm files, and it prints classes and counts, never item text or unit names.
- Run: one process, 2026-12-16T12:14:53Z – 12:19:05Z, rc 0. Output `DIAGNOSIS.json` c197f04b…, internal.
- Cost, gain and the read items belonged to steps 6 and 7 of the failed prereg and are not computed here.

| unit class | prefix shape | relation | occurrences |
|---|---|---|---|
| no systemd suffix | project path | part of the path | 8 |
| any other combination | url path, absolute path, domain, other; systemd-suffixed units; "a/b" of two units | | 0 |

- 8 items, 8 dropped units, one per item. This matches the failed control.
- **Correction (2026-12-16, after the commit 635077a5):** the "unit class" column carries no information on this kb. None of its 485
  units has a systemd suffix: a kb-only count, scratch `kb_units_paths.py` on kb 0dd7f508…, logic 3de7a36b. So "no systemd suffix"
  is true of every unit, not a finding about the 8. The prefix-shape and relation columns are unaffected.
  - The same kb count: 15 units and 25 bare images have the same name as the last segment of some path image (32 path images in
    all).
- **Reading (Hypothese):** in each of the 8 items, a unit without a systemd suffix has the same name as the last segment of a project
  path in the question. That is the shape of the image case of §1, applied to a unit.
  - The drop is the §3 rule acting on a unit. The control's premise ("no unit follows a `/`") was false on these inputs. The
    diagnosis shows no implementation error.
  - Whether a drop removed a wrong offer or a needed one would need gold, which was not read.
- **Consequence:** a follow-up (Z13-8) needs its own prereg with fresh controls. Two shapes are possible:
  - the same all-entry rule, with a unit cost count in the decision instead of the identity control;
  - an image-only boundary, with the unit offer unchanged as a control.
  Choosing between them is not part of this result.
