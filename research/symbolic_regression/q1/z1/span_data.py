"""Z1 span chooser (PLAN_Z1_span.md): the rows. CPU; no model is loaded, only the tokenizer (tokenizers library, tokenizer.json).
  train ZIP DEV_IDS.json ALIASES.json TOKENIZER.json OUT_DIR
        2Wiki TRAIN (data_ids/train.json inside ZIP), compositional + inference with exactly two supporting paragraphs. Held out:
        every question with a supporting title that is a title of any DEV context (all 12,576 DEV questions, all ten paragraphs).
        Positives: every span of at most MAX_WORDS words whose official normalisation equals that of the answer or one of its
        aliases/demonyms (ALIASES by answer_id, as the scorer's gold set), mapped to tokens. Rows without a positive inside
        MAX_LEN tokens are dropped (counted). A seeded sample of N_TRAIN rows -> OUT_DIR/train_rows.jsonl, counts in train_counts.json
  gate  ITEMS_GATE.json ANSWERS.json TOKENIZER.json OUT_DIR
        the gate items (question + the 2 paragraphs) -> OUT_DIR/gate_rows.jsonl (token ids only; goes to the GPU host) and
        OUT_DIR/gate_cands.json (context, token offsets, the system's answer a and its candidate spans C(a); stays here).
        GOLD-FREE: reads only the items and the system's answers (test_span.py checks the source of this mode's code path).
Context of a question: "<title 1>. <text 1> <title 2>. <text 2>", text = the sentences joined by one space (as the gate items).
Input: [CLS] question [SEP] context [SEP], truncated to MAX_LEN on the context side."""
import hashlib
import json
import random
import re
import string
import sys
import zipfile
from pathlib import Path

MAX_LEN, MAX_WORDS, MAX_EXTRA, N_TRAIN, SEED = 512, 12, 3, 40000, "z1-span-2026-12-11"
EDGE = string.punctuation + string.whitespace + "“”‘’«»–—"
STOP = {"of", "in", "and", "de", "la", "le", "les", "von", "van", "der", "den", "du", "da", "di", "del", "y", "on", "at", "to",
        "for", "by", "with", "from", "or", "s"}


def normalize_answer(s):
    """the official v1.1 normalisation (audit_draw.normalize_answer, copied)"""
    s = s.lower()
    s = "".join(ch for ch in s if ch not in set(string.punctuation))
    s = re.sub(r"\b(a|an|the)\b", " ", s)
    return " ".join(s.split())


def context(paras):
    return " ".join(f"{t}. {x}" for t, x in paras)


def ends_sentence(w):
    """a word that closes a sentence or a title: it ends with a full stop and is not an initial or a short abbreviation"""
    return w.endswith(".") and len(w.rstrip(".").strip(EDGE)) > 2


def spans(ctx, max_words=MAX_WORDS):
    """all word spans (char start, char end, text) of at most max_words words, edge punctuation stripped, unique by position;
    a span does not run over the end of a sentence or title (ends_sentence on an inner word) and has balanced brackets"""
    words = [(m.start(), m.end()) for m in re.finditer(r"\S+", ctx)]
    seen, out = set(), []
    for i in range(len(words)):
        for j in range(i, min(i + max_words, len(words))):
            if j > i and ends_sentence(ctx[words[j - 1][0]:words[j - 1][1]]):
                break
            a, b = strip_edges(ctx, words[i][0], words[j][1])
            if ctx[a:b].count("(") != ctx[a:b].count(")"):
                continue
            if a < b and (a, b) not in seen:
                seen.add((a, b))
                out.append((a, b, ctx[a:b]))
    return out


def candidates(ctx, a, max_words=MAX_WORDS):
    """C(a): spans whose normalised tokens (counted) include every token of a and are at most MAX_EXTRA more than a's, or
    whose tokens are a non-empty subset of a's tokens with no repeats; spans whose tokens are all stop words or single
    characters are dropped. Empty a -> no candidates."""
    A = normalize_answer(a).split()
    if not A:
        return []
    out = []
    for s, e, text in spans(ctx, max_words):
        T = normalize_answer(text).split()
        if not T or all(t in STOP or len(t) == 1 for t in T):
            continue
        sup = set(T) >= set(A) and len(T) <= len(A) + MAX_EXTRA
        sub = set(T) <= set(A) and len(T) == len(set(T))
        if sup or sub:
            out.append((s, e, text))
    return out


def tok_span(offsets, seq_ids, s, e):
    """(first, last) context token covering chars [s, e); None if the span is cut off by truncation"""
    ks = [k for k, (o, sid) in enumerate(zip(offsets, seq_ids)) if sid == 1 and o[1] > s and o[0] < e]
    if not ks:
        return None
    last_ctx = max(k for k, sid in enumerate(seq_ids) if sid == 1)
    if ks[-1] == last_ctx and offsets[last_ctx][1] < e:
        return None
    return ks[0], ks[-1]


def encode(tok, question, ctx):
    enc = tok.encode(question, ctx)
    sid = [x if x is not None else -1 for x in enc.sequence_ids]
    return enc.ids, enc.offsets, sid


def strip_edges(ctx, a, b):
    while a < b and ctx[a] in EDGE:
        a += 1
    while b > a and ctx[b - 1] in EDGE:
        b -= 1
    return a, b


def positives(ctx, golds, offsets, sid):
    """token spans of every word span (<= MAX_WORDS words) equal to a gold form after normalisation. Word by word: the
    normalisation of a span equals the join of its words' non-empty normalisations (punctuation, articles and spaces are
    removed per word), so only spans up to the longest gold form plus 3 removable words are looked at."""
    G = {normalize_answer(g) for g in golds} - {""}
    if not G:
        return []
    width = min(MAX_WORDS, max(len(g.split()) for g in G) + 3)
    words = [(m.start(), m.end(), normalize_answer(m.group())) for m in re.finditer(r"\S+", ctx)]
    out = set()
    for i in range(len(words)):
        if not words[i][2]:
            continue
        for j in range(i, min(i + width, len(words))):
            if " ".join(w[2] for w in words[i:j + 1] if w[2]) in G:
                s, e = strip_edges(ctx, words[i][0], words[j][1])
                t = tok_span(offsets, sid, s, e)
                if t:
                    out.add(t)
    return sorted(out)


def load_tok(p):
    from tokenizers import Tokenizer
    tok = Tokenizer.from_file(p)
    tok.enable_truncation(MAX_LEN, strategy="only_second")
    return tok


def stream_array(text):
    """the objects of a JSON array, one at a time (the 700 MB TRAIN file without building the whole list)"""
    dec, i, n = json.JSONDecoder(), text.index("[") + 1, len(text)
    while i < n:
        while i < n and text[i] in " \n\r\t,":
            i += 1
        if i >= n or text[i] == "]":
            return
        x, i = dec.raw_decode(text, i)
        yield x


def row(qid, ids, sid, pos=None):
    c = [k for k, x in enumerate(sid) if x == 1]
    r = {"id": qid, "input_ids": ids, "ctx": [c[0], c[-1]]}
    if pos is not None:
        r["starts"] = sorted({p[0] for p in pos}); r["ends"] = sorted({p[1] for p in pos})
    return r


def train(zip_p, dev_ids_p, aliases_p, tok_p, out_dir):
    tok = load_tok(tok_p)
    dev_titles = {t for x in json.load(open(dev_ids_p)) for t, _ in x["context"]}
    al = {}
    for line in open(aliases_p):
        r = json.loads(line); al[r["Q_id"]] = r["aliases"] + r["demonyms"]
    text = zipfile.ZipFile(zip_p).read("data_ids/train.json").decode("utf-8")
    c = {"train": 0, "chain_type": 0, "not_two_paragraphs": 0, "held_out_dev_title": 0, "no_positive_in_window": 0, "usable": 0}
    usable = []
    for x in stream_array(text):
        c["train"] += 1
        if x["type"] not in ("compositional", "inference"):
            continue
        c["chain_type"] += 1
        sup = list(dict.fromkeys(t for t, _k in x["supporting_facts"]))
        ctxd = {t: " ".join(s) for t, s in x["context"]}
        paras = [(t, ctxd[t]) for t, _s in x["context"] if t in sup]
        if len(sup) != 2 or len(paras) != 2:
            c["not_two_paragraphs"] += 1; continue
        if any(t in dev_titles for t in sup):
            c["held_out_dev_title"] += 1; continue
        ctx = context(paras)
        ids, offs, sid = encode(tok, x["question"], ctx)
        pos = positives(ctx, [x["answer"]] + al.get(x.get("answer_id"), []), offs, sid)
        if not pos:
            c["no_positive_in_window"] += 1; continue
        usable.append(row(x["_id"], ids, sid, pos))
    del text
    c["usable"] = len(usable)
    usable.sort(key=lambda r: r["id"])
    pick = sorted(random.Random(SEED).sample(range(len(usable)), min(N_TRAIN, len(usable))))
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    with open(out / "train_rows.jsonl", "w") as f:
        for k in pick:
            f.write(json.dumps(usable[k], separators=(",", ":")) + "\n")
    c["sampled"] = len(pick)
    c["mean_tokens"] = round(sum(len(usable[k]["input_ids"]) for k in pick) / max(1, len(pick)), 1)
    json.dump(c, open(out / "train_counts.json", "w"), indent=1, sort_keys=True)
    print(json.dumps(c, sort_keys=True))


def gate(items_p, answers_p, tok_p, out_dir):
    tok = load_tok(tok_p)
    items = sorted(json.load(open(items_p)), key=lambda x: x["id"])
    ans = json.load(open(answers_p))
    assert {x["id"] for x in items} == set(ans), "answers and items differ"
    rows, cands, cut = [], {}, 0
    for x in items:
        ctx = context(x["paras"])
        ids, offs, sid = encode(tok, x["question"], ctx)
        a = ans[x["id"]]["answer"]
        cs = []
        for s, e, text in candidates(ctx, a):
            t = tok_span(offs, sid, s, e)
            if t is None:
                cut += 1; continue
            cs.append({"s": s, "e": e, "text": text, "ts": t[0], "te": t[1]})
        rows.append(row(x["id"], ids, sid))
        cands[x["id"]] = {"a": a, "context": ctx, "offsets": offs, "seq": sid, "cands": cs}
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    with open(out / "gate_rows.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r, separators=(",", ":")) + "\n")
    json.dump(cands, open(out / "gate_cands.json", "w"), ensure_ascii=False, sort_keys=True)
    n = {"questions": len(rows), "with_candidates": sum(bool(v["cands"]) for v in cands.values()),
         "empty_answer": sum(not v["a"] for v in cands.values()), "candidates": sum(len(v["cands"]) for v in cands.values()),
         "candidates_cut_by_truncation": cut, "truncated_inputs": sum(len(r["input_ids"]) >= MAX_LEN for r in rows),
         "rows_sha256": hashlib.sha256((out / "gate_rows.jsonl").read_bytes()).hexdigest()}
    json.dump(n, open(out / "gate_counts.json", "w"), indent=1, sort_keys=True)
    print(json.dumps(n, sort_keys=True))


if __name__ == "__main__":
    if len(sys.argv) == 7 and sys.argv[1] == "train":
        train(*sys.argv[2:])
    elif len(sys.argv) == 6 and sys.argv[1] == "gate":
        gate(*sys.argv[2:])
    else:
        print(__doc__)
        sys.exit(2)
