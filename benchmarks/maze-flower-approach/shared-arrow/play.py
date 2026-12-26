"""Run one frozen Blarglike notebook and keep the original decision pictures."""
from argparse import ArgumentParser, Namespace
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
CASES = {'july': ('2026-07-23', 30), 'april': ('2032-04-09', 45),
         'october': ('2033-10-17', 45)}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('case', choices=CASES)
    parser.add_argument('player', choices=('parent', 'trial'))
    for name in ('package', 'kit', 'output'):
        parser.add_argument(name, type=lambda value: Path(value).resolve())
    args = parser.parse_args()
    when, seconds = CASES[args.case]
    hashes = (json.loads((HERE/'release.json').read_text()) if args.player == 'parent' else
              json.loads((HERE/'builds.json').read_text())['trial'])
    book = args.package/'sdcp-contest.ipynb'
    if sha256(book.read_bytes()).hexdigest() != hashes['notebook']:
        raise ValueError('Unexpected notebook')
    sys.path[:0] = [str(args.package/'installed'), str(args.kit)]
    from practice_notebook import Observations, official_dataset, practice

    original = Observations.record
    def record(self, log, packet, reply, elapsed_ms):
        original(self, log, packet, reply, elapsed_ms)
        if packet['elapsed_s'] > 12:
            folder = self.folder/'later'
            folder.mkdir(exist_ok=True)
            (folder/f"{packet['frame']:05d}.jpg").write_bytes(packet['image'])

    Observations.record = record
    options = Namespace(games='blarglike', minutes=seconds/60, notebook=book, output=args.output,
                        practice_date=date.fromisoformat(when), hash_frames=True,
                        maze_motion=True, reuse_tool_catalog=True)
    with official_dataset(args.kit) as official:
        practice(options, official)


if __name__ == '__main__':
    main()
