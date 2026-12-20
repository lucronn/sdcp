"""Play the external falling-block board through the organizer and retain every delivered picture."""
import argparse
from datetime import date
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace


def play(args):
    sys.path.insert(0, str(args.project))
    import practice_notebook as runner
    sys.path.insert(0, str(args.kit))
    game = 'field_turns'
    os.environ.update(GGA_ROOT=str(args.kit), GGA_HEADLESS='1', GGA_GAMES=game, GGA_MINUTES='3')
    from kaggle_evaluation import gga_gateway
    original = gga_gateway.GGAGateway._observation_request
    images, records = {}, []

    def store(data):
        data = bytes(data)
        digest = sha256(data).hexdigest()
        images.setdefault(digest, data)
        return digest

    def observe(gateway, packet, tools):
        rec = dict(frame=packet['frame'], seconds=packet['elapsed_s'], image=store(packet['image']),
                   recent=[[t, store(jpeg)] for t, jpeg in packet['frames']],
                   held=packet['held'], program=packet['program'])
        if not records:
            rec['info'] = packet['info']
        records.append(rec)
        return original(gateway, packet, tools)

    gga_gateway.GGAGateway._observation_request = observe
    try:
        runner.practice(SimpleNamespace(games=game, minutes=3, notebook=args.notebook, output=args.output,
                                        practice_date=date(2026,12,26), practice_seed_salt=args.salt,
                                        hash_frames=True, reuse_tool_catalog=True), args.kit)
    finally:
        gga_gateway.GGAGateway._observation_request = original
        if args.output.is_dir():
            path = args.output/'pictures'
            path.mkdir()
            for digest, data in images.items():
                (path/(digest+'.jpg')).write_bytes(data)
            (args.output/'pictures.json').write_text(json.dumps(records, separators=(',',':'))+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('project','kit','notebook','output'):
        parser.add_argument(name, type=lambda s:Path(s).resolve())
    parser.add_argument('--salt')
    play(parser.parse_args())
