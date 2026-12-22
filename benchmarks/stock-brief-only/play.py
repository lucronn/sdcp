"""Record the organizer's outgoing serialized requests while running the ordinary practice CLI."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys
from unittest.mock import patch


def play(stage, run, arm, date, salt=None, *, cached=False, pictures=False):
    source, kit = stage / "source", stage / "kit"
    sys.path[:0] = [str(source), str(kit)]
    os.environ.update(GGA_ROOT=str(kit), GGA_GAMES="all", GGA_MINUTES="0.5", GGA_HEADLESS="1", PYTHONPATH=str(kit))
    os.environ.pop("GGA_SEED_SALT", None)
    from kaggle_evaluation import gga_gateway
    from kaggle_evaluation.core import relay, serialization

    send = relay.Client._send_with_deadline
    episode = gga_gateway.GGAGateway._play_episode
    rows = {}
    camera = {}
    game = None

    def begin(gateway, instance, game_id, *args, **kwargs):
        nonlocal game
        game = game_id
        if game in rows:
            raise RuntimeError(f"Retried game {game}")
        rows[game] = []
        return episode(gateway, instance, game_id, *args, **kwargs)

    def outgoing(client, request):
        args = request.args
        if request.name == "predict" and len(args) == 1:
            fields = args[0].dict_value.payload_map
            if "observation" in fields:
                packet = fields["observation"].dict_value.payload_map
                frame = serialization.deserialize(packet["frame"])
                jpeg = bytes(packet["image"].bytes_value)
                image = sha256(jpeg).hexdigest()
                strip = [(at, sha256(data).hexdigest()) for at, data in serialization.deserialize(packet["frames"])]
                info = serialization.deserialize(packet["info"])
                tools = fields["tools"].SerializeToString(deterministic=True)
                rows[game].append(dict(frame=frame, image=image, strip=strip, info=info,
                                       tools=sha256(tools).hexdigest(), fields=sorted(packet)))
                if pictures:
                    camera.setdefault(image, jpeg)
        return send(client, request)

    argv = [str(source / "practice_notebook.py"), str(stage / "sdcp-contest.ipynb"), str(run),
            "--official", str(kit), "--games", "all", "--minutes", ".5", "--hash-frames", "--practice-date", date]
    if arm == "withheld":
        argv.append("--withhold-game-labels")
    if salt:
        argv.extend(["--practice-seed-salt", salt])
    if cached:
        argv.append("--reuse-tool-catalog")
    try:
        with patch.object(relay.Client, "_send_with_deadline", outgoing), patch.object(
            gga_gateway.GGAGateway, "_play_episode", begin
        ), patch.object(sys, "argv", argv):
            runpy.run_path(argv[0], run_name="__main__")
    finally:
        if run.is_dir():
            (run / "packets.json").write_text(json.dumps(rows, separators=(",", ":")) + "\n")
            if pictures:
                dest = run / "decision-pictures"
                dest.mkdir()
                for key, data in camera.items():
                    (dest / (key + ".jpg")).write_bytes(data)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stage", type=Path)
    cli.add_argument("run", type=Path)
    cli.add_argument("arm", choices=("named", "withheld"))
    cli.add_argument("date")
    cli.add_argument("--salt")
    cli.add_argument("--cached", action="store_true")
    cli.add_argument("--pictures", action="store_true")
    args = cli.parse_args()
    play(args.stage.resolve(), args.run.resolve(), args.arm, args.date, args.salt,
         cached=args.cached, pictures=args.pictures)
