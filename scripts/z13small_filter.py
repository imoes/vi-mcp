#!/usr/bin/env python3
"""Z13 small, deviation D1 (docs/DEVIATIONS_Z13_SMALL.md): the row filter on the teacher rows, and the D2 leak-read sample.

filter ROWS.jsonl OUT_DIR  writes OUT_DIR/rows_clean.jsonl and OUT_DIR/filter_report.json; ROWS.jsonl is only read.
sample CLEAN.jsonl OUT.jsonl  draws the D2 sample: 100 contrasts, seed 20261215, stratified by split in proportion.

Every clean row carries "row", its 0-based line index in ROWS.jsonl, so every number here can be traced to the original file.
"""
import argparse
import collections
import hashlib
import json
import random
import re
import sys
import unicodedata

MAX_CHARS = 300
FRESH_DROP = {951, 1484}  # rule h: the holder's fresh-set near-duplicates, 0-based indices of rows.jsonl
PLACEHOLDER = re.compile(r"\{[^{}\s]{1,40}\}")  # D1b; D1 was \{[A-Za-z_]+\}
SEED, N_SAMPLE = 20261215, 100
# Rule j (D1c): function words that occur in only one of the two languages; fixed before any count, never tuned on the flags.
STOP_EN = frozenset("the of how many which what are is does do have has with and not any there".split())
STOP_DE = frozenset("der das den dem wie viele welche welcher auf mit sind ist hat und nicht keine gibt von".split())
WORD = re.compile(r"[^\W\d_]+")
REGEN_MIN = 10  # D1b: a regenerated family with fewer kept phrasings is reported
# Rules k and l (D5), for contrasts only and only with --rules-kl; fixed before the D5 run, never tuned on its output.
AUX_EN = frozenset("is are was were do does did can could has have had will would should shall may might must".split())
WH_EN = frozenset("what which who whom whose where when how why".split())
VERB_DE = frozenset(("ist sind war waren hat haben hatte hatten hast habt gibt gab läuft laufen lief liefen kann können konnte "
                     "könnte könnten könntest kannst darf dürfen soll sollen sollte muss müssen wird werden würde würden "
                     "stimmt stimmen existiert existieren fehlt fehlen steht stehen").split())
WH_DE = frozenset(("wer wen wem wessen was wo wann wie warum weshalb wieso welche welcher welches welchen welchem woher wohin "
                   "womit worauf wieviel wieviele").split())
CLAUSE_YES_NO = frozenset(("whether", "if", "ob"))
COUNT_WORDS = re.compile(r"\bhow many\b|\bcount\b|\bnumber of\b|\bwie ?viele?\b|\banzahl\b|\bzahl der\b", re.IGNORECASE)
LIST_KINDS = frozenset(("absent_unit", "with_image", "node_os", "agree"))


def yes_no(q, lang):
    """Rule k: a yes/no question, by the family's language. en: the first word is an auxiliary of AUX_EN and no wh-word occurs.
    de: the first word is a finite verb of VERB_DE and no w-word occurs. de+en (the none families): either check, each with the
    wh-words of both languages, so German "Was läuft …" is not read as English "was". In every language, 'whether', 'if' or 'ob'
    as a word marks an embedded yes/no. Known limit: a terse yes/no without a verb ("kx-15a debian:11 vorhanden?") passes."""
    words = [w.casefold() for w in WORD.findall(q)]
    if not words:
        return False
    seen = set(words)
    if seen & CLAUSE_YES_NO:
        return True
    wh_en, wh_de = (WH_EN | WH_DE, WH_EN | WH_DE) if lang == "de+en" else (WH_EN, WH_DE)
    if lang in ("en", "de+en") and words[0] in AUX_EN and not seen & wh_en:
        return True
    return lang in ("de", "de+en") and words[0] in VERB_DE and not seen & wh_de


def count_over_list(q, family):
    """Rule l: a contrast of a list-type family (absent_unit, with_image, node_os, agree) that asks a count."""
    return family.split(".")[0] in LIST_KINDS and bool(COUNT_WORDS.search(q))


def contrast_rule(q, family, lang):
    """The first of rules k and l that drops a contrast, or None."""
    if yes_no(q, lang):
        return "k_yes_no"
    if count_over_list(q, family):
        return "l_count_over_list"
    return None


def norm_v1(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    return re.sub(r"\s+", " ", text).strip()


def row_rule(q):
    """The first of rules a-e that drops a single row, or None."""
    if not q.strip():
        return "a_empty"
    if "\n" in q or "\r" in q:
        return "b_newline"
    if PLACEHOLDER.search(q):
        return "c_placeholder"
    s = q.strip()
    if not any(ch.isalpha() for ch in s) or s.endswith("]:") or s.endswith("["):
        return "d_fragment"
    if len(q) > MAX_CHARS:
        return "e_too_long"
    return None


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def wrong_language(q, lang):
    """Rule j: a de or en row fails when it has a stop word of the other language and none of its own; a row with no stop word of
    either language passes (names and terse fragments often have none); de+en rows are exempt."""
    if lang not in ("de", "en"):
        return False
    words = {w.casefold() for w in WORD.findall(q)}
    own, other = (STOP_DE, STOP_EN) if lang == "de" else (STOP_EN, STOP_DE)
    return bool(words & other) and not (words & own)


def filter_rows(rows, extra=None, rules_kl=False):
    reason = {}
    for i, r in enumerate(rows):
        rule = row_rule(r["question"])
        if rule:
            reason[i] = rule
    left = [i for i in range(len(rows)) if i not in reason]
    labels = collections.defaultdict(set)
    for i in left:
        labels[norm_v1(rows[i]["question"])].add(json.dumps(rows[i]["label"], sort_keys=True))
    for i in left:
        if len(labels[norm_v1(rows[i]["question"])]) > 1:
            reason[i] = "f_label_conflict"
    seen = set()
    for i in range(len(rows)):
        if i in reason:
            continue
        k = (rows[i]["split"], norm_v1(rows[i]["question"]))
        if k in seen:
            reason[i] = "g_duplicate_in_split"
        seen.add(k)
    for i, r in enumerate(rows):  # rule h refers to the index in the first run's rows.jsonl (src_row in rows_v2)
        src = r.get("src_row", i) if "src_row" in r else i
        if src in FRESH_DROP and i not in reason:
            reason[i] = "h_fresh_set"
    if extra:  # rule i: §3.1 duplicates (Z13-6, Z13-2-test, fresh set); an entry is an input index or {family, question}
        for i in resolve_extra(rows, extra):
            if i not in reason:
                reason[i] = extra["reason"]
    for i, r in enumerate(rows):  # rule j, after a-i
        if i not in reason and wrong_language(r["question"], r["lang"]):
            reason[i] = "j_wrong_language"
    if rules_kl:  # rules k and l (D5), contrasts only, after a-j
        for i, r in enumerate(rows):
            if i not in reason and r["source"] == "contrast":
                rule = contrast_rule(r["question"], r["family"], r["lang"])
                if rule:
                    reason[i] = rule
    return reason


def resolve_extra(rows, extra):
    """Input indices of the rule-i entries. {family, question} matches exactly and stays valid across merges; an entry that
    matches no input row stops the filter, so nothing on the list is skipped silently."""
    out = []
    for e in extra["rows"]:
        if isinstance(e, int):
            if not 0 <= e < len(rows):
                raise SystemExit(f"extra drop: index {e} is not a row of the input")
            out.append(e)
            continue
        hit = [i for i, r in enumerate(rows) if r["family"] == e["family"] and r["question"] == e["question"]]
        if not hit:
            raise SystemExit(f"extra drop: no input row matches {e}")
        out += hit
    return out


def template_verbatim(rows, fams):
    """Phrasings that are their family's template with the label's names filled in, verbatim."""
    out = []
    for i, r in enumerate(rows):
        t = fams.get(r["family"], {}).get("template")
        if not t or r["source"] != "phrasing":
            continue
        filled = t
        for k, v in r["label"].items():
            if k != "kind":
                filled = filled.replace("{" + k + "}", v)
        if filled == r["question"]:
            out.append(i)
    return out


def cmd_filter(a):
    with open(a.rows) as f:
        rows = [json.loads(line) for line in f]
    extra = None
    if a.extra_drop:
        with open(a.extra_drop) as f:
            extra = json.load(f)
        if not extra["reason"].startswith("i_"):
            raise SystemExit("extra drop: the reason must start with i_")
    reason = filter_rows(rows, extra, a.rules_kl)
    clean_path = f"{a.out}/rows_clean.jsonl"
    with open(clean_path, "w") as f:
        for i, r in enumerate(rows):
            if i not in reason:
                f.write(json.dumps({"row": i, **r}, ensure_ascii=False) + "\n")
    dropped = collections.defaultdict(collections.Counter)
    for i, rule in reason.items():
        dropped[rule][f"{rows[i]['split']}/{rows[i]['source']}"] += 1
    per_family = collections.defaultdict(collections.Counter)
    expected, fam_defs = set(), {}
    if a.families_json:  # every planned family is listed, also one with no row at all in the input
        with open(a.families_json) as f:
            fam_defs = {fam["id"]: fam for fam in json.load(f)}
        expected = set(fam_defs)
    for fam in expected:
        per_family[fam]
    for r in rows:
        per_family[r["family"]]  # every family is listed, also one that loses all rows
    unplanned = sorted({r["family"] for r in rows} - expected) if expected else []
    for i, r in enumerate(rows):
        if i not in reason:
            per_family[r["family"]][r["source"]] += 1
    zero = sorted(fam for fam, c in per_family.items() if c["phrasing"] == 0)
    regen = {r["family"] for r in rows if r.get("regen")}
    for path in a.regen_report or []:  # a requested family with no kept row is still a regenerated family
        with open(path) as f:
            regen |= set(json.load(f)["requested"])
    regen = sorted(regen)
    regen_below = sorted(fam for fam in regen if per_family[fam]["phrasing"] < REGEN_MIN)
    split_of = {fam: d.get("split") for fam, d in fam_defs.items()}
    for r in rows:
        split_of.setdefault(r["family"], r["split"])
    below = {fam: {"phrasings": per_family[fam]["phrasing"], "split": split_of.get(fam)}  # D3c: every family, whatever run
             for fam in sorted(per_family) if per_family[fam]["phrasing"] < REGEN_MIN}
    verb = [i for i in template_verbatim(rows, fam_defs) if i not in reason]
    kept = [r for i, r in enumerate(rows) if i not in reason]
    report = {
        "input": {"path": a.rows, "sha256": sha256(a.rows), "rows": len(rows)},
        "output": {"path": clean_path, "sha256": sha256(clean_path), "rows": len(kept)},
        "dropped_total": len(reason),
        "dropped": {k: dict(sorted(v.items())) for k, v in sorted(dropped.items())},
        "dropped_rows": {k: sorted(i for i, r in reason.items() if r == k) for k in sorted(set(reason.values()))},
        "kept_by_split_source": dict(sorted(collections.Counter(f"{r['split']}/{r['source']}" for r in kept).items())),
        "kept_by_label": dict(sorted(collections.Counter(r["label"]["kind"] for r in kept).items())),
        "families": len(per_family),
        "families_planned": len(expected) or None,
        "families_not_planned": unplanned,
        "families_with_zero_phrasings": zero,
        "regenerated_families": len(regen),
        "regenerated_below_10_phrasings": regen_below,
        "families_below_10_phrasings": below,
        "template_verbatim_kept": dict(sorted(collections.Counter(rows[i]["split"] for i in verb).items())),
        "extra_drop": ({"reason": extra["reason"], "source": extra.get("source"), "entries": len(extra["rows"])} if extra else None),
        "per_family": {fam: {"phrasing": c["phrasing"], "contrast": c["contrast"]} for fam, c in sorted(per_family.items())},
        "rules": "a empty, b newline, c \\{[^{}\\s]{1,40}\\} (D1b), d no letter or ends ']:' or '[', e > 300 chars, "
                 "f NORM_V1 text with two labels (both sides), g NORM_V1 duplicate in split (first kept), h src rows 951, 1484 of rows.jsonl, i --extra-drop (§3.1 duplicates), j wrong language (D1c stop words)"
                 + (", k yes/no contrast, l count in a list-type family's contrast (D5, --rules-kl)" if a.rules_kl else ""),
        "rules_kl": a.rules_kl,
    }
    with open(f"{a.out}/filter_report.json", "w") as f:
        json.dump(report, f, indent=1, ensure_ascii=False)
    short = {k: v for k, v in report.items() if k not in ("per_family", "dropped_rows")}
    print(json.dumps(short, indent=1, ensure_ascii=False))
    return 4 if zero else (5 if regen_below or below else 0)


def cmd_sample(a):
    with open(a.clean) as f:
        rows = [json.loads(line) for line in f]
    exclude = set()
    if a.exclude:  # D2b: rows an earlier read saw (and the D4 prompts were written after) are not drawn again
        with open(a.exclude) as f:
            exclude = {json.loads(line)["row"] for line in f}
    contrasts = [r for r in rows if r["source"] == "contrast" and r["row"] not in exclude]
    by_split = collections.defaultdict(list)
    for r in sorted(contrasts, key=lambda r: r["row"]):
        by_split[r["split"]].append(r)
    total = len(contrasts)
    if total < N_SAMPLE:  # D5: a named stop instead of a traceback
        raise SystemExit(json.dumps({"stop": "fewer contrasts than the sample size", "contrasts": total, "n": N_SAMPLE}))
    quota = {s: N_SAMPLE * len(v) // total for s, v in by_split.items()}
    rest = sorted(by_split, key=lambda s: (-(N_SAMPLE * len(by_split[s]) % total), s))
    for s in rest[: N_SAMPLE - sum(quota.values())]:
        quota[s] += 1
    rng = random.Random(a.seed)
    sample = []
    for s in sorted(by_split):
        sample += rng.sample(by_split[s], quota[s])
    with open(a.out, "w") as f:
        for r in sample:
            f.write(json.dumps({"row": r["row"], "split": r["split"], "family": r["family"], "question": r["question"]},
                               ensure_ascii=False) + "\n")
    print(json.dumps({"contrasts": total, "excluded": len(exclude), "by_split": {s: len(v) for s, v in sorted(by_split.items())},
                      "quota": quota, "seed": a.seed, "out_sha256": sha256(a.out)}))
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("filter")
    f.add_argument("rows")
    f.add_argument("out")
    f.add_argument("--families-json", help="the planned families (families.json); without it, only families with rows are listed")
    f.add_argument("--extra-drop", help="rule i: JSON {reason: 'i_...', source, rows: [input indices]}")
    f.add_argument("--regen-report", action="append", help="the regeneration report.json; its requested families count as regenerated")
    f.add_argument("--rules-kl", action="store_true", help="D5: also rules k (yes/no) and l (count over a list type), contrasts only")
    s = sub.add_parser("sample")
    s.add_argument("clean")
    s.add_argument("out")
    s.add_argument("--seed", type=int, default=SEED, help="D2: 20261215 (default); D2b: 20261216")
    s.add_argument("--exclude", help="D2b: a sample file whose rows (field row) are left out of the population")
    a = ap.parse_args()
    return cmd_filter(a) if a.cmd == "filter" else cmd_sample(a)


if __name__ == "__main__":
    sys.exit(main())
