"""Verify the five Linux pictures and the participant's matching offline moves on both hosts."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
import tarfile


def check(root):
    bench=root.parent
    data=json.loads(gzip.decompress((root/'timings.json.gz').read_bytes()))
    for p,digest in data['scripts'].items():
        assert sha256((root/p).read_bytes()).hexdigest()==digest
    archive=json.loads(gzip.decompress((bench/'linux-circuit.json.gz').read_bytes()))
    turns=archive['games']['blarglike']['turns'][:5]
    frames=list(range(4,21,4))
    assert [r['frame'] for r in turns]==frames
    fields=json.loads((root/'recorded-fields.json').read_text())
    with tarfile.open(bench/'maze-opening.tar.gz') as pictures:
        for t,f,m in zip(turns,frames,fields,strict=True):
            assert (m['frame'],m['seconds'],m['previous'])==(f,t['seconds'],t['previous'])
            assert m['grid_frames']==4
            assert sha256(pictures.extractfile(str(f)+'.jpg').read()).hexdigest()==t['sha256']==m['image_sha256']
    basis=None
    results={}
    for host in ('mac','linux'):
        reader=data['hosts'][host]['reader']
        navigator=data['hosts'][host]['navigator']
        assert len(reader)==6 and len(navigator)==5
        for i,run in enumerate(reader):
            assert run['source']==archive['agent']
            parsed=[]
            for row,t in zip(run['rows'],turns,strict=True):
                assert (row['frame'],row['image'])==(t['frame'],t['sha256']) and row['cpu_ns']>0
                if i:
                    assert set(row['stages'])=={'read_rgb_source','normalize','read_tiles','read_hud'}
                    assert 0<sum(row['stages'].values())<=row['cpu_ns']
                else:assert not row['stages']
                parsed.append((row['cells'],row['hud']))
            if basis is None:basis=parsed
            assert parsed==basis
        for run in navigator:
            for row,t in zip(run,turns,strict=True):
                assert (row['frame'],row['image'],row['action'])==(t['frame'],t['sha256'],t['action'])
                assert row['scene_cpu_ns']>0 and row['remainder_cpu_ns']>=0
                assert row['navigator_cpu_ns']==row['scene_cpu_ns']+row['remainder_cpu_ns']
        fifth=[r[-1] for r in navigator]
        results[host]=dict(fifth_navigator_cpu_ns=[r['navigator_cpu_ns'] for r in fifth],
                           fifth_median_ns={k:median(r[k] for r in fifth) for k in (
                               'navigator_cpu_ns','scene_cpu_ns','remainder_cpu_ns')},
                           separate_reader_median_ns={k:median(r['rows'][-1]['stages'][k] for r in reader[1:])
                                                      for k in reader[1]['rows'][-1]['stages']})
    return results


if __name__=='__main__':
    root=Path(__file__).resolve().parent
    result=check(root)
    path=root/'results.json'
    if sys.argv[1:]==['--write']:path.write_text(json.dumps(result,indent=2)+'\n')
    else:assert result==json.loads(path.read_text())
    print({h:round(v['fifth_median_ns']['navigator_cpu_ns']/1e6,3) for h,v in result.items()})
