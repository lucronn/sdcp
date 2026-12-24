"""Place two known waits around a genuine local organizer exchange for calibration."""
from argparse import ArgumentParser
from datetime import date
import os
from pathlib import Path
import runpy
import subprocess
import sys
from time import sleep
from types import SimpleNamespace


HERE = Path(__file__).resolve().parent
PAUSE_S = 0.45


def serve(project, frame, command):
    sys.path.insert(0, str(project))
    from kaggle_evaluation.gga import gga_inference_server as server

    load = server._load_agent

    def delayed_load(*args, **kwargs):
        player = load(*args, **kwargs)

        def step(obs, tools):
            if obs.frame == frame:
                sleep(PAUSE_S)
            return player.step(obs, tools)

        return SimpleNamespace(step=step)

    # The ordinary clock wraps this player. It sees the wait inside the callback.
    server._load_agent = delayed_load
    sys.argv = [str(project / "practice_notebook.py"), *command]
    runpy.run_path(sys.argv[0], run_name="__main__")


def play(args):
    os.environ.update(GGA_ROOT=str(args.kit), GGA_HEADLESS="1",
                      GGA_GAMES=args.game, GGA_MINUTES=str(args.minutes))
    sys.path[:0] = [str(args.project), str(args.kit), str(HERE.parents[1] / "unfamiliar-paddle")]
    import practice_notebook as practice
    from kaggle_evaluation import gga_gateway
    from play import play as play_game

    request = gga_gateway.GGAGateway._observation_request

    def delayed_request(gateway, packet, tools):
        if packet["frame"] == args.prepare_frame:
            sleep(PAUSE_S)
        return request(gateway, packet, tools)

    class CalibrationProcess:
        def __getattr__(self, name):
            return getattr(subprocess, name)

        def Popen(self, command, *positional, **options):
            if (isinstance(command, (tuple, list)) and len(command) >= 4
                    and command[0] == sys.executable and Path(command[1]) == args.project / "practice_notebook.py"
                    and command[2] in ("--serve", "--serve-gap-clocks")):
                command = [sys.executable, str(Path(__file__).resolve()), "--participant",
                           str(args.project), str(args.player_frame), *command[2:]]
            return subprocess.Popen(command, *positional, **options)

    gga_gateway.GGAGateway._observation_request = delayed_request
    practice.subprocess = CalibrationProcess()
    try:
        if args.game == "columns":
            play_game(args.project, args.kit, args.notebook, args.output, args.game,
                      args.minutes, args.day, args.salt)
        else:
            normal = SimpleNamespace(notebook=args.notebook, games=args.game, output=args.output,
                                     minutes=args.minutes, practice_date=date.fromisoformat(args.day),
                                     practice_seed_salt=args.salt, hash_frames=True, reuse_tool_catalog=True)
            practice.practice(normal, args.kit)
    finally:
        gga_gateway.GGAGateway._observation_request = request
        practice.subprocess = subprocess


if __name__ == "__main__":
    if sys.argv[1:2] == ["--participant"]:
        serve(Path(sys.argv[2]), int(sys.argv[3]), sys.argv[4:])
    else:
        parser = ArgumentParser(description=__doc__)
        for name in ("project", "kit", "notebook", "output"):
            parser.add_argument(name, type=lambda value: Path(value).resolve())
        parser.add_argument("--game", default="columns")
        parser.add_argument("--minutes", type=float, default=.5)
        parser.add_argument("--day", default="2027-03-02")
        parser.add_argument("--salt", default="columns-mar02")
        parser.add_argument("--prepare-frame", type=int, default=332)
        parser.add_argument("--player-frame", type=int, default=452)
        args = parser.parse_args()
        assert args.prepare_frame != args.player_frame
        play(args)
