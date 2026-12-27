"""Replay the installed contest copy on nine block games and four maze recordings."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from build_player import BENCH, HERE, SELECTED, digest, read


def check_blocks(book, reader, kit, participant):
    from replay_games import FIRST, recoveries, replay, verify_modules

    package = read(HERE / "package.json")
    protocol = read(HERE / "protocol.json")
    module = protocol["modules"]["trial"]
    sys.path[:0] = [str(participant), str(reader), str(kit)]
    modules = verify_modules(participant, book.read_bytes(), package, module)
    assert len(package["native_helpers"]) == 7

    import agent
    import falling_blocks
    import growing_trail

    for loaded in (agent, falling_blocks, growing_trail):
        assert Path(loaded.__file__).resolve().parent == participant

    earlier = read(FIRST / "results.json")["games"]
    blocks = {}
    for series, cases in (("original", earlier), ("live", protocol["boards"])):
        reference = read(HERE / "controls" / f"{series}-trial.json")
        assert reference["notebook"] == package["notebook"] and reference["modules"] == len(modules)
        assert reference["games"].keys() == cases.keys()
        games = {}
        for case in cases:
            if series == "original":
                path = FIRST / f"{case}-trial.tar.xz"
                previous = earlier[case]["trial"]
                pin = dict(previous, agent=previous["source"])
                assert digest(path) == previous["archive_sha256"]
            else:
                path = HERE / f"{case}-trial.tar.xz"
                pin = dict(package, falling_blocks=module)
            with recoveries(falling_blocks, "trial") as events:
                game = replay(path, agent.Agent(), pin)
            game["recoveries"] = events
            assert json.loads(json.dumps(game)) == reference["games"][case], path.name
            games[case] = game
        blocks[series] = games
    return dict(modules=modules, blocks=blocks)


def check_mazes(participant, kit, cache):
    sys.path.insert(0, str(SELECTED))
    from check_steps import observe, verify_event
    from fresh import load_case, replay_camera

    plan = read(SELECTED / "series.json")
    index = read(SELECTED / "series-archives.json")
    expected = read(SELECTED / "results.json")["boards"]
    package = read(HERE / "package.json")
    cache.mkdir(parents=True, exist_ok=True)
    mazes = {}
    for case in plan["days"]:
        rows, _, card, _, camera = load_case(case, "trial", plan, index, cache, study=SELECTED)
        assert card == expected[case]["trial"]
        trace = replay_camera(participant, kit, cache, camera, index, rows, package, monitor=observe)
        assert Path(sys.modules["agent"].__file__).resolve().parent == participant
        assert trace["first_change"] is None and trace["matched"] == card["replies"] == 1199
        steps = [verify_event(rows, event) for event in trace["decisions"]]
        assert json.loads(json.dumps(steps)) == expected[case]["steps"]
        mazes[case] = dict(replies=trace["matched"], confirmed=sum(s["confirmed"] for s in steps),
                           forks=sum(s["route"]["tied_cases"] > 0 for s in steps),
                           camera=trace["camera_sha256"])
    assert mazes == read(SELECTED / "controls.json")["installed"]["mazes"]
    return mazes


def verify(book, reader, kit, cache, participant):
    identity = digest(book)
    assert read(participant / "listening.json")["notebook_sha256"] == identity
    # The historical block and maze readers import different modules named replay.
    command = [sys.executable, "-B", __file__, book, reader, kit, cache, "--participant", participant, "--blocks"]
    checked = json.loads(subprocess.check_output(command))
    mazes = check_mazes(participant, kit, cache)
    return dict(notebook=identity, **checked, mazes=mazes)


def run(book, reader, kit, cache, participant=None):
    files = read(BENCH / "submission-output/public-roster/hosted-linux/inputs.json")["files"]
    assert len(files) == 102 and all(digest(kit / name) == pin for name, pin in files.items())
    if participant:
        return verify(book, reader, kit, cache, participant)

    sys.path[:0] = [str(kit), str(reader), str(BENCH / "unfamiliar-paddle")]
    from camera_replay import participant as launch

    with TemporaryDirectory() as temp:
        folder = Path(temp).resolve() / "notebook"
        with launch(reader, kit, book, folder) as (_, identity):
            assert identity == digest(book)
        return verify(book, reader, kit, cache, folder)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("book", "reader", "kit", "cache"):
        cli.add_argument(name, type=lambda path: Path(path).resolve())
    cli.add_argument("--participant", type=lambda path: Path(path).resolve(),
                     help="Use the installed notebook left by a live starter run")
    cli.add_argument("--blocks", action="store_true", help="Check only the installed block player")
    if not __debug__:
        cli.error("Enable assertions to verify the notebook")
    args = cli.parse_args()
    if args.blocks:
        if args.participant is None:
            cli.error("--blocks requires --participant")
        result = check_blocks(args.book, args.reader, args.kit, args.participant)
    else:
        result = run(args.book, args.reader, args.kit, args.cache, args.participant)
    print(json.dumps(result, indent=2, allow_nan=False))
