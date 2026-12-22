"""Design input for Z13-8: kb units without suffix whose name equals the last segment of a path image. Reads only the kb."""
import re, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from vi_mcp import inventory_facts as F
kb = F.Kb(sorted(set(x.strip() for x in Path(sys.argv[2]).read_text().splitlines() if x.strip())))
units, imgs = sorted(kb.known_units()), sorted(kb.known_images())
def repo(e):
    n, c, t = e.rpartition(":")
    return n if c and "/" not in t else e
last = {}
for p in imgs:
    if "/" in repo(p):
        last.setdefault(repo(p).rsplit("/", 1)[1].lower(), []).append(p)
bare = [i for i in imgs if "/" not in repo(i)]
u_hit = [u for u in units if u.lower() in last]
b_hit = [b for b in bare if repo(b).lower() in last]
print({"units": len(units), "units_with_systemd_suffix": sum(bool(re.search(r"\.(service|socket|timer|mount|target|path|slice|scope|device|swap|automount)$", u)) for u in units),
       "units_equal_to_a_path_last_segment": len(u_hit), "bare_images_equal_to_a_path_last_segment": len(b_hit),
       "path_images_whose_last_segment_is_a_unit_or_bare_image": len({p for k in {u.lower() for u in u_hit} | {repo(b).lower() for b in b_hit} for p in last[k]})})
