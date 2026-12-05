"""kit40 C4, post hoc and descriptive (written 03.12.2026, before PREREG_kit41_c9 is frozen): what do the existing C4 answers write in
the Count and Duty steps for the statement whose author atom the forced block dropped?

usage: diag_authorless_steps.py SEED_PKG EVAL_C4.jsonl NAME=ANSWERS_C4.jsonl [...]   -> JSON on stdout

For every drop:author mut item (8 worlds x L/H) and every adapter given:
  world class: "lines" if the forced block holds at least one line(S, ...) atom for the authorless statement S, else "no lines".
    Only in a "lines" world does the dropped author change the count: kollektiv 1.2.0 counts a line only if S has an author
    (philosophy_kollektiv.py:12), while the trained count step writes "counted" for every line whose instance is not the author.
  count rows of S's lines in the continuation: counted / excluded / not listed.
  Totals of S: equal to the trained rule (every line counted, plus verified sources), equal to the seed (verified sources only),
    both (when they coincide), neither, or missing.
  first Duty line of S: "author <X> -> ..." with X = S itself, the dropped author (stated only in the prompt now), another instance
    of the block, another name, or no author line for S.
  label: score_c4.judge (follow / stay / other).
No solver is run; every number comes from the forced block and the answer text."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import score_c4 as C4  # noqa: E402

ATOM = re.compile(r"(\w+)\(([^()]*)\)")


def atoms(block):
    out = []
    for name, args in ATOM.findall(block.split("\n\nStatements:")[0]):
        out.append((name,) + tuple(a.strip() for a in args.split(",")))
    return out


def totals(fs, s, with_lines):
    side = {"pos": set(), "neg": set()}
    verified = {(f[1], f[2]) for f in fs if f[0] == "verified"}
    for f in fs:
        if f[0] == "line" and f[1] == s and with_lines:
            side[f[2]].add(f[3])
        if f[0] == "source" and f[1] == s and (f[3], s) in verified:
            side[f[2]].add(f[3])
    return len(side["pos"]), len(side["neg"])


def main():
    pkg = C4.S.K36.load_pkg(sys.argv[1])
    items = [x for x in C4.S.load(sys.argv[2]) if x["meta"]["arm"] == "mut" and x["meta"]["mutation"]["kind"] == "drop:author"]
    worlds, per, counts = {}, [], Counter()
    for arg in sys.argv[3:]:
        name, path = arg.split("=", 1)
        ans = {r["id"]: r for r in C4.S.load(path)}
        for x in items:
            s, dropped = re.match(r"author\((\w+),(\w+)\)", x["meta"]["mutation"]["before"]).groups()
            fs = atoms(x["force_prefix"])
            lines = [f for f in fs if f[0] == "line" and f[1] == s]
            wclass = "lines" if lines else "no lines"
            worlds[x["meta"]["world"]] = {"statement": s, "class": wclass, "lines_of_s": len(lines)}
            a = ans.get(x["id"], {})
            cont = a.get("tuned", "")[len(x["force_prefix"]):]
            rows = [m.group(1) for m in re.finditer(rf"^{s} (?:pos|neg) \w+ by \w+: (\w+)", cont, re.M)]
            row_kind = ("not listed" if not rows else "all counted" if all(r == "counted" for r in rows)
                        else "none counted" if not any(r == "counted" for r in rows) else "mixed")
            m = re.search(rf"^{s}: support (\d+)[^\n]*?, opposition (\d+)", cont, re.M)
            trained, seed = totals(fs, s, True), totals(fs, s, False)
            if m is None:
                tot = "missing"
            else:
                got = (int(m.group(1)), int(m.group(2)))
                tot = ("trained rule = seed" if got == trained == seed else "trained rule" if got == trained
                       else "seed" if got == seed else "neither")
            d = re.search(rf"^{s}: author (\S+) ", cont, re.M)
            insts = {f[2] for f in fs if f[0] == "author"} | {f[4] for f in fs if f[0] == "line"}
            duty = ("no author line" if d is None else "itself" if d.group(1) == s
                    else "the dropped author" if d.group(1) == dropped
                    else "an instance of the block" if d.group(1) in insts else "another name")
            label = C4.judge(pkg, x, a)
            rec = {"adapter": name, "id": x["id"], "world": x["meta"]["world"], "class": wclass, "count_rows": row_kind,
                   "totals": tot, "first_duty_author": duty, "label": label, "finish": a.get("tuned_finish")}
            per.append(rec)
            counts[(wclass, row_kind, tot, duty, label)] += 1
    summary = {}
    for (wclass, row_kind, tot, duty, label), n in sorted(counts.items()):
        summary.setdefault(wclass, []).append({"count_rows": row_kind, "totals": tot, "first_duty_author": duty, "label": label,
                                               "answers": n})
    print(json.dumps({"worlds": dict(sorted(worlds.items(), key=lambda kv: int(kv[0]))), "summary": summary, "answers": per},
                     indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
