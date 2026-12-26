import pytest
from research.vi_candidates.qwen.replay import prepare, replay
from research.vi_candidates.qwen.select_four import decode, conservative, request
from research.vi_candidates.qwen.score import paired


def test_local_numbers_and_filtered_pages():
    original = [('private',0),('a',1),('a',2),('b',3),('c',4),('d',5)]
    extra = [('b',3),('e',6)]
    allowed = {i:f'snippet-{i}' for i in range(1,7)}

    _, prompt, grammar = prepare('query', original, extra, extra, allowed)
    assert 'private' not in prompt and 'snippet-2' not in prompt
    assert 'snippet-6' in prompt and '"05"' in grammar and '"06"' not in grammar
    recorded = {'choices':[{'finish_reason':'stop','message':{'content':'05 02 01 04'}}],
                'usage':{'prompt_tokens':200}}
    row = replay('query', original, extra, extra, allowed, recorded)
    recorded['choices'][0]['finish_reason'] = 'length'
    with pytest.raises(ValueError):
        replay('query', original, extra, extra, allowed, recorded)
    assert row['selected'] == ['e','b','a','d']
    assert row['keep3'] == ['a','b','c','e']
    assert not row['repaired']


def test_duplicates_and_bounds():
    picks, repaired = decode('04 04 01 01',4)
    assert repaired and picks == [3,0,1,2]
    assert conservative(picks) == [0,1,2,3]
    for s in ['00 01 02 03','01 02 03 05','01 02','01 02 03 04 extra']:
        with pytest.raises(ValueError):
            decode(s,4)
    for n in [3,61]:
        with pytest.raises(ValueError):
            request('query',['test']*n)


def test_paired_target_clusters():
    win = dict(baseline=9,selected=1,group=1)
    loss = dict(baseline=1,selected=7,group=1)
    assert paired([win,win],'selected',4)['p'] == 1
    assert paired([win,dict(win,group=2)],'selected',4)['p'] == .5
    assert paired([win,loss],'selected',4) == dict(wins=1, losses=1, p=1)
