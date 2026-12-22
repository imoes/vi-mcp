"""Z13-2 reader view (PREREG_Z13_2 §5): each page reduced, mechanically and the same for both reader arms, to its title, its
'Serverinformationen' section and the sections the question type needs. Whole pages exceed the 16k-token prompt limit on absence,
set and > 2-hop items (development, 27.11.2026: median 125,030–130,682 characters of page text), so whole-page readers would mostly
measure truncation, not reading."""
import re

SECTIONS = {
    "count_guests": ("Proxmox Gäste",),
    "count_stopped": ("Proxmox Gäste",),
    "count_containers": ("Laufende Docker-Container",),
    "absent_unit": ("Proxmox Gäste", "Aktivierte Dienste (Autostart)", "Laufende Dienste"),
    "with_image": ("Proxmox Gäste", "Laufende Docker-Container"),
    "agree": ("Proxmox Gäste",),
    "node_os": ("Proxmox Gäste", "Laufende Docker-Container"),
}
ALWAYS = ("Serverinformationen",)
HEAD = re.compile(r"(?m)^## [^\n]*$")


def view(text: str, typ: str) -> str:
    keep = set(SECTIONS[typ]) | set(ALWAYS)
    title = next((line for line in text.splitlines() if line.startswith("# ")), "")
    parts, starts = [title], [m.start() for m in HEAD.finditer(text)] + [len(text)]
    for a, b in zip(starts, starts[1:]):
        block = text[a:b]
        name = re.sub(r".*> ", "", block.splitlines()[0][3:]).strip()
        if name in keep:
            parts.append(block.rstrip())
    return "\n\n".join(p for p in parts if p)
