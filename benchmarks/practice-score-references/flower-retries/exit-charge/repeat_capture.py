"""Play a fresh practice prefix and retain the requested already-observed frames for comparison."""
import argparse
from datetime import date
from pathlib import Path
import sys


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('source','notebook','output','official'):
        parser.add_argument(key,type=Path)
    parser.add_argument('--frames',nargs='+',type=int,required=True)
    parser.add_argument('--practice-date',type=date.fromisoformat,required=True)
    parser.add_argument('--minutes',type=float,required=True)
    parser.set_defaults(games='blarglike',reuse_tool_catalog=True,hash_frames=True,maze_motion=True,link_opening_frames=True)
    args=parser.parse_args()
    dest=args.output.resolve()/'witness'
    sys.path.insert(0,str(args.source.resolve()))
    import practice_notebook as practice
    original=practice.Observations.record
    def photograph(witness,ledger,packet,reply,elapsed):
        original(witness,ledger,packet,reply,elapsed)
        if packet['frame'] in args.frames:
            dest.mkdir(exist_ok=True)
            (dest/f"{packet['frame']:05d}.jpg").write_bytes(packet['image'])
    practice.Observations.record=photograph
    try:
        with practice.official_dataset(args.official.resolve()) as kit:
            practice.practice(args,kit)
    finally:
        practice.Observations.record=original
