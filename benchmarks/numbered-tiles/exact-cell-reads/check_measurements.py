"""Independently check timed replies against the original organizer pictures and controls."""
from hashlib import sha256
import argparse
import json
from pathlib import Path
import sys
import tarfile
from score import score

def check(study, file):
    def load(p):return json.loads(p.read_bytes())
    data=load(file);ids=load(study/'frozen.json')
    assert data['os']=='Linux' and data['pairs']==9
    assert data['parent']==ids['parent'] and data['candidate']==ids['candidate']
    assert sha256((study/'practice-source.tar.gz').read_bytes()).hexdigest()==ids['source']
    browser=study.parent/'portable-digits/browser-regular'
    sys.path.insert(0,str(browser))
    from qualify import verify_archive_positions
    assert verify_archive_positions(data['profiles'],browser.parent/'original-boards.tar.gz')
    assert data['summary']==score(data)
    with tarfile.open(browser/'debian-originals.tar.gz') as original:
        for side in (3,4):
            live='live/candidate-'+str(side)
            turns=[json.loads(line) for line in original.extractfile(live+'/turns.jsonl').read().splitlines()]
            reference=load(browser/'frozen.json')
            for turn in turns:
                key=turn['jpeg']
                assert sha256(original.extractfile(live+'/pictures/'+key+'.jpg').read()).hexdigest()==key
            for pair in data['cases'][str(side)]:
                for role,player in pair['players'].items():
                    assert player['agent']==(reference['agent'] if role=='parent' else ids['agent'])
                    for t,r in zip(turns,player['rows'],strict=True):
                        assert t['frame']==r['frame'] and t['jpeg']==r['jpeg']
                        assert r['match']==(r['action']==t['action'])
    return data['summary']

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('study',type=Path);cli.add_argument('file',type=Path)
    args=cli.parse_args();print(json.dumps(check(args.study.resolve(),args.file),indent=2))
