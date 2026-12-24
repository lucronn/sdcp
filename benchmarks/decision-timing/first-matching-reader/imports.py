"""Observe which installed participant modules load while configuring the first real brief."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from openings import GAMES, HERE, one


def inspection(source,kit,camera):
    before=None
    seen=None
    def observe(call,event,arg):
        nonlocal before,seen
        if seen is not None or call.f_code.co_qualname!='UnfamiliarGame.configure':
            return
        if event=='call':
            before=set(sys.modules)
        if event=='return' and before is not None:
            folder=Path(call.f_code.co_filename).parent
            seen=[]
            for name in sorted(set(sys.modules)-before):
                filename=getattr(sys.modules[name],'__file__',None)
                if filename and Path(filename).parent==folder:
                    seen.append(name)
    sys.setprofile(observe)
    try:
        run=one(source,kit,camera)
    finally:
        sys.setprofile(None)
    if seen is None: raise ValueError('No new participant brief was configured')
    return dict(imported_participant_modules=seen,first_control=run['controls'][0])


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    modes=cli.add_subparsers(dest='mode',required=True)
    for mode,fields in [('one',('source','kit','camera')),('panel',('release','trial','kit','cameras'))]:
        sub=modes.add_parser(mode)
        for field in fields: sub.add_argument(field,type=Path)
    a=cli.parse_args()
    if a.mode=='one':
        value=inspection(a.source,a.kit,a.camera)
    else:
        value={}
        for game in GAMES:
            value[game]={}
            for role in ('release','trial'):
                args=[sys.executable,str(HERE/'imports.py'),'one',str(getattr(a,role)),str(a.kit),str(a.cameras/game)]
                value[game][role]=json.loads(subprocess.check_output(args))
    print(json.dumps(value,indent=2))
