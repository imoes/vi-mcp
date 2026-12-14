"""qread3 stage 5 (PREREG_qread3_stage5): the training entry point of a stage-5 kit. Run in the kit directory, on the GPU host only after the
coordinator has given the slot. It changes no file of the vi-mcp runtime (train.py, training_runtime.py): it calls training_runtime.main
with the frozen recipe of run.json and sets four trainer options the runtime does not set, by wrapping trl.SFTConfig in this process:
  lr_scheduler_type   cosine
  warm-up             10 % of the steps (warmup_ratio, or warmup_steps as a fraction where the installed transformers has no warmup_ratio)
  save_strategy       epoch (one adapter checkpoint per epoch; the smoke run saves only its final adapter)
  output_dir          out/<run>   (run = seed<N> or smoke<N>)
  max_steps           only for the smoke run (run.json smoke_steps)
Every other option is the runtime's. The options the trainer actually received are written to out/<run>/s5_args.json from inside the
config's construction, so a wrong field name fails there, not silently.

usage:  python train_s5.py --seed N [--smoke] [--tokenizer-only | --preflight]
  --seed N   one of run.json "seeds" (a training run), or run.json "smoke_seed" with --smoke (the smoke run: it is not a run of the arm)
Refused (exit 2): a seed not allowed, split/train.jsonl not the sha in run.json, an output directory that exists already.
After a training run: out/<run>/epochs.json {epoch: {dir, adapter_sha256}} in step order, the runtime's preparation report copied, and the
learning rates the trainer logged (trainer_state.json), so the schedule is visible."""
import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def options(run, smoke, out_dir, fields):
    h = run["hyper"]
    o = {"lr_scheduler_type": h["lr_scheduler_type"], "output_dir": out_dir, "save_only_model": True,
         "save_strategy": "no" if smoke else "epoch"}
    if "warmup_ratio" in fields:
        o["warmup_ratio"] = h["warmup_ratio"]
    else:
        o["warmup_steps"] = h["warmup_ratio"]
    if smoke:
        o["max_steps"] = run["smoke_steps"]
    return o


def install(trl, extra, record):
    """replace trl.SFTConfig by a subclass that sets `extra` and records the constructed values"""
    base = trl.SFTConfig

    class SFTConfigS5(base):
        def __init__(self, *a, **kw):
            kw.update(extra)
            super().__init__(*a, **kw)
            got = {k: getattr(self, k, None) for k in sorted(set(extra) | {"learning_rate", "num_train_epochs", "seed", "per_device_train_batch_size"})}
            Path(record).parent.mkdir(parents=True, exist_ok=True)
            Path(record).write_text(json.dumps(got, indent=1, sort_keys=True, default=str) + "\n")

    trl.SFTConfig = SFTConfigS5
    return base


def runtime_argv(run, seed, mode):
    h = run["hyper"]
    argv = ["--stage", "sft", "--lora-rank", str(h["lora_rank"]), "--lr", str(h["lr"]), "--epochs", str(h["epochs"]), "--seed", str(seed),
            "--revision", run["base_revision"]]
    if h["precision"] == "fp32":
        argv.append("--fp32")
    if mode:
        argv.append(mode)
    return argv


def epochs(out_dir):
    cps = sorted(Path(out_dir).glob("checkpoint-*"), key=lambda p: int(p.name.split("-")[1]))
    res = {}
    for i, p in enumerate(cps, 1):
        a = p / "adapter_model.safetensors"
        res[str(i)] = {"dir": str(p), "adapter_sha256": sha(a) if a.exists() else None}
    lrs = []
    if cps and (cps[-1] / "trainer_state.json").exists():
        lrs = [[x.get("step"), x.get("learning_rate")] for x in json.loads((cps[-1] / "trainer_state.json").read_text())["log_history"]
               if "learning_rate" in x]
    return res, lrs


def main(argv=None, trl_module=None, runtime_main=None):
    p = argparse.ArgumentParser()
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--smoke", action="store_true")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--tokenizer-only", action="store_true")
    g.add_argument("--preflight", action="store_true")
    o = p.parse_args(argv)
    run = json.loads(Path("run.json").read_text(encoding="utf-8"))
    if (o.smoke and o.seed != run["smoke_seed"]) or (not o.smoke and o.seed not in run["seeds"]):
        print("refused: seed not allowed for this kit", file=sys.stderr)
        return 2
    if sha(Path("split") / "train.jsonl") != run["train_sha256"]:
        print("refused: split/train.jsonl is not the kit's", file=sys.stderr)
        return 2
    name = f"{'smoke' if o.smoke else 'seed'}{o.seed}"
    out_dir = Path("out") / name
    mode = "--tokenizer-only" if o.tokenizer_only else "--preflight" if o.preflight else None
    if mode is None and out_dir.exists() and any(out_dir.glob("checkpoint-*")):
        print(f"refused: {out_dir} holds a run already", file=sys.stderr)
        return 2
    if trl_module is None and mode != "--tokenizer-only":
        import trl as trl_module  # noqa: PLC0415 - only where the trainer is built
    if trl_module is not None:
        install(trl_module, options(run, o.smoke, str(out_dir), trl_module.SFTConfig.__dataclass_fields__),
                out_dir / f"s5_args{'.' + mode.strip('-') if mode else ''}.json")
    if runtime_main is None:
        sys.path.insert(0, str(Path.cwd()))
        from training_runtime import main as runtime_main  # noqa: PLC0415
    code = runtime_main(runtime_argv(run, o.seed, mode))
    if code or mode:
        return code
    out_dir.mkdir(parents=True, exist_ok=True)
    rep = Path("preparation-sft.json")
    if rep.exists():
        shutil.copyfile(rep, out_dir / "preparation-sft.json")
    if o.smoke:
        final = out_dir / "final"
        shutil.copytree(Path("out") / "sft", final, dirs_exist_ok=True)
        a = final / "adapter_model.safetensors"
        res = {"final": {"dir": str(final), "adapter_sha256": sha(a) if a.exists() else None}}
        lrs = []
    else:
        res, lrs = epochs(out_dir)
        if len(res) != run["hyper"]["epochs"]:
            print(f"warning: {len(res)} checkpoints for {run['hyper']['epochs']} epochs", file=sys.stderr)
    (out_dir / "epochs.json").write_text(json.dumps({"run": name, "adapters": res, "learning_rates": lrs}, indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
