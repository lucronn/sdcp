"""Build each entrant on this host, materialize its native helpers, and run the normal suite."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from build import build

ACTIVE = 'f19c42c1d3eff8984ef680569f0da0e6548f3e8a57d96862e923ef924764d734'
EXPECTED = {'two':'cec6567da3bb12ab7e2bc3113ac48a00bb1bf5a7d78cf19af5b86eb02c5e6210',
            'three':'b76bfebddafea722216fa3936144957c9f6bf9de61d46a486ce57e973400850a'}

def digest(p):
    return sha256(p.read_bytes()).hexdigest()

def verify(project, kit, resultdir, host):
    study = project/'runs/maze-bank-stairs-20261220/nearby-flower/exact-reader'
    original = study/'built/candidate.ipynb'
    source = json.loads((study/'built/identity.json').read_text())
    registry = project/'runs/verified-notebooks/current.ipynb'
    assert digest(registry)==ACTIVE and registry.resolve().name==ACTIVE+'.ipynb'
    suite_source = study/'built/candidate-project' if host=='linux' else project
    result = {}
    for horizon, label in ((2,'two'),(3,'three')):
        outfile=resultdir/f'{host}-{label}-suite.txt'
        with TemporaryDirectory(prefix='maze-exit-suite-') as work, outfile.open('w') as log:
            folder = Path(work)
            book=folder/'candidate.ipynb'
            def execute(*args):
                subprocess.run([sys.executable, *args],check=True,stdout=log,stderr=subprocess.STDOUT)
            execute(project/'build_submission.py',folder/'active.ipynb')
            checkout_build = digest(folder/'active.ipynb')
            ids=build(original,book,horizon)
            assert ids['candidate']==EXPECTED[label]
            candidate_sources={**source['candidate_sources'],'agent.py':ids['agent_sha256']}
            (folder/'identity.json').write_text(json.dumps(dict(candidate_sources=candidate_sources)))
            execute(study/'tools/extract_runtime.py',book,folder/'trial',ids['candidate'])
            execute(study/'tools/suite.py',suite_source,kit,folder)
            execute(folder/'candidate-project/build_submission.py',folder/'normal.ipynb')
            assert (folder/'normal.ipynb').read_bytes()==book.read_bytes()
            log.flush()
            text=outfile.read_text()
            counts=re.findall(r'^Ran (\d+) tests? in ',text,re.MULTILINE)
            assert len(counts)==1 and re.search(r'^OK$',text,re.MULTILINE)
            assert digest(registry)==ACTIVE
            result[label] = {**ids,'active':ACTIVE,'practice_checkout_build':checkout_build,
                             'suite_source':str(suite_source.relative_to(project)),'ordinary_builder_matches':True,
                             'native_helpers':len(list((folder/'trial').glob('*.so'))),
                             'tests':int(counts[0]),'suite_log':outfile.name}
            assert result[label]['native_helpers']==6
    (resultdir/f'{host}-checks.json').write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':
    verify(*(Path(a).resolve() for a in sys.argv[1:4]),sys.argv[4])
