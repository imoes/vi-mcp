"""PREREG_CT_S1B_AMEND3 GPU check — NOT scored, never part of any result table. It runs one s1b.py version's real eval (arm G,
16 items per test file, the G_s0 adapter) with the CUDA memory capped by torch.cuda.set_per_process_memory_fraction, so that
batches of 16 run out of memory and the OOM halving has to work. It logs torch.cuda.memory_allocated() at the entry of every
generate() call. The frozen code keeps the failed batches' tensors alive (allocated memory grows with each nested retry); the
fixed code must start every retry from the level of the first call.

usage (job directory, inside the training container):
  python gpu_check_amend3.py S1B_FILE ADAPTER FRACTION OUT_JSON
Output: OUT_JSON with per-call [batch size, allocated GiB at entry, ok/oom], oom_splits, the exit status, and the verdict
  pass = OOM happened at least once AND every later call starts within 0.05 GiB of the first call's level AND the eval finished.
"""
import importlib.util
import json
import sys
import traceback


def main():
    src, adapter, frac, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
    import torch  # noqa: PLC0415
    torch.cuda.set_per_process_memory_fraction(frac)
    spec = importlib.util.spec_from_file_location("s1b_under_test", src)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    calls = []
    base_loader = m.z3q.tok_and_model

    def loader(*a, **kw):
        tok, model = base_loader(*a, **kw)
        gen = model.generate

        def logged(**kw2):
            entry = {"batch": int(kw2["input_ids"].shape[0]), "alloc_gib": round(torch.cuda.memory_allocated() / 2**30, 3)}
            calls.append(entry)
            try:
                y = gen(**kw2)
                entry["result"] = "ok"
                return y
            except torch.OutOfMemoryError:
                entry["result"] = "oom"
                raise
        model.generate = logged
        return tok, model
    m.z3q.tok_and_model = loader
    eval_out = out + ".eval.json"
    sys.argv = ["s1b.py", "eval", "--arm", "G", "--adapter", adapter, "--data", "data", "--out", eval_out, "--limit", "16"]
    status, err = "finished", None
    try:
        m.main()
    except Exception:  # noqa: BLE001
        status, err = "died", traceback.format_exc().strip().splitlines()[-1]
    splits = None
    if status == "finished":
        splits = json.load(open(eval_out)).get("oom_splits")
    first = calls[0]["alloc_gib"] if calls else None
    oom_seen = any(c.get("result") == "oom" for c in calls)
    max_excess = max((c["alloc_gib"] - first for c in calls), default=None)
    verdict = bool(oom_seen and status == "finished" and max_excess is not None and max_excess <= 0.05)
    res = {"s1b": src, "fraction": frac, "total_gib": round(torch.cuda.get_device_properties(0).total_memory / 2**30, 2),
           "status": status, "error": err, "oom_splits": splits, "first_call_gib": first, "max_excess_gib": max_excess,
           "oom_seen": oom_seen, "pass": verdict, "calls": calls}
    json.dump(res, open(out, "w"), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "calls"}))


if __name__ == "__main__":
    main()
