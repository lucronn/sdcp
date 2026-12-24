"""Download the two actual notebook releases, then reproduce all tactical choices."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen

from continuations import validate
from extra_boards import SEEDS
from grade import grade
from referee import sample

HERE=Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def extracted(root,pins,role):
    pin=pins[role]
    url='https://github.com/lucronn/sdcp/releases/download/'+pin['release']+'/sdcp-contest.ipynb'
    with urlopen(Request(url,headers={'User-Agent':'SDCP-disc-verification'}),timeout=60) as response:
        data=response.read()
    assert sha256(data).hexdigest()==pin['notebook']
    cell,=[c for c in json.loads(data)['cells'] if c.get('id')=='column-game']
    command,source=''.join(cell['source']).split('\n',1)
    assert command=='%%writefile column_game.py'
    folder=root/role
    folder.mkdir()
    (folder/'column_game.py').write_text(source)
    return folder


def verify():
    pins=read(HERE/'releases.json')
    extra={r['seed']:r for r in read(HERE/'extra.json')}
    seen=set()
    result=dict(positions=0,previous_optimal=0,revised_optimal=0)
    with TemporaryDirectory() as tmp:
        release,trial=[extracted(Path(tmp),pins,k) for k in ('release','trial')]
        for seed in (2026122404,*SEEDS):
            cases=json.loads(json.dumps(sample(seed)))
            for case in cases['cases']:
                key=tuple(case['board'])
                assert key not in seen
                seen.add(key)
            checked=grade(cases,release,trial)
            second=validate(cases,checked)
            assert second['verified_positions']==checked['count']
            if seed==2026122404:
                assert cases==read(HERE/'positions.json') and second==read(HERE/'proofs.json')
                past=read(HERE/'tactics.json')
                for a,b in zip(checked['rows'],past['rows'],strict=True):
                    assert a['best']==b['best']
                    for key in ('released','trial'):
                        assert (a[key]['column'],a[key]['value'])==(b[key]['column'],b[key]['value'])
            else:
                audit=extra[seed]
                assert checked['released']['optimal']==audit['released'] and checked['trial']['optimal']==audit['trial']
                assert checked['worse']==audit['worse']
                assert [r['index'] for r in audit['changes']]==checked['improved']+checked['worse']
                for change in audit['changes']:
                    i=change['index']
                    assert cases['cases'][i]['board']==change['board']
                    for key in ('released','trial'):
                        actual,expected=checked['rows'][i][key],change['choices'][key]
                        assert (actual['column'],actual['value'])==(expected['column'],expected['value'])
            result['positions']+=checked['count']
            result['previous_optimal']+=checked['released']['optimal']
            result['revised_optimal']+=checked['trial']['optimal']
    return result


if __name__=='__main__':
    result=verify()
    if len(sys.argv)>1:Path(sys.argv[1]).write_text(json.dumps(result,indent=2)+'\n')
    print(result)
