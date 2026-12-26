"""Offline regression checks using the VI object dialect in disposable SQLite."""
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from vi_mcp import memory, logic
from roles import FIELDS, candidates, compile_rule, features, fit, promote, symbols

def check_objects(rule):
    if rule not in candidates():
        raise ValueError('bad predicate')
    expected=set()
    for j, bits in enumerate(product((0,1), repeat=len(rule))):
        tags=['topic:lookup',f'slot:s{j}']+[f'{k}:yes' for k,b in zip(rule,bits) if b]
        memory.new_object('insight',f'Synthetic feature row {j}',tags,{})
        if all(bits):
            expected.add(f'selected("s{j}")')
    source='selected(S) <= (O in objects("topic:lookup")) & (O.slot == S)'
    source+=''.join(f' & (O.{k} == "yes")' for k in rule)
    result=logic.check(source)
    assert result['evidenz']=='inferred' and result['vollstaendig']
    assert expected=={s for s in result['folgerungen'] if s.startswith('selected(')}
    print('object rule checked',source)

if __name__=='__main__':
    with TemporaryDirectory() as d:
        memory.open_db(Path(d)/'offline.db')
        try:
            flags=[frozenset(k for k,b in zip(FIELDS,bits) if b)
                   for bits in product((0,1),repeat=len(FIELDS))]
            for rule in candidates():
                assert compile_rule(rule)(flags)==promote(flags,rule)
            check_objects(('coverage','title'))
            from research.vi_roles.preview import previewer
            from types import SimpleNamespace
            run=previewer()
            hits=[SimpleNamespace(id=i,text=s,hashtags=[]) for i,s in enumerate(["alpha","beta","gamma","delta","beta"])]
            assert [o.id for o in run("beta",hits)]==[1,0,2,3,4]
            assert run("beta",[])==[]
            assert run("",hits)==hits
            assert [o.id for o in run("beta",hits,lambda o:o.text)]==[1,0,2,3,4]
            assert fit([])==()
            assert not features('',symbols('foo',[]))
            assert {'entity','action','context'} <= features(
                'Projekt Alpha prüfen Entwicklung',symbols('Status von Alpha',['project:alpha','area:entwicklung']))
            assert promote([frozenset(),frozenset()],('entity',))==[0,1]
            print(len(candidates()),'policies over',len(flags),'feature patterns verified')
        finally:
            memory.close_db()
