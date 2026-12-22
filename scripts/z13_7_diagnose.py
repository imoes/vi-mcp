"""Z13-7 post-hoc diagnosis (decides nothing; RESULT_Z13_7 §5, coordinator 2026-12-16): the units the new boundary drops.

Reads questions and the kb only, never gold or arm files: cost, gain and the read items belonged to steps 6 and 7 of a failed prereg.
Prints classes and counts only, never item text or unit names.

Per dropped unit occurrence:
- unit class: the systemd suffix of the unit name (.service, .socket, .timer, .mount, .target, .path, .slice, .scope, .device,
  .swap, .automount) or "no_suffix";
- prefix shape of the "/"-joined token before the unit: url_path (the token holds "://"), absolute_path (the token starts with "/"),
  domain (its first component holds "." or ":"), project_path (another non-empty head), other;
- relation: alternative (the component directly before the "/" is itself a known unit or a known unit without its suffix, i.e. two
  units written as "a/b"), path_part (anything else).
"""
import argparse
import collections
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import z13_7_offer as O  # noqa: E402

SUFFIXES = (".service", ".socket", ".timer", ".mount", ".target", ".path", ".slice", ".scope", ".device", ".swap", ".automount")


def unit_class(u: str) -> str:
    return next((s for s in SUFFIXES if u.lower().endswith(s)), "no_suffix")


def occurrences(q: str, u: str):
    """The "/"-joined token directly before each occurrence of unit u that follows a "/"."""
    for m in re.finditer(r"(\S*)/" + O._body(u) + r"(?![A-Za-z0-9_])", q, re.I):
        yield m.group(1)


def shape(head: str) -> str:
    if "://" in head:
        return "url_path"
    if head.startswith("/") or head == "":
        return "absolute_path"
    first = head.split("/")[0]
    if "." in first or ":" in first:
        return "domain"
    return "project_path" if first else "other"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--logic", required=True, type=Path)
    ap.add_argument("--kb", required=True, type=Path)
    ap.add_argument("--questions", nargs="+", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    sys.path.insert(0, str(a.logic))
    from vi_mcp import inventory_facts as F  # noqa: E402
    kb = F.Kb(sorted(set(x.strip() for x in a.kb.read_text().splitlines() if x.strip())))
    units = sorted(kb.known_units())
    known = {u.lower() for u in units} | {re.sub(r"\.[a-z]+$", "", u.lower()) for u in units}
    items, drops = 0, collections.Counter()
    items_with_drop, units_dropped = 0, 0
    for qf in a.questions:
        for line in qf.read_text().splitlines():
            if not line.strip():
                continue
            q = json.loads(line)["q"]
            items += 1
            dropped = sorted(set(O.mentioned_old(q, units)) - set(O.mentioned(q, units, slash_boundary=True)))
            if not dropped:
                continue
            items_with_drop += 1
            units_dropped += len(dropped)
            for u in dropped:
                for head in occurrences(q, u):
                    last = head.rsplit("/", 1)[-1].lower()
                    rel = "alternative" if last in known else "path_part"
                    drops[(unit_class(u), shape(head), rel)] += 1
    rep = {"note": "post-hoc, decides nothing", "items": items, "items_with_dropped_unit": items_with_drop,
           "dropped_units": units_dropped,
           "occurrences_by_class_shape_relation": [{"unit_class": c, "prefix_shape": s, "relation": r, "n": n}
                                                   for (c, s, r), n in sorted(drops.items())]}
    a.out.write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
