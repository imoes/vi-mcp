"""Test of run_kit40.py and phil_answers_k40.py without a GPU (PREREG_kit40): stand-in torch/transformers/peft modules, a stand-in
nvidia-smi and a stand-in train.py are written into a temporary directory. The stand-in model "generates" a fixed answer one
character per step, so the answer script's loop, block detector, cost fields, resume and the runner's logs and sums are exercised.
usage: test_run_kit40.py KIT35_DIR   (the rebuilt kit35 directory; only its file hashes are read, its train.py is never run)"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
fails = []


def check(name, cond, detail=""):
    if not cond:
        fails.append(f"{name}: {detail}")


TORCH = '''
import contextlib
float32, bool = "float32", "bool"
class T:
    def __init__(self, rows): self.rows = rows
    @property
    def shape(self): return (len(self.rows), len(self.rows[0]))
    def __getitem__(self, k):
        r, c = k
        return T([self.rows[r][c]]) if isinstance(c, slice) else self.rows[r][c]
    def tolist(self): return self.rows[0] if len(self.rows) == 1 else self.rows
    def to(self, d): return self
    @property
    def device(self): return "cpu"
def full(shape, flag, dtype=None, device=None): return [flag] * shape[0]
def no_grad(): return contextlib.nullcontext()
class cuda:
    peak = 0
    @staticmethod
    def synchronize(): pass
    @staticmethod
    def reset_peak_memory_stats(): cuda.peak = 0
    @staticmethod
    def max_memory_allocated(): return 123 << 20
'''
TRANSFORMERS = '''
import torch
ANSWER = "Facts:\\n[1] closed(s1)\\n[2] author(s1,x)\\n\\nStatements: s1\\n\\nStatement s1 has no evidence.\\nDuties: x must not confirm s1.\\n"
EOS = 0
class StoppingCriteria: pass
class StoppingCriteriaList(list): pass
class Enc(dict):
    def to(self, d): return self
class Tok:
    eos_token_id, pad_token_id = EOS, None
    def apply_chat_template(self, m, **k): return "PROMPT:" + m[-1]["content"][:10]
    def __call__(self, text, **k): return Enc(input_ids=torch.T([[ord(c) for c in text]]))
    def decode(self, ids, skip_special_tokens=True): return "".join(chr(i) for i in ids if i != EOS)
class AutoTokenizer:
    @staticmethod
    def from_pretrained(b): return Tok()
class Model:
    def to(self, d): return self
    def eval(self): return self
    def generate(self, input_ids, max_new_tokens, stopping_criteria, **k):
        seq = list(input_ids.rows[0])
        for ch in [ord(c) for c in ANSWER] + [EOS]:
            seq.append(ch)
            if any(any(c(torch.T([seq]), None)) for c in stopping_criteria) or ch == EOS:
                break
        return torch.T([seq])
class AutoModelForCausalLM:
    @staticmethod
    def from_pretrained(b, dtype=None): return Model()
'''
PEFT = '''
class PeftModel:
    @staticmethod
    def from_pretrained(m, a): return m
'''
SMI = '''#!/bin/sh
case "$*" in *name*) echo "name"; echo "Stand-in GPU";; *) echo "P2, 1950, 7301, 1950, 2100, 50, 30, 60, 80.1, 170, 4321, 12288, 0x0000000000000000";; esac
'''
TRAIN = '''
import json, sys
from pathlib import Path
a = sys.argv[1:]
st = a[a.index("--stage") + 1]
if "--preflight" in a:
    Path("preflight-sft.json").write_text(json.dumps({"status": "preflight_passed", "argv": a}))
    print("preflight ok"); sys.exit(0)
Path("out", st).mkdir(parents=True, exist_ok=True)
Path("out", st, "adapter_model.safetensors").write_bytes(("adapter " + st + " " + a[a.index("--seed") + 1]).encode())
Path(f"preparation-{st}.json").write_text(json.dumps({"stage": st, "argv": a}))
print("trained", st, " ".join(a))
'''

kit_src = Path(sys.argv[1])
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    (d / "fake").mkdir()
    (d / "fake" / "torch.py").write_text(TORCH)
    (d / "fake" / "transformers.py").write_text(TRANSFORMERS)
    (d / "fake" / "peft.py").write_text(PEFT)
    (d / "bin").mkdir()
    (d / "bin" / "nvidia-smi").write_text(SMI)
    os.chmod(d / "bin" / "nvidia-smi", 0o755)
    (d / "faketrain.py").write_text(TRAIN)
    kit = d / "kit35"
    kit.mkdir()
    for f in ("train.py", "training_runtime.py", "run.json"):
        shutil.copyfile(kit_src / f, kit / f)
    (kit / "split").mkdir()
    for f in ("train.jsonl", "logic.train.jsonl"):
        os.symlink(kit_src / "split" / f, kit / "split" / f)
    env = dict(os.environ, PATH=f"{d / 'bin'}:{os.environ['PATH']}", PYTHONPATH=f"{d / 'fake'}", DEVICE="cuda",
               KIT40_TEST_TRAIN=str(d / "faketrain.py"))
    run = lambda args, cwd: subprocess.run([sys.executable, str(HERE / "run_kit40.py")] + args, cwd=cwd, env=env,  # noqa: E731
                                           capture_output=True, text=True)
    # train
    r = run(["train", "--kit", str(kit), "--seed", "44", "--out", str(d / "tr44")], d)
    check("train exit 0", r.returncode == 0, r.stdout[-800:] + r.stderr[-800:])
    check("out renamed", (kit / "out_s44" / "logic" / "adapter_model.safetensors").exists() and not (kit / "out").exists())
    log = (d / "tr44" / "train_s44_logic.log").read_text() if (d / "tr44" / "train_s44_logic.log").exists() else ""
    check("exact recipe", "--stage logic --fp32 --lora-rank 64 --epochs 2 --lr 2e-4 --seed 44" in log, log)
    check("preflight ran", (d / "tr44" / "preparation_s44_preflight.json").exists())
    sums = (d / "tr44" / "SHA256SUMS").read_bytes() if (d / "tr44" / "SHA256SUMS").exists() else b""
    check("sums LF", sums and b"\r" not in sums and b"gpu_log.csv" in sums and b"ADAPTER_s44.sha256" in sums, sums[:300])
    r = run(["train", "--kit", str(kit), "--seed", "44", "--out", str(d / "tr44b")], d)
    check("no retrain of a finished seed", r.returncode != 0 and "already trained" in (r.stdout + r.stderr))
    (kit / "out").mkdir()
    r = run(["train", "--kit", str(kit), "--seed", "45", "--out", str(d / "tr45")], d)
    check("foreign out refused", r.returncode != 0 and "another seed" in (r.stdout + r.stderr))
    shutil.rmtree(kit / "out")
    r = run(["train", "--kit", str(kit), "--seed", "47", "--out", str(d / "tr47")], d)
    check("seed list", r.returncode != 0)
    (kit / "run.json").write_text("{}")
    r = run(["train", "--kit", str(kit), "--seed", "45", "--out", str(d / "tr45")], d)
    check("kit hash check", r.returncode != 0 and "nothing was run" in (r.stdout + r.stderr))
    # answers
    ak = d / "answerkit"
    ak.mkdir()
    (ak / "run.json").write_text(json.dumps({"base_model": "stand-in"}))
    items = [{"id": f"kit40:L:{i}", "set": "kit40_L", "messages": [{"role": "system", "content": "s"}, {"role": "user", "content": f"q{i}"}]}
             for i in range(3)]
    (ak / "eval_kit40.jsonl").write_text("".join(json.dumps(x) + "\n" for x in items))
    adapter = d / "ad"
    adapter.mkdir()
    (adapter / "adapter_model.safetensors").write_bytes(b"x")
    r = run(["answers", "--mode", "full", "--out", str(d / "ans"), "s44=" + str(adapter)], ak)
    check("full exit 0", r.returncode == 0, r.stdout[-800:] + r.stderr[-1500:])
    r = run(["answers", "--mode", "reader", "--out", str(d / "ans"), "s44=" + str(adapter)], ak)
    check("reader exit 0", r.returncode == 0, r.stdout[-800:] + r.stderr[-1500:])
    full = [json.loads(l) for l in open(d / "ans" / "answers_full_s44.jsonl")] if (d / "ans" / "answers_full_s44.jsonl").exists() else []
    read = [json.loads(l) for l in open(d / "ans" / "answers_reader_s44.jsonl")] if (d / "ans" / "answers_reader_s44.jsonl").exists() else []
    check("3 rows each", len(full) == 3 and len(read) == 3, (len(full), len(read)))
    if full and read:
        f, q = full[0], read[0]
        check("full stop", f["tuned_finish"] == "stop" and f["tuned"].endswith("confirm s1."), f)
        check("reader block_end", q["tuned_finish"] == "block_end" and q["tuned"] == "Facts:\n[1] closed(s1)\n[2] author(s1,x)\n\nStatements: s1", q)
        check("same block step", f["block_tokens"] == q["block_tokens"] == q["new_tokens"], (f["block_tokens"], q["block_tokens"], q["new_tokens"]))
        check("full tokens", f["new_tokens"] > q["new_tokens"] and f["block_wall_s"] is not None and f["block_wall_s"] <= f["gpu_wall_s"], f)
        check("peak memory", f["peak_mem_bytes"] == 123 << 20)
    r = run(["answers", "--mode", "full", "--out", str(d / "ans"), "s44=" + str(adapter)], ak)
    check("resume adds nothing", sum(1 for _ in open(d / "ans" / "answers_full_s44.jsonl")) == 3)
    sums = (d / "ans" / "SHA256SUMS").read_text()
    check("answer sums", all(x in sums for x in ("answers_full_s44.jsonl", "answers_reader_s44.jsonl", "times_full_s44.txt", "gpu_log.csv")), sums)
    r = run(["answers", "--mode", "full", "--out", str(d / "ans2"), "run35=" + str(adapter)], ak)
    check("known adapter hash enforced", r.returncode != 0 and "nothing was run" in (r.stdout + r.stderr))
    r = run(["answers", "--mode", "full", "--out", str(d / "ans2"), "--gpu-logger", str(d / "nope.ps1"), "s45=" + str(adapter)], ak)
    check("missing ps1 noted", "GPU LOG MISSING" in (d / "ans2" / "times.txt").read_text())
    r = run(["smoke", "--out", str(d / "sm"), "s44=" + str(adapter)], ak)
    check("smoke pass", r.returncode == 0 and "SMOKE PASS" in r.stdout, r.stdout[-800:] + r.stderr[-800:])

print("ALL OK" if not fails else "FAIL\n" + "\n".join(fails))
sys.exit(1 if fails else 0)
