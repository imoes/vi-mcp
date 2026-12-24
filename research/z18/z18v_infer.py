"""Z18 stage 1 inference (PREREG_Z18V.md §2): Z18 B's z18inv_infer.py, unchanged, with one more mode `vocab`.

  z18v_infer.py vocab BASE ADAPTER OUT.jsonl V_ITEMS.jsonl [...]   V writes one inventory line per testable item (key = item id)
  z18v_infer.py inv   BASE ADAPTER OUT.jsonl W_ITEMS.jsonl [...]   the B reader with the written inventory (z18inv_infer mode inv)

Generation is z18inv_infer's: greedy, no max_new_tokens (max_length = the model's context), stop at EOS or newline, OOM halving.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18inv_infer as I      # noqa: E402

_reader_work_list = I.work_list


def vocab_work_list(item_files):
    """-> [(item id, V prompt)] for the testable items, in file order. CPU only, tested without torch."""
    work = []
    for path in item_files:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if line.strip():
                it = json.loads(line)
                if it["testable"]:
                    work.append((it["id"], it["v_prompt"]))
    keys = [k for k, _ in work]
    if len(keys) != len(set(keys)):
        raise SystemExit("duplicate keys in the work list")
    return work


def work_list(mode, item_files):
    return vocab_work_list(item_files) if mode == "vocab" else _reader_work_list(mode, item_files)


def main(argv=None):
    I.MODES = tuple(I.MODES) + ("vocab",)
    I.work_list = work_list
    return I.main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
