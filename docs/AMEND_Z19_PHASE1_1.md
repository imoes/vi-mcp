# Amendment 1 to PREREG_Z19_PHASE1: the implementation choices

**2026-12-25 (date -u). Written after the freeze (2c69efa8) and before any code goes live.** Nothing has been switched on, and no data
has been read. It amends [PREREG_Z19_PHASE1.md](PREREG_Z19_PHASE1.md) (frozen, marker `PREREG_Z19_PHASE1.FROZEN`) with every
implementation choice the plan left open, and with one correction of its wording.

The decision rule, the estimators, the gates, ρ, the target and the run length are unchanged.

Code (branch `z19-phase1`):
- `vi_mcp/intuition.py`: `WITHHOLD`, `WITHHOLD_EXEMPT`, `withhold_coins()`, and the call in `before()`;
- `vi_mcp/config.py` and `vi_mcp/server.py`: the key `withhold`;
- `scripts/z19_phase1_monitor.py`.

Tests: `tests/test_withhold.py` and `tests/test_z19_phase1_monitor.py`.

## I1 The exemption covers every stored spelling of the class (a wording correction)

- §3.1 names "`topic:requirement` (in the older stored spelling also `thema:requirement`)". That older spelling is wrong.
  - `vi_mcp/names.py` 254 maps the German value `vorgabe` of the topic kind to `requirement`.
  - So the older spelling of `topic:requirement` is `thema:vorgabe`, not `thema:requirement`.
- **The intent is the class, the user's rules,** in any stored form. The code exempts a hint whose hashtags contain any of
  `topic:requirement`, `thema:vorgabe`, `topic:vorgabe` or `thema:requirement`.
- The 0.67.0 name migration rewrites stored German hashtags at start, so production should carry only `topic:requirement`. The other
  three spellings are defence in depth.
- The coordinator's pin (486 slots) counted `topic:requirement`.

## I2 The ε pick keeps its id when its coin withholds it

- `exploration_id` is set before the per-hint coins, as the last place after the ε draw.
- If its coin withholds the ε candidate, `exploration` and `exploration_id` stay in the record, and the id is in `withheld`, not in
  `shown`. Nothing is lost: the offer propensities and the coins together describe the draw.

## I3 The config value: only values in [0, 0.25] are taken

- §3.3 says the key is "clamped to [0, 0.25], and a value outside that range falls back to 0". The code reads this as:
  - a value inside [0, 0.25] is used as it is;
  - anything else (above 0.25, negative, or not a number) gives 0, off.
- A typo never runs the experiment at its maximum. Start-up logs the probability when the key is on.

## I4 What the agent sees

- §3.1 says a withheld hint is not named in the answer, and that the agent sees fewer hints and nothing else.
- One more thing changes, exactly as under the whole-set hold-back today:
  - the closing line "… N more hits in memory — vi_drilldown(…)" counts the candidates not shown, so a withheld hint raises N by one;
  - an agent that calls `vi_drilldown` can find it.
- This is named here, not changed in the code. Changing it would make the two coins differ.

## I5 The monitor (§8), the choices in the script

- **Database:** SQLite only, the pinned backend. It is opened with `mode=ro`.
- **Window times:** given in ISO, converted to the stored form of `memory.now()` (UTC, milliseconds, `+00:00`), so that the text
  comparison on `object.ts` is exact.
- **Outcome:** `ok:yes` = 1 and `ok:no` = 0, as in Phase 0 C5. An action with both tags, or neither, has no label.
- **Harm sequence:**
  - the units are taken in the order (ts, id);
  - the lower bound is computed after every unit;
  - STOP if it was above 0 at any unit so far (time-uniform, Lemma 3);
  - c₀ is computed once, from the logged ρ.
- **Two design checks added, both STOP:**
  - more than one logged ρ value;
  - a coin set larger than 4 (`HINT_BUDGET`), for which c₀ would not bound X.
  Neither can occur by the code. They tighten the gates and loosen none.
- **Exit codes:** 0 continue, 3 STOP, 2 a usage or data error. The output is one JSON object of aggregates. A test asserts that no
  object id appears in it.
- **Equality checks in tests:**
  - the boundary equals the frozen `scripts/z19_phase1_power.py` boundary (to 1e-9);
  - the harm path equals the power script's vectorised path on the same units (to 1e-9);
  - the exact binomial p equals `scipy.stats.binomtest` (to 1e-6);
  - ζ(1.4) equals `scipy.special.zeta(1.4)`.

## I6 Other records that read "shown"

- `metrics.holdback_effect` compares held-back actions with all others. During Phase 1 the others include actions with withheld
  hints, so its "shown" arm means shown under per-hint withholding. Its comparison stays randomised.
- The bandit (`bandit.book_entry`) and the company adapter (`company_adapter.feedback`) receive only the shown ids, as §10 names.
