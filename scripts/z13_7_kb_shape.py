"""Design input for the Z13 slash-boundary prereg: how the frozen kb's image list is shaped. Reads only the kb, no item."""
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])  # logic tree
from vi_mcp import inventory_facts as F  # noqa: E402

kb_path = Path(sys.argv[2])
kb = F.Kb(sorted(set(x.strip() for x in kb_path.read_text().splitlines() if x.strip())))
imgs = sorted(kb.known_images())


def repo(e):
    """Image without its tag (the part after the last colon, if that colon is after the last slash)."""
    name, colon, tag = e.rpartition(":")
    return name if colon and "/" not in tag else e


paths = [e for e in imgs if "/" in repo(e)]
bare = [e for e in imgs if "/" not in repo(e)]
last = {repo(p).rsplit("/", 1)[1] for p in paths}
bare_as_last = [b for b in bare if repo(b) in last]
print({"images": len(imgs), "with_slash": len(paths), "bare": len(bare),
       "bare_repos_equal_to_a_path_last_segment": len(bare_as_last),
       "distinct_last_segments_of_path_images": len(last)})
