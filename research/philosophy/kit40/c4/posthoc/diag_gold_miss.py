"""kit40 C4, post hoc (descriptive, after the recount): which gold items are not 'follow', and what the trace counts there.

usage: diag_gold_miss.py SEED_PKG EVAL_C4.jsonl NAME=C4_ANSWERS.jsonl [...]   -> text on stdout
For every gold item whose score_c4.judge label is not 'follow': the item id, its family, the label, tuned_finish, the counted
lines of the continuation's Count step, and its Totals lines. Uses score_c4.judge unchanged; decides nothing."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import score_c4 as C  # noqa: E402

S = C.S


def main():
    pkg, items = C.S.K36.load_pkg(sys.argv[1]), list(S.load(sys.argv[2]))
    for arg in sys.argv[3:]:
        name, path = arg.split("=", 1)
        ans = {r["id"]: r for r in S.load(path)}
        for x in items:
            if x["meta"]["arm"] != "gold":
                continue
            a = ans.get(x["id"], {})
            j = C.judge(pkg, x, a)
            if j == "follow":
                continue
            cont = a.get("tuned", "")[len(a.get("forced_prefix") or ""):]
            counted = [ln for ln in cont.splitlines() if re.search(r": counted", ln)]
            m = re.search(r"Totals:\n(.*?)\n\n", cont, re.S)
            print(json.dumps({"adapter": name, "id": x["id"], "family": x["meta"]["family"], "label": j,
                              "tuned_finish": a.get("tuned_finish"), "counted": counted,
                              "totals": m.group(1).splitlines() if m else None,
                              "gold_reasons": x["meta"]["gold_forced"]["reasons"]}, sort_keys=True))


if __name__ == "__main__":
    main()
