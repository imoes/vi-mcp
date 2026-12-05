"""Pre-push check for a 3060 kit directory (kit41 C7, C9, C10; the coordinator's condition of 03.12.2026).

usage: check_kit_clean.py KIT_DIR   -> exit 0 and "KIT CLEAN" or exit 1 with every finding

Asserts:
  - no __pycache__ directory and no *.pyc / *.pyo file anywhere under KIT_DIR;
  - KIT_DIR/SHA256SUMS exists, lists every other file under KIT_DIR exactly once (paths "./rel/path"), and every listed sha256
    matches the file on disk.
It writes nothing and imports nothing from the kit."""
import hashlib
import sys
from pathlib import Path


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    kit = Path(sys.argv[1]).resolve()
    bad = [f"bytecode: {p.relative_to(kit)}" for p in kit.rglob("*")
           if p.name == "__pycache__" or p.suffix in (".pyc", ".pyo")]
    sums = kit / "SHA256SUMS"
    files = {"./" + str(p.relative_to(kit)) for p in kit.rglob("*") if p.is_file() and p != sums}
    listed = {}
    if not sums.exists():
        bad.append("SHA256SUMS missing")
    else:
        for line in sums.read_text(encoding="utf-8").splitlines():
            digest, _, path = line.partition("  ")
            if path in listed:
                bad.append(f"listed twice: {path}")
            listed[path] = digest
        bad += [f"not listed: {p}" for p in sorted(files - set(listed))]
        bad += [f"listed but missing: {p}" for p in sorted(set(listed) - files)]
        bad += [f"sha256 mismatch: {p}" for p in sorted(files & set(listed)) if sha(kit / p) != listed[p]]
    if bad:
        print("\n".join(bad))
        sys.exit(1)
    print(f"KIT CLEAN: {len(files)} files, no bytecode")


if __name__ == "__main__":
    main()
