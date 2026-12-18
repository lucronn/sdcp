"""Stage continued visual verification while a pickup message remains on screen."""
from hashlib import sha256
from pathlib import Path
import difflib
import json
import shutil
import sys


def stage(work, public):
    previous=work/'trial'; trial=work/'persistent'; trial.mkdir()
    for f in previous.iterdir():
        if f.is_file() and f.suffix in ('.py','.c','.so'):
            shutil.copy2(f,trial/f.name)
    for sub in ('tests','practice_assets'):
        shutil.copytree(previous/sub,trial/sub,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    age='                        if frame - reference > 8 * cadence:\n                            continue\n'
    old=(previous/'agent.py').read_text()
    assert old.count(age)==1
    new=old.replace(age,'')
    (trial/'agent.py').write_text(new)
    delta=difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/agent.py',tofile='b/agent.py')
    (trial/'persistent.patch').write_text(''.join(delta))
    sys.path.insert(0,str(trial))
    from build_submission import build_notebook
    encode=lambda code:(json.dumps(build_notebook(code),indent=1)+'\n').encode()
    orig=(previous/'candidate.ipynb').read_bytes()
    assert encode(old)==orig
    notebook=encode(new);(trial/'candidate.ipynb').write_bytes(notebook)
    digest=lambda a:sha256(a).hexdigest()
    f=json.loads((previous/'identity.json').read_text())
    identity=dict(selected=digest(orig),selected_agent=digest(old.encode()),candidate=digest(notebook),
                  candidate_agent=digest(new.encode()),previous_runner=f['runner'],runner=f['runner'],evidence=f['evidence'])
    (trial/'identity.json').write_text(json.dumps(identity,indent=2)+'\n')
    native=work/'persistent-linux'
    native.mkdir()
    for file in (work/'linux').glob('*.py'):shutil.copy2(file,native/file.name)
    observer=native/'maze_terrain_witness.py'
    assert observer.read_text().count(age)==1
    observer.write_text(observer.read_text().replace(age,''))
    base=json.loads((work/'linux/linux-identity.json').read_text())['files']
    hashes={p.name:digest(p.read_bytes()) for p in native.glob('*.py')}
    (native/'linux-identity.json').write_text(json.dumps(dict(previous_runner=base['practice_notebook.py'],parents=base,files=hashes),indent=2)+'\n')
    public.mkdir(exist_ok=True)
    for name in ('identity.json','persistent.patch'):shutil.copy2(trial/name,public/name)
    shutil.copy2(native/'linux-identity.json',public/'linux-identity.json')


if __name__=='__main__':
    stage(*map(Path,sys.argv[1:]))
