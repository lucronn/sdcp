"""Pack the first attempt with its original controls, score pictures, and served identity."""
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory


def pack(run, out, *, extra_files=()):
    if out.exists():
        raise FileExistsError(out)
    result = json.loads((run/'practice.json').read_bytes())
    names = {'practice.json','turns.jsonl','gga_run_details.json','submission.parquet','best.jpg','best.json'}
    names.update(extra_files)
    names.update(f'opening/{f:05}.jpg' for f in result['opening_layout']['frames'])
    for pat in ('first-room-*.jpg','branch-*.jpg'):
        names.update(p.name for p in run.glob(pat))
    for life in result['maze_attempts']:
        names.update(life[k]['image'] for k in ('opening','peak','depletion') if life[k])
    startup = json.loads((run/'notebook/listening.json').read_bytes())
    agent = sha256((run/'notebook/agent.py').read_bytes()).hexdigest()
    assert startup['notebook_sha256']==result['notebook_sha256'] and agent==result['source_sha256']
    served = json.dumps({'notebook':startup['notebook_sha256'],'agent':agent}).encode()
    with TemporaryDirectory(dir=out.parent) as work:
        finished = Path(work) / 'game.tar.xz'
        with tarfile.open(finished, 'x:xz', preset=2) as archive:
            for name in sorted(names):
                archive.add(run / name, arcname=name, recursive=False)
            info = tarfile.TarInfo('served.json')
            info.size = len(served)
            archive.addfile(info, io.BytesIO(served))
        os.link(finished, out)


if __name__=='__main__':
    pack(*(Path(v) for v in sys.argv[1:]))
