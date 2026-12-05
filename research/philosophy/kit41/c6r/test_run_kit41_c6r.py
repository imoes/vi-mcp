"""Test of run_kit41_c6r.py without a GPU (PREREG_kit41_c6r). It reuses kit40's stand-ins (torch/transformers/peft modules, an
nvidia-smi and a train.py), read as string constants from kit40/test_run_kit40.py without running that file.

usage: test_run_kit41_c6r.py KIT35_DIR   (kit40's kit35; only its file hashes are read, its train.py is never run)
Checks: seed 44 trains with kit40's exact recipe; seed 45 is refused; a kit with C6's logic.train is refused; a changed
run_kit40.py is refused; answers accept only r2s44; the kit40 control name s44 and the C6 name c6s44 are refused; smoke passes."""
import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
K40 = HERE.parents[1] / "kit40"
fails = []


def check(name, cond, detail=""):
    if not cond:
        fails.append(f"{name}: {detail}")


consts = {n.targets[0].id: n.value.value for n in ast.parse((K40 / "test_run_kit40.py").read_text()).body
          if isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str)}

kit_src = Path(sys.argv[1])
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    (d / "fake").mkdir()
    for mod, key in (("torch", "TORCH"), ("transformers", "TRANSFORMERS"), ("peft", "PEFT")):
        (d / "fake" / f"{mod}.py").write_text(consts[key])
    (d / "bin").mkdir()
    (d / "bin" / "nvidia-smi").write_text(consts["SMI"])
    os.chmod(d / "bin" / "nvidia-smi", 0o755)
    (d / "faketrain.py").write_text(consts["TRAIN"])
    tool = d / "tool"
    tool.mkdir()
    for f in (HERE / "run_kit41_c6r.py", K40 / "run_kit40.py", K40 / "phil_answers_k40.py"):
        shutil.copyfile(f, tool / f.name)
    kit = d / "kit35_r2"
    kit.mkdir()
    for f in ("train.py", "training_runtime.py", "run.json"):
        shutil.copyfile(kit_src / f, kit / f)
    (kit / "split").mkdir()
    for f in ("train.jsonl", "logic.train.jsonl"):
        os.symlink(kit_src / "split" / f, kit / "split" / f)
    env = dict(os.environ, PATH=f"{d / 'bin'}:{os.environ['PATH']}", PYTHONPATH=f"{d / 'fake'}", DEVICE="cuda",
               KIT40_TEST_TRAIN=str(d / "faketrain.py"), PYTHONDONTWRITEBYTECODE="1")
    run = lambda args, cwd: subprocess.run([sys.executable, "-B", str(tool / "run_kit41_c6r.py")] + args, cwd=cwd, env=env,  # noqa: E731
                                           capture_output=True, text=True)
    r = run(["train", "--kit", str(kit), "--seed", "45", "--out", str(d / "tr45")], d)
    check("seed 45 refused", r.returncode != 0 and "is not one of (44,)" in (r.stdout + r.stderr), r.stdout + r.stderr)
    r = run(["train", "--kit", str(kit), "--seed", "44", "--out", str(d / "tr44")], d)
    check("train exit 0", r.returncode == 0, r.stdout[-800:] + r.stderr[-800:])
    log = (d / "tr44" / "train_s44_logic.log").read_text() if (d / "tr44" / "train_s44_logic.log").exists() else ""
    check("exact recipe", "--stage logic --fp32 --lora-rank 64 --epochs 2 --lr 2e-4 --seed 44" in log, log)
    sft = (d / "tr44" / "train_s44_sft.log").read_text() if (d / "tr44" / "train_s44_sft.log").exists() else ""
    check("exact sft recipe", "--stage sft --fp32 --lora-rank 64 --epochs 2 --lr 2e-4 --seed 44" in sft, sft)
    check("adapter sums", (d / "tr44" / "ADAPTER_s44.sha256").exists())
    # a kit with C6's stage B must be refused
    kit6 = d / "kit35_c6like"
    shutil.copytree(kit, kit6, symlinks=True, ignore=shutil.ignore_patterns("out_s44"))
    (kit6 / "split" / "logic.train.jsonl").unlink()
    (kit6 / "split" / "logic.train.jsonl").write_text("{}\n")
    r = run(["train", "--kit", str(kit6), "--seed", "44", "--out", str(d / "tr44c")], d)
    check("other stage B refused", r.returncode != 0 and "nothing was run" in (r.stdout + r.stderr), r.stdout + r.stderr)
    # answers: names
    ak = d / "answerkit"
    ak.mkdir()
    (ak / "run.json").write_text(json.dumps({"base_model": "stand-in"}))
    items = [{"id": f"kit40:L:{i}", "set": "kit40_L", "messages": [{"role": "system", "content": "s"}, {"role": "user", "content": f"q{i}"}]}
             for i in range(3)]
    (ak / "eval_kit40.jsonl").write_text("".join(json.dumps(x) + "\n" for x in items))
    adapter = d / "ad"
    adapter.mkdir()
    (adapter / "adapter_model.safetensors").write_bytes(b"x")
    for bad in ("s44", "c6s44", "run35"):
        r = run(["answers", "--mode", "full", "--out", str(d / f"ans_{bad}"), f"{bad}=" + str(adapter)], ak)
        check(f"name {bad} refused", r.returncode != 0 and "is not one of" in (r.stdout + r.stderr), r.stdout + r.stderr)
    r = run(["answers", "--mode", "full", "--out", str(d / "ans"), "r2s44=" + str(adapter)], ak)
    check("r2s44 full exit 0", r.returncode == 0, r.stdout[-800:] + r.stderr[-1500:])
    check("answer file name", (d / "ans" / "answers_full_r2s44.jsonl").exists())
    r = run(["smoke", "--out", str(d / "sm"), "r2s44=" + str(adapter)], ak)
    check("smoke pass", r.returncode == 0 and "SMOKE PASS" in r.stdout, r.stdout[-800:] + r.stderr[-800:])
    # a changed runner must be refused
    with open(tool / "run_kit40.py", "a") as f:
        f.write("\n# changed\n")
    r = run(["train", "--kit", str(kit), "--seed", "44", "--out", str(d / "tr44d")], d)
    check("runner sha enforced", r.returncode != 0 and "nothing was run" in (r.stdout + r.stderr), r.stdout + r.stderr)
    check("no bytecode", not any(p.name == "__pycache__" for p in d.rglob("*")))

print("ALL OK" if not fails else "FAIL\n" + "\n".join(fails))
sys.exit(1 if fails else 0)
