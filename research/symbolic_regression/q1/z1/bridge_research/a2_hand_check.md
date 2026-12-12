# Control a2: hand check (10.12.2026, before any read; DRAFT_PREREG_Z1_bridge.md §3)

Built by `qread_rows.py controls` from the 400 chain questions of fresh2 and fresh3: 50 drawn, 3 dropped by the builder's code rule
(paragraph 2 names the work), **47 kept**. File: controls/a.json in the bridge data directory (sha256 in the freeze).

**Exclusion rule, fixed before the check:** an item goes if the rename does not cut the chain, i.e.
1. the old full name or the old first name still stands outside paragraph 2 (checked by code: 0 of 47), or
2. paragraph 2 names the work, with or without its bracketed suffix ("The Serpent's Egg" for "The Serpent's Egg (film)") —
   the builder's rule compares the full title only, so this was checked again by code on the main title: 0 of 47, or
3. paragraph 2 otherwise gives the link away (a band, a work's characters, as in the three of 09.12.), read by hand: 0 of 47.

**Result: 0 excluded, 47 kept.** Noted, not excluded:
- Item 40 (Sand and Sorrow): already in 2Wiki the bridge is wrong — paragraph 2 is about a Yale historian of the same name, not the
  film's director. The renamed chain is broken either way.
- Items 27, 31, 33, 44: the bare last name stays in paragraph 1 ("starring Piel", "starring Edwards", "written by Kubrick",
  "Ireland also served as the film's co-director"). A rule that binds a bare last name could still reconnect them; that is what a2 measures.
- Item 45: the new first name "Michael" stands next to "her".
- Item 47: a second Gershwin (Ira, the lyricist) stands in paragraph 1.

Limit: one reader of the sheet (this session); rule 3 is a judgment.
