"""Stub test of phil_answers_k38.py without torch: fake torch/peft/transformers modules, a fake model that "generates" a fixed text.
Checks the control flow: unforced items, forced prefixes, CALF taking the same run's CAL block, no_own_block, resume.
usage: test_answers_k38_stub.py   (runs in a temporary directory)"""
import json
import os
import sys
import tempfile
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
OWN = "Facts:\n[1] author(s1, v)\n[2] closed(s1)\n\nStatements: s1"
TAIL = "\n\nCount:\nTotals:\nDuties: v must not confirm s1."
calls = []


class T(list):
    @property
    def shape(self):
        return (1, len(self[0]))

    def tolist(self):
        return list(self)


class Ids(dict):
    def to(self, _d):
        return self


class Tok:
    eos_token_id, pad_token_id = 0, 0

    @staticmethod
    def from_pretrained(_b):
        return Tok()

    def apply_chat_template(self, messages, **_k):
        return "<prompt:" + messages[1]["content"] + ">"

    def __call__(self, text, **_k):
        calls.append(text)
        return Ids(input_ids=T([[1] * len(text)]), text=text)

    def decode(self, ids, **_k):
        return "".join(x for x in ids if isinstance(x, str))  # skip_special_tokens: the eos id 0 is dropped


class Model:
    @staticmethod
    def from_pretrained(*_a, **_k):
        return Model()

    def to(self, _d):
        return self

    def eval(self):
        return self

    def generate(self, input_ids, text, **_k):
        n = len(input_ids[0])
        if text.endswith(">"):
            body = list("NOBLOCK") if "noblock" in text else list(OWN + TAIL)
        else:
            body = list(TAIL)
        return [[1] * n + body + [0]]


class NoGrad:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


torch = types.ModuleType("torch"); torch.float32 = "f32"; torch.no_grad = NoGrad
peft = types.ModuleType("peft"); peft.PeftModel = Model
tr = types.ModuleType("transformers"); tr.AutoModelForCausalLM = Model; tr.AutoTokenizer = Tok
sys.modules.update({"torch": torch, "peft": peft, "transformers": tr})




src = (HERE / "phil_answers_k38.py").read_text().replace('out[0, ids["input_ids"].shape[1]:].tolist()',
                                                       'out[0][ids["input_ids"].shape[1]:]')
fails = []
with tempfile.TemporaryDirectory() as d:
    os.chdir(d)
    Path("run.json").write_text(json.dumps({"base_model": "stub"}))
    m = lambda u: [{"role": "system", "content": "sys"}, {"role": "user", "content": u}]  # noqa: E731
    items = [{"id": "kit38:CAL:0", "set": "kit38_CAL", "messages": m("cal0"), "meta": {}},
             {"id": "kit38:CALF:0", "set": "kit38_CALF", "messages": m("cal0"), "force_own_from": "kit38:CAL:0", "meta": {}},
             {"id": "kit38:CAL:1", "set": "kit38_CAL", "messages": m("noblock"), "meta": {}},
             {"id": "kit38:CALF:1", "set": "kit38_CALF", "messages": m("noblock"), "force_own_from": "kit38:CAL:1", "meta": {}},
             {"id": "kit38:E1:0", "set": "kit38_E1", "messages": m("e1"), "force_prefix": "Facts:\n[1] unknown\n\nStatements: s1", "meta": {}}]
    Path("ev.jsonl").write_text("".join(json.dumps(x) + "\n" for x in items))
    sys.argv = ["phil_answers_k38.py", "adapter", "ev.jsonl", "out.jsonl"]
    exec(compile(src, "phil_answers_k38", "exec"), {"__name__": "__main__"})
    out = {json.loads(l)["id"]: json.loads(l) for l in open("out.jsonl")}
    if out["kit38:CAL:0"]["tuned"] != (OWN + TAIL).strip():
        fails.append("CAL unforced text")
    if out["kit38:CALF:0"]["forced_prefix"] != OWN or out["kit38:CALF:0"]["tuned"] != OWN + TAIL:
        fails.append(f"CALF own block {out['kit38:CALF:0']}")
    if not calls[1].endswith(">" + OWN):
        fails.append(f"CALF prompt text {calls[1][-80:]!r}")
    if out["kit38:CALF:1"]["tuned_finish"] != "no_own_block":
        fails.append("no_own_block")
    if out["kit38:E1:0"]["tuned"] != "Facts:\n[1] unknown\n\nStatements: s1" + TAIL or out["kit38:E1:0"]["tuned_finish"] != "stop":
        fails.append(f"E1 forced {out['kit38:E1:0']}")
    n = len(calls)
    exec(compile(src, "phil_answers_k38", "exec"), {"__name__": "__main__"})   # resume: nothing new
    if len(calls) != n or sum(1 for _ in open("out.jsonl")) != 5:
        fails.append("resume")
print("ALL OK" if not fails else "FAIL\n" + "\n".join(fails))
sys.exit(1 if fails else 0)
