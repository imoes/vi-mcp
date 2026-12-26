"""One offline trial. Only recorded decisions are accepted. No model connection."""
from research.vi_candidates.extra import supplement
from research.vi_candidates.qwen.select_four import conservative, decode, request


def prepare(query, original, lexical, symbolic, authorized_text):
    """Lists contain (page, object) pairs. authorized_text must omit ineligible IDs."""
    pages = {}
    for page, obj in original:
        if obj in authorized_text:
            pages.setdefault(page, authorized_text[obj])
    for page, obj in supplement(pages, lexical, symbolic, 30):
        if obj in authorized_text:
            pages.setdefault(page, authorized_text[obj])
    prompt, grammar = request(query, list(pages.values()))
    return list(pages), prompt, grammar


def replay(query, original, lexical, symbolic, authorized_text, response):
    """Read an existing response without invoking a model."""
    pages, _, _ = prepare(query, original, lexical, symbolic, authorized_text)
    choice = response['choices'][0]
    if choice['finish_reason'] != 'stop':
        raise ValueError('incomplete selection')
    picks, repaired = decode(choice['message']['content'], len(pages))
    return dict(selected=[pages[i] for i in picks],
                keep3=[pages[i] for i in conservative(picks)],
                repaired=repaired, usage=response['usage'])
