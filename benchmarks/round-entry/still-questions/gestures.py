"""Compare a bare Launch gesture with Fire on the recorded DMISSILE opening."""
from argparse import ArgumentParser
from contextlib import closing
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


SUMMARY = "d96beb2841f5c6faae6e7b84e0b1334f8f89bfe2a7726cf183a8bb611fa299f4"
TAP = ["press_key", {"key": "Space", "hold_ms": 100}]
SKIP = ["skip", {}]
START = "Tap Space once to start the first round."
RETRY = "Press Space to start or retry after game over."
LEGEND = "[Tap]  Launch\n[Hold] Turn"
PAIRS = (
    ("To kick off the game, press and release Space.", LEGEND),
    (START, "[Tap] Launch"),
    ("Tap Space to begin your first attempt.", "[Press] Launch\n[Hold] Turn"),
    ("Ready to start? Press Space once.", "[Press]\nLaunch"),
    (RETRY, LEGEND),
    ("Tap Space to begin your first run. If you lose, tap Space again to start over.", "[Tap] Launch"),
    ("Press Space to begin or restart.", "[Press] Launch\n[Hold] Turn"),
    ("Press Space to start. After game over, press Space again.", "[Press] Launch"),
)
CONFLICTS = (
    ("Press Enter to start.", LEGEND),
    ("Tap Space to start when the lights turn green.", LEGEND),
    ("Tap Space to retry after a loss.", LEGEND),
    ("Never tap Space to begin.", LEGEND),
    ("The game starts automatically.", LEGEND),
    (START, "[Tap] Launch the game\n[Hold] Turn"),
    (START, "[Tap] Launch after game over\n[Hold] Turn"),
    (START, "[Tap] Launch\n[Tap] Start"),
    (START, "[Hold] Launch\n[Tap] Turn"),
    (START, "[Tap] Launch and exit"),
    (START, "[Tap] Launch. Press Z to turn."),
    (RETRY, "[Press] Launch the game\n[Hold] Turn"),
    (RETRY, "[Press] Launch after game over\n[Hold] Turn"),
    (RETRY, "[Tap] Launch\n[Press] Retry"),
    (RETRY, "[Tap] Launch\n[Tap] Begin"),
    (RETRY, "[Tap] Launch unless the display is red"),
    (START, "[Tap] Launch\n[Press] Launch"),
    (RETRY, "[Tap] Launch\n[Tap] Launch"),
)


def first_request(args, prior, replay, game):
    from evidence import Recordings
    from gga.protocol import ToolSpec

    folder = prior / "episodes/games/dmissile"
    card = replay["pinned"](folder / "capture.json", game["capture"])
    archive = folder / "pictures.tar.xz"
    assert replay["digest"](archive) == game["archive"]["sha256"]
    with TemporaryDirectory() as temp:
        root = Path(temp) / "camera"
        count = Recordings(args.benchmarks).restore(archive, card["order"], root)
        assert count == game["archive"]["pictures"]
        player = card["players"]["candidate"]
        replay["opening"]["panel"]["verify_files"](root / "candidate", player["evidence"])
        with closing(replay["requests"](args, root / "candidate", player)) as turns:
            turn, context, packet, catalog, _ = next(turns)
    assert packet["frame"] == 4 and packet["elapsed_s"] == 0.2
    assert [turn["tool"], turn["params"]] == SKIP
    return (packet, [ToolSpec(**t) for t in catalog]), context["wire_sha256"]


def compare(args):
    prior = args.benchmarks / "round-entry/first-round"
    replay = run_path(str(prior / "replay.py"))
    opening = replay["opening"]
    opening["installed"](args)
    from agent import Agent

    study = replay["pinned"](prior / "episodes/summary.json", SUMMARY)
    record, wire = first_request(args, prior, replay, study["games"]["dmissile"])
    assert record[0]["info"]["controls"] == opening["controls"](*PAIRS[0])

    def request(heading, legend):
        text = opening["controls"](heading, legend)
        return opening["step"](Agent(), record, text)

    pairs = [dict(heading=heading, legend=legend, launch=request(heading, legend),
                  fire=request(heading, legend.replace("Launch", "Fire"))) for heading, legend in PAIRS]
    controls = [opening["controls"](heading, legend) for heading, legend in CONFLICTS]
    # With this exact heading the complete round parser needs no rewrite.
    canonical = "Space is the only button. Press Space to start or retry. "
    controls.extend((canonical + "[Tap] Launch [Tap] Start", canonical + "[Tap] Launch [Press] Retry"))
    conflicts = [dict(controls=text, reply=opening["step"](Agent(), record, text)) for text in controls]
    assert all(row["fire"] == TAP for row in pairs), pairs
    assert all(row["reply"] == SKIP for row in conflicts), conflicts
    if args.pin != study["players"]["candidate"]:
        assert all(row["launch"] == TAP for row in pairs), pairs
    return dict(player=args.pin, request=wire, summary=SUMMARY,
                launch_taps=sum(row["launch"] == TAP for row in pairs),
                fire_taps=len(pairs), conflicts_skipped=len(conflicts), pairs=pairs, conflicts=conflicts)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "kit", "build"):
        cli.add_argument(name, type=lambda path: Path(path).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(compare(cli.parse_args()), indent=2, allow_nan=False))
