"""qread3 stage 2 (PREREG_qread3_stage2): draws the 240 worlds, renders T, writes the writer prompts. Calls no model.

usage: make_worlds_s2.py PKG_1_2_0.py EVAL_V EVAL_T EVAL_M EVAL_N I5_P OUT_DIR        -> summary as JSON on stdout

OUT_DIR/worlds.jsonl   {id, rung, facts, gold}
OUT_DIR/texts_T.jsonl  {id, rung, writer: "T", sentences: [{text, facts}]}
OUT_DIR/prompts.jsonl  {id, rung, prompt}  (the same prompt for W and K; every one passed name_scan)
EVAL_N is read only to exclude its worlds; nothing of it is printed or used. Refused (exit 3) if an input is not its pin, a T text fails
its own code check, or a prompt fails the name scan."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s2_common as C  # noqa: E402

PINS = {"V": "2790620e3d485c40b6cfda1656a093d14fdac72e750bd326af392144f25fab79", "T": "baf289d22f35b3358f86b25e72521de44fcff4ad389d262cdcf19394da8e1c1f",
        "M": "a68a04a9e992ff0258a90cefa55e79066855a6f2dfe04065d2804c1b9017bd6b", "N": "23118fae424e8d586914d6b3f0f31cee83350249375370fbacc9cef79848b998",
        "P": "ee92eac8f61ef525be3c228640377c58c9fbc7d892a0bad0e0351a4029ecfb33"}


def load(path):
    return [json.loads(x) for x in Path(path).read_text().splitlines() if x.strip()]


def main():
    pkg = C.load_pkg(sys.argv[1])
    exclude = set()
    for name, path in zip(PINS, sys.argv[2:7]):
        if C.sha256(path) != PINS[name]:
            print(f"refused: {name} is not the pinned file", file=sys.stderr)
            sys.exit(3)
        exclude |= {C.facts_key(x["meta"]["facts"].splitlines()) for x in load(path)}
    out = Path(sys.argv[7])
    out.mkdir(parents=True, exist_ok=True)
    worlds, skipped = C.worlds(pkg, exclude)
    texts, prompts = [], []
    for w in worlds:
        t = C.render_t(pkg, w)
        why = C.check_text(w, t)
        if why:
            print(f"refused: T of {w['id']} fails its check: {why}", file=sys.stderr)
            sys.exit(3)
        texts.append({"id": w["id"], "rung": w["rung"], "writer": "T", "sentences": t})
        p = C.writer_prompt(w)
        if C.name_scan(p):
            print(f"refused: the prompt of {w['id']} hits the name scan: {C.name_scan(p)}", file=sys.stderr)
            sys.exit(3)
        prompts.append({"id": w["id"], "rung": w["rung"], "prompt": p})
    files = {"worlds.jsonl": worlds, "texts_T.jsonl": texts, "prompts.jsonl": prompts}
    shas = {}
    for name, rows in files.items():
        data = C.dump(rows)
        (out / name).write_bytes(data)
        shas[name] = C.sha256(out / name)
    print(json.dumps({"worlds": dict(Counter(w["rung"] for w in worlds)), "skipped": skipped, "excluded_keys": len(exclude),
                      "facts_per_world": {r: [min(len(w["facts"]) for w in worlds if w["rung"] == r), max(len(w["facts"]) for w in worlds if w["rung"] == r)]
                                          for r in C.RUNGS},
                      "statements_per_world": {r: dict(sorted(Counter(len(w["gold"]["subjects"]) for w in worlds if w["rung"] == r).items()))
                                               for r in C.RUNGS},
                      "states": dict(Counter(w["gold"]["state"] for w in worlds)),
                      "fact_kinds": dict(sorted(Counter(re.match(r"\w+", f).group(0) for w in worlds for f in w["facts"]).items())),
                      "sha256": shas}, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
