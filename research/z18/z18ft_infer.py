"""Z18FT inference (PREREG_Z18FT.md §3), GPU host, the pinned image: z18v_infer_a1.py, unchanged, with one more mode `reader`.

  z18ft_infer.py reader BASE ADAPTER OUT.jsonl ITEMS.jsonl [...]   R1.7 writes one FOL line per unique sentence and statement
  z18ft_infer.py vocab|inv|lstar ...                                exactly z18v_infer_a1.py

Mode `reader` takes its work list from z18inv_infer.work_list("reader") (the Z18 reader prompt z18_data.R_PROMPT, key = the
sentence text, as in the Z18 R1.7 outputs). Generation, batch 8, the OOM recovery and the `oom_total_len` field are z18v_infer_a1's,
so the R1.7 rows on F carry the same OOM classes as V and W. On D, R1.7 ran with z18_infer.py (batch 64, then a batch-1 rerun);
this difference is infrastructure only and is named in PREREG_Z18FT §3.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18v_infer_a1 as A     # noqa: E402

MODES = tuple(A.MODES) + ("reader",)


def main(argv=None):
    A.MODES = MODES               # A.work_list -> z18v_infer.work_list -> z18inv_infer.work_list, which knows "reader"
    return A.main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
