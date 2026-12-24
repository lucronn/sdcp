"""Compare the repeat with the original April cameras, including every shared control and frame."""
import argparse
import json
from pathlib import Path
import sys

from score_panel import records, score_course, shared


def compare(root, reader=None):
    result = score_course('april',root/'april-repeat',reader)
    repeated = {}
    for role in ('release','trial'):
        original_moves = records(root/'april/cameras'/role)
        repeat_moves = records(root/'april-repeat/cameras'/role)
        frames = shared(original_moves[0],repeat_moves[0])
        controls = shared(original_moves[1],repeat_moves[1])
        repeated[role] = dict(pictures=frames, controls=controls,
                              new_decisions=sorted(repeat_moves[1].keys()-original_moves[1].keys()),
                              new_pictures=sorted(repeat_moves[0].keys()-original_moves[0].keys()))
    result['against_first_attempt'] = repeated
    return result


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('--native-source',type=Path)
    args=cli.parse_args()
    reader=None
    if args.native_source:
        sys.path.insert(0,str(args.native_source.resolve()))
        from jpeg_rows import read_rows
        reader=read_rows
    print(json.dumps(compare(args.root,reader),indent=2))
