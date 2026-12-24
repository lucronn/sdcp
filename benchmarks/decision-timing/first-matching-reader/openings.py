"""Recheck the first eight received decisions on real game pictures in fresh participant processes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
from shutil import copyfile
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
GAMES=('river','lines','corridor')
ROLES=('release','trial')


def extract(source, out):
    out.mkdir()
    (out/'pictures').mkdir()
    packets=json.loads((source/'pictures.json').read_bytes())[:8]
    turns=(source/'turns.jsonl').read_bytes().splitlines(keepends=True)[:8]
    assert len(packets)==len(turns)==8 and packets[0]['frame']==4
    for p,t in zip(packets,turns,strict=True):
        row=json.loads(t)
        assert p['frame']==row['frame'] and p['image']==row['image_sha256']
        for key in {p['image'], *[k for _,k in p['recent']]}:
            raw=(source/'pictures'/(key+'.jpg')).read_bytes()
            assert sha256(raw).hexdigest()==key
            (out/'pictures'/(key+'.jpg')).write_bytes(raw)
    (out/'pictures.json').write_text(json.dumps(packets,separators=(',',':'))+'\n')
    (out/'turns.jsonl').write_bytes(b''.join(turns))
    copyfile(source/'practice.json',out/'practice.json')


def one(installed, kit, game):
    # Use new module paths with no participant bytecode, as in a fresh notebook
    # save. The notebook builder and files are prepared outside the decision clock.
    with TemporaryDirectory() as work:
        current=Path(work)
        for p in installed.iterdir():
            if p.suffix in ('.py','.so') and p.is_file():
                copyfile(p,current/p.name)
        sys.path.insert(0,str(HERE.parents[1]/'moving-lanes/transfer/multiple-frogs'))
        from replay import replay
        clocks=[]
        choices=[]
        result=replay(current,kit,game,decision_times=clocks,choices=choices)
        assert result['turns']==len(clocks)==8
        return dict(cpu_ms=[round(ns/1e6,4) for ns in clocks],controls=choices,
                    original_matches=result['matching'],first_difference=result['first_difference'])


def panel(release, trial, kit, cameras, pairs):
    sources={'release':release,'trial':trial}
    samples=[]
    for n in range(pairs):
        for i,name in enumerate(GAMES):
            game=cameras/name
            order=ROLES if (i+n)%2==0 else ROLES[::-1]
            for role in order:
                cmd=[sys.executable,str(Path(__file__).resolve()),'one',str(sources[role]),str(kit),str(game)]
                run=json.loads(subprocess.check_output(cmd))
                samples.append(dict(game=name,pair=n+1,role=role,**run))
    result={}
    for name in GAMES:
        rows=[r for r in samples if r['game']==name]
        first={role:median(r['cpu_ms'][0] for r in rows if r['role']==role) for role in ROLES}
        action=rows[0]['controls']
        result[name]=dict(first_turn_cpu_ms=first,saved_percent=round(100*(1-first['trial']/first['release']),2),
                          identical_controls=all(r['controls']==action for r in rows),
                          original_matches=sorted(set(r['original_matches'] for r in rows)))
    return dict(platform=platform.platform(),python=platform.python_version(),pairs_per_game=pairs,
                clock='thread CPU inside normal Agent.step; one fresh participant process per sample',
                games=result,samples=samples)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    modes=cli.add_subparsers(dest='mode',required=True)
    for name,paths in [('extract',('source','out')),('one',('installed','kit','game')),
                       ('panel',('release','trial','kit','cameras'))]:
        sub=modes.add_parser(name)
        for path in paths: sub.add_argument(path,type=Path)
        if name=='panel': sub.add_argument('--pairs',type=int,default=6)
    args=cli.parse_args()
    if args.mode=='extract': extract(args.source,args.out)
    if args.mode=='one': print(json.dumps(one(args.installed,args.kit,args.game)))
    if args.mode=='panel': print(json.dumps(panel(args.release,args.trial,args.kit,args.cameras,args.pairs),indent=2))
