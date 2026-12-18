"""Publish a qualified notebook and its matching observer under the local registry lock."""
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


def read(path):
    return json.loads(path.read_bytes())


def digest(data):
    return sha256(data).hexdigest()


def select(project, stage, payload, evidence, practice, host):
    assert host in ('mac','linux')
    frozen=read(evidence/'identity.json')
    linux=read(evidence/'linux-identity.json')
    study=read(evidence/'results.json')
    suites=read(evidence/'suites.json')
    assert study['qualified'] and suites[host]['exit']==0 and suites[host]['count']>0
    assert suites[host]['source']==frozen['candidate_agent']
    assert len(study['archived_pickups'])==3 and study['games']['march']['trial']['agent_corrections']>0
    if 'standing' in study:
        episode=study['standing']
        assert episode['newly_corrected'] and episode['identical_before']<episode['first']
        assert episode['restored']>episode['newly_corrected'][-1]
    for pair in study['games'].values():
        assert pair['trial']['peak']>=pair['selected']['peak'] and not pair['trial']['receipt_errors']
    notebook=payload.read_bytes()
    assert digest(notebook)==frozen['candidate']
    first=''.join(json.loads(notebook)['cells'][0]['source'])
    assert first.startswith('%%writefile agent.py\n')
    source=first.split('\n',1)[1].encode()
    assert digest(source)==frozen['candidate_agent']
    run=read(practice/'practice.json')
    assert (run['notebook_sha256'],run['source_sha256'])==(digest(notebook),digest(source))
    assert digest((practice/'notebook/agent.py').read_bytes())==digest(source)
    assert run['game_s']>=45 and run['wall_capped_s'] is None and not any(run[k] for k in ('agent_errors','refused','dropped'))
    rows=[json.loads(line) for line in (practice/'turns.jsonl').read_bytes().splitlines()]
    assert len(rows)==run['steps'] and any(r.get('terrain_corrections') for r in rows)
    assert all(row['maze_tiles'][c['index']]=='.' for row in rows for c in row.get('terrain_corrections',[]))
    photos=[p for row in rows for p in row.get('terrain_pictures',[])]
    assert {p['role'] for p in photos}=={'before','covered','floor_again'}
    for p in photos:
        assert digest((practice/'terrain-pictures'/(p['sha256']+'.jpg')).read_bytes())==p['sha256']
    if host=='mac':
        files={'agent.py':source,'practice_notebook.py':(stage/'practice_notebook.py').read_bytes(),
               'maze_terrain_evidence.py':(stage/'maze_terrain_evidence.py').read_bytes()}
        parents={'agent.py':frozen['selected_agent'],'practice_notebook.py':frozen['previous_runner']}
        assert digest(files['practice_notebook.py'])==frozen['runner']
        assert digest(files['maze_terrain_evidence.py'])==frozen['evidence']
    else:
        files={name:(stage/name).read_bytes() for name in linux['files']}
        assert {k:digest(data) for k,data in files.items()}==linux['files']
        parents=dict(linux.get('parents',{}))
        parents['practice_notebook.py']=linux['previous_runner']
    reg=project/'runs/verified-notebooks'
    current=reg/'current.ipynb'
    relative=Path('by-sha256')/(digest(notebook)+'.ipynb')
    with (reg/'.qualify.lock').open('a') as lock, TemporaryDirectory(dir=reg) as tmp:
        fcntl.flock(lock,fcntl.LOCK_EX)
        work=Path(tmp)
        assert current.is_symlink() and current.readlink().parent==relative.parent
        assert digest(current.read_bytes()) in (frozen['selected'],frozen['candidate'])
        target=reg/relative
        if not target.exists():
            (work/'new.ipynb').write_bytes(notebook)
            os.replace(work/'new.ipynb',target)
        assert digest(target.read_bytes())==frozen['candidate']
        backups={}
        for name,data in files.items():
            dest=project/name
            assert not dest.is_symlink()
            previous=dest.read_bytes() if dest.is_file() else None
            assert (None if previous is None else digest(previous)) in (parents.get(name),digest(data))
            if previous is not None:
                backup=work/(name+'.old')
                backup.write_bytes(previous)
                backup.chmod(dest.stat().st_mode & 0o777)
                backups[name]=backup
            prepared=work/name
            prepared.write_bytes(data)
            prepared.chmod(0o644 if previous is None else dest.stat().st_mode & 0o777)
        receipt=dict(host=host,notebook=frozen['candidate'],source=frozen['candidate_agent'],
                     files={n:digest(d) for n,d in files.items()},observed_decisions=len(rows),
                     observed_terrain_corrections=sum(len(r.get('terrain_corrections',[])) for r in rows),
                     tests=suites[host]['count'])
        dest=reg/'qualifications'/frozen['candidate']
        dest.mkdir(parents=True,exist_ok=True)
        (work/'receipt').write_text(json.dumps(receipt,indent=2)+'\n')
        (work/'current').symlink_to(relative)
        changed=[]
        try:
            for name in files:
                os.replace(work/name,project/name)
                changed.append(name)
            os.replace(work/'receipt',dest/('maze-pickup-text-'+host+'.json'))
            os.replace(work/'current',current)
        except BaseException:
            for name in reversed(changed):
                if name in backups: os.replace(backups[name],project/name)
                else: (project/name).unlink()
            raise
        assert digest(current.read_bytes())==frozen['candidate']
        return receipt


if __name__=='__main__':
    print(json.dumps(select(*map(Path,sys.argv[1:6]),sys.argv[6]),indent=2))
