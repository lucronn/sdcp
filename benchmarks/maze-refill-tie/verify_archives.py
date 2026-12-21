"""Read the seven published game histories with the frozen notebook and the public organizer kit."""
import argparse
from hashlib import sha256
from importlib.util import module_from_spec,spec_from_file_location
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent

def verify(study,public,source,kit):
    baseline=public/'benchmarks/maze-last-return/verify.py'
    spec=spec_from_file_location('published_maze_history',baseline)
    history=module_from_spec(spec)
    spec.loader.exec_module(history)
    expected=json.loads((study/'archives.json').read_bytes())
    identity=json.loads((study/'identity.json').read_bytes())
    assert len(expected)==7
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        book=root/'refill.ipynb'
        subprocess.run([sys.executable,'build_submission.py',book],cwd=source,check=True)
        assert sha256(book.read_bytes()).hexdigest()==identity['candidate']
        for name,registered in expected.items():
            agent=history.REPLAY['LOAD_PLAYER'](book,kit,source)
            with history.observations(name,root) as game:
                result=history.REPLAY['replay_decisions'](agent,identity['candidate'],game,kit,11996,
                        junction=3324 if name=='october' else None,optical_opening=True,measure_images=True)
            assert result==registered['comparison'],(name,result,registered)
            print(name,result['status'],result['matching_turns'],flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sdk',type=Path,required=True)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--study',type=Path,default=HERE)
    parser.add_argument('--public',type=Path,default=HERE.parents[1])
    args=parser.parse_args()
    verify(args.study.resolve(),args.public.resolve(),args.source.resolve(),args.sdk.resolve())
