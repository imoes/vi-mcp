"""kit42 vote (PREREG_kit42_vote): eight stored readers vote, per sentence line, on the facts of the blind set N. No training, no GPU.

usage: vote_k42.py PKG_1_2_0.py EVAL_N.jsonl ANSWERS_DIR_PRE ANSWERS_DIR_NEW      -> JSON on stdout, counts only, no timings

One reader's ballot for one item: for every line "[i] ..." of its Facts block (the text before "Statements:"; posthoc_k40.block_lines), the
SET of facts on that line.
  - A fact written twice on a line is one vote. A line number that occurs twice is one line.
  - "unknown", an empty line and a line the reader did not write are the same: no vote for any fact there. The threshold stays.
  - A budget answer and a missing answer cast no vote on any line of the item. The threshold stays.
  - A fact outside a numbered line casts no vote (counted).
  - A line number that no sentence has is treated like any other line.
The vote keeps a fact on a line if at least NEED of the readers wrote it there: 5 of 8, 3 of 4, 2 of 3. So 4 to 4 is not kept.
The same fact kept on two lines stays twice, and the item is then wrong, as in facts_exact.

Decides: facts_exact of the eight-reader vote (score_k37.atoms_of == gold_atoms) on 160 items. READING below.
Refusals: exit 2 clingo missing; exit 3 an input's sha256 differs from its pin; exit 4 a single reader's facts_exact differs from the
count already scored for kit42."""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "kit40"))
try:
    import clingo  # noqa: F401
except ImportError:
    sys.stderr.write("refused: clingo cannot be imported\n")
    sys.exit(2)
import posthoc_k40 as P  # noqa: E402

K, S = P.K, P.S
PINS = {"pkg": "e5e6a546b87f30e71899c1db03bcef7ab7a127298d7f58a9ee31161a623621d9",
        "eval": "23118fae424e8d586914d6b3f0f31cee83350249375370fbacc9cef79848b998"}
# reader: (directory, sha256 of answers_N_<reader>.jsonl, facts_exact on N as scored on 08.12.2026)
READERS = {
    "s44": ("pre", "42871f5aa61128066cfa47fdbbb22dd013aae894971ed82d82d6d2c075d167a9", 82),
    "s45": ("pre", "c9e1c136465a5a18465e05b94f78fc6a6e617435aedf9a7bd7581dd0868c18e9", 63),
    "s46": ("pre", "196696543e872ad7989238d75e0ce581001d7021cc555b1402dce18c317a55e4", 66),
    "r2s44": ("pre", "b4af7a54c2d4b027249b407b7cae94832af8c55ff431e5e2069fd2b6c05faf87", 81),
    "k42s44": ("new", "4c9dd42073d939a5acf68b79c5f784930d9f1ecc632c3c9815e810e4f32feb1f", 40),
    "k42s45": ("new", "1fb8e954295cdce64c0064f738e1242ff01ba994477bbaaae767162ce1c62d47", 92),
    "k42s46": ("new", "411108e0301009d304d165341684b526e611899477e8e7d3834e16f393475003", 70),
    "k42r2s44": ("new", "82aef20a8c0f4ad417b82942e4be9bc43cd913adbf8dd1eeb7ee581f1d91d0f5", 85)}
VOTES = {"all eight (decides)": (tuple(READERS), 5),
         "kit35 recipe, four": (("s44", "s45", "s46", "r2s44"), 3), "R, four": (("k42s44", "k42s45", "k42s46", "k42r2s44"), 3),
         "kit35 recipe, seeds 44-46": (("s44", "s45", "s46"), 2), "R, seeds 44-46": (("k42s44", "k42s45", "k42s46"), 2)}
USABLE, NOISE = 136, 110


def reading(n):
    if n >= USABLE:
        return "usable: the vote reaches the bar without training; C11 is not needed"
    if n >= NOISE:
        return "run noise is a large part of N's errors: average the adapters before any new kit"
    return "most readers make the remaining errors together: C11, with the run-level rule"


def ballot(ans):
    """{line number: set of facts}; empty for a missing or budget answer"""
    if not ans or ans.get("tuned_finish") == "budget":
        return {}
    return {i: set(c) for i, c in P.block_lines(ans.get("tuned", "")).items()}


def vote(answers, need):
    """-> (the voted Facts block as text, facts that missed the threshold by one vote)"""
    count = Counter((i, f) for a in answers for i, fs in ballot(a).items() for f in fs)
    kept = {}
    for (i, f), n in count.items():
        if n >= need:
            kept.setdefault(i, []).append(f)
    text = "Facts:\n" + "".join(f"[{i}] {', '.join(sorted(kept[i]))}\n" for i in sorted(kept)) + "Statements:\n"
    return text, sum(n == need - 1 for n in count.values())


def outside(ans):
    """facts in the Facts block that stand on no numbered line"""
    text = (ans or {}).get("tuned", "")
    return sum(S.atoms_of(text).values()) - sum(sum(c.values()) for c in P.block_lines(text).values())


def exact(x, text):
    return S.atoms_of(text) == S.gold_atoms(x["meta"]["facts"])


def run(pkg, items, answers):
    """answers: {reader: {id: row}}"""
    out = {"votes": {}}
    for name, (readers, need) in VOTES.items():
        right = verdicts = near = 0
        for x in items:
            text, miss = vote([answers[r].get(x["id"]) for r in readers], need)
            right += exact(x, text)
            verdicts += K.arm2(pkg, x["meta"]["gold"], {"tuned": text, "tuned_finish": "block_end"})[0]
            near += miss
        out["votes"][name] = {"readers": len(readers), "need": need, "n": len(items), "facts_exact": right,
                              "interval_95": [round(v * len(items), 1) for v in K.clopper_pearson(right, len(items))],
                              "right_verdicts": verdicts, "facts_one_vote_short": near}
    hist = Counter(sum(exact(x, (answers[r].get(x["id"]) or {}).get("tuned", "")) for r in READERS) for x in items)
    out["items_by_number_of_readers_right"] = {str(k): hist[k] for k in range(len(READERS) + 1)}
    out["no_ballot"] = {r: sum(not ballot(answers[r].get(x["id"])) for x in items) for r in READERS}
    out["facts_outside_numbered_lines"] = {r: sum(outside(answers[r].get(x["id"])) for x in items) for r in READERS}
    n = out["votes"]["all eight (decides)"]["facts_exact"]
    out["decision"] = {"facts_exact": n, "of": len(items), "reading": reading(n)}
    return out


def pinned(path, want):
    got = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    if got != want:
        sys.stderr.write(f"refused: {Path(path).name} is {got[:8]}, pinned {want[:8]}\n")
        sys.exit(3)
    return path


def main():
    pkg_path, eval_path, pre, new = sys.argv[1:5]
    pkg = S.K36.load_pkg(pinned(pkg_path, PINS["pkg"]))
    items = list(S.load(pinned(eval_path, PINS["eval"])))
    dirs = {"pre": Path(pre), "new": Path(new)}
    answers = {r: {a["id"]: a for a in S.load(pinned(dirs[d] / f"answers_N_{r}.jsonl", sha))} for r, (d, sha, _) in READERS.items()}
    for r, (_, _, known) in READERS.items():
        got = sum(exact(x, (answers[r].get(x["id"]) or {}).get("tuned", "")) for x in items)
        if got != known:
            sys.stderr.write(f"refused: {r} has {got} items right, scored as {known}\n")
            sys.exit(4)
    print(json.dumps(run(pkg, items, answers), indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
