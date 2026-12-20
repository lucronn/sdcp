"""Keep the original organizer outputs and the pictures used by the public check."""
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import tarfile


def pack(run, output):
    practice = json.loads((run/'practice.json').read_bytes())
    names = {'practice.json','turns.jsonl','gga_run_details.json','submission.parquet',
             'best.jpg','best.json','last-hud.jpg','last-hud.json'}
    names.update(f'opening/{f:05d}.jpg' for f in practice['opening_layout']['frames'])
    names.update(p.name for p in run.glob('branch-*.jpg'))
    for life in practice['maze_attempts']:
        for k in ('opening','peak','depletion'):
            if life.get(k):
                names.add(life[k]['image'])
    runtime = json.loads((run/'notebook/listening.json').read_bytes())
    agent = sha256((run/'notebook/agent.py').read_bytes()).hexdigest()
    assert runtime['notebook_sha256'] == practice['notebook_sha256']
    assert agent == practice['source_sha256']
    with tarfile.open(output, 'w:xz', preset=3) as tape:
        for name in sorted(names):
            tape.add(run/name, arcname=name, recursive=False)
        served = json.dumps(dict(notebook=runtime['notebook_sha256'],agent=agent)).encode()
        info = tarfile.TarInfo('served.json')
        info.size = len(served)
        tape.addfile(info,io.BytesIO(served))


if __name__=='__main__':
    pack(*(Path(p) for p in sys.argv[1:]))
