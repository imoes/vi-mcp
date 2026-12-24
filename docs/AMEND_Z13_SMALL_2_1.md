# Amendment 1 to PREREG_Z13_SMALL_2 (draft)

**APPROVED 2026-12-24 (date -u), as d782745a (sha256 1e7f0955…) byte for byte apart from this header line.** M1, M3 and M4 were accepted by the coordinator; M2 by the user: "ja, drei Läufe je Schreiber" (given directly to the coordinator, after 11:45:47Z; VI topic:requirement topic:z13-small). Written after the freeze of PREREG_Z13_SMALL_2 (c71d821c) and before any writer run. Nothing has been
generated, trained or measured for attempt 2. It is frozen only with the coordinator's check and the user's yes, before step 2.

These points came up while preparing the writer runs. Two of them leave §3.2 unrunnable as written, so they need a decision before
any data exists.

## M1 The brief: which text exactly

- PREREG_Z13_SMALL_2 §3.2 and §9 name the calibration and gate writers' brief as "the attempt-1 brief `d10db369…`".
- `d10db369` is a **commit**, not a file sha256. The research note (L158) called it "brief sha", which is wrong, and is corrected here.
- **The brief is fixed as:** the text below the first `---` line of `docs/BRIEF_Z13_SMALL_WRITERS.md` at commit d10db369, as bytes,
  sha256 `af7da907fe335e4f0ebbda18b99ab858ededde68d43f4d8b4f079435fc027990`, 2,628 characters.
  - The attempt-1 holder recorded the same brief sha256, `af7da907…` (VI insight:3f9a40d7).
- The W3′ brief (§3.2: "the attempt-1 brief, with the none share set to 50 %") is `docs/BRIEF_Z13_SMALL_2_W3.md`.
  - It is the same text with exactly two changes: "About 75 %" → "About 50 %" and "About 25 %" → "About 50 %".
  - Its text below the rule has sha256 `defc457da786b750ea13ffa31dbc31883204b012f6a298dea8491efe5a9af07b`. A diff against the
    attempt-1 text shows those two lines only.
  - It asks for 400 items, 200 German and 200 English, which is W3′'s quota.

## M2 The quota of 1,000 per calibration and gate writer, with a brief that says "exactly 400"

- §3.2 sets W1′ and W2′ to 1,000 items each, under the attempt-1 brief "unchanged". That brief says: "Write exactly 400 questions:
  200 in German and 200 in English." One run cannot give 1,000 items without changing the brief.
- **Proposal:**
  - each of W1′ and W2′ makes **three independent runs** of the unchanged brief, each a fresh session with nothing carried over;
  - **every kept item of the three runs enters the split.** There is no sub-selection, so no selection rule is needed;
  - the raw total is 1,200 per writer, and §3.2's "1,000" becomes the lower target. Top-up and F0 stay as frozen.
  - Duplicates between the runs are removed by check 5 of §3.3 (internal duplicates).
- **Totals:**
  - raw: 1,200 + 1,200 + 400 = 2,800 items, against the user's "about 2,400" (the frozen plan's 1,000 + 1,000 + 400);
  - W1′ + W2′ give 2,400 raw instead of 2,000, so after the 50/50 split each part holds about 1,200 instead of about 1,000.
- **Power:** the power stated in §5 (for about 1,000 items per part) is a lower bound for this proposal, because the parts are larger.
  Nothing the user approved gets weaker.
- **Alternatives:**
  - Two runs per writer: 800 each, so each part holds about 800 instead of 1,000. Power falls below §5's statement; for example the
    gate allows 2 wrong at 700 answered, against 3 at 800. That would go back to the user. Not proposed.
  - 2½ runs: a third run cut at a fixed `n` would give exactly 1,000, but it adds a selection rule by position (the brief does not
    order items by kind or language). Not proposed.

## M3 The second labeller: what attempt 1 did

- The coordinator found no record of a second labeller for attempt 1's fresh set.
- VI insight:3f9a40d7 (2026-12-10, from the holder's sealing) records one: "every item labelled blind by a second labeller crossed by
  family (Claude for W1/W3, fresh Codex for W2)". Agreement was 1,186 of 1,200.
- PREREG_Z13_SMALL_2 §3.2 names Claude for W1′/W3′ and Gemma for W2′. That follows the same crossing rule (never the writer's
  family), with Gemma in place of Codex for W2′.
- **No change proposed;** this is a correction of the record. RESULT_Z13_SMALL_GATE.md:164 ("labelled by them") should be read
  with it.

## M4 The Codex command (step 3), for the coordinator's go

For each run r ∈ {1, 2, 3}:

```bash
R=<data root>/data/z13small/a2_writers/w1p_run$r          # new, mode 700; nothing else in it
mkdir -m 700 -p "$R/home" "$R/work"
cp ~/.codex/auth.json "$R/home/"                     # sign-in only: no config.toml, no MCP servers, no rules, no history
cp BRIEF_TEXT "$R/brief.txt"                         # the M1 text; sha256 checked = af7da907…
cd "$R/work" && CODEX_HOME="$R/home" codex exec --skip-git-repo-check --ephemeral --ignore-user-config --ignore-rules \
    -s read-only -o "$R/out.txt" "$(cat "$R/brief.txt")" </dev/null >"$R/codex.log" 2>&1
sha256sum "$R/brief.txt" "$R/out.txt" > "$R/SHA256SUMS"
rm -f "$R/home/auth.json" && test ! -e "$R/home/auth.json" && \
  echo "$(date -u +%FT%TZ) $R/home/auth.json deleted; reason: sign-in copy for one Codex run (AMEND_Z13_SMALL_2_1 M4)" \
  >> <data root>/data/z13small/a2_writers/TOMBSTONE_auth_copies.txt
```

- **Condition (coordinator, 2026-12-24):** the copied sign-in file is deleted right after each run, also after a failed run. A
  tombstone line records the path, the time (date -u) and the reason. No credential copy stays on disk.

- The prompt is the brief text and nothing else. The working directory is empty, so there is no repository and no VI.
- With `--ignore-user-config` and a CODEX_HOME holding only the sign-in, no MCP server can load.
- The model and the CLI version (codex-cli 0.169.0) are read from `codex.log`.
- `out.txt` goes to the holder unread by the author.
- **Note for the RESULT's method line:** attempt 2 keeps attempt 1's crossing rule for the second labeller (never the writer's
  family) but not its pairing. W2′ (Claude) is labelled by Gemma, where attempt 1's W2 was labelled by a fresh Codex. The holder parses it as JSONL and assigns ids `W1-…` that are unique across
  the three runs.
