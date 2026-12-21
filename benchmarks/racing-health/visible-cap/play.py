"""Run the unmodified stock game and retain the public observations for replay."""
import argparse
import os
from datetime import date
import json
from pathlib import Path
import sys
from types import SimpleNamespace

from race_packets import Recorder

def play(args):
    sys.path.insert(0, str(args.project))
    import practice_notebook as practice
    with practice.official_dataset(args.official) as kit:
        sys.path.insert(0,str(kit))
        os.environ.update(GGA_ROOT=str(kit), GGA_HEADLESS='1', GGA_GAMES='off_line', GGA_MINUTES=str(args.seconds/60))
        from kaggle_evaluation import gga_gateway
        original = gga_gateway.GGAGateway._observation_request
        recording = Recorder()
        def observed(gateway, packet, tools):
            recording.observe(packet, tools)
            return original(gateway,packet,tools)
        gga_gateway.GGAGateway._observation_request = observed
        try:
            practice.practice(SimpleNamespace(games='off_line', minutes=args.seconds/60,
                notebook=args.notebook, output=args.output, practice_date=date.fromisoformat(args.day),
                practice_seed_salt=args.salt, hash_frames=True, reuse_tool_catalog=True),kit)
        finally:
            gga_gateway.GGAGateway._observation_request = original
            if args.output.is_dir():
                folder=args.output/'pictures'
                folder.mkdir()
                for digest,data in recording.pictures.items():(folder/(digest+'.jpg')).write_bytes(data)
                with (args.output/'packets.jsonl').open('x') as out:
                    for row in recording.rows:print(json.dumps(row,separators=(',',':')),file=out)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('project','official','notebook','output'):
        parser.add_argument(name,type=lambda p:Path(p).resolve())
    parser.add_argument('--seconds',type=int,default=90)
    parser.add_argument('--day',default='2026-11-03')
    parser.add_argument('--salt')
    play(parser.parse_args())
