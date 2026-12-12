"""Z1-F (PREREG_Z1_F.md): start/end logits of a saved span checkpoint on encoded rows. GPU (or CPU). No training.
  logits CKPT.pt ROWS.jsonl MODEL_DIR OUT.jsonl
CKPT.pt is span_train.py's saved state_dict (span_train.train, the save step); MODEL_DIR the DeBERTa source it was built from.
The forward pass and the output format are span_train.gate_logits, unchanged."""
import sys

import torch

import span_train as T


def logits(ckpt, rows_p, model_dir, out_p):
    T.setup(0)
    model = T.SpanModel(model_dir, 0)
    model.load_state_dict(torch.load(ckpt, map_location="cpu"))
    model.to(T.DEV)
    T.gate_logits(model, T.jl(rows_p), out_p)


if __name__ == "__main__":
    if len(sys.argv) == 6 and sys.argv[1] == "logits":
        logits(*sys.argv[2:])
    else:
        print(__doc__)
        sys.exit(2)
