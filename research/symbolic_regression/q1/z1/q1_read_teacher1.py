"""Z1 step 1 (PLAN_Z1_step1.md): a teacher reads the gold paragraphs of the questions in --ids through a llama.cpp server
(OpenAI-compatible /v1/chat/completions, streamed). Standard library only. Extends q1_read_teacher.py (step 0b) without changing it:
  --prompt P0  the step 0b messages, byte-identical: q1_read_teacher.messages() (the 0.6B reader's system message, read prompt, 2 shots).
  --prompt P1  the same messages, with one change: the system message gets the relation guidelines GUIDE below (value type and
               typical values per relation, written from the relation names and 2Wiki TRAIN conventions, never tuned on fresh4/fresh5)
               and four reading rules (facts about the title entity only; copy the object as written; nothing for an unstated
               relation; one line per object). The user turns and the 2 shots are those of P0.
Generation: temperature 0, thinking off, NO token cap, the same loop tests as step 0b (stream closed on a loop).
--max-prompt-chars N: a read whose message text is longer than N characters is NOT sent; it is recorded with
  stats.skipped_prompt_size (the plan's prompt-size bound).
--slots-url URL: before EVERY request, GET URL (the server's /slots) and send only when no slot is processing; otherwise wait 5 s and
  check again (never queue behind another user). Every check is appended to --check-log as one JSON line.
Requests go through an opener with no proxy (urllib would otherwise honour the environment proxy).
Questions in the order of --ids; resumable (ids already in OUT are skipped); --stop-at ISO stops at a QUESTION boundary.
usage: q1_read_teacher1.py DEV.json OUT.jsonl --ids IDS.json --url URL --prompt P0|P1 [--max-prompt-chars 24000]
                           [--slots-url URL --check-log FILE] [--stop-at 2026-12-02T05:30:00Z]"""
import argparse
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from d0_docs import FACT, PRED  # noqa: E402
import q1_read_teacher as T0  # noqa: E402

INV = {v: k for k, v in PRED.items()}
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

GUIDE = {
    "director": "a person who directed the film or show (not an actor, writer or producer)",
    "date of birth": "a date or a year, as written (\"1957\", \"3 March 1921\")",
    "father": "a person: the subject's father (not a father-in-law, not the subject's child)",
    "date of death": "a date or a year, as written",
    "publication date": "a date or a year when the work was first released or published",
    "country of citizenship": "a country or nationality of a person, as written; a demonym such as \"French\" or \"American\" counts",
    "place of birth": "the place where the subject was born, as written (a city, town or region)",
    "spouse": "a person married to the subject",
    "mother": "a person: the subject's mother",
    "place of death": "the place where the subject died, as written",
    "country of origin": "the country a film, work or band comes from; an adjective such as \"American film\" counts",
    "country": "the country in which the place, building or organisation lies",
    "performer": "a singer, band or actor who performs the work (not its writer or composer)",
    "composer": "a person who wrote the music (not the performer)",
    "educated at": "a school, college or university the person attended",
    "place of burial": "a cemetery or place where the person is buried",
    "employer": "an organisation the person worked for",
    "inception": "a date or a year when the organisation, place or work was founded or began",
    "award received": "an award or prize the subject received",
    "child": "a person: a son or daughter of the subject",
    "sibling": "a person: a brother or sister of the subject",
    "cause of death": "an illness, accident or other cause of the subject's death",
    "founded by": "a person or organisation that founded the subject",
    "producer": "a person or company that produced the film or record",
    "publisher": "a company or person that published the work",
    "occupation": "a profession or role of a person (\"poet\", \"actor\", \"politician\")",
    "creator": "a person who created the work or character",
    "has part": "a member or component that is part of the subject",
    "editor": "a person who edited the film or publication",
    "presenter": "a person who presents or hosts the show",
    "manufacturer": "a company that made the product",
    "student of": "a person the subject studied under",
    "doctoral advisor": "the supervisor of the subject's doctorate",
    "record label": "the label that released the record",
}
RULES = ("Rules:\n"
         "1. Write only facts the text states about the entity named in the request itself. A fact about another person or thing "
         "the text mentions (a parent's birthplace, a spouse's nationality, an actor of the film) is not a fact about that entity.\n"
         "2. Copy the object as the text writes it.\n"
         "3. A relation the text does not state gets no line.\n"
         "4. One line per object; a relation with several objects gets several lines.")


def system_p1():
    assert set(GUIDE) == set(PRED), "GUIDE must cover exactly the 34 relations"
    lines = "\n".join(f"- {PRED[r]}: {GUIDE[r]}" for r in PRED)
    return f"{T0.SYSTEM}\n\nRelations and what their object is:\n{lines}\n\n{RULES}"


def messages(text, title, prompt):
    msgs = T0.messages(text, title, 2)
    if prompt == "P1":
        msgs = [{"role": "system", "content": system_p1()}] + msgs[1:]
    return msgs


def slots_free(url, log):
    while True:
        try:
            with OPENER.open(url, timeout=30) as r:
                sl = json.load(r)
            busy = [s["id"] for s in sl if s.get("is_processing")]
            err = None
        except Exception as ex:  # noqa: BLE001 — an unreadable /slots counts as busy
            busy, err = None, f"{type(ex).__name__}: {str(ex)[:120]}"
        with open(log, "a") as f:
            f.write(json.dumps({"utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "busy": busy, "error": err}) + "\n")
        if busy == []:
            return
        time.sleep(5)


def read(url, msgs):
    body = {"messages": msgs, "temperature": 0, "stream": True,
            "chat_template_kwargs": {"enable_thinking": False}}          # no max_tokens / n_predict: no token cap
    req = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    out, chunks, hit, t0 = "", 0, False, time.perf_counter()
    with OPENER.open(req, timeout=600) as r:
        for raw in r:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            delta = json.loads(data)["choices"][0].get("delta", {}).get("content") or ""
            out += delta; chunks += 1
            if chunks % 16 == 0 and T0.looped(out):
                hit = True
                break                                                       # closing the stream stops the generation
    dt = time.perf_counter() - t0
    return out.strip(), {"chunks": chunks, "seconds": round(dt, 4), "stopped_repetition": hit}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dev"); ap.add_argument("out")
    ap.add_argument("--ids", required=True); ap.add_argument("--url", required=True)
    ap.add_argument("--prompt", choices=["P0", "P1"], required=True)
    ap.add_argument("--max-prompt-chars", type=int, default=24000)
    ap.add_argument("--slots-url", default=""); ap.add_argument("--check-log", default="")
    ap.add_argument("--stop-at", default="")
    a = ap.parse_args()
    if a.slots_url and not a.check_log:
        sys.exit("--slots-url needs --check-log")
    stop = datetime.fromisoformat(a.stop_at.replace("Z", "+00:00")) if a.stop_at else None
    dev = {x["_id"]: x for x in json.load(open(a.dev))}
    order = json.load(open(a.ids))
    done = set()
    try:
        done = {json.loads(l)["id"] for l in open(a.out)}
    except FileNotFoundError:
        pass
    with open(a.out, "a") as f:
        for i in order:
            if i in done:
                continue
            if stop and datetime.now(timezone.utc) >= stop:
                print(f"STOPPED at {i} (stop time {a.stop_at})", flush=True)
                return
            x = dev[i]
            ctxt = {t: " ".join(s) for t, s in x["context"]}
            reads = []
            for title in dict.fromkeys(t for t, _ in x["supporting_facts"]):
                if title not in ctxt:
                    continue
                msgs = messages(ctxt[title], title, a.prompt)
                size = sum(len(m["content"]) for m in msgs)
                if size > a.max_prompt_chars:
                    reads.append({"title": title, "raw": "", "triples": [],
                                  "stats": {"skipped_prompt_size": size, "seconds": 0.0, "stopped_repetition": False}})
                    continue
                if a.slots_url:
                    slots_free(a.slots_url, a.check_log)
                txt, st = read(a.url, msgs)
                st["prompt_chars"] = size
                triples = [[s_, INV[p], o] for p, s_, o in FACT.findall(txt) if p in INV]
                reads.append({"title": title, "raw": txt, "triples": triples, "stats": st})
            f.write(json.dumps({"id": i, "type": x["type"], "prompt": a.prompt, "reads": reads}, ensure_ascii=False) + "\n")
            f.flush()
            print(i, len(reads), "paragraphs", round(sum(r["stats"]["seconds"] for r in reads), 1), "s", flush=True)
    print("complete", flush=True)


if __name__ == "__main__":
    main()
