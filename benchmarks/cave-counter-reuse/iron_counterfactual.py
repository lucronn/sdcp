"""Offline diagnostic on reviewed frames. This code never supplies readings to a live policy."""
import gzip,json,sys,tarfile
from hashlib import sha256
from pathlib import Path
from measure import notebook, observations

def compare(root,public):
    helpers=root/'control/notebook'
    sys.path[:0]=[str(helpers),str(root/'official')]
    import jpeg_rows
    assert jpeg_rows._decoder() is not None
    with tarfile.open(public/'iron-pictures.tar.xz') as data:
        reviewed={int(Path(m.name).stem) for m in data}
    frozen=json.loads((public/'frozen.json').read_text())
    module=notebook('diagnostic_policy',root/'trial.ipynb',frozen['trial'],helpers)
    sequence=observations(root/'mac-before',root/'official')
    original=json.loads(gzip.decompress((public/'mac/calls.json.gz').read_bytes()))['actions']
    policy=module.Agent()
    read=policy.cave.read_balances
    replaced=[]
    def known_iron(image):
        result=read(image)
        if obs.frame in reviewed:
            assert result is not None and result[1]==19
            replaced.append(obs.frame)
            return (result[0],13,result[2])
        return result
    policy.cave.read_balances=known_iron
    changed=[]
    controls=[]
    for (obs,_),base in zip(sequence,original,strict=True):
        assert obs.frame==base['frame']
        result=policy.step(obs,[])
        controls.append([obs.frame,result.tool,result.params])
        if [result.tool,result.params]!=base['base']:
            changed.append(dict(frame=obs.frame,previous=base['base'],diagnostic=[result.tool,result.params]))
    raw=json.dumps(controls,sort_keys=True,separators=(',',':')).encode()
    return dict(confirmed_prints=len(reviewed),actual_balance_reads=replaced,moves_compared=len(original),
                control_sha256=sha256(raw).hexdigest(),changed=changed)

if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),indent=2))
