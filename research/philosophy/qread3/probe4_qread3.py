"""qread3 pre-start check: two requests per server slot (one word, then prose), pinned by id_slot, 60 s each; prints tokens, null log
probabilities, finish, draft_n and draft_n_accepted; then the runner's own probe. Not a frozen program. usage: probe4_qread3.py BASE_URL"""
import json, sys, time, urllib.request
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent.parent / 'qread2'))
import run_qread2 as R
B = sys.argv[1].rstrip('/')
print(R.now(), R.pin(B), 'busy:', [s['id'] for s in R.get(B + '/slots') if s['is_processing']])
bad = 0
for i in range(4):
    for q in ('Say only: OK', 'Explain in three sentences why the sky is blue.'):
        body = {"model": R.MODEL, "messages": [{"role": "user", "content": q}], "temperature": 0, "seed": 0, "stream": True, "id_slot": i, "cache_prompt": False,
                "logprobs": True, "top_logprobs": 1, "chat_template_kwargs": {"enable_thinking": False}}
        t, n, null, text, fin, tm = time.monotonic(), 0, 0, '', None, {}
        try:
            with R.OPEN(urllib.request.Request(B + '/v1/chat/completions', json.dumps(body).encode(), {'Content-Type': 'application/json'}), timeout=60) as r:
                for line in r:
                    line = line.decode().strip()
                    if not line.startswith('data:') or line == 'data: [DONE]':
                        continue
                    ev = json.loads(line[5:])
                    tm = ev.get('timings') or tm
                    c = (ev.get('choices') or [{}])[0]
                    text += (c.get('delta') or {}).get('content') or ''
                    fin = c.get('finish_reason') or fin
                    for x in (c.get('logprobs') or {}).get('content') or []:
                        n += 1; null += x.get('logprob') is None
                    if null > 2 or time.monotonic() - t > 60:
                        break
        except Exception as e:
            fin = type(e).__name__
        bad += null > 0 or fin != 'stop'
        print(R.now(), 'slot', i, 'tokens', n, 'null', null, fin, 'draft', tm.get('draft_n'), 'accepted', tm.get('draft_n_accepted'), repr(text[:60]))
try:
    R.probe(B); print(R.now(), 'runner probe OK')
except R.Void as e:
    bad += 1; print(R.now(), 'runner probe VOID', e)
print('CLEAN' if not bad else f'BAD {bad}')
