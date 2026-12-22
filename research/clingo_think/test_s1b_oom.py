"""PREREG_CT_S1B_AMEND3 check without a GPU: runs the real gen_batch from s1b.py (cut out of cmd_eval with ast) against a fake
tokenizer/model/torch. The fake generate() keeps a large object in its own frame and raises OutOfMemoryError for batches larger
than LIMIT. Checks: (1) while a smaller batch is retried, no large object of a failed call is alive any more; (2) outputs keep the
input order; (3) splits are counted; (4) a batch of 1 that does not fit raises OutOfMemoryError.
usage: python test_s1b_oom.py [path/to/s1b.py]   (exit 0 = pass)"""
import ast
import gc
import sys
import weakref
from pathlib import Path


class OOM(RuntimeError):
    pass


class Big:  # stands for the KV cache / activations of one generate() call
    pass


class Rows:
    def __init__(self, rows):
        self.rows = rows

    def __getitem__(self, key):
        _, sl = key
        return [Row(r[sl]) for r in self.rows]


class Row(list):
    def tolist(self):
        return list(self)


class Ids:
    def __init__(self, n, width):
        self.shape = (n, width)


class Enc(dict):
    def to(self, _):
        return self


def build(src, limit):
    tree = ast.parse(src)
    fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "gen_batch")
    alive, seen_alive = [], []

    class Model:
        def generate(self, input_ids, max_new_tokens, do_sample, pad_token_id):
            seen_alive.append(sum(1 for w in alive if w() is not None))  # large objects of earlier calls still alive
            big = Big(); alive.append(weakref.ref(big))
            n = input_ids.shape[0]
            if n > limit:
                raise OOM("fake CUDA out of memory")
            return Rows([[0, 0] + [100 + i, 7] for i in range(n)])

    class Tok:
        pad_token_id = 0

        def __call__(self, texts, **_):
            return Enc(input_ids=Ids(len(texts), 2))

        def decode(self, ids, skip_special_tokens):
            return str(ids[0])

    class NoGrad:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    class Cuda:
        @staticmethod
        def empty_cache():
            pass

    class Torch:
        OutOfMemoryError = OOM
        cuda = Cuda

        @staticmethod
        def no_grad():
            return NoGrad()

    calls = {}
    ns = {"tok": Tok(), "model": Model(), "torch": Torch, "gc": gc, "budget": 8, "splits": [], "end_ids": {7}}
    exec(compile(ast.Module(body=[fn], type_ignores=[]), "s1b_gen_batch", "exec"), ns)
    calls["seen_alive"] = seen_alive
    return ns, calls


def main():
    src = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).with_name("s1b.py")).read_text(encoding="utf-8")
    ok = True
    ns, calls = build(src, limit=2)
    out = ns["gen_batch"]([f"t{i}" for i in range(16)])
    texts = [t for t, _ in out]
    print("outputs", len(out), "splits", ns["splits"], "alive at each generate()", calls["seen_alive"])
    # fake decode returns 100+i of the position inside the sub-batch: order check = 16 outputs in sub-batch order
    if len(out) != 16 or any(hit for _, hit in out):
        ok = False; print("FAIL: wrong number of outputs or budget flags")
    if texts != [str(100 + (i % 2)) for i in range(16)]:
        ok = False; print("FAIL: order", texts)
    if ns["splits"] != [16, 8, 4, 4, 8, 4, 4]:  # every batch larger than 2 is split once, depth first
        ok = False; print("FAIL: splits", ns["splits"])
    if max(calls["seen_alive"]) > 0:
        ok = False; print("FAIL: memory of a failed generate() is still alive during the retry")
    ns1, _ = build(src, limit=0)
    try:
        ns1["gen_batch"](["a"])
        ok = False; print("FAIL: a batch of 1 that does not fit did not raise")
    except OOM:
        pass
    print("PASS" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
