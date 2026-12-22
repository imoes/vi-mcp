"""Z13-4 (PREREG_Z13_4 §3.2): word 3-gram overlap of the writers' texts with the Z13-2 templates (DE and EN), counts per text.
A template slot ({node} {host} {guest} {unit} {image}) and a need placeholder (single capital N H G U I) are the same token <slot>,
so a 3-gram around a slot counts too. Nothing is excluded. The rule for the freeze: every count is 0.

  python3 -I scripts/z13_4_need_overlap.py scripts/z13_2_templates.json scripts/z13_4_needs.json [BRIEF.txt]
"""
import hashlib
import json
import re
import sys

SLOT = re.compile(r"\{(node|host|guest|unit|image)\}")


def words(text: str, need: bool) -> list[str]:
    text = SLOT.sub(" SLOTTOKEN ", text)
    out = []
    for w in re.findall(r"[^\W_]+(?:[-'][^\W_]+)*", text):
        if w == "SLOTTOKEN" or (need and w in ("N", "H", "G", "U", "I")):
            out.append("<slot>")
        else:
            out.append(w.lower())
    return out


def grams(ws: list[str]) -> set[tuple]:
    return {tuple(ws[i:i + 3]) for i in range(len(ws) - 2)}


def template_grams(tpl: dict) -> set[tuple]:
    out = set()

    def walk(x):
        if isinstance(x, str):
            out.update(grams(words(x, False)))
        elif isinstance(x, list):
            for y in x:
                walk(y)
        elif isinstance(x, dict):
            for k, y in x.items():
                if k != "_doc":
                    walk(y)
    walk(tpl)
    return out


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main(tpl_path, needs_path, brief_path=None):
    tg = template_grams(json.load(open(tpl_path, encoding="utf-8")))
    needs = {k: v for k, v in json.load(open(needs_path, encoding="utf-8")).items() if k != "_doc"}
    res = {k: sorted(" ".join(g) for g in grams(words(v, True)) & tg) for k, v in needs.items()}
    if brief_path:
        res["_brief"] = sorted(" ".join(g) for g in grams(words(open(brief_path, encoding="utf-8").read(), True)) & tg)
    return {"template_3grams": len(tg), "counts": {k: len(v) for k, v in res.items()}, "shared": {k: v for k, v in res.items() if v},
            "all_zero": all(not v for v in res.values()),
            "sha256": {"templates": sha(tpl_path), "needs": sha(needs_path), **({"brief": sha(brief_path)} if brief_path else {})}}


if __name__ == "__main__":
    print(json.dumps(main(*sys.argv[1:4]), indent=1, ensure_ascii=False))
