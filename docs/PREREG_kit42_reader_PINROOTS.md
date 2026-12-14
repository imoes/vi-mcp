# PREREG_kit42_reader: where each pin is checked (a record added after the freeze, no rule change)

The frozen pin file `PREREG_kit42_reader.sha256` (sha256 0ebe0a7603a04716…, frozen in 6300afe5) is **unchanged**. Its 16 lines
live in four places. This note names the root of each group so that every pin can be checked from a documented place. It was
added on 06.12.2026 at the coordinator's request, after the coordinator's check of the freeze, in which 7 of 16 pins checked
from the repository root.

| Group | Pins | Root | Check |
|---|---|---|---|
| REPO | 7: the prereg text, phil_answers_k40, score_k40, run_kit40, dedupe_c7, check_kit_clean, eval_c8_T | vi-mcp-sr repository root, branch symbolic-regression | `sha256sum -c docs/PREREG_kit42_reader_REPO.sha256` |
| KITS | 6: `kit41-c6/eval_kit40.jsonl`; kit35's `split/train.jsonl`, `split/logic.train.jsonl`, `train.py`, `training_runtime.py`, `run.json` | root of a vi-ft-kits checkout (main) | `sha256sum -c <vi-mcp-sr>/docs/PREREG_kit42_reader_KITS.sha256` |
| VI-MCP | 2: kollektiv 1.2.0 (`control/kollektiv120.py`) and kollektiv 1.3.0 | the vi-mcp repository (git objects) | `git show v0.66.0:clingo_object/philosophy_kollektiv.py \| sha256sum` → e5e6a546…; `git show e824f92e:clingo_object/philosophy_kollektiv.py \| sha256sum` → 0dbd572c… |
| SOURCE | 1: the HERA paper PDF | the paper's URL, gki.informatik.uni-freiburg.de/papers/lindner-bentzen-nebel-iros2017.pdf | download, then `sha256sum` → a349a5a9… (the file as fetched on 06.12.2026) |

**Checked on 06.12.2026 by the author:**
- REPO: 7/7 OK.
- KITS: 6/6 equal. Checked with `git show origin/main:<path> | sha256sum` in a vi-ft-kits clone, since the clone's working tree is
  sparse.
- VI-MCP: both `git show` values equal the pins.
- SOURCE: equal to the local copy that was read.

The name `control/kollektiv120.py` in the frozen file is the name the file had in the scoring directories of C4–C6. Its content
is v0.66.0's `clingo_object/philosophy_kollektiv.py`, byte for byte.

**Note on 1.3.0.** The pinned bytes are those of e824f92e, the last commit that touched the file on branch built-for. Their package
hash is 1f205f4c…, the kollektiv 1.3.0 that the VI binds.
