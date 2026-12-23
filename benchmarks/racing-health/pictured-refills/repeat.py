"""Independently score the one additional Linux F pair."""
import argparse
import json
from pathlib import Path
import sys
from study import HERE
from pair import read

sys.path.insert(0, str(HERE.parent / 'pictured-car-center'))
from repeat_result import result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('race', type=Path)
    cli.add_argument('mac', type=Path)
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    host = read(args.race / 'host.json')
    assert host['os'] == 'Linux' and host['machine'] == 'x86_64'
    assert host['order'] == ['trial', 'release']
    measured = result(args.race, args.mac, HERE)
    dest = HERE / 'f-repeat.json'
    if args.check:
        assert read(dest) == measured
    else:
        dest.write_text(json.dumps(measured, indent=2) + '\n')
