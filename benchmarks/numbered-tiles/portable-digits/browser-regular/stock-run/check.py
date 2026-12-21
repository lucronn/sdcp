"""Verify the stock organizer's original save files, notebook identity and four game clocks."""
import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path
import runpy
import tarfile
from tempfile import TemporaryDirectory

def read(path):
    return json.loads(path.read_bytes())

def verify(study, repo):
    selection=read(study.parent/'results.json')['selection']
    ids=read(study.parent/'frozen.json')
    delivery=read(study.parent/'delivery/relay.json')
    inputs=read(study/'staged.json')['inputs']
    assert selection['selected'] and selection['after']==ids['candidate']==inputs['current.ipynb']==delivery['notebook']
    assert inputs['generalist-gaming-agent.zip']==delivery['organizer_zip']
    kit=repo/'benchmarks/submission-output/public-roster/owned-reader/arm-linux/full/kit.json'
    assert inputs['rehearse.py']==read(kit)['rehearse.py']
    raw=study/'linux-originals.tar.gz'
    assert hashlib.sha256(raw.read_bytes()).hexdigest()==read(study/'finished.json')['archive']
    health=read(study/'environment.json')
    assert health['arch']=='aarch64' and health['cpus']==6
    samples=[json.loads(row) for row in (study/'power.jsonl').read_bytes().splitlines()]
    stamps=[datetime.fromisoformat(x['utc']).timestamp() for x in samples]
    gaps=[b-a for a,b in zip(stamps,stamps[1:])]
    assert samples and all(gap>0 for gap in gaps)
    power=dict(samples=len(samples),all_ac=all(s['source']=='AC Power' for s in samples),largest_gap_s=round(max(gaps,default=0),2))
    with TemporaryDirectory() as tmp,tarfile.open(raw) as archive:
        root=Path(tmp)
        archive.extractall(root,filter='data')
        assert read(root/'stage.json')==read(study/'staged.json')
        status=read(root/'exit.json')['exit_code']
        assert status==read(study/'finished.json')['exit_code']
        proof=root/'proof-full'
        if status:
            return dict(notebook=ids['candidate'],exit_code=status,qualified=False,power=power,retained_files=sorted(str(p.relative_to(root)) for p in root.rglob('*') if p.is_file()))
        assert read(root/'launch-full.json')==read(proof/'launch.json')
        api=runpy.run_path(str(repo/'benchmarks/card-pairs/linux-release/check_stock.py'))
        release=dict(candidate=ids['candidate'],agent=ids['agent'],native_helpers=delivery['compiled_helpers'])
        build=dict(notebook=ids['candidate'],organizer=delivery['organizer_zip'],python=health['python'],kernel=health['kernel'])
        result=api['verify_stock_files'](proof,repo,release,build)
        launch=read(proof/'launch.json')
        first=datetime.fromisoformat(launch['started_utc']).timestamp()
        power['first_sample_minus_launch_s']=round(stamps[0]-first,2)
        power['last_sample_minus_expected_finish_s']=round(stamps[-1]-first-launch['wall_s'],2)
        power['covers_run']=power['all_ac'] and power['largest_gap_s']<=75 and abs(power['first_sample_minus_launch_s'])<=75 and abs(power['last_sample_minus_expected_finish_s'])<=75
        return dict(notebook=ids['candidate'],exit_code=status,power=power,qualified=result['full']['qualified'],save_outputs=result['saves'],stock=result['full'])

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('study',type=Path);cli.add_argument('repo',type=Path)
    args=cli.parse_args();result=verify(args.study.resolve(),args.repo.resolve())
    assert result==read(args.study/'results.json')
    print(json.dumps(result,indent=2))
