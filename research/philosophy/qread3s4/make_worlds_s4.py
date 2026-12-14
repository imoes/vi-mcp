"""qread3 stage 4 (PREREG_qread3_stage4): draws the 240 new worlds and writes the W writer prompts. Calls no model.

usage: make_worlds_s4.py PKG_1_2_0.py EVAL_V EVAL_T EVAL_M EVAL_N I5_P S2_WORLDS S3_WORLDS OUT_DIR     -> summary as JSON on stdout

As make_worlds_s3, with seed s4_common.SEED and ids s4:<rung>:<n>; stage 2's and stage 3's 240 worlds each (pinned) are excluded as well.
OUT_DIR/worlds.jsonl and prompts.jsonl. T is rendered in memory only, to check that the splitter leaves every T sentence unchanged (it is
not written and not read). EVAL_N is read only to exclude its worlds.
Refused (exit 3) if an input is not its pin, a T text fails its own code check, the splitter changes a T sentence, a prompt fails the name
scan, or s3_common.FAILED_CAP verdicts fail in the draw. Refused (exit 2) if clingo cannot be imported. Run with python3.12 and the vi-mcp
venv's site-packages on PYTHONPATH, never with -I."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

try:
    import clingo  # noqa: F401
except ImportError:
    sys.stderr.write("refused: clingo cannot be imported\n")
    sys.exit(2)

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "qread3s3"), str(HERE.parent / "qread3s2")]
import s4_common as S4  # noqa: E402
import make_worlds_s2 as MW  # noqa: E402

C, S3, SP = S4.C, S4.S3, S4.SP


def refuse(why):
    print(f"refused: {why}", file=sys.stderr)
    sys.exit(3)


def main():
    if len(sys.argv) != 10:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    pkg = C.load_pkg(sys.argv[1])
    exclude = set()
    for name, path in zip(MW.PINS, sys.argv[2:7]):
        if C.sha256(path) != MW.PINS[name]:
            refuse(f"{name} is not the pinned file")
        exclude |= {C.facts_key(x["meta"]["facts"].splitlines()) for x in MW.load(path)}
    if C.sha256(sys.argv[7]) != S3.S2_PINS["worlds"]:
        refuse("stage 2's worlds are not the pinned file")
    if C.sha256(sys.argv[8]) != S4.S3_PINS["worlds"]:
        refuse("stage 3's worlds are not the pinned file")
    s2 = {C.facts_key(w["facts"]) for w in MW.load(sys.argv[7])}
    s3 = {C.facts_key(w["facts"]) for w in MW.load(sys.argv[8])}
    exclude |= s2 | s3
    out = Path(sys.argv[9])
    out.mkdir(parents=True, exist_ok=True)
    worlds, skipped = S4.worlds(pkg, exclude)
    prompts, t_sentences, t_changed = [], 0, 0
    for w in worlds:
        t = C.render_t(pkg, w)
        why = C.check_text(w, t)
        if why:
            refuse(f"T of {w['id']} fails its check: {why}")
        for s in t:
            t_sentences += 1
            t_changed += SP.split(s["text"]) != [s["text"]]
        p = C.writer_prompt(w)
        if C.name_scan(p):
            refuse(f"the prompt of {w['id']} hits the name scan: {C.name_scan(p)}")
        prompts.append({"id": w["id"], "rung": w["rung"], "prompt": p})
    if t_changed:
        refuse(f"the splitter changes {t_changed} of {t_sentences} T sentences")
    files = {"worlds.jsonl": worlds, "prompts.jsonl": prompts}
    shas = {}
    for name, rows in files.items():
        (out / name).write_bytes(C.dump(rows))
        shas[name] = C.sha256(out / name)
    print(json.dumps({"worlds": dict(Counter(w["rung"] for w in worlds)), "skipped": skipped, "excluded_keys": len(exclude),
                      "stage2_worlds_excluded": len(s2), "stage3_worlds_excluded": len(s3),
                      "facts_per_world": {r: [min(len(w["facts"]) for w in worlds if w["rung"] == r), max(len(w["facts"]) for w in worlds if w["rung"] == r)]
                                          for r in C.RUNGS},
                      "statements_per_world": {r: dict(sorted(Counter(len(w["gold"]["subjects"]) for w in worlds if w["rung"] == r).items()))
                                               for r in C.RUNGS},
                      "T_sentences_checked_unchanged": t_sentences,
                      "states": dict(Counter(w["gold"]["state"] for w in worlds)),
                      "fact_kinds": dict(sorted(Counter(re.match(r"\w+", f).group(0) for w in worlds for f in w["facts"]).items())),
                      "sha256": shas}, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
