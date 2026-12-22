"""PREREG_CT_Z12_RLVR (draft) §5: the RL run with TRL's GRPOTrainer (chosen because it supports the frozen setup directly and is less
code to trust: beta 0, num_iterations = mu = 2, epsilon 0.2, loss_type "grpo", group-scaled rewards, custom reward functions that
receive the item's columns and the trainer state; it logs the clip ratio and the mean completion length).

usage: ct_rlvr_train.py --arm V|R|F --seed S --adapter START --data D --out O [--steps N] [--prompts P] [--lr 1e-5] [--batch B]
       [--smoke]
- Prompts: draw_prompts over D/train_items.jsonl (pool-worded Z12 L1 training items), rendered as GR renders them (chat template,
  thinking off), so TRL gets plain-text prompts and applies no template of its own.
- The start adapter's sha256 is checked (ct_rlvr.START_ADAPTER_SHA) unless --smoke (seed 90 smoke runs may use any GR adapter, and
  then the hash is only recorded).
- Collapse monitor as a callback on "completions/mean_length"; a collapsed run stops and writes collapsed.json.
- Rewards: ct_rlvr.reward_v / reward_r / reward_f. The hack rate (V = 1 but not semantic) is logged per step for every arm.
Heavy imports (torch, transformers, trl, peft) happen inside main(), so the reward wrappers are testable on a CPU host."""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ct_rlvr as R  # noqa: E402

BASE, REV_FILE = "Qwen/Qwen3-0.6B", HERE.parent / "symbolic_regression" / "z3" / "z3q.py"
BUDGET = 384  # audit.json GR budget of the Z12 L1 data (2 x the longest gold target)
SMOKE_SEED = 90


def truncated(ids, eos_ids, cap=BUDGET):
    """a completion that reached the cap without an end token (TRL keeps tokens up to and including the first EOS)"""
    return len(ids) >= cap and not (set(ids) & eos_ids)


def make_rewards(arm, seed, eos_ids=frozenset(), cap=BUDGET, pairs_path=None):
    """-> (reward function for the arm, hack-rate function); both take TRL's (completions, completion_ids, **kwargs).
    A truncated completion gets reward 0 in EVERY arm (also R), and the truncation rate is logged per step (never cut silently)."""
    def items(kw, n):
        return [{"facts_prog": kw["facts_prog"][i], "answer": kw["answer"][i], "rules": kw["rules"][i], "G": kw["G"][i],
                 "id": kw["id"][i]} for i in range(n)]

    def cut(kw, n):
        ids = kw.get("completion_ids")
        flags = [truncated(x, eos_ids, cap) for x in ids] if ids is not None else [False] * n
        if kw.get("log_metric"):
            try:
                kw["log_metric"]("truncation_rate", sum(flags) / n)
            except TypeError:
                pass
        return flags

    def r_v(completions, **kw):
        t = cut(kw, len(completions))
        return [0.0 if tr else float(R.reward_v(it, c))
                for it, c, tr in zip(items(kw, len(completions)), completions, t, strict=True)]

    def r_f(completions, **kw):
        t = cut(kw, len(completions))
        return [0.0 if tr else float(R.reward_f(it, c))
                for it, c, tr in zip(items(kw, len(completions)), completions, t, strict=True)]

    def r_r(completions, **kw):
        t = cut(kw, len(completions))
        step = kw["trainer_state"].global_step
        out = [0.0 if t[i] else float(R.reward_r(seed, step, kw["id"][i], i)) for i in range(len(completions))]
        if pairs_path is not None:  # §8 check: R's reward against V's verdict on the same samples (|r| < 0.05), per sample
            its = items(kw, len(completions))
            with open(pairs_path, "a", encoding="utf-8") as f:
                for i, (it, c) in enumerate(zip(its, completions, strict=True)):
                    f.write(json.dumps({"step": step, "id": it["id"], "i": i, "r": out[i], "v": float(R.reward_v(it, c)),
                                        "item": float(R.reward_item(it, c)), "truncated": t[i]}) + "\n")
        return out

    def hack_rate(completions, **kw):
        its = items(kw, len(completions))
        h = sum(R.hacked(it, c) for it, c in zip(its, completions, strict=True)) / len(completions)
        if kw.get("log_metric"):
            try:
                kw["log_metric"]("hack_rate", h)
            except TypeError:  # signature differs between TRL versions; the rate is then only in the completions table
                pass
        return [0.0] * len(completions)  # weight 0: a monitor, not a reward

    def item_monitor(completions, **kw):
        """amendment 07.12.2026: the item-only verdict (the draft's old V), logged for comparison; weight 0, never a reward"""
        t = cut(kw, len(completions))
        return [0.0 if tr else float(R.reward_item(it, c))
                for it, c, tr in zip(items(kw, len(completions)), completions, t, strict=True)]

    fn = {"V": r_v, "R": r_r, "F": r_f}[arm]
    fn.__name__ = f"reward_{arm}"
    hack_rate.__name__ = "hack_monitor"
    item_monitor.__name__ = "item_monitor"
    fn.item_monitor = item_monitor
    return fn, hack_rate


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=["V", "R", "F"], required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--adapter", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--steps", type=int, default=20)
    ap.add_argument("--prompts", type=int, default=2000)
    ap.add_argument("--lr", type=float, default=1e-5)
    ap.add_argument("--batch", type=int, default=2, help="prompts per optimizer step (x 8 generations)")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--items", default=None, help="prompt pool file (default DATA/train_items.jsonl); signal checks of 07.12.2026")
    ap.add_argument("--depths", default=None, help="keep only items of these depths, e.g. 3 (signal check pool P1)")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    ad_sha = sha256(Path(a.adapter) / "adapter_model.safetensors")
    if not a.smoke and ad_sha != R.START_ADAPTER_SHA[a.seed]:
        raise SystemExit(f"start adapter sha {ad_sha} != expected for seed {a.seed}")

    import torch  # noqa: PLC0415
    from datasets import Dataset  # noqa: PLC0415
    from peft import PeftModel  # noqa: PLC0415
    from transformers import AutoModelForCausalLM, AutoTokenizer, TrainerCallback  # noqa: PLC0415
    from trl import GRPOConfig, GRPOTrainer  # noqa: PLC0415

    rev = next(line.split('"')[1] for line in REV_FILE.read_text().splitlines() if line.startswith("REV ="))
    tok = AutoTokenizer.from_pretrained(BASE, revision=rev); tok.padding_side = "left"
    model = AutoModelForCausalLM.from_pretrained(BASE, revision=rev, dtype=torch.float32)
    model = PeftModel.from_pretrained(model, a.adapter, is_trainable=True)
    model.config.use_cache = False

    items = [json.loads(line) for line in open(a.items or Path(a.data) / "train_items.jsonl", encoding="utf-8")]
    if a.depths:
        keep = {int(x) for x in a.depths.split(",")}
        items = [it for it in items if it["depth"] in keep]
    drawn = R.draw_prompts(items, a.prompts)

    def render(p):
        return tok.apply_chat_template([{"role": "user", "content": p}], tokenize=False, add_generation_prompt=True,
                                       enable_thinking=False)
    ds = Dataset.from_list([{"prompt": render(it["problem"]), "id": it["id"], "facts_prog": it["facts_prog"],
                             "answer": it["answer"], "rules": json.dumps(it["rules"]), "G": it["G"]} for it in drawn])

    eos_ids = frozenset(i for i in (tok.eos_token_id, tok.convert_tokens_to_ids("<|im_end|>")) if i is not None)
    reward_fn, hack_fn = make_rewards(a.arm, a.seed, eos_ids, pairs_path=out / "r_v_pairs.jsonl" if a.arm == "R" else None)

    def hack_wrap(completions, **kw):  # rules travel as JSON through the dataset
        kw = dict(kw); kw["rules"] = [json.loads(r) for r in kw["rules"]]
        return hack_fn(completions, **kw)
    hack_wrap.__name__ = "hack_monitor"

    def item_wrap(completions, **kw):
        kw = dict(kw); kw["rules"] = [json.loads(r) for r in kw["rules"]]
        return reward_fn.item_monitor(completions, **kw)
    item_wrap.__name__ = "item_monitor"

    def reward_wrap(completions, **kw):
        kw = dict(kw); kw["rules"] = [json.loads(r) for r in kw["rules"]]
        return reward_fn(completions, **kw)
    reward_wrap.__name__ = reward_fn.__name__

    mon = R.CollapseMonitor()
    log_path = out / "log.jsonl"
    t_start = time.time()

    class Watch(TrainerCallback):
        def on_log(self, args, state, control, logs=None, **kw):
            logs = logs or {}
            # elapsed seconds and peak GPU memory on every line, so a run stopped at the slot end still gives s/step and memory
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps({"step": state.global_step, "utc": time.strftime("%FT%TZ", time.gmtime()),
                                    "elapsed_s": round(time.time() - t_start, 1),
                                    "peak_mem_gb": round(torch.cuda.max_memory_allocated() / 2**30, 3), **logs}) + "\n")
            ml = logs.get("completions/mean_length")
            if ml is not None and mon.update(ml):
                (out / "collapsed.json").write_text(json.dumps({"step": state.global_step, "mean_length": ml,
                                                                "base": mon.base}))
                control.should_training_stop = True

    cfg = GRPOConfig(
        output_dir=str(out / "trainer"), seed=a.seed, max_steps=a.steps, learning_rate=a.lr, lr_scheduler_type="constant",
        warmup_steps=0, per_device_train_batch_size=8, gradient_accumulation_steps=a.batch, num_generations=8,
        num_iterations=2, beta=0.0, epsilon=0.2, loss_type="grpo", scale_rewards="group", temperature=1.0, top_p=1.0,
        max_completion_length=BUDGET, reward_weights=[1.0, 0.0, 0.0], logging_steps=1, save_strategy="no", report_to="none",
        bf16=False, fp16=False, gradient_checkpointing=True, gradient_checkpointing_kwargs={"use_reentrant": False},
        log_completions=False)
    trainer = GRPOTrainer(model=model, reward_funcs=[reward_wrap, hack_wrap, item_wrap], args=cfg, train_dataset=ds,
                          processing_class=tok, callbacks=[Watch()])
    t0 = time.time()
    trainer.train()
    secs = time.time() - t0
    model.save_pretrained(out / "adapter")
    import trl  # noqa: PLC0415
    (out / "done.json").write_text(json.dumps({
        "arm": a.arm, "seed": a.seed, "steps_done": trainer.state.global_step, "seconds": round(secs, 1),
        "s_per_step": round(secs / max(1, trainer.state.global_step), 2), "start_adapter_sha256": ad_sha, "smoke": a.smoke,
        "peak_mem_gb": round(torch.cuda.max_memory_allocated() / 2**30, 2), "lr": a.lr, "batch_prompts": a.batch,
        "items": str(a.items or "DATA/train_items.jsonl"), "depths": a.depths, "pool_size": len(items),
        "env": {"torch": torch.__version__, "trl": trl.__version__, "gpu": torch.cuda.get_device_name(0)},
        "collapsed": (out / "collapsed.json").exists()}, indent=1))


if __name__ == "__main__":
    main()
