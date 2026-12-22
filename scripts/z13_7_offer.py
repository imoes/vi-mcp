"""Z13-7 (PREREG_Z13_7 §3): the offer's left boundary with and without "/".

`mentioned_old` is a verbatim copy of `vi_mcp.inventory_rules.mentioned` at origin/main 5bfd1b57 (identical at logic tree 3de7a36b,
which ran Z13-6). `mentioned(..., slash_boundary=True)` is the frozen rule change. Nothing here is imported by the server; merging into
inventory_rules is a later decision.
"""
import re

# Prefixes the image-reference parser treats as the same repository (distribution/reference normalize.go, splitDockerDomain):
# docker.io and the legacy index.docker.io for every name; library/ for a name without "/" (officialRepoPrefix). Longest first.
PREFIX_ANY = ["index.docker.io/", "docker.io/"]
PREFIX_BARE = ["index.docker.io/library/", "docker.io/library/", "library/"]


def mentioned_old(text: str, gazetteer) -> list[str]:
    """Gazetteer entries (units, images) that occur in the question as a whole word, longest first; a hyphen may follow the entry
    (German compounds "{image}-Container"). An entry "name:tag" also matches when the question writes spaces or tabs instead of its
    LAST colon ("nginx alpine" for nginx:alpine): in Z13-4, 5 of 600 questions wrote the tag so, and the tagged image was never
    offered (Z13 LVc reading, 04.12.2026). Every other character of the entry must match as before."""
    out = []
    for e in sorted(gazetteer, key=len, reverse=True):
        name, colon, tag = e.rpartition(":")
        body = re.escape(name) + r"(?::|[ \t]+)" + re.escape(tag) if colon and name and tag else re.escape(e)
        if re.search(r"(?<![A-Za-z0-9_-])" + body + r"(?![A-Za-z0-9_])", text, re.I):
            out.append(e)
    return out


def _body(e: str) -> str:
    name, colon, tag = e.rpartition(":")
    return re.escape(name) + r"(?::|[ \t]+)" + re.escape(tag) if colon and name and tag else re.escape(e)


def prefixes_for(e: str) -> list[str]:
    """The parser-equivalent prefixes that may stand before entry e."""
    return PREFIX_ANY + ([] if "/" in e else PREFIX_BARE)


def left(e: str, slash_boundary: bool) -> str:
    if not slash_boundary:
        return r"(?<![A-Za-z0-9_-])"
    pfx = sorted(prefixes_for(e), key=len, reverse=True)
    return (r"(?:(?<![A-Za-z0-9_/-])|(?<![A-Za-z0-9_./:-])(?:" + "|".join(re.escape(p) for p in pfx) + r"))")


def mentioned(text: str, gazetteer, slash_boundary: bool = False) -> list[str]:
    """As mentioned_old; with slash_boundary=True an entry directly after "/" counts only when the text before it is one of the
    parser-equivalent prefixes, itself starting at a boundary (not after a letter, digit, "_", ".", "/", ":" or "-")."""
    out = []
    for e in sorted(gazetteer, key=len, reverse=True):
        if re.search(left(e, slash_boundary) + _body(e) + r"(?![A-Za-z0-9_])", text, re.I):
            out.append(e)
    return out


def equivalent_prefix_occurs(text: str, e: str) -> bool:
    """Control of §5: entry e occurs in the text directly after one of its parser-equivalent prefixes, that prefix at a boundary."""
    pfx = sorted(prefixes_for(e), key=len, reverse=True)
    pat = r"(?<![A-Za-z0-9_./:-])(?:" + "|".join(re.escape(p) for p in pfx) + r")" + _body(e) + r"(?![A-Za-z0-9_])"
    return re.search(pat, text, re.I) is not None
