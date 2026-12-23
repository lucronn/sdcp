"""Play the published notebook and preserve each delivered decision picture."""
from argparse import ArgumentParser, Namespace
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch


def capture(stage, output, minutes=10, *, seed_salt=None, game="asteroid_capitalist"):
    if output.exists():
        raise FileExistsError(output)
    kit, source = stage/"kit", stage/"source"
    sys.path[:0] = [str(source), str(kit)]
    from practice_notebook import Observations, practice

    original = Observations.record
    final_pair = []
    def record(observer, log, packet, reply, elapsed_ms):
        jpeg = packet["image"]
        image = observer.folder/"decision-pictures"/(sha256(jpeg).hexdigest()+".jpg")
        if not image.is_file():
            image.parent.mkdir(exist_ok=True)
            image.write_bytes(jpeg)
        final_pair[:] = packet.get("frames", ())[-2:]
        return original(observer, log, packet, reply, elapsed_ms)

    args = Namespace(notebook=stage/"sdcp-contest.ipynb", output=output, games=game,
                     minutes=minutes, hash_frames=True, headed=False, practice_seed_salt=seed_salt)
    try:
        with patch.object(Observations, "record", record):
            practice(args, kit)
    finally:
        if final_pair:
            photos = []
            for seconds, jpeg in final_pair:
                key = sha256(jpeg).hexdigest()
                path = output/"decision-pictures"/(key+".jpg")
                if not path.is_file():
                    path.write_bytes(jpeg)
                photos.append([seconds,key])
            (output/"last-pair.json").write_text(json.dumps(photos)+"\n")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("stage", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--minutes", type=float, default=10)
    cli.add_argument("--seed-salt")
    cli.add_argument("--game", choices=("asteroid_capitalist", "blarglike"), default="asteroid_capitalist")
    args = cli.parse_args()
    capture(args.stage.resolve(), args.output.resolve(), args.minutes, seed_salt=args.seed_salt, game=args.game)
