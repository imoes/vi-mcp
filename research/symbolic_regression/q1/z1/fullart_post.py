"""Z1, POST HOC and exploratory (coordinator's request 10.12.2026; decides nothing): do the facts the judge called "not stated"
in the 2 gold paragraphs stand in the FULL English Wikipedia article of their subject? Tests the hypothesis that 2Wiki took them
from the whole article while the context holds only its first paragraph (Ho et al. 2020 §3.2). Today's article, not 2019's.
Sample: 30 of the 96 text-class misses of A1 (RESULT_Z1_miss_gate.md), seeded. Facts: each evidence the judge labelled not_stated.
Article: the 2Wiki context title of the subject (title equal to the subject after normalisation, parenthesis dropped; else the
supporting-fact title sharing most tokens with it). Access: en.wikipedia.org API (action=query, prop=extracts, explaintext,
redirects), read-only, generic User-Agent, one request in flight, at least PAUSE s apart, back-off on 429/503/maxlag, every
request logged with its UTC time, every successful response cached; an error response is never cached.
Classes per fact: "stated" = the object (normalised) stands in a sentence that also holds a keyword of the relation (KEY);
"object only" = the object stands in the article, never with a keyword; "absent"; "no article" = the page is missing.
usage: fullart_post.py CODE_DIR DATA_DIR CACHE.jsonl LOG.txt OUT.json"""
import collections
import json
import random
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = "https://en.wikipedia.org/w/api.php"
AGENT = "research-article-lookup/0.1 (batch, read-only)"
PAUSE, BACKOFF, RETRIES = 1.0, 30.0, 6
RETRY_CODES = {"maxlag"}
N, SEED = 30, "z1-fullart-2026-12-10"
KEY = {"place of birth": r"\bborn\b|\bbirth", "place of death": r"\bdied\b|\bdeath\b|\bkilled\b|\bpassed away\b",
       "father": r"\bfather\b|\bson of\b|\bdaughter of\b|\bchild of\b|\bborn to\b",
       "mother": r"\bmother\b|\bson of\b|\bdaughter of\b|\bchild of\b|\bborn to\b",
       "place of burial": r"\bburied\b|\bburial\b|\binterred\b|\bgrave\b|\btomb\b|\bcemetery\b|\bentombed\b",
       "educated at": r"\beducated\b|\bstudied\b|\bgraduated\b|\battended\b|\balumn|\bschool\b|\buniversity\b|\bcollege\b",
       "spouse": r"\bmarried\b|\bwife\b|\bhusband\b|\bspouse\b|\bwidow|\bmarriage\b",
       "country of citizenship": r"\bcitizen|\bnational|\bborn\b",
       "sibling": r"\bbrother\b|\bsister\b|\bsibling", "composer": r"\bcompos|\bmusic\b|\bscore\b",
       "award received": r"\baward|\bprize\b|\bwon\b|\breceived\b|\bhonou?r", "creator": r"\bcreat"}


class Client:
    def __init__(self, cache_p, log_p, opener=urllib.request.urlopen, sleep=time.sleep, clock=time.monotonic):
        self.cache_p, self.log = Path(cache_p), open(log_p, "a")
        self.cache = {}
        if self.cache_p.exists():
            for line in open(self.cache_p):
                r = json.loads(line)
                self.cache[r["key"]] = r["resp"]
        self.out = open(self.cache_p, "a")
        self.opener, self.sleep, self.clock, self.last = opener, sleep, clock, None

    def get(self, params):
        key = urllib.parse.urlencode(sorted(params.items()))
        if key in self.cache:
            return self.cache[key]
        for k in range(RETRIES + 1):
            if self.last is not None:
                self.sleep(max(0.0, PAUSE - (self.clock() - self.last)))
            self.last = self.clock()
            self.log.write(f"{datetime.now(timezone.utc).isoformat(timespec='seconds')} GET {key}\n")
            self.log.flush()
            try:
                with self.opener(urllib.request.Request(f"{API}?{key}", headers={"User-Agent": AGENT})) as r:
                    resp = json.loads(r.read().decode())
            except urllib.error.HTTPError as e:
                if e.code not in (429, 503) or k == RETRIES:
                    raise
                self.sleep(BACKOFF * 2 ** k)
                continue
            err = resp.get("error")
            if err:
                if err.get("code") not in RETRY_CODES or k == RETRIES:
                    raise RuntimeError(f"API error {err.get('code')}")
                self.sleep(BACKOFF * 2 ** k)
                continue
            self.cache[key] = resp
            self.out.write(json.dumps({"key": key, "resp": resp}, ensure_ascii=False) + "\n")
            self.out.flush()
            return resp
        raise RuntimeError("unreachable")


def article(c, title):
    r = c.get({"action": "query", "prop": "extracts", "explaintext": "1", "redirects": "1", "titles": title, "format": "json",
               "formatversion": "2", "maxlag": "5"})
    pages = (r.get("query") or {}).get("pages") or []
    return None if not pages or pages[0].get("missing") else pages[0].get("extract") or ""


def classify(norm, rel, obj, text):
    if text is None:
        return "no article"
    o = f" {norm(obj)} "
    if not norm(obj) or o not in f" {norm(text)} ":
        return "absent"
    key = re.compile(KEY.get(rel, r"$^"), re.I)
    sents = re.split(r"(?<=[.!?])\s+|\n+", text)
    return "stated" if any(o in f" {norm(s)} " and key.search(s) for s in sents) else "object only"


def subject_title(norm, s, d):
    sup = [t for t, _ in d["supporting_facts"]]
    strip = lambda t: re.sub(r"\s*\([^)]*\)\s*$", "", t)  # noqa: E731
    exact = [t for t, _ in d["context"] if norm(strip(t)) == norm(s) or norm(t) == norm(s)]
    if exact:
        return exact[0], "title equal"
    toks = set(norm(s).split())
    best = max(sup, key=lambda t: len(toks & set(norm(strip(t)).split())))
    return best, "most shared tokens"


def main(code_dir, data_dir, cache_p, log_p, out_p):
    sys.path.insert(0, str(Path(code_dir).resolve()))
    import miss_gate as MG
    D = Path(data_dir).resolve()
    P, rt = MG.runtime(str(D / "step1/rt/kin"), str(D / "planb/out/model"))
    norm = P.S.normalize_answer
    K = json.load(open(D / "miss_gate/key.json"))
    J = {r["n"]: r for r in json.load(open(D / "miss_gate/judge.json"))}
    E = collections.defaultdict(list)
    for n, v in sorted(K["judge"].items()):
        E[v["id"]].append((n, v["role"]))
    text_ids = sorted(r["id"] for r in json.load(open(D / "miss_gate_mine/miss_gate.json"))["rows"]["A1"] if r["cls"] == "text")
    sample = random.Random(SEED).sample(text_ids, N)
    c = Client(cache_p, log_p)
    rows = []
    for i in sample:
        d = rt.dev[i]
        facts = MG.labels_for(i, "A1", E, J)["facts"]
        for k, lab in enumerate(facts):
            if lab != "not_stated":
                continue
            s, rel, o = d["evidences"][k]
            t, how = subject_title(norm, s, d)
            text = article(c, t)
            rows.append({"id": i, "fact": [s, rel, o], "title": t, "title_by": how, "chars": None if text is None else len(text),
                         "class": classify(norm, rel, o, text)})
    summ = {"questions": len(sample), "facts": len(rows), "by_class": dict(collections.Counter(r["class"] for r in rows)),
            "questions_with_a_stated_fact": len({r["id"] for r in rows if r["class"] == "stated"}),
            "by_relation": {rel: dict(collections.Counter(r["class"] for r in rows if r["fact"][1] == rel)) for rel in sorted({r["fact"][1] for r in rows})},
            "title_by": dict(collections.Counter(r["title_by"] for r in rows)),
            "title_fallback_share": round(sum(r["title_by"] != "title equal" for r in rows) / max(1, len(rows)), 3),
            "chars_min_median_max": (lambda v: [v[0], v[len(v) // 2], v[-1]] if v else None)(sorted(r["chars"] for r in rows if r["chars"] is not None))}
    json.dump({"summary": summ, "rows": rows}, open(out_p, "w"), indent=1, ensure_ascii=False, sort_keys=True)
    print(json.dumps(summ, indent=1, sort_keys=True))


if __name__ == "__main__":
    if len(sys.argv) != 6:
        print(__doc__)
        sys.exit(2)
    main(*sys.argv[1:])
