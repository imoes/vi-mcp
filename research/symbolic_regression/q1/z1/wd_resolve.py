"""Z1 lever A, stage 0 (PLAN_Z1_wdlabel.md): replace the system's answer by the English Wikidata label of the entity it names.
GOLD-FREE BY CONSTRUCTION: this module sees only question texts and the system's answers (ANSWERS.json from wd_stage0.py answers).
It imports no project module and opens no gold, alias or id file (test_wd_resolve.py checks the source).

Search contract (frozen):
  1. Skip: an empty answer, a date answer (DATE_RE), or a question whose type is DATE. The answer stays.
  2. wbsearchentities: search=<answer>, language=en, uselang=en, type=item, limit=LIMIT, strictlanguage=1, maxlag=5.
  3. Candidates: hits whose matched text (label or alias) equals the answer after normalize().
  4. wbgetentities for those ids (props=labels|claims, languages=en), batched by 50: English label, P31 values.
  5. Constraint by question type (QTYPE, first matching row): HUMAN needs P31 ∋ Q5; NONHUMAN needs Q5 ∉ P31. No candidate may
     be a Wikimedia disambiguation page (Q4167410) or lack an English label.
  6. If the answer (normalised) is the label of a passing candidate: keep it ("same label"). Otherwise, exactly one distinct
     normalised label among the passing candidates: answer := that label ("replaced"). None ("no candidate") or more ("tie"): keep.
Access: read-only, one request in flight, at least PAUSE seconds between requests, generic User-Agent, backoff on HTTP 429/503 and
on the API error codes in RETRY_CODES (BACKOFF * 2**k seconds, at most RETRIES retries per request, then stop), every request
logged with its UTC time, every successful response cached (CACHE.jsonl) so a rerun asks nothing again; an error response is
never cached.
Amendment 1 (2026-12-10, PLAN_Z1_wdlabel.md §9): RETRY_CODES gains cirrussearch-too-busy-error, PAUSE 1.0 -> 2.0 s, the retry
cap is explicit (6 retries: 30, 60, 120, 240, 480, 960 s). The search contract above is unchanged.
usage: wd_resolve.py ANSWERS.json CACHE.jsonl LOG.txt OUT.json"""
import json
import re
import string
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = "https://www.wikidata.org/w/api.php"
AGENT = "research-label-lookup/0.1 (batch, read-only)"
LIMIT, PAUSE = 7, 2.0
BACKOFF, RETRIES = 30.0, 6                     # waits 30, 60, 120, 240, 480, 960 s, then the request fails
TRIES = RETRIES + 1
RETRY_CODES = {"maxlag", "cirrussearch-too-busy-error"}   # transient API error codes (amendment 1)
HUMAN, NONHUMAN, DATE = "human", "nonhuman", "date"
# question type by the question's words, first match wins (frozen)
QTYPE = [(re.compile(r"\bwhen\b|\bwhat (?:is|was) the date\b|\bdate of\b|\bwhat year\b|\bwhich year\b|\bhow old\b"), DATE),
         (re.compile(r"^(?:who|whom|whose)\b"), HUMAN),
         (re.compile(r".*"), NONHUMAN)]
DATE_RE = re.compile(r"^\s*(?:\d{1,2}\s+)?(?:january|february|march|april|may|june|july|august|september|october|november|december)?\s*\d{1,4}\s*(?:bc|ad)?\s*$", re.I)
HUMAN_Q, DISAMBIG = "Q5", "Q4167410"


def normalize(s):
    """SQuAD-style, as the official 2Wiki script: lower case, no punctuation, no articles, single spaces"""
    s = "".join(ch for ch in s.lower() if ch not in set(string.punctuation))
    return " ".join(re.sub(r"\b(a|an|the)\b", " ", s).split())


def qtype(question):
    q = " ".join(question.lower().split())
    return next(t for rx, t in QTYPE if rx.search(q))


def skip(answer, question):
    return not normalize(answer) or bool(DATE_RE.match(answer)) or qtype(question) == DATE


def candidates(search_resp, answer):
    """ids of hits whose matched label or alias equals the answer (normalised), in search order"""
    a = normalize(answer)
    return [h["id"] for h in search_resp.get("search", []) if normalize((h.get("match") or {}).get("text", "")) == a]


def choose(answer, question, ids, entities):
    """entities[id] = {"label": str or None, "p31": [ids]}; returns (new answer, reason)"""
    t = qtype(question)
    ok = []
    for i in ids:
        e = entities.get(i) or {}
        p31 = set(e.get("p31") or [])
        if not e.get("label") or DISAMBIG in p31:
            continue
        if (t == HUMAN) != (HUMAN_Q in p31):
            continue
        ok.append(e["label"])
    labels = {normalize(x): x for x in ok}
    if not labels:
        return answer, "no candidate"
    if normalize(answer) in labels:                 # the answer already is the label of a fitting entity
        return answer, "same label"
    if len(labels) > 1:
        return answer, "tie"
    return next(iter(labels.values())), "replaced"


def parse_entities(resp):
    out = {}
    for i, e in (resp.get("entities") or {}).items():
        lab = ((e.get("labels") or {}).get("en") or {}).get("value")
        p31 = [c["mainsnak"]["datavalue"]["value"]["id"] for c in (e.get("claims") or {}).get("P31", [])
               if c.get("mainsnak", {}).get("datavalue", {}).get("value", {}).get("id")]
        out[i] = {"label": lab, "p31": p31}
    return out


class Client:
    """read-only, cached, logged, polite"""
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
        for k in range(TRIES):
            if self.last is not None:
                self.sleep(max(0.0, PAUSE - (self.clock() - self.last)))
            self.last = self.clock()
            self.log.write(f"{datetime.now(timezone.utc).isoformat(timespec='seconds')} GET {key}\n")
            self.log.flush()
            try:
                req = urllib.request.Request(f"{API}?{key}", headers={"User-Agent": AGENT})
                with self.opener(req) as r:
                    resp = json.loads(r.read().decode())
            except urllib.error.HTTPError as e:
                if e.code not in (429, 503) or k == TRIES - 1:
                    raise
                wait = e.headers.get("Retry-After") if e.headers else None
                self.sleep(float(wait) if wait and wait.isdigit() else BACKOFF * 2 ** k)
                continue
            err = resp.get("error")
            if err:
                if err.get("code") not in RETRY_CODES or k == TRIES - 1:
                    raise RuntimeError(f"API error {err.get('code')}")
                self.sleep(BACKOFF * 2 ** k)
                continue
            self.cache[key] = resp
            self.out.write(json.dumps({"key": key, "resp": resp}, ensure_ascii=False) + "\n")
            self.out.flush()
            return resp
        raise RuntimeError("unreachable")


def search(c, answer):
    return c.get({"action": "wbsearchentities", "search": answer, "language": "en", "uselang": "en", "type": "item",
                  "limit": str(LIMIT), "strictlanguage": "1", "maxlag": "5", "format": "json"})


def entities(c, ids):
    out = {}
    for k in range(0, len(ids), 50):
        out |= parse_entities(c.get({"action": "wbgetentities", "ids": "|".join(ids[k:k + 50]), "props": "labels|claims",
                                     "languages": "en", "maxlag": "5", "format": "json"}))
    return out


def main(answers_p, cache_p, log_p, out_p):
    A = json.load(open(answers_p))          # {id: {"question": str, "answer": str}}
    assert all(set(v) == {"question", "answer"} for v in A.values()), "ANSWERS.json carries exactly question and answer"
    c = Client(cache_p, log_p)
    out = {}
    for i in sorted(A):
        q, a = A[i]["question"], A[i]["answer"]
        if skip(a, q):
            out[i] = {"answer": a, "new": a, "reason": "skipped"}
            continue
        ids = candidates(search(c, a), a)
        ent = entities(c, ids) if ids else {}
        new, why = choose(a, q, ids, ent)
        out[i] = {"answer": a, "new": new, "reason": why, "candidates": ids}
    json.dump(out, open(out_p, "w"), indent=1, ensure_ascii=False, sort_keys=True)
    from collections import Counter
    print(dict(Counter(v["reason"] for v in out.values())))


if __name__ == "__main__":
    if len(sys.argv) != 5:
        print(__doc__)
        sys.exit(2)
    main(*sys.argv[1:])
