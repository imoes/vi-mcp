"""Recount predictions and resolve addresses in a temporary VI only."""
import json
from tempfile import TemporaryDirectory
from pathlib import Path
from vi_mcp import memory
from vi_mcp.vil import parse
from balanced import te, root, objects, report
from induce import address

with TemporaryDirectory() as tmp:
    memory.open_db(Path(tmp)/'roles.db')
    try:
        table = {}
        for j,x in enumerate(reversed(objects)):
            tags = parse(address(x)).filter.split()
            table[x] = memory.new_object('insight',f'Synthetic row {j}',tags,{}).id
        for x in objects:
            hits = memory.recall(parse(address(x)).filter)
            assert [o.id for _,o,_ in hits] == [table[x]], (x,len(hits))
        print('144/144 exact VI addresses')
        for k,r in json.loads((root/'balanced.json').read_text()).items():
            pred = [tuple(a) if a is not None else None for a in r['predicted']]
            expected = [sum(a==x for a,(_,x,j) in zip(pred,te) if j==i) for i in range(5)]
            assert r['by_template']==expected and sum(expected[1:4])==r['new']
            print(k,expected)
    finally:
        memory.close_db()
