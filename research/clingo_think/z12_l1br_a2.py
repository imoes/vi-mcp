"""PREREG_CT_Z12_L1BR_AMEND2: the stress set (reported only): union and filter wordings without the easy words. Work directory W, as z12_l1b_test.py.
  test prompt|author|filter|check|build ...   build writes OUT/testL1B.jsonl (renamed to testSTRESS.jsonl); needs L1BR_KEPT (testL1BR's kept.json) in the environment
  read STRESS PP PR GRP [P2]                  the registered reading from the eval files"""
import json
import os
import random
import re
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import z12_l1_a2 as A2  # noqa: E402
import z12_l1_data as D  # noqa: E402
import z12_l1b_test as T  # noqa: E402
import z12_l1b_test_a1 as T1  # noqa: E402
import z12_l1br as R  # noqa: E402
import z12_pool as P  # noqa: E402

ADDED = ("\n\nAlso, do not use any of these words: or, either, alternatively, link, links, connection, connections. A sentence with one of them is thrown "
         "away.")
EASY = {"or", "either", "alternatively", "link", "links", "connection", "connections"}
_format_ok, _seed, _prompt = T.format_ok, T.seed, T1.author_prompt


def easy(s):
    """the forbidden words of a sentence ("{A}-linked" is allowed: the nouns are meant)"""
    return EASY & set(re.findall(r"[a-z]+", P.PLACEHOLDER.sub(" ", s).lower()))


def cmd_test(argv):
    known = {A2.norm(x) for v in json.loads(Path(os.environ["L1BR_KEPT"]).read_text(encoding="utf-8"))["slots"].values() for x in v} if argv[0] == "filter" else set()
    T.SLOTS, T.MIN_SLOTS = ("filter", "union"), 0
    T.author_prompt = lambda slot: _prompt(slot) + ADDED
    T.seed = lambda *p: _seed(*(("stress",) + p if p[0] == "test" else p))
    T.format_ok = lambda slot, s: _format_ok(slot, s) and not easy(s) and A2.norm(s) not in known
    T.random = types.SimpleNamespace(Random=lambda s: random.Random(f"stress:{s}"))  # its own items
    sys.argv = ["z12_l1b_test.py"] + argv
    T.main()


def reading(c):
    """c: arm -> {(slot, wording): [right, items]}"""
    out = {}
    for a in ("GR-P+", "GR-P2"):
        if a in c:
            per, broken, words = R.harm(c[a], c["GR-Pr"])
            out[a] = {"failures per slot, against GR-Pr": per, "slots broken": broken, "wordings broken": words}
    out["GR-P+"]["reading"] = "stage 1's harm shows here too" if out["GR-P+"]["slots broken"] else "stage 1's harm is not shown beyond the one sentence"
    if "GR-P2" in out:
        out["GR-P2"]["if it passes"] = "gain kept, harm outside the easy sentences" if out["GR-P2"]["slots broken"] else "no harm in the stress set either"
    return out


def cmd_read(stress, pp, pr, grp, p2=None):
    import z12_l1b_analyze as A  # noqa: PLC0415
    test = {x["id"]: x for x in D.rows(stress)}
    c = {a: A.by_wording(test, A.load(f, "testSTRESS")) for a, f in (("GR-P+", pp), ("GR-Pr", pr), ("GR-P", grp), ("GR-P2", p2)) if f}
    print(json.dumps({**reading(c), "first try right per slot": {a: A.slots(x) for a, x in c.items()},
                      "per wording": {f"{s}:{i}": {a: x[s, i][0] for a, x in c.items()} for s, i in c["GR-Pr"]}}, indent=1))


if __name__ == "__main__":
    {"test": lambda *a: cmd_test(list(a)), "read": cmd_read}[sys.argv[1]](*sys.argv[2:])
