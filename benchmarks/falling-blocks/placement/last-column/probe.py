"""Replay the installed and trial block controllers on previously delivered pictures."""
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from difflib import unified_diff
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ARCHIVED = HERE.parent/'double-descent/initial/mac-previous.tar.xz'
BASE = HERE.parents[2]/'racing-health/visible-cap/installed.ipynb'


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    obj = importlib.util.module_from_spec(spec)
    sys.modules[name] = obj
    spec.loader.exec_module(obj)
    return obj


@contextmanager
def players():
    ids = json.loads((HERE/'builds.json').read_bytes())
    with TemporaryDirectory() as temporary:
        root=Path(temporary)
        sources=[]
        for role,book in [('installed',BASE),('candidate',HERE/'candidate.ipynb')]:
            data=book.read_bytes()
            assert sha256(data).hexdigest()==ids[role]
            cells={c['id']:''.join(c['source']) for c in json.loads(data)['cells']}
            source=cells['falling-blocks'].removeprefix('%%writefile falling_blocks.py\n')
            sources.append(source)
            assert sha256(source.encode()).hexdigest()==ids['original_module' if role=='installed' else 'candidate_module']
            (root/(role+'.py')).write_text(source)
            if role=='installed':
                first_cells=cells
                (root/'growing_trail.py').write_text(cells['growing-trail'].removeprefix('%%writefile growing_trail.py\n'))
            else:
                assert cells.keys()==first_cells.keys()
                assert all(cells[k]==first_cells[k] for k in cells if k!='falling-blocks')
        patch=''.join(unified_diff(sources[0].splitlines(True),sources[1].splitlines(True),
                                   fromfile='a/falling_blocks.py',tofile='b/falling_blocks.py',n=0)).encode()
        assert patch==(HERE/'last-column.patch').read_bytes() and sha256(patch).hexdigest()==ids['patch']
        sys.path.insert(0,str(root))
        try:
            yield module(root/'installed.py','installed_blocks'),module(root/'candidate.py','trial_blocks')
        finally:
            sys.path.remove(str(root))


def negative_cases(before, obs, key):
    original=('press_key',{'key':key})
    changes = [{'last_action':{}}, {'frame':obs.frame+4}, {'elapsed_s':0},
               {'info':dict(obs.info,grid_frames=5)}, {'held':None}, {'held':{'keys':[],'buttons':[]}}, {'held':{'keys':[key],'buttons':['left']}}]
    for field,value in [('ok',False),('replaced',True),('dropped',True),('error','refused'),('notice','late'),
                        ('frame',obs.frame-4),('received_frame',obs.frame+1),('tool','sequence')]:
        changes.append({'last_action':dict(obs.last_action,**{field:value})})
    # A reset can also remove the underlying pile; it must clear pending movement.
    for update in changes:
        driver=deepcopy(before)
        altered=SimpleNamespace(**(vars(obs)|update))
        action=driver.decide(altered)
        if 'elapsed_s' in update:
            fresh=type(driver)((driver.left,driver.right,driver.rotate,driver.down))
            assert action==fresh.decide(altered) and driver.last_request==fresh.last_request
        else:
            assert action==original,update
    last=before.last_request
    for update in [{'shape':()}, {'column':last.column+1}, {'row':last.row-2}, {'target':last.target+1},
                   {'key':'ArrowUp'}, {'pile':last.pile|{(-1,-1)}}]:
        driver=deepcopy(before)
        driver.last_request=replace(last,**update)
        assert driver.decide(obs)==original
    driver=deepcopy(before)
    assert driver.decide(obs)==('skip',{}) and driver.last_request is None
    # Different JPEG bytes with the same decoded pose exercise the normal retry.
    later=SimpleNamespace(**(vars(obs)|dict(frame=obs.frame+4,elapsed_s=obs.elapsed_s+.2,
                              image=obs.image+b'\0',last_action={'tool':'skip','ok':True})))
    assert driver.decide(later)==original
    return len(changes)+7


def content(archive):
    with tarfile.open(archive) as bundle:
        return {m.name:bundle.extractfile(m).read() for m in bundle if m.isfile()}


def probe():
    data=content(ARCHIVED)
    records=json.loads(data['pictures.json'])
    turns=[json.loads(s) for s in data['turns.jsonl'].splitlines()]
    info=records[0]['info']
    first=None
    matches=0
    changed=[]
    with players() as (base,trial):
        keys=base.block_keys(info['controls'],info['description'])
        a,b=base.BlockPlayer(keys),trial.BlockPlayer(keys)
        for packet,turn in zip(records,turns,strict=True):
            jpeg=data['pictures/'+packet['image']+'.jpg']
            assert sha256(jpeg).hexdigest()==packet['image']==turn['image_sha256']
            obs=SimpleNamespace(frame=packet['frame'],elapsed_s=packet['seconds'],image=jpeg,info=info,
                                last_action=turn['previous'],held=packet['held'])
            base_move=a.decide(obs)
            assert base_move==(turn['tool'],turn['params'])
            matches+=1
            snapshot=deepcopy(b) if first is None and b.last_request is not None else None
            trial_move=b.decide(obs)
            if base_move!=trial_move:
                changed.append(obs.frame)
                if first is None:
                    assert snapshot is not None
                    pending=snapshot.last_request
                    first=dict(frame=obs.frame,seconds=obs.elapsed_s,previous_request=pending.frame,
                               column=pending.column,target=pending.target,receipt=obs.last_action,
                               installed=base_move,trial=trial_move,
                               negative_cases=negative_cases(snapshot,obs,pending.key))
    return dict(archived_installed_moves_matched=matches,changed_requests=changed,first=first)


if __name__=='__main__':
    print(json.dumps(probe(),indent=2))
