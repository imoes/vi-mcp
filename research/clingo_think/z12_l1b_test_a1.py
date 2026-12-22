"""PREREG_CT_Z12_L1B_AMEND1: z12_l1b_test.py with one paragraph added at the end of the author prompt and a new seed tag; everything else is the
frozen code. Why: under the frozen prompt all 200 sentences of round 1 broke the rule "no variables such as X or Y".
usage: as z12_l1b_test.py (use a new work directory), and
  pilot OUT URL MODEL     the amended prompt on filter and union, which are no slots of this lever: how many sentences pass the filters?"""
import json
import sys
from pathlib import Path

import z12_l1_a2 as A2
import z12_l1b_test as T
import z12_pool as P

_prompt, _seed = T.author_prompt, T.seed
ADDED = ("\n\nImportant: X, Y and Z are only the notation of the rule above. A sentence in which X, Y or Z appears is thrown away. Refer to the things "
         "in ordinary English words of your own choice.")


def author_prompt(slot):
    return _prompt(slot) + ADDED


def seed(*parts):
    return _seed(*(("a1",) + parts if parts[0] == "test" else parts))


def pilot(out, url, model):
    train, f34, res = A2.train_wordings(), A2.heldout_family_bigrams(), {}
    for slot in ("filter", "union"):
        text, fin, usage, sec = T.call(url, model, author_prompt(slot), T.SAMPLING, T.seed("pilot", slot))
        s = T.numbered(text)[:T.N_ASK]
        ok = [x for x in s if P.placeholders_ok(slot, x) and T.format_ok(slot, x)]
        let = [x for x in ok if A2.script_ok(x) and T.letters_ok(x)]
        kept, drop = A2.filter_slot(slot, let, train, f34, set())
        res[slot] = {"finish": fin, "raw": text, "written": len(s), "placeholders ok": len(ok), "letters ok": len(let), "passed": kept, "dropped": drop}
        print(slot, fin, "written", len(s), "placeholders ok", len(ok), "letters ok", len(let), "passed", len(kept), "seconds", sec)
    out.write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    T.author_prompt, T.seed = author_prompt, seed
    if sys.argv[1] == "pilot":
        pilot(Path(sys.argv[2]), sys.argv[3], sys.argv[4])
    else:
        T.main()
