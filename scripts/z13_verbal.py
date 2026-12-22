"""Z13 verbalisation (PREREG_Z13 §4.5): a sentence in the question's language, filled ONLY from the solver's atoms, and the
mechanical check that every value in the sentence is in the answer set. Not scored beyond that check.

  verbalise(row_cut, goal, lang) -> str        row_cut: {"state", "answer"?, "why", "missing"}; goal: (rel, mode, name) or None
  check(sentence, row_cut) -> bool             every quoted value «…» in the sentence is an answer value
"""
import re

REL = {"en": {"os": "operating system", "gateway": "default gateway", "ip": "IPv4 addresses", "type": "server type",
              "pve_role": "Proxmox role", "pve_host": "recorded Proxmox node", "it_site": "responsible IT team"},
       "de": {"os": "Betriebssystem", "gateway": "Standard-Gateway", "ip": "IPv4-Adressen", "type": "Servertyp",
              "pve_role": "Proxmox-Rolle", "pve_host": "eingetragener Proxmox-Node", "it_site": "zuständiges IT-Team"}}
T = {"en": {"answered": "The {rel} of {who} is {vals} (sources: {src}).",
            "host_of": "the machine that runs {name}", "self": "{name}",
            "contradiction": "No answer: the candidates contradict each other for {who}.",
            "unknown_host": "No answer: no candidate records where {name} runs.",
            "unknown_attr": "No answer: no candidate states the {rel} of {host}.",
            "unknown_entity": "No answer: no candidate holds facts about {name}.",
            "no_goal": "No answer: the question could not be expressed in the vocabulary."},
     "de": {"answered": "{rel} von {who}: {vals} (Quellen: {src}).",
            "host_of": "der Maschine, auf der {name} läuft", "self": "{name}",
            "contradiction": "Keine Antwort: die Kandidaten widersprechen sich zu {who}.",
            "unknown_host": "Keine Antwort: kein Kandidat verzeichnet, wo {name} läuft.",
            "unknown_attr": "Keine Antwort: kein Kandidat nennt {rel} von {host}.",
            "unknown_entity": "Keine Antwort: kein Kandidat enthält Fakten zu {name}.",
            "no_goal": "Keine Antwort: die Frage lässt sich im Vokabular nicht ausdrücken."}}


def verbalise(cut: dict, goal, lang: str) -> str:
    t = T[lang]
    st = cut["state"]
    if goal is None or st == "no_goal":
        return t["no_goal"]
    rel, mode, name = goal
    who = t[mode].format(name=name)
    if st == "answered":
        vals = ", ".join(f"«{v}»" for v in cut.get("answer") or sorted({w[0] for w in cut["why"]}))
        src = "; ".join(sorted({w[2] for w in cut["why"]} | {w[1] for w in cut["why"] if w[1] != "none"}))
        return t["answered"].format(rel=REL[lang][rel], who=who, vals=vals, src=src)
    host = next((m.split('"')[1] for m in cut.get("missing") or [] if m.startswith("attr(")), name)
    return t[st].format(rel=REL[lang][rel], who=who, name=name, host=host)


def check(sentence: str, cut: dict) -> bool:
    vals = set(cut.get("answer") or {w[0] for w in cut.get("why") or []})
    found = re.findall(r"«([^»]*)»", sentence)
    return all(v in vals for v in found) and (cut["state"] != "answered" or bool(found))
