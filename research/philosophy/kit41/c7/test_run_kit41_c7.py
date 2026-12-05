"""Test of run_kit41_c7.py without a GPU (PREREG_kit41_c7). It reuses kit40's stand-ins (torch/transformers/peft modules, an
nvidia-smi and a train.py), read as string constants from kit40/test_run_kit40.py without running that file.

usage: test_run_kit41_c7.py KIT35_C7_DIR   (the C7 kit; only its file hashes are read, its train.py is never run)
Checks: seeds 44 and 46 train with kit40's exact recipe in both stages; seed 43 is refused; a kit with another stage B (e.g.
kit40's own) is refused; a changed run_kit40.py is refused; answers and smoke accept c7s44; the kit40 control name s44, the C6 name
c6s44, the C6R name r2s44 and run35 are refused; no bytecode is written."""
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
    for f in (HERE / "run_kit41_c7.py", K40 / "run_kit40.py", K40 / "phil_answers_k40.py"):
        shutil.copyfile(f, tool / f.name)
    kit = d / "kit35_c7"
    kit.mkdir()
    for f in ("train.py", "training_runtime.py", "run.json"):
        shutil.copyfile(kit_src / f, kit / f)
    (kit / "split").mkdir()
    for f in ("train.jsonl", "logic.train.jsonl"):
        os.symlink(kit_src / "split" / f, kit / "split" / f)
    env = dict(os.environ, PATH=f"{d / 'bin'}:{os.environ['PATH']}", PYTHONPATH=f"{d / 'fake'}", DEVICE="cuda",
               KIT40_TEST_TRAIN=str(d / "faketrain.py"), PYTHONDONTWRITEBYTECODE="1")
    run = lambda args, cwd: subprocess.run([sys.executable, "-B", str(tool / "run_kit41_c7.py")] + args, cwd=cwd, env=env,  # noqa: E731
                                           capture_output=True, text=True)
    r = run(["train", "--kit", str(kit), "--seed", "43", "--out", str(d / "tr43")], d)
    check("seed 43 refused", r.returncode != 0 and "is not one of (44, 45, 46)" in (r.stdout + r.stderr), r.stdout + r.stderr)
    for seed in (44, 46):
        r = run(["train", "--kit", str(kit), "--seed", str(seed), "--out", str(d / f"tr{seed}")], d)
        check(f"train s{seed} exit 0", r.returncode == 0, r.stdout[-800:] + r.stderr[-800:])
        for st in ("sft", "logic"):
            p = d / f"tr{seed}" / f"train_s{seed}_{st}.log"
            log = p.read_text() if p.exists() else ""
            check(f"exact {st} recipe s{seed}",
                  f"--stage {st} --fp32 --lora-rank 64 --epochs 2 --lr 2e-4 --seed {seed}" in log, log)
        check(f"adapter sums s{seed}", (d / f"tr{seed}" / f"ADAPTER_s{seed}.sha256").exists())
    # a kit with another stage B (kit40's own, or anything else) must be refused
    kit4 = d / "kit35_other"
    shutil.copytree(kit, kit4, symlinks=True, ignore=shutil.ignore_patterns("out_s*"))
    (kit4 / "split" / "logic.train.jsonl").unlink()
    (kit4 / "split" / "logic.train.jsonl").write_text("{}\n")
    r = run(["train", "--kit", str(kit4), "--seed", "45", "--out", str(d / "tr45o")], d)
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
    for bad in ("s44", "c6s44", "r2s44", "run35"):
        r = run(["answers", "--mode", "reader", "--out", str(d / f"ans_{bad}"), f"{bad}=" + str(adapter)], ak)
        check(f"name {bad} refused", r.returncode != 0 and "is not one of" in (r.stdout + r.stderr), r.stdout + r.stderr)
    r = run(["answers", "--mode", "reader", "--out", str(d / "ans"), "c7s44=" + str(adapter)], ak)
    check("c7s44 reader exit 0", r.returncode == 0, r.stdout[-800:] + r.stderr[-1500:])
    check("answer file name", (d / "ans" / "answers_reader_c7s44.jsonl").exists())
    r = run(["smoke", "--out", str(d / "sm"), "c7s44=" + str(adapter)], ak)
    check("smoke pass", r.returncode == 0 and "SMOKE PASS" in r.stdout, r.stdout[-800:] + r.stderr[-800:])
    # a changed runner must be refused
    with open(tool / "run_kit40.py", "a") as f:
        f.write("\n# changed\n")
    r = run(["train", "--kit", str(kit), "--seed", "45", "--out", str(d / "tr45d")], d)
    check("runner sha enforced", r.returncode != 0 and "nothing was run" in (r.stdout + r.stderr), r.stdout + r.stderr)
    check("no bytecode", not any(p.name == "__pycache__" for p in d.rglob("*")))

print("ALL OK" if not fails else "FAIL\n" + "\n".join(fails))
sys.exit(1 if fails else 0)
