"""Offline evaluation only. Never supply target aliases to the retrieval stage."""
import re

def align(old, original_tags, eligible_candidates):
    """Candidates are (page key, tags) from an independently authorized snapshot."""
    def identity(tags):
        return frozenset(t for t in tags if t.startswith(('page:', 'space:')))
    source=identity(original_tags)
    pages=[t[5:] for t in source if t.startswith('page:')]
    if len(pages)!=1 or not any(t.startswith('space:') for t in source):
        return old
    if pages[0] not in re.findall(r'\d+',old):
        return old
    matches={page for page,tags in eligible_candidates if identity(tags)==source}
    return next(iter(matches)) if len(matches)==1 else old
