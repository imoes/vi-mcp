# qread3 stage 5, Amendment 3 addendum 2: stop on role errors the writer's own audit does not catch (FROZEN)

**FROZEN 2026-12-14 (time in the freeze commit, from `date -u`), before the 16:00Z timer.** Pins: `PREREG_qread3_stage5_AMEND3_ADDENDUM2.sha256`.
- The draft is 1f968c34 (sha256 `cc63d2e8…`).
- The coordinator accepted it unchanged. They checked that the three repo files match their shas, that `claude_classes.json` gives
  pass 120, strict 78, borderline 2 from the replies `60034d02…` and the sample `4d2641d5…`, and that no `audit_Q` or `audit_replies_Q`
  file exists in `run_q`.
- After the night, `decide` runs first. r, its Wilson bound and the counts go to the coordinator before `audit-report` and before any
  build; the coordinator recounts `decide` before the build may start.

Qwen4's audit does not start without this rule.

**Why.** Claude's blind audit of the 200 sample worlds failed 80 of them (`run_q/record.md`, 11:01:22Z). The frozen F7 stays as it is:
Claude's verdicts remove no world. What has not been measured is how many of these errors Qwen4's own audit lets through. The coordinator
asked on 2026-12-14 for a stop rule on that number, fixed before it exists. **This addendum only tightens.** It adds a reason to stop and
changes nothing else: the floors, F7, the measure and the table stay as they are.

**What exists, and what does not.**
- Exists: Claude's replies (`claude_audit/replies.jsonl`, sha256 `60034d02…`) and the sample (`sample.txt`, `4d2641d5…`).
- Does not exist: `audit_Q.jsonl` and `audit_replies_Q.jsonl`. `classify` checks this and refuses otherwise.

## 1. Claude's classes, fixed by code before Qwen4's audit

`qread3s5/stoprule_s5.py classify` gives every sample world one class. It reads Claude's reply with stage 2's `read_audit`, and each "no"
line by its reason text.

| World class | Rule |
|---|---|
| pass | Claude passes the world. |
| strict | Claude fails it, and at least one "no" line is strict. |
| borderline | Claude fails it, and every "no" line is borderline. |
| unreadable | Claude's reply cannot be read. It counts as strict, because the rule only tightens. |

**What makes a "no" line borderline.** Only the two calls the auditors named, and only when the line claims no reversal and no swap
(`revers|swap|invert|wrong direction|the other way`):
- **topic:** the origin is given only as a topic (`regarding`, `concerning`, `only as a topic`, `as topics`);
- **checked:** a `verified()` fact is half stated, i.e. the line contains both `checked` and `passage`.

**Every other "no" line is strict.** That covers:
- swapped roles in `line()`;
- reversed authorship;
- wrong polarity;
- omissions;
- added facts.

**The classes**, computed 2026-12-14 11:08:57Z (`date -u`), before any audit verdict of Q existed. Output: `run_q/claude_classes.json`,
sha256 `aa1365e5a6364cc1b548839dc4c3a94c7ef5490bb20ae57ef8639c9a0881aba4`.

| Class | Worlds |
|---|---|
| pass | 120 |
| strict | 78 |
| borderline | 2 |
| unreadable | 0 |

There are 188 "no" lines: 177 strict, 7 topic and 4 checked.

## 2. The stop rule, after Qwen4's audit (`stoprule_s5.py decide`)

**The quantity.**
- **r** = (sample worlds Qwen4 passes that Claude failed strictly or unreadably) / (sample worlds Qwen4 passes).
- The upper Wilson 95 % bound of r is reported beside it.

**The rule.**

| Case | Consequence |
|---|---|
| **r > 0.10** (integer test: 10·k > n) | **The stage stops before `join_s5.py build`.** No kit is built and nothing is trained. The verdict is "training source invalid: role errors not caught by the writer's own audit", and it goes to the user. |
| **r ≤ 0.10** | Everything runs as frozen. r, its bound and the miss rate (`build_kit_s5.py audit-report`) are reported beside the result as a named limit. |
| **Qwen4 passes no sample world** | r cannot be computed, and the rule does not stop the stage. No such world enters a kit. This is reported. |

- **The order after the night:** `stoprule_s5.py decide` first, then `build_kit_s5.py audit-report`. Only if there is no stop does
  `join_s5.py build` follow.
- **Nothing else changes:**
  - Claude's verdicts still remove no world (F7).
  - The floors stay.
  - Qwen4's audit of Q3 and the dev writing are not part of this rule.

**What to expect (an estimate, not a rule).** If Qwen4 passes all 120 worlds Claude passed, r ≤ 0.10 allows at most 13 of Claude's 78
strict fails to pass Qwen4 as well. So the stage runs only if Qwen4's audit catches most of the role errors Claude found.

## Code and tests

| File | sha256 |
|---|---|
| `qread3s5/stoprule_s5.py` | `7351731ea213eba4896e0b02d9a29cb9e862edbe4158282e3cd411015f48ebca` |
| `qread3s5/test_stoprule_s5.py` | `6c3f78a280c3ec339eacc7cb258ba12a5c056cc5633610d620df88c8a92b9d7a` |

`test_stoprule_s5.py` has 24 checks:
- **The line classes:**
  - topic and checked lines are borderline;
  - a reversed `verified()` line is strict, and so is a swap that mentions "regarding";
  - swapped roles, reversed authorship, wrong polarity, other omissions, and "passage" without "checked" are strict.
- **The world classes:** a mixed world is strict, an all-borderline world is borderline, and there is an unreadable case.
- **Wilson:** 0/10 → 0.2775, 10/100 → 0.1744, and n = 0 gives no bound.
- **On files:**
  - the class counts;
  - r = 11/110 is exactly the limit and does not stop; borderline worlds are not counted and unreadable ones are;
  - r = 12/111 stops, with the verdict;
  - when Qwen4 passes nothing, there is no stop;
  - `classify` is refused once `audit_Q` exists, and `decide` is refused for classes of another sample;
  - usage.

**The run:** `test_stoprule_s5.py`, 2026-12-14 11:08:48Z, exit 0, "ALL 24 PASSED". Output: `<DATA>/qread3s5/join/ts.out`, sha256 `e06baff5…`.
The command, from `research/philosophy/`:

```
systemd-run --user --scope -q -p MemoryMax=6G -p MemorySwapMax=0 env OMP_NUM_THREADS=4 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=<VENV_SITE> \
  /usr/bin/python3.12 -B qread3s5/test_stoprule_s5.py
```
