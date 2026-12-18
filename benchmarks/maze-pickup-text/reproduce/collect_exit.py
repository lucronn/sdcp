"""Publish the bounded stair experiment's pictures and the unchanged run's room transition."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def collect(ordinary,held,public):
    rows=[json.loads(x) for x in (ordinary/'turns.jsonl').read_bytes().splitlines()]
    overrides=[json.loads(x) for x in (held/'notebook/oracle-actions.jsonl').read_bytes().splitlines()]
    assert overrides, 'The target picture was not matched'
    f=overrides[0]['frame']
    transition=next(r['floor_transition'] for r in rows if r['frame']>f and r.get('floor_transition'))
    (public/'exit-actions.json').write_text(json.dumps(dict(overrides=overrides,ordinary_transition=transition),indent=2)+'\n')
    for file in (held/'oracle-pictures').glob('*.jpg'):
        data=file.read_bytes()
        assert sha256(data).hexdigest()==file.stem
        existing=public.parent/'maze-adjacent-batteries/pictures'/file.name
        new=public/'pictures'/file.name
        if new.exists():assert new.read_bytes()==data
        elif not existing.exists():(public/'pictures'/file.name).write_bytes(data)


if __name__=='__main__':
    collect(*map(Path,sys.argv[1:]))
