"""Check January's two opening cameras and compare the timer-free field with the earlier six."""
from argparse import ArgumentParser
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'passage-closures'))
from transfer_openings import inspect_opening


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('january_previous',type=Path)
    cli.add_argument('january_trial',type=Path)
    cli.add_argument('earlier',nargs='+',metavar='LABEL=CAMERA_DIR')
    a=cli.parse_args()
    courts={name:Path(path) for name,path in (item.split('=',1) for item in a.earlier)}
    courts['January trial']=a.january_trial
    print(json.dumps({name:inspect_opening(path,a.january_previous,label='january')
                      for name,path in courts.items()},indent=2))
