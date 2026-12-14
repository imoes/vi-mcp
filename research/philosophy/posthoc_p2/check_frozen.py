"""For every PLANS/*.sha256 (the freeze records, paths as in the source repositories), look up a file with the same basename in this
artifact and compare its sha256. Prints matched / differs / absent per record; 'differs' and 'absent' are listed with the reason file
README.md gives (sanitised copies, data kept outside the artifact).
usage: check_frozen.py ARTIFACT_DIR"""
import hashlib
import sys
from pathlib import Path

root = Path(sys.argv[1])
files = {}
for p in root.rglob("*"):
    if p.is_file() and not p.name.endswith(".sha256"):
        files.setdefault(p.name, []).append(p)
tot = {"matched": 0, "differs": 0, "absent": 0}
for rec in sorted((root / "PLANS").glob("*.sha256")):
    for line in rec.read_text().splitlines():
        if not line.strip():
            continue
        sha, path = line.split(None, 1)
        name = Path(path.strip()).name
        cands = files.get(name, [])
        hit = [c for c in cands if hashlib.sha256(c.read_bytes()).hexdigest() == sha]
        state = "matched" if hit else ("differs" if cands else "absent")
        tot[state] += 1
        print(f"{rec.name}\t{state}\t{path.strip()}" + (f"\t-> {hit[0].relative_to(root)}" if hit else ""))
print("TOTAL", tot)
