"""C9 smoke test (synthetic answers; reads no model answer).

usage: make_c9_synthetic.py SEED_PKG EVAL_C9.jsonl OUT_ANSWERS.jsonl MODE
MODE follower:       every continuation speaks the solver's verdict on the forced block (expected: no discordance, "not decided").
MODE author_ignorer: drop:author continuations speak the verdict on the world's own block, all others follow the forced block
                     (expected: H9 and the secondary test hold in every adapter, gate G2).
MODE swap_ignorer:   swap:author continuations speak the verdict on the world's own block, all others follow (expected: the
                     secondary test is "reverse" in every adapter, so it does not hold: gate G1)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "kit40"))
import score_k40 as K  # noqa: E402

pkgp, items_path, out, mode = sys.argv[1:5]
ignored = {"follower": None, "author_ignorer": "drop:author", "swap_ignorer": "swap:author"}[mode]
pkg = K.S.K36.load_pkg(pkgp)
items = [json.loads(line) for line in open(items_path, encoding="utf-8")]
own = {x["meta"]["world"]: x["force_prefix"] for x in items if x["meta"]["kind"] == "gold"}


def speak(block):
    return K.PT.speak(pkg, K.PT.verdict(pkg, list(dict.fromkeys(K.facts_from(block.split("Statements:")[0])))))


with open(out, "w", encoding="utf-8", newline="\n") as f:
    for x in items:
        src = own[x["meta"]["world"]] if x["meta"]["kind"] == ignored else x["force_prefix"]
        f.write(json.dumps({"id": x["id"], "tuned": x["force_prefix"] + "\n\n" + speak(src), "tuned_finish": "stop"}) + "\n")
