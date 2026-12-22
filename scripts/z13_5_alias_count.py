"""Z13-5 draft: how many gazetteer images a model-free alias could reach (frozen Z13 kb; no question data). Counts only.

  python3 -I scripts/z13_5_alias_count.py KB.lp VI_LOGIC_TREE

Alias forms of an image I (each only when it differs from I):
  full_no_tag   I without its tag (":tag" after the last "/")
  last_tag      the last path segment of I, with its tag
  last_no_tag   the last path segment of I, without its tag
An alias is KEPT iff it names exactly one image (case-insensitive over all forms of all images), has at least 4 characters, is not
a unit or host/guest name of the kb, and is not itself another image's full name.
"""
import collections
import hashlib
import json
import sys
from pathlib import Path


def last(i: str) -> str:
    return i.rsplit("/", 1)[-1]


def notag(s: str) -> str:
    return s.rsplit(":", 1)[0] if ":" in s.rsplit("/", 1)[-1] else s


FORMS = {"full_no_tag": notag, "last_tag": last, "last_no_tag": lambda i: notag(last(i))}


def main(kb_path: str, logic: str) -> dict:
    sys.path.insert(0, logic)
    from vi_mcp import inventory_facts as F
    kb = F.Kb(sorted({x.strip() for x in Path(kb_path).read_text().splitlines() if x.strip()}))
    imgs = sorted(kb.known_images())
    units = {u.lower() for u in kb.known_units()}
    names = {n.lower() for n in kb.known_names()}
    full = {i.lower() for i in imgs}
    owner = collections.defaultdict(set)
    form_of = collections.defaultdict(set)
    for i in imgs:
        for fname, f in FORMS.items():
            a = f(i)
            if a != i:
                owner[a.lower()].add(i)
                form_of[a.lower()].add(fname)
    kept, drop = {}, collections.Counter()
    for a, s in owner.items():
        if len(s) != 1:
            drop["ambiguous"] += 1
        elif len(a) < 4:
            drop["short"] += 1
        elif a in units or a in names:
            drop["collides_unit_or_name"] += 1
        elif a in full:
            drop["equals_other_full_image"] += 1
        else:
            kept[a] = next(iter(s))
    per_form = {}
    for fname, f in FORMS.items():
        groups = collections.defaultdict(set)
        for i in imgs:
            groups[f(i).lower()].add(i)
        per_form[fname] = {"distinct": len(groups), "images_unique": sum(1 for i in imgs if len(groups[f(i).lower()]) == 1),
                           "images_kept_alias": sum(1 for i in imgs if f(i) != i and kept.get(f(i).lower()) == i),
                           "family_sizes": dict(sorted(collections.Counter(len(v) for v in groups.values()).items()))}
    return {"kb_sha256": hashlib.sha256(Path(kb_path).read_bytes()).hexdigest(), "images": len(imgs),
            "alias_candidates": len(owner), "kept": len(kept), "dropped": dict(drop),
            "images_reachable_by_kept_alias": len(set(kept.values())),
            "images_without_any_other_form": sum(1 for i in imgs if all(f(i) == i for f in FORMS.values())),
            "per_form": per_form}


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1], sys.argv[2]), indent=1))
