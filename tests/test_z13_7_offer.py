"""Z13-7 unit tests (PREREG_Z13_7 §3), synthetic strings only."""
import hashlib
import inspect
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import z13_7_offer as O  # noqa: E402

G = ["nginx", "nginx:alpine", "proj/nginx", "reg.example:443/proj/nginx:main", "redis", "ssh.service"]


def new(t):
    return set(O.mentioned(t, G, slash_boundary=True))


def test_project_path_does_not_offer_bare():
    assert "nginx" not in new("vms with container proj2/nginx")
    assert "nginx" in set(O.mentioned_old("vms with container proj2/nginx", G))  # the Z13-6 cause, reproduced


def test_official_prefixes_offer_bare():
    assert "nginx" in new("vms with library/nginx")
    assert "nginx" in new("vms with docker.io/library/nginx")
    assert "nginx" in new("vms with index.docker.io/library/nginx")


def test_prefix_must_start_at_boundary():
    assert "nginx" not in new("vms with x.docker.io/library/nginx")
    assert "nginx" not in new("vms with foo/library/nginx")


def test_tag_written_with_space_still_offered():
    assert "nginx:alpine" in new("vms with nginx alpine")


def test_hyphen_compound_still_offered():
    assert "nginx" in new("VMs mit nginx-Container")


def test_new_subset_of_old():
    rnd = random.Random(7)
    parts = ["nginx", "/", "library/", "docker.io/", "proj/", "x.", " ", "-", ":", "alpine", "main", "redis", "reg.example:443/"]
    for _ in range(5000):
        t = "".join(rnd.choice(parts) for _ in range(rnd.randint(1, 8)))
        assert set(O.mentioned(t, G, slash_boundary=True)) <= set(O.mentioned_old(t, G)), t


def test_default_equals_old():
    for t in ["proj/nginx", "nginx alpine", "library/nginx", "ssh.service down", "reg.example:443/proj/nginx:main"]:
        assert O.mentioned(t, G) == O.mentioned_old(t, G)


def test_old_copy_is_verbatim():
    """mentioned_old's body equals origin/main 5bfd1b57 inventory_rules.mentioned (sha256 of the def … return out lines, without
    the def line's name); prefix 298953a8 measured on 2026-12-16 with sed/sha256sum."""
    src = inspect.getsource(O.mentioned_old).replace("def mentioned_old(", "def mentioned(", 1)
    assert hashlib.sha256(src.encode()).hexdigest().startswith("298953a8")
