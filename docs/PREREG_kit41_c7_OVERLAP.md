# kit41 C7: overlap check after the freeze (follow-up note to PREREG_kit41_c7)

The frozen prereg is unchanged: vi-mcp-sr cf1db8f8, `PREREG_kit41_c7.md` sha256 ab080580…. This note records only the check's class
and its sha, as that prereg's § "After the freeze" requires.

**Who ran it.** The coordinator ran the check at about 17:29 UTC on 02.12.2026, as the prereg requires. The author of K1–K5 did
not run it.
- A checker agent worked in an empty directory.
- Its inputs:
  - `FAMILY_M.md`, sha256 45af94d3… (the same file pinned in PREREG_kit41_c8_ITEMS);
  - the frozen K1–K5 table extracted from the prereg, sha256 0c2329a4….

**Result.**
- **Class: "shares a connective"** with one of K1–K5. It is **not** "same as K_i".
- Raw checker output, `overlap_result.json`: sha256 **aeff9fbf486c57d50962992f2cd4815f00f2e25262eb0ee3380953a189d7bf58**.
- The coordinator keeps it with a SHA256SUMS file. The author does not open it before C7 is scored, because it describes M's
  construction.

**Consequence, as pre-stated.** H1 and H2 are reported as tests on a **held-out** construction. The title does not say "trained
construction".
